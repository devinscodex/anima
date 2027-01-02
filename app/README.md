# Anima paint, version 0.5 (Windows)

Pen painting in up to 12 layers: pressure sets the line width, the pen's
eraser end erases, undo and redo, mirror, zoom, pan. Saves `.anima` files, which keep the
layers; opens PNG and exports flat PNG.

## Use

Run `anima.exe`, or `anima.exe picture.png`. Tool bar: brush, eraser, undo, redo,
five sizes, twelve colours.

| Keys | |
|---|---|
| B, E | brush, eraser |
| [ , ] | smaller, larger |
| Ctrl+Z, Ctrl+Y | undo, redo |
| Ctrl+N, Ctrl+O, Ctrl+S | new, open, save |
| + , -, 0, 1 | zoom in, out, fit window, actual size |
| mouse wheel | zoom at the pointer |
| Space+drag or middle drag | move the picture |
| M | mirror the view |
| S | steady lines |
| N | new layer |
| PgUp, PgDn | go to the layer above, below |
| Ctrl+PgUp, Ctrl+PgDn | move the layer up, down |
| H | show or hide the layer |
| Ctrl+E | merge down |

The title bar shows which layer you are on.

For pressure, turn on Windows Ink in the tablet driver.

**Help > Pen test** shows what the tablet reports while you draw. Choose it again
for a summary, also saved as `anima-pen-report.txt` in the folder Anima runs from.

New pictures are 2048x1536; opened ones may be up to 4096x4096. Not there yet:
a layer panel, opacity, rotating the view, animation, TART, presentation.

## Build

    ./run.sh                             # tests (Linux)
    ./run.sh /mnt/c/Users/<you>/anima    # tests, then anima.exe (from WSL)

Needs [bpx](https://github.com/devinscodex/bloodpixel) (Bloodpixel) at `~/projects/bpx`
and Blood 0.0.27 on both sides. `doc.blood` is the layers and history, `file.blood` the `.anima` format,
`main.blood` the tools and files. The window, pen input, view, menu and dialogs
are bpx's `app` package.
