#!/bin/bash
# Rebuild all viewer data from the scenes. Usage: build.sh <folder with circus.blend, quadrant.blend, selfridges.blend> <work dir> <out dir>
# The work dir needs meshoptimizer: (cd <work dir> && npm i meshoptimizer@1.3.0). PY is a Python with bpy, embreex, scipy, shapely and opencv.
set -e; H=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python3}; B=$1; W=$2; O=$3; mkdir -p "$O"; $PY $H/0_assets.py "$O"
for z in circus quadrant selfridges; do
  mkdir -p "$W/$z"; $PY $H/1_dump.py "$B/$z.blend" "$W/$z" $z; $PY $H/2_plan.py "$W/$z" $z; node --max-old-space-size=6000 $H/3_simplify.mjs "$W/$z"; $PY $H/4_bake.py "$W/$z" $z; $PY $H/4b_walk.py "$W/$z"; node $H/5_pack.mjs "$W/$z" $z "$O"; $PY $H/m3_routes.py "$W/$z" $z "$O"
done
$PY $H/m1_movers.py "$W/movers"; node $H/m2_pack.mjs "$W/movers" "$O"      # people and vehicles; needs assets/people_rig.npz (src/humans.py <MakeHuman data> rig)
$PY $H/6_materials.py "$W" "$O"
$PY $H/7_posters.py "$O"
