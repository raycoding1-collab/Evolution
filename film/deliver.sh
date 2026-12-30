#!/bin/bash
# deliver.sh master.mp4 out.mp4 [megabytes]   – the finished film as one file of a given size (GitHub takes at most 100 MB): two passes, so the busy pictures get the room the calm ones leave; the sound is copied untouched
set -e; I=$1; O=$2; MB=${3:-94}; T=$(mktemp -d); D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$I"); A=$(ffprobe -v error -select_streams a -show_entries stream=bit_rate -of csv=p=0 "$I"); R=$(python3 -c "print(int(($MB*8e6/$D-${A:-0})/1000*.995))")
X="-c:v libx264 -preset slower -tune film -profile:v high -pix_fmt yuv420p -b:v ${R}k -maxrate 24000k -bufsize 32000k -g 48 -colorspace bt709 -color_primaries bt709 -color_trc bt709"
ffmpeg -y -loglevel error -i "$I" $X -pass 1 -passlogfile "$T/p" -an -f null -; ffmpeg -y -loglevel error -i "$I" $X -pass 2 -passlogfile "$T/p" -c:a copy -movflags +faststart "$O"; rm -r "$T"; ls -la "$O"
