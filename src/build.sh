#!/bin/bash
# Rebuild the film.  Needs: Blender 4.5 LTS, ffmpeg, python3 + numpy + scipy.  Several hours on a 4-core CPU.
#   BLENDER=/path/to/blender BODY=/path/body.npz PLANET=/path/three-globe/package ./build.sh WORKDIR [W H SPP]
# BODY   : body.npz (+ body2.npz beside it), extracted from Blender's CC0 "Human Base Meshes" by extract_body.py
# PLANET : unpacked npm package "three-globe" (NASA Earth textures)
# PH     : photographed skies, scanned surfaces and models (default WORKDIR/ph, downloaded by fetch_assets.py)
#          optional: PH/earth/earth_nightmap.jpg, an 8K night map (see Credits); without it the three-globe one is used
# CARDS  : simulated clouds, smoke and fire (default WORKDIR/cards, baked below)
set -e; D=$(cd "$(dirname "$0")" && pwd); O=$1 W=${2:-1280} H=${3:-536} P=${4:-6}; mkdir -p "$O"
export PH=${PH:-$O/ph} CARDS=${CARDS:-$O/cards} BODY PLANET; mkdir -p "$CARDS"
python3 $D/fetch_assets.py "$PH"
for k in cumulus:0 cumulus:1 cumulus:2 cumulus:3 cumulus:4 cumulus:5 cumulus:6 smoke:0 smoke:1 smoke:2 smoke:3 smoke:4 wisp:0 wisp:1 wisp:2; do [ -f "$CARDS/${k/:/}.npy" ] || python3 $D/bake_clouds.py "$CARDS" ${k/:/ }; done
[ -f "$CARDS/fire.npy" ] || { $BLENDER -b --factory-startup -P $D/bake_fire.py -- $O/fire 128 120; python3 $D/fire_img.py $O/fire/cache $O/fire/frames.npy 2 "$CARDS/fire.npy"; }
for s in open1 openf open2 open3 end; do $BLENDER -b --factory-startup -P $D/bookends.py -- $O/frames $s $W $H $((P+4)); done
for s in savanna medieval sea industry clouds city orbit; do $BLENDER -b --factory-startup -P $D/film.py -- $O/frames $s $W $H $P; done
for i in 0 1 2 3; do $BLENDER -b --factory-startup -P $D/comp.py -- $O/frames $O/png 1920 804 $i 4 & done; wait
python3 $D/sound.py $O/score.wav
ffmpeg -y -framerate 24 -i $O/png/%05d.png -i $O/score.wav -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -af volume=-2.5dB -c:a aac -b:a 256k -shortest -movflags +faststart $O/evolution.mp4
