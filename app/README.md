# Anima paint, version 0.7 (Windows)

Drawing and frame-by-frame animation with a pen: pressure sets the line width,
the pen's eraser end erases. Up to 12 layers a frame and 96 frames, onion skin
(the frame before in blue, after in red) and playback.

## Use

Run `anima.exe`, or `anima.exe picture.anima`. Left: brush, eraser, colour
picker, move, undo, redo. Top: size, pressure, steady lines, mirror, zoom.
Right: colour and layers. Bottom: frames.
Point at a button to see its name.

| Keys | |
|---|---|
| B, E, I | brush, eraser, pick colour (or Ctrl+click) |
| [ , ] | smaller, larger |
| Ctrl+Z, Ctrl+Y | undo, redo (each frame has its own) |
| Ctrl+N, Ctrl+O, Ctrl+S | new, open, save |
| + , -, 0, 1 | zoom in, out, fit window, actual size |
| mouse wheel | zoom at the pointer |
| Space+drag or middle drag | move the picture |
| M, S | mirror the view, steady lines |
| N, PgUp, PgDn, H, Ctrl+E | new layer, layer above, below, show or hide, merge down |
| A, D | new frame, duplicate frame |
| comma, period | previous, next frame |
| Enter, O | play or stop, onion skin |

Save writes an `.anima` file with every frame and layer. **File > Export PNG**
writes the current frame flat; **Export all frames** writes `name_001.png` and on.
Deleting a frame cannot be undone.

For pressure, turn on Windows Ink in the tablet driver. **Help > Pen test** shows
what the tablet reports while you draw; choose it again for a summary, also saved
as `anima-pen-report.txt`.

New pictures are 2048x1536; opened ones may be up to 4096x4096. Not there yet:
brush opacity and textures, rotating the view, video or GIF export, TART,
presentation.

## Build

    ./run.sh                             # tests (Linux)
    ./run.sh /mnt/c/Users/<you>/anima    # tests, then anima.exe (from WSL)

Needs [bpx](https://github.com/devinscodex/bloodpixel) (Bloodpixel) at `~/projects/bpx`
and Blood 0.0.27 on both sides. `doc.blood` is the layers and history, `anim.blood` the frames, `file.blood` the
`.anima` format, `ui.blood`, `icons.blood` and `panels.blood` the interface,
`main.blood` the tools and files. The window, pen input, view, menu and dialogs
are bpx's `app` package.
