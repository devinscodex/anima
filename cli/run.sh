#!/bin/sh
# Test, and build the `anima` command.
#   ./run.sh                      # tests only
#   ./run.sh ~/.local/bin         # tests, then anima there
# BPX and BLOOD override the bpx checkout and the compiler.
set -e
cd "$(dirname "$0")"
bpx=${BPX:-$HOME/projects/bpx}
blood=${BLOOD:-$HOME/.local/blood-toolchain/blood}
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mkdir -p "$t/bpx" "$t/tool"
cp "$bpx"/bpx/*.blood "$bpx"/bpx/*.c "$t/bpx/"
cp "$bpx"/package.lock "$t/"
cp ./*.blood "$t/tool/"
echo 'Workspace { members: ["bpx", "tool"] }' > "$t/workspace.blood"
(cd "$t" && "$blood" check && "$blood" test tool)
[ -n "$1" ] || exit 0
if [ "$1" = --windows ]; then
    exe=${BLOOD_EXE:?set BLOOD_EXE to the Windows blood.exe}
    mkdir -p "$2"
    cp -r "$t"/. "$2"/
    cd "$2"
    "$exe" build tool.main --release -o anima.exe
    exit
fi
mkdir -p "$1"
out=$(cd "$1" && pwd)
(cd "$t" && "$blood" build tool.main --release -o "$out/anima")
