#!/bin/bash
# Build every zone once, then render the published views one after another. Usage: render_all.sh <python with bpy> <work dir>
# One process at a time: each full scene needs several GB of memory.
P=${1:-python3}; W=${2:-/tmp/london}; H=$(cd "$(dirname "$0")" && pwd); O=$H/../renders; mkdir -p "$W" "$O/day" "$O/dusk"
for z in circus quadrant selfridges; do
  [ -f "$W/$z.blend" ] || $P "$H/scene.py" none --zone $z --save "$W/$z.blend"
  [ -f "$W/${z}_dusk.blend" ] || $P "$H/scene.py" none --zone $z --wet .8 --dusk 1 --save "$W/${z}_dusk.blend"
done
day() { z=$1; s=$2; shift 2; one day $z.blend $s --spp 40 --rot 60 --exp .3 --look "AgX - High Contrast" "$@"; }
dusk() { z=$1; s=$2; shift 2; one dusk ${z}_dusk.blend $s --spp 72 --sky kloppenheim_06_puresky --rot 100 --strength .06 --exp 2.9 "$@"; }
one() { d=$1; f=$2; s=$3; shift 3; $P "$H/scene.py" $s --load "$W/$f" --out "$W/$d" --w 1920 --h 1080 "$@" 2>&1 | grep -E 'rendered|Error' && $P "$H/post.py" "$W/$d/$s.png" "$O/$d/$s.jpg" && echo "$d/$s written"; }
day circus hero; dusk circus east; day selfridges selfridges2; day quadrant quadrant2; dusk quadrant quadrant2
day circus match_nw --w 1600 --h 1200 --rot 40; day selfridges match_sf --w 1200 --h 1600 --rot 40; dusk selfridges selfridges2; day circus detail; day circus west; day circus aerial; dusk circus hero; day selfridges selfridges; day quadrant quadrant
echo ALL DONE
