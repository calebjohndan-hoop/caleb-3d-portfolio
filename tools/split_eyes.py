"""Cut the painted eyes out of a me.glb face into eye_L / eye_R meshes the site can turn.

What a learner does by hand in Blender for the Secret Mission: import me.glb, select each eye's
faces, Separate (P), rename, set the origin to the eyeball's centre, export over me.glb with the
camera, CameraAction and focus-* kept.

  blender -b --python tools/split_eyes.py -- --glb web/public/models/me.glb --out me-eyes.glb \
      --eyes 0.15,0.37 --radius 0.06 [--depth 0.09] [--check check.png]

--eyes is one eye's (across, up) on the head front, -1 to 1, the same units as build_glb.py's
layout; the other eye is its mirror. --radius is the cut size and --depth how far behind the
surface the turning centre sits, both in metres (head is about 1.9 tall).
"""
import argparse
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
p = argparse.ArgumentParser()
p.add_argument("--glb", required=True)
p.add_argument("--out", required=True)
p.add_argument("--eyes", required=True)
p.add_argument("--radius", type=float, default=0.06)
p.add_argument("--depth", type=float, default=0.09)
p.add_argument("--check")
p.add_argument("--ball", action="store_true",
               help="swap each cut patch for an eyeball sphere wearing the patch's texture, so turning it "
                    "doesn't open a hole in the face (a scanned bust has no eyeball behind its painted eyes)")
a = p.parse_args(argv)


def ball(eye, centre, radius):
    """Replace the patch mesh with a UV sphere; each sphere vertex takes the face texture's UV of the
    patch point straight in front of it, so the sphere shows the same painted eye."""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    pm = eye.data
    uvl = pm.uv_layers.active.data
    world = [eye.matrix_world @ v.co for v in pm.vertices]
    tree = BVHTree.FromPolygons(world, [list(f.vertices) for f in pm.polygons])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=radius)
    for v in bm.verts:
        v.co += centre - eye.matrix_world.translation  # mesh space = world minus the origin we set
    uv = bm.loops.layers.uv.new(pm.uv_layers.active.name)
    for f in bm.faces:
        for lp in f.loops:
            w = lp.vert.co + eye.matrix_world.translation
            hit = tree.ray_cast(Vector((w.x, w.y - 2, w.z)), Vector((0, 1, 0)))
            loc, _, i, _ = hit if hit[0] else tree.find_nearest(w)
            poly = pm.polygons[i]
            wts = poly_3d_calc([world[k] for k in poly.vertices], loc)
            lp[uv].uv = sum((uvl[li].uv * wt for li, wt in zip(poly.loop_indices, wts)), Vector((0, 0)))
    mats = list(pm.materials)
    bm.to_mesh(pm)
    bm.free()
    pm.materials.clear()
    for m in mats:
        pm.materials.append(m)
    for poly in pm.polygons:
        poly.use_smooth = True

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a.glb)
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH"]
face = max(meshes, key=lambda o: len(o.data.polygons))  # stickers are tiny planes
corners = [face.matrix_world @ Vector(c) for c in face.bound_box]
lo = Vector([min(c[i] for c in corners) for i in range(3)])
hi = Vector([max(c[i] for c in corners) for i in range(3)])
mid, half = (lo + hi) / 2, (hi - lo) / 2
dg = bpy.context.evaluated_depsgraph_get()

u, v = map(float, a.eyes.split(","))
for name, uu in (("eye_L", abs(u)), ("eye_R", -abs(u))):
    origin = Vector((mid.x + uu * half.x, lo.y - 5, mid.z + v * half.z))
    ok, hit, normal, _, obj, _ = scene.ray_cast(dg, origin, Vector((0, 1, 0)))
    if not ok or obj != face:
        sys.exit(f"{name}: ray missed the face at {uu},{v}")
    inv = face.matrix_world.inverted()
    centre = inv @ hit
    r = a.radius / face.matrix_world.to_scale().x
    bm = bmesh.new()
    bm.from_mesh(face.data)
    for f in bm.faces:
        f.select = (f.calc_center_median() - centre).length < r
    sel = sum(f.select for f in bm.faces)
    bm.to_mesh(face.data)
    bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = face
    face.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    eye = next(o for o in bpy.context.selected_objects if o != face)
    eye.name = eye.data.name = name
    # turning centre: behind the surface, like the middle of an eyeball
    scene.cursor.location = hit - normal.normalized() * a.depth
    bpy.ops.object.select_all(action="DESELECT")
    eye.select_set(True)
    bpy.context.view_layer.objects.active = eye
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    print(f"{name}: {sel} faces, centre {tuple(round(x, 3) for x in scene.cursor.location)}")
    if a.ball:
        ball(eye, scene.cursor.location.copy(), a.depth)
    dg = bpy.context.evaluated_depsgraph_get()

if a.check:  # front render with the eyes tinted red
    for n in ("eye_L", "eye_R"):
        m = bpy.data.materials.new(n + "-check")
        m.diffuse_color = (1, 0, 0, 1)
        scene.objects[n].data.materials.clear()
        scene.objects[n].data.materials.append(m)
    cam = bpy.data.objects.new("check-cam", bpy.data.cameras.new("check-cam"))
    scene.collection.objects.link(cam)
    target = Vector((mid.x, lo.y, mid.z + v * half.z))
    cam.location = target + Vector((0, -2.2, 0))
    cam.rotation_euler = (1.5708, 0, 0)
    cam.data.lens = 85
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = scene.render.resolution_y = 600
    scene.render.filepath = a.check
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    sys.exit(0)

bpy.ops.export_scene.gltf(filepath=a.out, export_format="GLB", export_cameras=True, export_animations=True,
                          export_draco_mesh_compression_enable=True, export_image_format="WEBP")
print("wrote", a.out)
