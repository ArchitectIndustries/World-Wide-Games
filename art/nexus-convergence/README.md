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
runtime GLBs to `assets/nexus-convergence/`, and shoots the select-screen portraits and
HUD faces in a browser from the shipped GLBs (run `npm run build` first for three.js). A full rebuild takes about 30 seconds on a 4-core CPU with no GPU.

| Script | Produces |
| --- | --- |
| `nxlib.py` | Shared toolkit: lofted/swept meshes, sculpted ellipsoids, armor plates, humanoid armature, skin weights, aim/IK pose solver, Actions, GLB export |
| `nxanim.py` | Pose helpers (torso aim, two-bone leg/arm IK, run cycle) |
| `nxtex.py` | Procedural texture authoring in Blender (numpy): tileable fabric weaves, engraved gold filigree, lamellar armor, hakama cloud pattern, rune glyph sheets, hair strand maps, painted lat-long face and oni-mask sheets, plus glTF-safe textured materials |
| `build_arcanon.py` | `arcanon.blend` / `arcanon.glb` |
| `build_raijin.py` | `raijin-kade.blend` / `raijin-kade.glb` |
| `sanctum_textures.py` | Original tiling colour/normal/ORM sets (marble, rock, frieze, wood) plus blossom and banner cards, made with numpy and Pillow into `source/textures/` (not tracked; the `.blend` files link to it, so run this before opening them) |
| `build_sanctum.py` | `arcane-sanctum`, `sanctum-vista` and `sanctum-props` `.blend` / `.glb` from `assets/nexus-convergence/sanctum-layout.js` (the same layout the gameplay collision uses), with ray-traced vertex occlusion |
| `pack_glb.py` | Quantizes those GLBs for the web (KHR_mesh_quantization) |
| `../portraits/` | Renders portraits and HUD faces from the shipped GLBs with the in-game materials |
| `render_preview.py`, `render_portrait.py`, `render_arena.py` | Cycles validation renders |

## What exists now (benchmark quality, not final art)

| Asset | Contents | Triangles |
| --- | --- | --- |
| Arcanon | Art pass 2 (matched to the owner's roster concept): sculpted head with a painted face sheet, voluminous swept-back silver hair built from tapered clumps, deep violet coat with a tall flared collar and six split, pointed tails with gold trim and rune lines, ivory tabard with gold chevrons and violet diamond emblems, layered gold pauldrons with spikes, bell sleeves with ivory lining, translucent astral cape and two veil ribbons carrying glowing rune circles, tall gold-greaved boots, crescent-and-armillary staff with an astral orb and crystal spear tip, diamond rune cards. Ascendant (Astral Archmage) mesh: halo, astral wings, crown, waist rune rings | 29,294 body + 2,928 Ascendant |
| Raijin Kade | Art pass 2: oni menpo (sculpted snarl, painted pearl mask with red lacquer markings, ember eye slits, fangs) with small swept horns, slick black hair, tall topknot and a wide wild ponytail on a 2-bone chain, gorget, pearl lamellar do and layered sode, twisted red rope belt with bow knot and long tassels, black hakama aprons with a grey cloud pattern, kusazuri, suneate with red trim, glowing red katana and saya. Ascendant (Thunder Sovereign) mesh: storm crest, lightning ring, armor glow, extended energy blade | 17,458 body + 1,502 Ascendant |
| Arcane Sanctum | Art pass 3: paved marble court with a brass compass star, rune band and glowing conduits, panelled daises with friezes, altar and portal gate with swirling veil, four broken fluted pillars, ruined arcade with banners and braziers, balustrade, two Ley Spring pads, blossom trees, cliffed isle | 87,773 |
| Sanctum vista (streamed after start) | Distant floating isles, towers, waterfalls and a ringed arc | 26,756 |
| Props | Rune crate, arcane urn, Nexus Fragment | 5,910 |

Arcanon has a 26-bone rig and Raijin Kade a 22-bone rig (a 19-bone humanoid plus weapon, cape, hair and artifact bones). Each has 23 named
Actions: Idle, Run, Jump, Fall, Land, Dash, Light1-3, Heavy, Special, AirAttack, Guard,
Hit, Knockdown, GetUp, Pickup, Carry, Throw, Transform, AscIdle, Victory, KO. The two
fighters have their own choreography: Arcanon idles in the concept's channelling pose
(staff planted, free hand open and extended), gathers before the Arcane Bolt and spins
the staff in Light2, and meditates in the air; Raijin Kade idles in the concept's low
waki-gamae guard (blade low at the right side, left hand on the saya) and his slashes
carry follow-through frames.

Skinning is rigid per armor/cloth part, with height-blended weights on the torso, robe
skirts, cape and hair. That is appropriate for armored, layered costumes but is not a
production retopology with painted weights.

## Honest gap to the brief's final art bar

These are procedural models. Art pass 2 brought the silhouettes, palettes, faces, hair
and surface detail much closer to the roster concept, and every fighter material now
carries Blender-generated color and normal textures that export in the GLB (WebP), so
the game shows the same detail as the renders. They still do not match painted concept
art: no high-poly sculpt or retopology pass, no hand-painted texture sets, no facial
rig, no cloth or hair simulation (capes, veils and hair follow bone chains), and the
glowing magic in the concept (rune circles, energy trails, petals) is runtime VFX or
absent rather than modeled. `validation/concept-before-after.jpg` shows the gap honestly. Image-to-3D tools (TRELLIS.2, Hunyuan3D, TripoSR and
others) were not run: the cloud workspace has no GPU, and no paid service was used.
The next art pass should sculpt over these rigs on a GPU workstation.

## Validation

`validation/` holds Cycles contact sheets of each fighter (front, side, back,
three-quarter, attack poses, Ascendant) and screenshots from real gameplay captured
in headless Chromium.

## License

Original work by Architect Industries, under the repository license. Blender is used
as a tool only; its GPL does not apply to the generated assets.
