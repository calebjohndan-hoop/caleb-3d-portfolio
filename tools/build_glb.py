"""Build web/public/models/me.glb from your face model and your stickers.

Runs inside Blender with no window. It does what Sen did by hand in sen.blend:
  1. imports your face glb (from Meshy or any image-to-3D tool), centres it and scales it to Sen's size
  2. lays each sticker PNG on the face: a small grid plane with a Shrinkwrap (Project) modifier
  3. adds the empties the site looks for: focus-0 (hero), focus-1..N (one per CV entry), focus-works
  4. keyframes a camera into a clip named CameraAction: frame 0 = hero, frame 50*k = CV entry k,
     last frame = works
  5. exports me.glb (WebP textures) and, with --preview, one still per camera stop

Usage (from the repo root):
  blender -b --python tools/build_glb.py -- --face face-in/face.glb --stickers stickers \
      --out web/public/models/me.glb --entries 5 [--turn 0] [--size 0.13] [--layout layout.json] [--dist 1] [--preview previews]

Stickers are used in filename order. The first N go on the N CV stops; the rest are decoration.
--layout takes a JSON list of [x, z] pairs from -1 to 1 (across, up) to choose where each sticker goes.
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

FRAMES_PER_NODE = 50  # must match web/src/data/focusPoints.ts
HEAD_HEIGHT = 1.906  # Sen's head height, so the site's lights, depth of field and camera feel stay right

# Where stickers go, as [across, up] from -1 to 1 over the head's front. First ones are the CV stops.
DEFAULT_LAYOUT = [
    [0.42, 0.15], [-0.42, 0.15], [0.3, 0.5], [-0.3, 0.5], [0.0, -0.35],
    [0.55, -0.15], [-0.55, -0.15], [0.0, 0.72], [0.25, -0.55], [-0.25, -0.55],
    [0.6, 0.4], [-0.6, 0.4], [0.15, 0.3], [-0.15, 0.3], [0.0, 0.1], [0.4, -0.4],
]

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--face", required=True)
p.add_argument("--stickers", required=True)
p.add_argument("--out", required=True)
p.add_argument("--entries", type=int, default=5)
p.add_argument("--turn", type=float, default=0, help="degrees to spin the face about the vertical axis")
p.add_argument("--size", type=float, default=0.13, help="sticker width in metres (head is ~1.9 tall)")
p.add_argument("--layout")
p.add_argument("--dist", type=float, default=1.0, help="multiply every camera distance, e.g. 1.9 for a bust with shoulders")
p.add_argument("--camera", choices=["front", "sen"], default="front",
               help="sen: close, varied angles across a sticker-covered cheek, pull back to the whole face on the "
                    "last CV stop, then the back of the head for Works (like Sen's site). Needs a full 3D head")
p.add_argument("--close", type=float, default=1.0, help="sen camera: metres from each CV sticker (Sen's is about 1)")
p.add_argument("--orbit", default="35,55", help="sen camera: degrees off the front at the first and last close-up")
p.add_argument("--face-v", type=float, default=0.1, help="height (-1 to 1) of the middle of the face, for the wide shots")
p.add_argument("--max-faces", type=int, help="thin the face mesh to about this many triangles (AI 3D heads are dense)")
p.add_argument("--draco", action="store_true",
               help="compress the mesh (the site's useGLTF decodes it); shrinks dense AI heads without thinning them")
p.add_argument("--camera-copy", help="a reference me.glb (e.g. Sen's): copy its CameraAction frame by frame, moved onto "
               "this face, and put the CV stickers exactly where its camera looks. Use with --camera sen")
p.add_argument("--copy-scale", type=float, default=1.0, help="with --camera-copy: shrink the path towards the face (smaller face)")
p.add_argument("--copy-orbit", type=float, default=1.0, help="with --camera-copy: scale how far round the head the camera goes")
p.add_argument("--copy-hero", type=float, default=1.0, help="with --camera-copy: extra pull-back for the opening view, eased out by the first CV stop")
p.add_argument("--works-spin", type=float, default=-330, help="sen camera: degrees the head turns during Works (Sen: -330). "
               "Use a small turn for heads that only look right from the front")
p.add_argument("--hero-dist", type=float, default=1.0, help="extra pull-back for the opening view only, so the whole head fits")
p.add_argument("--hero-v", type=float, default=0.16, help="height (-1 to 1) the opening view aims at; lower puts the head higher on screen")
p.add_argument("--torso", action="store_true", help="add a plain dark torso under a bust that is cut off at the shoulders")
p.add_argument("--preview")
args = p.parse_args(argv)

random.seed(7)  # same sticker tilt every run
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080

# 1. Face -------------------------------------------------------------------
bpy.ops.import_scene.gltf(filepath=args.face)
meshes = [o for o in scene.objects if o.type == "MESH"]
for o in list(scene.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)
for o in meshes:
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = mw
# Meshes named "eye" stay separate objects with their own origin: the site rotates them to follow
# the cursor. Everything else becomes one "face" mesh.
eyes = [o for o in meshes if "eye" in o.name.lower()]
meshes = [o for o in meshes if o not in eyes]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
face = bpy.context.view_layer.objects.active
face.name = "face"
bpy.ops.object.shade_smooth()  # AI meshes often come flat-shaded: lit facets show on the skin up close

# Colour layers left by AI 3D tools (glTF COLOR_0) multiply the texture on the site: blotchy pale patches.
# Keep only "Col", the layer make_cartoon_head.py / clean_head.py paint on purpose.
for a in list(face.data.color_attributes):
    if a.name != "Col":
        face.data.color_attributes.remove(a)
if args.max_faces:
    tris = sum(len(p.vertices) - 2 for p in face.data.polygons)
    if tris > args.max_faces:
        dec = face.modifiers.new("thin", "DECIMATE")
        dec.ratio = args.max_faces / tris
        bpy.ops.object.modifier_apply(modifier="thin")
        print(f"decimated face: {tris} -> {sum(len(p.vertices) - 2 for p in face.data.polygons)} triangles")
face.rotation_mode = "XYZ"
face.rotation_euler.z += math.radians(args.turn)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

corners = [face.matrix_world @ Vector(c) for c in face.bound_box]
lo = Vector([min(c[i] for c in corners) for i in range(3)])
hi = Vector([max(c[i] for c in corners) for i in range(3)])
s = HEAD_HEIGHT / (hi.z - lo.z)
face.location = -(lo + hi) / 2 * s
face.scale = (s, s, s)
bpy.ops.object.transform_apply(location=True, scale=True)
turn = Matrix.Rotation(math.radians(args.turn), 4, "Z")
for e in eyes:
    e.matrix_world = Matrix.Translation(-(lo + hi) / 2 * s) @ Matrix.Scale(s, 4) @ turn @ e.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    e.select_set(True)
    bpy.context.view_layer.objects.active = e
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
corners = [Vector(c) for c in face.bound_box]
half = Vector([max(abs(c[i]) for c in corners) for i in range(3)])
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()


def hit_front(u, v):
    """Shoot a ray from in front of the face (-Y, Blender's front) at (u, v) and return (point, normal)."""
    origin = Vector((u * half.x, -10, v * half.z))
    ok, loc, normal, *_ = scene.ray_cast(depsgraph, origin, Vector((0, 1, 0)))
    return (loc, normal.normalized()) if ok else None


# 1b. Copy a reference camera path ------------------------------------------
ref_mats = []
if args.camera_copy:
    before = set(scene.objects)
    actions_before = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=args.camera_copy)
    new = [o for o in scene.objects if o not in before]
    ref_cam = next(o for o in new if o.type == "CAMERA")
    ref_focus = {o.name.split(".")[0]: o.matrix_world.translation.copy() for o in new if o.name.startswith("focus-")}
    ref_lens, ref_sensor = ref_cam.data.lens, ref_cam.data.sensor_width
    f1 = int(ref_cam.animation_data.action.frame_range[1])
    for f in range(0, f1 + 1):
        scene.frame_set(f)
        ref_mats.append(ref_cam.matrix_world.copy())
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    for a in set(bpy.data.actions) - actions_before:  # free the names CameraAction etc. for ours
        bpy.data.actions.remove(a)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    our_hero = (hit_front(0, args.face_v) or (Vector((0, -half.y, args.face_v * half.z)), None))[0]
    delta = our_hero - ref_focus["focus-0"]  # move the whole reference path onto this face

    def adapt(m):
        """Reference camera matrix -> this face: moved, shrunk towards the face, orbit angle scaled."""
        loc, q, _ = m.decompose()
        loc = our_hero + (loc + delta - our_hero) * args.copy_scale
        rel = loc - our_hero
        ang = math.atan2(rel.x, -rel.y)  # 0 = straight in front
        turn = Matrix.Rotation(ang * args.copy_orbit - ang, 4, "Z")
        return our_hero + turn @ rel, turn.to_quaternion() @ q, turn

    ref_mats = [adapt(m) for m in ref_mats]
    for f in range(min(FRAMES_PER_NODE, len(ref_mats))):  # pull the opening view back, easing into the copied path
        t = f / FRAMES_PER_NODE
        extra = 1 + (args.copy_hero - 1) * (1 - t * t * (3 - 2 * t))
        loc, q, turn = ref_mats[f]
        ref_mats[f] = (our_hero + (loc - our_hero) * extra, q, turn)
    # where the reference camera looks at each stop, in this face's space
    ref_aims = [our_hero + ref_mats[min(FRAMES_PER_NODE * k, f1)][2] @ ((ref_focus.get(f"focus-{k}", ref_focus["focus-0"]) + delta - our_hero) * args.copy_scale)
                for k in range(0, args.entries + 1)]
    print(f"copied {len(ref_mats)} camera frames")

# 2. Stickers ----------------------------------------------------------------
layout = json.load(open(args.layout)) if args.layout else DEFAULT_LAYOUT
files = sorted(f for f in os.listdir(args.stickers) if f.lower().endswith((".png", ".webp")) and f != "contact.png")
if len(files) < args.entries:
    sys.exit(f"Need at least {args.entries} stickers (one per CV entry), found {len(files)}")

stops = []  # (point, normal) for each CV stop
for i, name in enumerate(files[: len(layout)]):
    hit = hit_front(*layout[i][:2])
    if not hit:
        print(f"skip {name}: nothing to stick to at {layout[i]}")
        continue
    point, normal = hit
    img = bpy.data.images.load(os.path.abspath(os.path.join(args.stickers, name)))
    w = args.size * (layout[i][2] if len(layout[i]) > 2 else 1)  # optional third value: size multiplier
    h = w * img.size[1] / img.size[0]

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=9, y_subdivisions=9, size=1)
    st = bpy.context.object
    st.name = f"sticker{i}"
    st.scale = (w, h, 1)
    st.rotation_mode = "QUATERNION"
    roll = Quaternion(normal, math.radians(random.uniform(-15, 15)))
    st.rotation_quaternion = roll @ normal.to_track_quat("Z", "Y")
    st.location = point + normal * 0.05

    sw = st.modifiers.new("stick", "SHRINKWRAP")
    sw.target = face
    sw.wrap_method = "PROJECT"
    sw.use_project_z = True
    sw.use_negative_direction = True
    sw.use_positive_direction = True
    sw.offset = 0.004 + 0.0008 * i  # Sen used 3-5 mm so the sticker sits just above the skin

    mat = bpy.data.materials.new(f"sticker{i}")
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    bsdf = nodes["Principled BSDF"]
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.45
    st.data.materials.append(mat)

    if len(stops) < args.entries:
        stops.append((point, normal))

if len(stops) < args.entries:
    sys.exit(f"Only {len(stops)} stickers landed on the face, need {args.entries}. Try --layout or --turn.")

if args.torso:  # carry the shirt on below the cut, so the shoulders run off the bottom of the screen like Sen's
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
    torso = bpy.context.object
    torso.name = "torso"
    torso.scale = (half.x * 1.02, half.y * 0.85, 1.3)
    torso.location = (0, half.y * 0.15, -half.z - 1.3 + 0.35)
    bpy.ops.object.shade_smooth()
    tm = bpy.data.materials.new("torso")
    tm.use_nodes = True
    tm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.022, 1)
    tm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    torso.data.materials.append(tm)

# 3. Focus empties -----------------------------------------------------------
def empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    scene.collection.objects.link(e)
    return e


hero = hit_front(0, args.face_v) or (Vector((0, -half.y, args.face_v * half.z)), Vector((0, -1, 0)))
works = hit_front(0, -0.15) or hero
if args.camera == "sen":
    works = hero  # Sen's Works view slides sideways off the whole face, so it keeps focus on the face
empty("focus-0", hero[0])
for k, (pt, n) in enumerate(stops, start=1):
    last_wide = args.camera == "sen" and k == len(stops)
    empty(f"focus-{k}", hero[0] if last_wide else pt + n * 0.005)
empty("focus-works", works[0])

# 4. Camera ------------------------------------------------------------------
cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 50
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.rotation_mode = "QUATERNION"


def shot(frame, target, normal, dist, side=0.0, lift=0.0, frame_left=0.0):
    """frame_left pushes the target towards the left of the screen, so the CV text on the right
    doesn't sit on top of the sticker (the CV column is on the right, like Sen's site)."""
    right = normal.cross(Vector((0, 0, 1))).normalized()
    dist *= args.dist
    pos = target + normal * dist + right * side + Vector((0, 0, lift))
    screen_right = (target - pos).normalized().cross(Vector((0, 0, 1))).normalized()
    aim = target + screen_right * frame_left
    q = (aim - pos).to_track_quat("-Z", "Y")
    if cam.animation_data and cam.animation_data.action and q.dot(cam.rotation_quaternion) < 0:
        q.negate()  # keep the turn short between keys
    cam.location = pos
    cam.rotation_quaternion = q
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_quaternion", frame=frame)


hero_shot = hit_front(0, args.hero_v) or hero  # the hero frames a little lower, so the head sits high above the title
shot(0, hero_shot[0], Vector((0, -1, 0)), dist=(2.4 if args.camera == "front" else 2.75) * args.hero_dist, lift=0.1)
last = FRAMES_PER_NODE * (args.entries + 1)
if args.camera == "sen":
    # Measured from Sen's CameraAction: close-ups about 1 m from the sticker, about 45 degrees off the
    # front, a little below it (looking up), sliding one way down the cheek; a dead stop at every key;
    # a pull-back to the whole face; Works slides straight sideways without turning.
    front = Vector((0, -1, 0))
    close = stops[:-1] if not ref_mats else []
    side_sign = -1 if sum(p.x for p, _ in close) < 0 else 1
    for k, (pt, n) in enumerate(close, start=1):
        t = (k - 1) / max(len(close) - 1, 1)  # 0 at the first close-up, 1 at the last
        a0, a1 = map(float, args.orbit.split(","))
        ang = math.radians(a0 + (a1 - a0) * t)  # orbit gently round the cheek, one way
        s = (1 if pt.x > 0 else -1) if abs(pt.x) > 0.05 else side_sign  # orbit on the sticker's own cheek
        view = Vector((s * math.sin(ang), -math.cos(ang), 0))
        shot(FRAMES_PER_NODE * k, pt, view, dist=args.close / args.dist, lift=-0.05 - 0.1 * t, frame_left=0.15)
    wide = FRAMES_PER_NODE * len(stops)
    from bpy_extras import anim_utils  # Blender 4.4+ keeps f-curves in a channel bag per action slot

    if ref_mats:  # the reference path, frame by frame, moved onto this face
        cam_data.lens, cam_data.sensor_width = ref_lens, ref_sensor
        last = len(ref_mats) - 1
        prev = None
        # Keep the reference camera's positions and easing, but turn it at each stop so our sticker sits
        # where the reference's focus point sat on screen; blend that turn along the path in between.
        targets = [hero[0]] + [pt for pt, _ in stops[:-1]] + [hero[0]]
        keys = [min(FRAMES_PER_NODE * k, last) for k in range(len(targets))]
        fix = [(ref_aims[min(k, len(ref_aims) - 1)] - ref_mats[f][0]).normalized().rotation_difference(
            (targets[k] - ref_mats[f][0]).normalized()) for k, f in enumerate(keys)]
        dist = [0.0]
        for f in range(1, last + 1):
            dist.append(dist[-1] + (ref_mats[f][0] - ref_mats[f - 1][0]).length + 1e-6)
        prev = None
        for f, (loc, q, _) in enumerate(ref_mats):
            k = max(i for i in range(len(keys)) if keys[i] <= f)
            if k + 1 < len(keys):
                t = (dist[f] - dist[keys[k]]) / max(dist[keys[k + 1]] - dist[keys[k]], 1e-6)
                corr = fix[k].slerp(fix[k + 1], t)
            else:
                corr = fix[k]
            q = corr @ q
            if prev is not None and q.dot(prev) < 0:
                q.negate()
            prev = q
            cam.location, cam.rotation_quaternion = loc, q
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_quaternion", frame=f)
    else:
        last = wide + 100  # Sen's Works segment is 100 frames
        shot(wide, hero[0], front, dist=2.45, side=0.2, lift=0.1, frame_left=0.3)
        cam.location = cam.location + Vector((1.1, 0, 0))  # Works: same view, slid to the right
        cam.keyframe_insert("location", frame=last)
        cam.keyframe_insert("rotation_quaternion", frame=last)
        bag = anim_utils.action_get_channelbag_for_slot(cam.animation_data.action, cam.animation_data.action_slot)
        for fc in bag.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "SINE"
                kp.easing = "EASE_IN_OUT"  # ease out of and into every stop

    # Works: the head turns about 330 degrees while the camera slides (Sen's manAction). Everything on
    # the head (eyes, stickers, focus points) is parented to it so it turns too.
    for o in list(scene.objects):
        if o is not face and o is not cam and o.parent is None:
            o.parent = face
            o.matrix_parent_inverse = face.matrix_world.inverted()
    face.rotation_mode = "XYZ"
    face.rotation_euler = (0, 0, 0)
    face.keyframe_insert("rotation_euler", index=2, frame=wide)
    face.rotation_euler.z = math.radians(args.works_spin)
    face.keyframe_insert("rotation_euler", index=2, frame=last)
    face.animation_data.action.name = "faceAction"
    for fc in anim_utils.action_get_channelbag_for_slot(face.animation_data.action, face.animation_data.action_slot).fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "SINE"
            kp.easing = "EASE_IN_OUT"
else:
    for k, (pt, n) in enumerate(stops, start=1):
        side = 0.12 if k % 2 else -0.12
        shot(FRAMES_PER_NODE * k, pt, n, dist=0.8, side=side, frame_left=0.17)
    shot(last, works[0], Vector((-0.5, -1, 0)).normalized(), dist=1.7, lift=0.15)
cam.animation_data.action.name = "CameraAction"
scene.frame_start, scene.frame_end = 0, last

# 5. Export ------------------------------------------------------------------
os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=args.out,
    export_format="GLB",
    export_cameras=True,
    export_apply=True,  # bakes the Shrinkwrap into the sticker shapes
    export_animations=True,
    export_animation_mode="ACTIONS",
    export_image_format="WEBP",
    export_vertex_color="ACTIVE",
    export_draco_mesh_compression_enable=args.draco,  # keeps painted skin colours (make_cartoon_head.py); no effect without them
)
print(f"wrote {args.out}: {len(stops)} CV stops, {len([o for o in scene.objects if o.name.startswith('sticker')])} stickers, {last} frames")

if args.preview:
    os.makedirs(args.preview, exist_ok=True)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 33
    for f in [0] + [FRAMES_PER_NODE * k for k in range(1, args.entries + 1)] + [last]:
        scene.frame_set(f)
        scene.render.filepath = os.path.abspath(os.path.join(args.preview, f"frame-{f:03d}.png"))
        bpy.ops.render.render(write_still=True)
    print("previews in", args.preview)
