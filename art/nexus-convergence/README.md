# Nexus Fighters 5.0: Convergence art library

Blender is the source of truth for every Convergence art asset. Everything here is
original Architect Industries work, produced by the Python (`bpy`) scripts in
`blender/scripts/` and run in Blender 4.2.3 LTS. No third-party models, textures,
scans or AI-generated meshes are included.

## Rebuild

```
BLENDER=/path/to/blender art/nexus-convergence/blender/build.sh
```

The script rebuilds the editable `.blend` sources in `blender/source/`, exports the
runtime GLBs to `assets/nexus-convergence/`, and renders the select-screen portraits
and stage card. A full rebuild takes about 30 seconds on a 4-core CPU with no GPU.

| Script | Produces |
| --- | --- |
| `nxlib.py` | Shared toolkit: lofted/swept meshes, sculpted ellipsoids, armor plates, humanoid armature, skin weights, aim/IK pose solver, Actions, GLB export |
| `nxanim.py` | Pose helpers (torso aim, two-bone leg/arm IK, run cycle) |
| `build_arcanon.py` | `arcanon.blend` / `arcanon.glb` |
| `build_raijin.py` | `raijin-kade.blend` / `raijin-kade.glb` |
| `build_sanctum.py` | `arcane-sanctum.blend` / `.glb` from `assets/nexus-convergence/sanctum-layout.js` (the same layout the gameplay collision uses), plus `sanctum-props.blend` / `.glb` |
| `render_preview.py`, `render_portrait.py`, `render_arena.py` | Cycles validation renders |

## What exists now (benchmark quality, not final art)

| Asset | Contents | Triangles |
| --- | --- | --- |
| Arcanon | Sculpted head and face, swept silver hair, layered coat, cape on a 3-bone chain, gold armor, ivory tabard with emissive runes, independent staff bone, 3 floating artifact bones. Ascendant (Astral Archmage) mesh: halo, astral wings, crown, waist rune rings | 14,850 body + 2,928 Ascendant |
| Raijin Kade | Sculpted head, storm mask, crest, topknot and ponytail on a 2-bone chain, segmented do, sode, kusazuri, hakama, kote, suneate, katana (energy blade, tsuba, wrapped grip) on its own bone, saya. Ascendant (Thunder Sovereign) mesh: storm crest, lightning ring, armor glow, extended energy blade | 11,174 body + 1,502 Ascendant |
| Arcane Sanctum | Floating island floor with baked stone texture, rune inlays, balustrade, two daises, altar with portal gate and spires, four broken pillars, two Ley Spring launch pads, backdrop isles, crystals and blossom trees | 25,898 |
| Props | Rune crate, arcane urn, Nexus Fragment | 2,068 |

Arcanon has a 26-bone rig and Raijin Kade a 22-bone rig (a 19-bone humanoid plus weapon, cape, hair and artifact bones). Each has 23 named
Actions: Idle, Run, Jump, Fall, Land, Dash, Light1-3, Heavy, Special, AirAttack, Guard,
Hit, Knockdown, GetUp, Pickup, Carry, Throw, Transform, AscIdle, Victory, KO. The two
fighters have their own choreography: Arcanon casts and strikes with the staff and
meditates in the air; Raijin Kade fights from a two-handed sword stance.

Skinning is rigid per armor/cloth part, with height-blended weights on the torso, robe
skirts, cape and hair. That is appropriate for armored, layered costumes but is not a
production retopology with painted weights.

## Honest gap to the brief's final art bar

These are procedural benchmark models. They read clearly in the arena and animate
correctly, but they do not yet match the detail of the approved concept art: no
high-poly sculpt, no retopology pass, no painted PBR texture sets (materials are
flat PBR values plus emission; only the stone surfaces have baked textures), no facial
rig, and no cloth simulation. Image-to-3D tools (TRELLIS.2, Hunyuan3D, TripoSR and
others) were not run: the cloud workspace has no GPU, and no paid service was used.
The next art pass should sculpt over these rigs on a GPU workstation.

## Validation

`validation/` holds Cycles contact sheets of each fighter (front, side, back,
three-quarter, attack poses, Ascendant) and screenshots from real gameplay captured
in headless Chromium.

## License

Original work by Architect Industries, under the repository license. Blender is used
as a tool only; its GPL does not apply to the generated assets.
