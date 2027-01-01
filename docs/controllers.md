# Controller catalog

The built-in gallery contains 39 static controller designs: 23 DualSense, nine DualShock 4, and seven Xbox. The installer, main preview, customization gallery and controller overlay all use this catalog. Buttons, sticks and triggers still show live input.

A custom skin can be installed in `skins/<name>/skin.json` next to the app.

## How the designs are made

Every design is rendered from code in `tools/controllers`; no picture is loaded from anywhere.

| File | Holds |
|---|---|
| `shapes.py` | outlines and button positions of the three controller types |
| `art.py` | the drawn patterns |
| `themes.py` | colours, material and pattern of each design |
| `build.py` | the 3D models and lighting (Blender) |
| `pack.py` | writes `assets/controllers` and `src/controller_catalog.rs` |

To change or add a design, edit `themes.py` and run:

```sh
sh tools/controllers/render.sh "$PWD/target/controller-art"
python tools/controllers/pack.py target/controller-art
```

Rendering skips designs that are already in the folder. It needs Blender 5.2, packing needs Pillow. Button positions must match `Geometry` in `src/pad.rs`. Keep the ids of existing designs: settings store them.
