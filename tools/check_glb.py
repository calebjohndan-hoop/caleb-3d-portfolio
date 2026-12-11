"""Check a me.glb has everything web/src/scene/Scene.tsx looks for. Plain Python, no installs.

Usage: python3 tools/check_glb.py web/public/models/me.glb [entries]
"""
import json
import os
import struct
import sys

path = sys.argv[1]
entries = int(sys.argv[2]) if len(sys.argv) > 2 else 5
data = open(path, "rb").read()
assert data[:4] == b"glTF", "not a .glb file"
length = struct.unpack("<I", data[12:16])[0]
gltf = json.loads(data[20:20 + length])

names = {n.get("name") for n in gltf["nodes"]}
cameras = [n for n in gltf["nodes"] if "camera" in n]
clips = {a.get("name"): a for a in gltf.get("animations", [])}
problems = []
if not cameras:
    problems.append("no camera node")
if "CameraAction" not in clips:
    problems.append(f"no CameraAction clip (found {sorted(clips)})")
for name in ["focus-0"] + [f"focus-{k}" for k in range(1, entries + 1)]:
    if name not in names:
        problems.append(f"missing empty {name}")
if "focus-works" not in names:
    print("note: no focus-works, the works section reuses the last CV stop")

frames = None
if "CameraAction" in clips:
    sampler_inputs = {s["input"] for s in clips["CameraAction"]["samplers"]}
    frames = round(max(gltf["accessors"][i]["max"][0] for i in sampler_inputs) * 24)
    if frames < 50 * entries:
        problems.append(f"CameraAction is {frames} frames, needs at least {50 * entries} for {entries} entries")

mb = os.path.getsize(path) / 1e6
if mb > 5:
    problems.append(f"{mb:.1f} MB, keep it under 5 MB so the site loads fast")

stickers = sorted(n for n in names if n and n.startswith("sticker"))
print(f"{path}: {mb:.2f} MB, {len(stickers)} stickers, CameraAction {frames} frames")
if problems:
    sys.exit("FAIL\n- " + "\n- ".join(problems))
print("OK")
