# Nexus Convergence – fighter pass 3: separate parts

Made by the daily studio automation (Claude Code) in Blender 5.3 with free tools only.
These scripts run headless on the pass-2 blends (`<key>_pass2.blend`) and use `pass2/p2.py` for the per-fighter config.

    blender -b <key>_pass2.blend --factory-startup -P s6_parts.py    (env FIGHTER=<key>)  -> <key>_pass3.blend
    blender -b <key>_pass3.blend --factory-startup -P s7_render.py   -> exploded view + Run frame 5 PNGs
    blender -b <key>_pass3.blend --factory-startup -P s8_export.py   -> <key>_pass3.glb
    python check_glb.py      # 23 actions, triangles within +10 % of pass 2, < 4 MB, morph targets per mesh
    python parts_jpg.py      # art/nexus-convergence/pass3/<key>-parts.jpg

`s6_parts.py` classifies every face of the single body mesh by its dominant bone, height, distance from the
head axis and the colour of the baked base-colour texture, cleans the labels (majority filter + small-island
absorb), separates `<Name>_Body/_Hair/_Weapon/_Armor/_Cloth` (same rig, same material and texture), fills the
openings left on the body and drops shape keys from parts that do not use them (face morphs stay on `_Body`).
`dbg_hsv.py` and `dbg_solo.py` are the debugging helpers used to tune the per-fighter rules.
