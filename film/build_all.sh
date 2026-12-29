#!/bin/bash
# Builds the requested shots from the sources in this folder.   film/build_all.sh <blender> <workdir> shot02 shot03 ...
set -euo pipefail
B=$1; W=$2; shift 2; F=$(cd "$(dirname "$0")" && pwd); mkdir -p "$W/maps"; echo "$*" > "$W/farm.txt"; run() { "$B" -b "$@" < /dev/null; }; export SMOKE="$W/smoke" CLOUDS="$W/clouds" MAPS_CLEAN="$W/maps_clean"
wants() { for s in $SHOTS; do case " $* " in *" $s "*) return 0;; esac; done; return 1; }; SHOTS="$*"
if wants shot01 shot02 shot03 shot15; then                                                                             # the hunter: skin, eyes, hair
  cp "$F/assets/caveman_body.blend" "$W/body.blend"
  run "$W/body.blend" --python-exit-code 1 -P "$F/bake_positions.py" -- "$W/headpos.npz" 4096
  python3 "$F/paint_head.py" "$W/headpos.npz" "$F/assets/skins" "$W/maps"
  if wants shot15; then mkdir -p "$W/maps_clean"; python3 "$F/paint_head.py" "$W/headpos.npz" "$F/assets/skins" "$W/maps_clean" clean; fi; rm "$W/headpos.npz"
  run "$W/body.blend" --python-exit-code 1 -P "$F/caveman_look.py" -- "$W/caveman.blend" "$W/maps" "$F/assets/skins"
fi
if wants shot04 shot05 shot06 shot07 shot08 shot09 shot11 shot13 && [ ! -d "$SMOKE/data" ]; then "$B" -b --python-exit-code 1 -P "$F/smoke_sim.py" -- "$SMOKE" 170 60 < /dev/null | grep SMOKE; fi      # gun smoke
if wants shot09 shot10 shot11 shot12; then run --python-exit-code 1 -P "$F/clouds.py" -- "$CLOUDS" | grep CLOUD; fi
build() { case $1 in shot01|shot02|shot03|shot15) run "$W/caveman.blend" --python-exit-code 1 -P "$F/$1.py" -- "$W/$1.blend";; shot14|shot16) run "$F/assets/astro_body.blend" --python-exit-code 1 -P "$F/$1.py" -- "$W/$1.blend";; *) run --python-exit-code 1 -P "$F/$1.py" -- "$W/$1.blend";; esac; }
for s in "$@"; do (build "$s" > "$W/$s.log" 2>&1 || { tail -30 "$W/$s.log"; exit 1; }; grep BUILT "$W/$s.log") & done
for j in $(jobs -p); do wait "$j"; done; ls -la "$W"
