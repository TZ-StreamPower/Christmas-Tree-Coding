#!/bin/bash
# finish.sh <frames dir> <sound.wav> <out.mp4> [crf maxrateM]: the cut of edit.py, joined, encoded, checked
set -e; cd "$(dirname "$0")"; PY=${PY:-python3}; L=$(mktemp); trap 'rm -f $L' EXIT
$PY - "$1" > $L <<P
import edit, os, sys
F = edit.files(sys.argv[1]); M = [f for f in F if not os.path.exists(f) or not os.path.getsize(f)]
if M: sys.exit(f'{len(M)} pictures missing, first {M[0]}')
print('\n'.join(f"file '{f}'\nduration 0.0416666667" for f in F))
P
ffmpeg -v error -y -f concat -safe 0 -r 24 -i $L -i $2 -c:v libx264 -preset slow -crf ${4:-19} -maxrate ${5:-40}M -bufsize ${5:-40}M -pix_fmt yuv420p -vf "scale=out_color_matrix=bt709:out_range=tv" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -r 24 -c:a aac -b:a 224k -shortest -movflags +faststart $3
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv=p=0 $3; ls -l $3; $PY flash.py $3
