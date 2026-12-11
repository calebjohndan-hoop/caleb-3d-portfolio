# 3D portfolio tools

Blender scripts that turn a 3D bust of you (for example a Tripo GLB) and your sticker PNGs into the `me.glb` that [Sen Zheng's 3D résumé](https://github.com/dayinji/sen-3d-resume) loads. Used by the NextWork project "Build a 3D Portfolio Site".

Needs Blender 5.2 LTS or later. Run every command from the root of your `sen-3d-resume` fork, with this repo cloned into `tools/`.

## Build me.glb

```bash
blender -b --python tools/build_glb.py -- \
  --face ~/Downloads/your-model.glb --stickers ~/Desktop/career-stickers \
  --out web/public/models/me.glb --entries 5 \
  --dist 1.9 --camera sen --orbit 30,40 --layout tools/layout-bust.json --face-v 0.35 \
  --torso --draco --max-faces 120000 --preview previews
```

- Stickers go on in filename order. The first `--entries` are the résumé stops; the rest are decoration. Keep only the sticker PNGs in the folder.
- `--layout` places each sticker as `[across, up, size]` from -1 to 1 on the front of the head. `layout-bust.json` keeps them on the cheeks and forehead of a head-and-shoulders bust.
- `--preview previews` renders one still per camera stop. Check them: if a sticker sits on an eye, the hair or the neck, move it in the layout and run again.
- The output has a camera with a `CameraAction` clip (frame 0 is the hero, frame 50·k is résumé stop k, the last frame is Works) and `focus-0` to `focus-N` plus `focus-works`, which is what `web/src/scene/Scene.tsx` looks for.

## Check it

```bash
python3 tools/check_glb.py web/public/models/me.glb 5
```

## Eyes that follow the cursor

A photo-to-3D bust has its eyes painted on. This cuts each eye opening out and swaps it for an eyeball wearing the same texture, named `eye_L` and `eye_R`:

```bash
cp web/public/models/me.glb ~/Desktop/me-backup.glb
blender -b --python tools/split_eyes.py -- --glb ~/Desktop/me-backup.glb \
  --out web/public/models/me.glb --eyes 0.15,0.40 --radius 0.04 --depth 0.05 --ball
```

Add `--check eyes.png` (and no `--ball`) to render the cut in red first. Move `--eyes` (across, up) until both red patches sit on the eyes.

## Licence

MIT. See `LICENSE`.
