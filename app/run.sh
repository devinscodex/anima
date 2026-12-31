#!/bin/sh
# Test on Linux and build the Windows program from WSL.
#   ./run.sh                               # tests only
#   ./run.sh /mnt/c/Users/<you>/anima      # tests, then anima.exe there
# BPX, BLOOD and BLOOD_EXE override the bpx checkout and the compilers.
set -e
cd "$(dirname "$0")"
bpx=${BPX:-$HOME/projects/bpx}
blood=${BLOOD:-$HOME/.local/blood-toolchain/blood}
stage() {
    mkdir -p "$1/bpx" "$1/anima"
    cp "$bpx"/bpx/*.blood "$bpx"/bpx/*.c "$1/bpx/"
    mkdir -p "$1/app"
    cp "$bpx"/app/*.blood "$bpx"/app/*.c "$1/app/"
    cp "$bpx"/package.lock "$1/"
    cp ./*.blood "$1/anima/"
    echo 'Workspace { members: ["bpx", "app", "anima"] }' > "$1/workspace.blood"
}
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
stage "$t"
(cd "$t" && "$blood" check && "$blood" test anima)
[ -n "$1" ] || exit 0
user=$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')
exe=${BLOOD_EXE:-/mnt/c/Users/$user/AppData/Local/Programs/Blood/bin/blood.exe}
stage "$1"
cd "$1"
"$exe" build anima.main --release -o anima.exe
