# anima (command line and MCP server)

Check, show, draw and paint, without the window. Made so coding agents (and
people) can make `.tart` character art and see what they made.

    anima check FILE...                 format errors and art warnings (.tart, .map)
    anima show FILE [--frame N] [--put SPRITE X Y]...
    anima render FILE [-o OUT.png] [--scale N] [--frame N] [--put SPRITE X Y]...
    anima save FILE < text              write .tart/.map only if it has no errors
    anima paint SPEC.json               strokes on a new or existing PNG
    anima guide                         the formats and the art rules
    anima mcp                           the same actions as MCP tools on stdio

`SPEC.json`:

    {"out": "a.png", "width": 256, "height": 256, "background": "#ffffff",
     "strokes": [{"points": [[10, 10], [200, 180]], "width": 8, "color": "#b4232c"}]}

## MCP

    {"mcpServers": {"anima": {"command": "anima", "args": ["mcp"]}}}

Tools: `guide`, `check`, `show`, `render`, `save`, `paint`. `render` and `paint`
return the picture. The server reads and writes whatever files its user can.

## Build

    ./run.sh                  # tests
    ./run.sh ~/.local/bin     # tests, then anima there

Needs [Bloodpixel](https://github.com/devinscodex/bloodpixel) at `~/projects/bpx`
and Blood 0.0.27. On Windows, build with `run.sh` from WSL:
`BLOOD_EXE=.../blood.exe ./run.sh --windows /mnt/c/some/folder`.
