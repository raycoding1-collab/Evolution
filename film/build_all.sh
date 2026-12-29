#!/bin/bash
# Builds the requested shots from the sources in this folder.   film/build_all.sh <blender> <workdir> shot02 shot03 ...
set -euo pipefail
B=$1; W=$2; shift 2; F=$(cd "$(dirname "$0")" && pwd); mkdir -p "$W/maps"; run() { "$B" -b "$@" < /dev/null; }
cp "$F/assets/caveman_body.blend" "$W/body.blend"
run "$W/body.blend" --python-exit-code 1 -P "$F/bake_positions.py" -- "$W/headpos.npz" 4096
python3 "$F/paint_head.py" "$W/headpos.npz" "$F/assets/skins" "$W/maps"; rm "$W/headpos.npz"
run "$W/body.blend" --python-exit-code 1 -P "$F/caveman_look.py" -- "$W/caveman.blend" "$W/maps" "$F/assets/skins"
from() { [ "$1" = shot16 ] && echo "$F/assets/astro_body.blend" || echo "$W/caveman.blend"; }          # which body a shot starts from
for s in "$@"; do (run "$(from "$s")" --python-exit-code 1 -P "$F/$s.py" -- "$W/$s.blend" > "$W/$s.log" 2>&1 || { tail -30 "$W/$s.log"; exit 1; }; grep BUILT "$W/$s.log") & done
for j in $(jobs -p); do wait "$j"; done; ls -la "$W"
