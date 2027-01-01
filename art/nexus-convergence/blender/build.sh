#!/usr/bin/env bash
# Rebuild every Nexus Convergence Blender asset, export GLBs to the game and render previews.
# Usage: BLENDER=/path/to/blender art/nexus-convergence/blender/build.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; root="$(cd "$here/../../.." && pwd)"
B="${BLENDER:-blender}"; S="$here/scripts"; work="$here/source"; pub="$root/assets/nexus-convergence"
mkdir -p "$work" "$pub/renders"
"$B" -b --python "$S/build_arcanon.py" -- "$work"
"$B" -b --python "$S/build_raijin.py" -- "$work"
python3 "$S/sanctum_textures.py" "$work/textures"
"$B" -b --python "$S/build_sanctum.py" -- "$work" "$pub/sanctum-layout.js" "$work/textures"
for f in arcane-sanctum sanctum-vista sanctum-props; do python3 "$S/pack_glb.py" "$work/$f.glb" "$pub/$f.glb"; done
# Shipped fighters come from TRELLIS.2 meshes fitted in Blender by scripts/fit_trellis.py (needs the HD
# mesh on the art machine). The procedural fighters above stay the rig/animation/Ascendant source;
# set NX_PROCEDURAL_FIGHTERS=1 to ship them instead.
if [ "${NX_PROCEDURAL_FIGHTERS:-0}" = 1 ]; then cp "$work"/{arcanon,raijin-kade}.glb "$pub/"; fi
# Portraits and HUD faces are shot from the shipped GLBs with the in-game materials (needs `npm run build` and Playwright).
# renders/arcane-sanctum.jpg is an in-game capture of round one, not a Blender render.
node "$here/../portraits/render.cjs"
rm -f "${work:?}"/*.glb "${work:?}"/*.blend1
