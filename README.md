# Anima

Paint program for Windows: [`app/`](app/README.md). Command line and MCP server
for agents: [`cli/`](cli/README.md). Below, a Krita plugin.

## Angle Reference

A dockable 3D reference head for Krita: turn it to any angle and draw from it. No photos, no network,
no extra dependencies. Tried in Krita 5.3.5 and 6.0.5 on Linux.

### Install

1. Krita: **Tools > Scripts > Import Python Plugin from File**, pick `anima_angleref.zip`.
   Or copy `anima_angleref.desktop` and the `anima_angleref` folder from `pykrita/` into Krita's
   `pykrita` folder (**Settings > Manage Resources > Open Resource Folder**).
2. Restart Krita, enable **Anima Angle Reference** in **Settings > Configure Krita > Python Plugin Manager**,
   restart again.
3. **Settings > Dockers > Angle Reference**. Drag it out or make it taller for a bigger head.

### Use

| Tab | What it does |
|---|---|
| (the head) | Drag to turn: sideways is yaw, up/down is pitch. |
| Pose | Yaw, pitch, roll sliders and number fields; 15° snapping; front, 3/4, profile, up-shot, down-shot, random. |
| Light | Drag the dot: centre lights from the front, dashed ring from the side, rim from behind. Soft, flat (two-tone) or no shading; core-shadow line. |
| Head | Loomis or planes head; child, teen, adult; narrow/wide; jaw short/long; each guide on or off. |
| Drill | A new random angle every 30 s, 60 s, 2 min or 5 min, with a countdown and a list of the angles drawn. |
| Timeline | Keyframe the turn and bake it into an animation layer. |

Number fields take the keyboard only when clicked; press Enter to hand it back to the canvas.

### Putting the head on your drawing

- **Pin to canvas** draws the current view into a locked, faded, blue layer under your drawing (above a
  white Background layer, so you can see it). Pinning again replaces it. **Unpin** removes it.
- **Krita's own File > Export includes that layer.** Use **Export without ref…** in the panel, or Unpin first.
  Saving a `.kra` keeps the layer.
- If you want something Krita never exports: **Copy view**, then **Edit > Paste as Reference** (accept the
  color profile question). It sits above your lines, not under them; lower its opacity in the
  reference images tool.

### Head turns and character sheets

1. On the **Timeline** tab set **Frame**, pose the head, press **Set key**. **Use timeline frame** reads
   Krita's current frame. **Turnaround keys** makes front, profile, back over 24 frames.
2. Scrub **Frame** to preview.
3. **Bake to timeline** draws the turn into the layer "Angle reference (turn)", one picture every N frames
   (N shrinks if needed so every key gets a picture).

Krita plugins cannot keyframe a panel's settings, so the bake is pictures: change a key, then bake again.
Keys are not saved with the file and are gone when Krita closes; the baked layer stays.
**Render Animation** includes the baked layer: hide or unpin it first.

### Changing the heads

`pykrita/anima_angleref/models/*.json` are small hand-written meshes (units and layout are described in the
files). Restart Krita after editing.

### Checks

    python3 -B tests/test_model.py          # the math; no Qt or Krita needed
    python3 -B tools/shots.py OUTDIR        # panel screenshots, offscreen; needs PyQt5 or PyQt6

MIT license, see [LICENSE](LICENSE).
