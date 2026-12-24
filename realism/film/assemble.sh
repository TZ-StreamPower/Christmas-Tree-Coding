#!/bin/bash
# assemble.sh <frames dir> <sound.wav> <out.mp4> [crf]: joins the acts, checks nothing is missing, encodes with sound
set -e; D=$1; L=$(mktemp); trap 'rm -f $L' EXIT
for p in ${ACTS:-calm:132 dusk:228 hand:132 gilt:120 crack:254 rot:336 wake:94 gilt2:144}; do a=${p%:*}; for i in $(seq 0 $((${p#*:}-1))); do f=$D/$a/$(printf %04d $i).png; [ -s $f ] || { echo MISSING $f; exit 1; }; printf "file '%s'\nduration 0.0416666667\n" $f >> $L; done; done
ffmpeg -v error -y -f concat -safe 0 -r 24 -i $L -i $2 -c:v libx264 -preset slow -crf ${4:-19} -maxrate ${5:-60}M -bufsize ${5:-60}M -pix_fmt yuv420p -vf "scale=out_color_matrix=bt709:out_range=tv" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -r 24 -c:a aac -b:a 224k -shortest -movflags +faststart $3; ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv=p=0 $3; ls -l $3
