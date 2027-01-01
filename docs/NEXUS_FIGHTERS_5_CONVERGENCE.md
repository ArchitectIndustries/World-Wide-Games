# Nexus Fighters 5.0: The Convergence (Milestone B arena preview)

`games/nexus-fighters/arena.html` is a free-roaming 3D arena brawler, built alongside
the existing game. The 16-fighter side-view game (`index.html`) is unchanged and remains
the Legacy Classic mode, with its progression keys. It links to the arena.

## Architecture

| File | Role |
| --- | --- |
| `assets/nexus-convergence/sim.js` | Authoritative fixed-step (60 Hz) simulation: X/Z movement, Y elevation and gravity, platform tops and sides, pillars, arena bound, launch pads, melee arcs, AoE, projectiles, hit/hurt rules, knockback, knockdown and recovery invulnerability, guard/parry/barrier, input buffer, object pickup/carry/throw/break/respawn, Nexus Fragments, Resonance, Ascendant forms and ultimates, rounds and timer. No DOM or wall clock. |
| `assets/nexus-convergence/ai.js` | Deterministic CPU opponent (Rookie / Standard / Master): collects fragments (jumping to raised ones), picks up and throws objects, kites as a caster, dodges projectiles and dash attacks, guards, ascends, spends ultimates, avoids an Ascendant opponent, unsticks itself. |
| `assets/nexus-convergence/sanctum-layout.js` | Arena layout shared by the simulation and the Blender build. |
| `assets/nexus-convergence/arena.js` | Three.js r187 client: GLTFLoader, SkeletonUtils clones, one AnimationMixer per fighter with crossfades, PBR materials from Blender, ACES tone mapping, shadow maps, fog, sky dome, pooled additive VFX, synthesized audio, HUD, keyboard/gamepad/touch input, dynamic camera. Rendering only reads simulation state. |
| `assets/nexus-convergence/render-pipeline.js` | HDR frame: multisampled half-float target, bloom pyramid, film grade. Low quality draws straight to the screen. |
| `assets/nexus-convergence/sanctum-stage.js` | Sanctum sky, environment light and animated materials (portal, flames, banners, blossom, water, drifting petals). |
| `assets/nexus-convergence/combat-vfx.js` | Pooled hit sparks, dust, debris, slashes, shockwaves, beams, barriers and fighter sigils. |
| `assets/nexus-convergence/performance-rig.js` | Cosmetic pose corrections and fighter shading (rim light, aura, hit flash). |

Animations never move fighters or decide damage. Clips are chosen from simulation
state (`animFor`); attack clips are scrubbed by attack progress.

## Gameplay summary

- Movement is camera-relative and fully 360 degrees, with a low camera that zooms
  with fighter separation, rises over platforms that hide a fighter, flies in on round one,
  closes on the winner after a K.O., reframes transformations and ultimates, fades pillars that
  block the view, and has a reduced-motion option (no shake, no cinematic reframing).
- Arcanon: staff light combo (3 hits), Rune Burst AoE, Arcane Bolt, blink dash, barrier
  guard (blocks projectiles fully). Astral Archmage: Astral Nova, three-bolt homing
  volley, Dimensional Prison ultimate (a seeking cage that traps).
- Raijin Kade: katana light combo with lunges, Rising Storm launcher, Lightning Dash,
  parry (an 8-frame window that staggers the attacker). Thunder Sovereign: Sovereign
  Storm AoE, Thunder Step, Precision Strike ultimate.
- Nexus Resonance: fragments give 34, damage dealt gives 0.6x, damage taken 0.3x. A
  full meter allows a 40-frame transformation that a hit interrupts (minus 30
  Resonance). The form lasts up to 12 s while energy drains; an ultimate costs 40.
  Hits of 12 or more knock 20 energy loose as a fragment. Ascendant fighters deal
  1.25x and take 0.8x damage, and their knockdown/AoE moves break guard. Dashes keep
  10 i-frames, so every ultimate can be evaded.
- Arena: two 1.5 m daises (jump or vault up), an altar at 2.8 m reached from the step or
  the Ley Spring launch pads, four pillars that block movement and projectiles, five
  rune crates (thrown: 14 damage and a knockdown) and two arcane urns (explode in a
  2.6 m radius), which respawn after 8 s.
- Modes: Arena Duel vs CPU, local 2-player (keyboard and two gamepads), Training
  Grounds (dummy, infinite time, health refills, hitbox and hurtbox view), and a
  CPU-vs-CPU showcase.

All numbers above are balance parameters to test, not fixed rules. In 80 seeded
Standard-vs-Standard CPU matches, the cross-character results were 10–10 with Arcanon as
P1 and 15–5 for Raijin Kade as P1, so Raijin Kade still has an edge.

## Determinism and online readiness

Inputs are quantized to 18 bits per player per frame (`encodeInput`). The match RNG
lives in state. `snapshot`/`restore` and `hashState` exist, and the tests confirm that
replaying the input log, or restoring a mid-match snapshot, reproduces the final hash
for every pairing and difficulty. The simulation uses floating-point and `Math.sin`/
`Math.atan2`, so bit-exact agreement across different browsers is not yet proven.
That is the first item for online play (Milestone E).

## Evidence (December 6, 2026)

- `node --test tests/qa-regression/nexus-convergence.test.cjs`: 9 tests covering
  movement, dais vaulting and wall blocking, launch pads, fragments → Ascendant →
  reversion, transformation interrupt, crate pickup/throw/break/respawn, dash i-frames,
  dislodging, and replay/snapshot determinism plus AI match completion for 4 pairings x 3
  levels.
- Headless Chromium (SwiftShader software WebGL) loaded all four GLBs with no page
  errors, ran CPU-vs-CPU matches, and accepted keyboard play. Diagonal WASD movement
  and a J-J-J combo dealt exactly 20 damage, and Q ascended. See
  `art/nexus-convergence/validation/`.
- Performance: software rendering gave about 10 fps at 1280x720 with shadows,
  90–140 draw calls and about 115k triangles per frame. That is a CPU rasterizer and
  says nothing about GPU frame rates. No GPU measurement has been taken yet.

## Art pass 2 (concept match)

Arcanon and Raijin Kade were rebuilt in Blender against the owner's roster concept
sheet. They have new silhouettes, faces, hair and palettes, and Blender-generated
color and normal textures that ship inside the GLBs (WebP). The idle poses and attack
follow-through were restyled per character. Rig, bone names and the 23 action names
are unchanged, so `sim.js` timing and `animFor` mapping are untouched. The arena now
hides every primitive of a multi-material Ascendant mesh in base form. Before this
fix, only the last primitive was hidden, so halo and storm parts showed outside
Ascendant form.

Budgets: Arcanon is 29.3k triangles in the body plus 2.9k for the Ascendant mesh, in
a 2.7 MB GLB. Raijin Kade is 17.5k plus 1.5k, in a 1.6 MB GLB. Both stay under the
4 MB precache file limit. Evidence is in
`art/nexus-convergence/validation/concept-before-after.jpg` and the refreshed contact
sheets. A new GLB contract test checks the actions, textures and Ascendant mesh.

## Not done yet

Four-player modes, online play, Championship, the other six Convergence fighters,
the other seven arenas, climbing poles and temporary weapons, dynamic stage events,
voice and music, painted textures and sculpted final-quality models.

## Art pass 3: TRELLIS.2 models fitted in Blender (2026-12-07)

The shipped Arcanon and Raijin Kade models now come from the owner's roster concepts through
TRELLIS.2 image-to-3D (MIT code and weights; BiRefNet background removal, MIT; DINOv3 features under
Meta's licence, accepted by the owner), run locally on the owner's RTX 4090, then fitted for the game in
Blender 5.3 by `art/nexus-convergence/blender/scripts/fit_trellis.py`:

1. HD mesh (about 280k triangles, 2048 textures) normalised: faces -Y, soles at z 0.
2. Voxel remesh (6 mm) and collapse decimation to 26k triangles, fresh UV atlas, then colour, packed
   roughness/metal and tangent-space normal maps baked from the HD mesh (Cycles, GPU), shipped at 1024.
3. The shared humanoid rig placed on joints measured from orthographic grid renders and vertex
   statistics (values in `FIGHTERS`). Bone heat fails on these meshes in Blender 5.3, so weights use the
   distance solve plus smoothing.
4. The weapon (staff, katana) is selected geometrically, split from the faces it was fused to, and
   bound 100% to the `weapon` bone.
5. Ascendant parts and Arcanon's floating artifacts are carried over from the procedural build and
   re-seated on the new rig; the same 23 choreographed actions are added.

Limits, stated plainly: weights are automatic (no hand painting yet), so cloth and sleeves deform
softly rather than cloth-simulated; a few small staff fragments can separate in extreme poses; the
procedural builds remain the rig/animation/Ascendant source and can still ship with
`NX_PROCEDURAL_FIGHTERS=1`. Portraits on the select screen still show the procedural models.

## Art pass 4: the full eight-fighter roster (2026-12-07)

Colt Vesper, Aegis-9, Hex Volt, Embermaw, Nexis and Xylar Voss were made the same way from crops of
the roster sheet (`art/nexus-convergence/concepts/`), with these additions in `fit_trellis.py`:

- `center`: measured pelvis (x, y) is subtracted so every rig stands on the vertical axis.
- `loose` prop masks: floating parts (Hex's drone, Nexis's shards) are picked by connected component
  inside a region, then bound to `artifact*` bones that orbit with absolute targets (`at` in the Poser).
- `drop_loose`: tiny floating image-to-3D debris is deleted.
- `glow`: TRELLIS bakes light into the colour, so an emission map is rebuilt from texels close in hue to
  the fighter's light colour (Aegis/Hex cyan, Nexis blue-violet, Xylar green, Embermaw's hottest embers).
- `make_aura`: these fighters have no procedural build, so the Ascendant is a generated halo and two hip
  rings in the fighter's colour.

Choreography for the six is `anim_roster.py`. Each has its own move list and CPU profile in `sim.js`
(`ai` field read by `ai.js`). The arena loads only the two picked fighter GLBs. Select-screen portraits
for the six are Cycles renders of the shipped GLBs. Same limits as pass 3: automatic weights, no cloth
simulation, and the meshes inherit whatever TRELLIS guessed for parts the concept image did not show.
