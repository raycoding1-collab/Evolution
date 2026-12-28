#!/bin/bash
# Rebuild the film.  Needs: Blender 4.5 LTS, ffmpeg, python3 + numpy + scipy
#   BLENDER=/path/to/blender BODY=/path/body.npz PLANET=/path/three-globe/package ./build.sh WORKDIR [W H SPP]
# BODY   : body.npz (+ body2.npz beside it), extracted from Blender's CC0 "Human Base Meshes" by extract_body.py
# PLANET : unpacked npm package "three-globe" (NASA Earth textures)
set -e; D=$(cd "$(dirname "$0")" && pwd); O=$1 W=${2:-1280} H=${3:-536} P=${4:-6}; mkdir -p "$O"
for s in open1 openf open2 open3 end; do $BLENDER -b --factory-startup -P $D/bookends.py -- $O/frames $s $W $H $((P+4)); done
for s in savanna medieval sea industry clouds city orbit; do $BLENDER -b --factory-startup -P $D/film.py -- $O/frames $s $W $H $P; done
for i in 0 1 2 3; do $BLENDER -b --factory-startup -P $D/comp.py -- $O/frames $O/png 1920 804 $i 4 & done; wait
python3 $D/sound.py $O/score.wav
ffmpeg -y -framerate 24 -i $O/png/%05d.png -i $O/score.wav -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest -movflags +faststart $O/evolution.mp4
