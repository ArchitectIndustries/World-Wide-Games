#!/usr/bin/env bash
# Rebuild every Nexus Convergence Blender asset, export GLBs to the game and render previews.
# Usage: BLENDER=/path/to/blender art/nexus-convergence/blender/build.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; root="$(cd "$here/../../.." && pwd)"
B="${BLENDER:-blender}"; S="$here/scripts"; work="$here/source"; pub="$root/assets/nexus-convergence"
mkdir -p "$work" "$pub/renders"
"$B" -b --python "$S/build_arcanon.py" -- "$work"
"$B" -b --python "$S/build_raijin.py" -- "$work"
"$B" -b --python "$S/build_sanctum.py" -- "$work" "$pub/sanctum-layout.js"
cp "$work"/{arcane-sanctum,sanctum-props}.glb "$pub/"
# Shipped fighters come from TRELLIS.2 meshes fitted in Blender by scripts/fit_trellis.py (needs the HD
# mesh on the art machine). The procedural fighters above stay the rig/animation/Ascendant source;
# set NX_PROCEDURAL_FIGHTERS=1 to ship them instead.
if [ "${NX_PROCEDURAL_FIGHTERS:-0}" = 1 ]; then cp "$work"/{arcanon,raijin-kade}.glb "$pub/"; fi
"$B" -b "$work/arcanon.blend" --python "$S/render_portrait.py" -- "$work/arcanon-portrait.png" 18
NX_RIM=".9 .3 .3" "$B" -b "$work/raijin-kade.blend" --python "$S/render_portrait.py" -- "$work/raijin-kade-portrait.png" -22
"$B" -b "$work/arcane-sanctum.blend" --python "$S/render_arena.py" -- "$work/arcane-sanctum.png"
python3 - "$work" "$pub/renders" <<'PY'
import sys
from PIL import Image
w, r = sys.argv[1], sys.argv[2]
Image.open(f'{w}/arcane-sanctum.png').convert('RGB').save(f'{r}/arcane-sanctum.jpg', quality=84)
for n in ('arcanon', 'raijin-kade'):
    Image.open(f'{w}/{n}-portrait.png').save(f'{r}/{n}-portrait.webp', quality=86)
PY
rm -f "${work:?}"/*.glb "${work:?}"/*-portrait.png "${work:?}"/arcane-sanctum.png "${work:?}"/*.blend1
