# Caleb John Daniel Balakumar · 3D Portfolio

A scroll-driven 3D portfolio: a 3D bust of me that the camera moves around as you scroll through my résumé, projects and achievements.

- **About me:** first-year Electronics and Communication Engineering student at Chennai Institute of Technology, working on VLSI, FPGA and AI projects.
- **Links:** [GitHub](https://github.com/calebjohndan-hoop) · [LinkedIn](https://www.linkedin.com/in/caleb-john-daniel-balakumar) · calebjohndan@gmail.com

## Credits

The scene code (React Three Fiber, scroll-driven camera, post-processing) is the open-source project **sen-3d-resume** by Sen Zheng, MIT licensed. Original 3D portfolio code by Sen Zheng: https://about.senbuzy.com. See `LICENSE` and `NOTICE`.

All personal content here (character model, stickers, résumé text, project write-ups, section covers) is my own and replaces Sen's. The studio HDR lighting map was generated procedurally for this project.

## Run locally

```bash
cd web
npm ci
npm run dev      # development
npm run build    # production build into web/dist
```

Pushes to `main` build and deploy to GitHub Pages through `.github/workflows/deploy.yml`.

## Rebuilding the 3D character

`tools/build_glb.py` (run under Blender's Python) turns a head model plus sticker images into `web/public/models/me.glb` with the camera path the site expects. See `tools/README.md`.
