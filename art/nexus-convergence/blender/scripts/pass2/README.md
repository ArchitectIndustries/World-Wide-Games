# Nexus fighters, art pass 2 (Blender 5.3, headless)

These scripts produce the pass-2 GLBs in `assets/nexus-convergence/` and the before/after sheets in
`art/nexus-convergence/pass2/`. They run on copies of the pass-1 game scenes and do not modify the pass-1 pipeline
(`fit_trellis.py`, `anim_roster.py`, `nxlib.py`).

Choose the fighter with the `FIGHTER` environment variable (`colt-vesper`, `aegis-9`, `hex-volt`, `embermaw`,
`nexis`, `xylar-voss`, `arcanon`, `raijin-kade`). Then run each step:

    blender -b <blend> --factory-startup -P <script>

The source and output folders are hard-coded in `p2.py` (`GAME`, `OUT`, `PIPE`). Change them for another machine.

1. `s1_prepare.py`: copies the fighter's scene to `<key>_pass2.blend`. When a source scene's NLA strips are empty,
   it rebuilds the 23 actions with `anim_roster.add_actions`. It also renders the "before" poses and a front
   orthographic head render, which is where the face landmarks in `s4_face.py` were read from.
2. `s2_weights.py`: cleans up the skin weights.
   - Props stay at 100% on their bones.
   - For long coats and robes (`coat` in `p2.py`), the back and side cloth moves to the hips and the cape chain by
     height, and the legs keep only the leg core.
   - Stray vertices are reassigned.
   - Edge-stretch metrics are printed before and after.
   - A leg cross-talk heuristic is kept but switched off (`LEG_XTALK`). On all seven fighters it increased the
     number of stretched edges.
3. `s3_chains.py`: secondary motion with Blender cloth.
   - Each chain (coat/cape, hair, tail, wings) gets a narrow cloth ribbon. It is skinned to the chain bones and
     goal-pinned: fully at the root, softly toward the tip.
   - The authored animation is the goal, and the cloth adds lag and overlap.
   - The static droop measured at rest is removed.
   - The chain bones are re-aimed at the simulated centre line and keyed as quaternions. This covers Idle, Run,
     Dash, Jump, Fall, Land and Heavy.
   - Loops: three cycles are simulated, the last is kept, and the loop seam is spread out.
   - One-shots: the first pose is held for 24 frames before the move.
   - Per-fighter `tune` in `p2.py`:
     - `(clip, bone): degrees` caps that bone's deviation from the authored pose. The whole chain's cloth difference
       is scaled down (slerp toward the authored pose); keys are not clipped. Used for Hex's Run and Dash coat
       (30°) and for Embermaw's Heavy tail tip (35°) and wing tips (25°).
     - `("mean", root): True` removes each clip's mean cloth offset, so the chain oscillates around its authored
       pose. Used for Xylar's tail.
4. `s4_face.py`: adds the JawOpen, Snarl and Blink shape keys. Blink is added only where the eyes are visible
   (Arcanon). The keys are animated in Idle, Hit, Victory and KO through a shape-key slot on those same actions,
   so the GLB has morph-weight channels inside those four animations.
5. `s5_export.py`: exports the GLB (ACTIONS mode, WEBP quality 82, `use_active_scene=True`, morph targets on,
   morph normals off) and renders the "after" poses.

`nexis_bridges.py` and `nexis_worst.py` investigate Nexis's extreme edge-stretch ratios.
- The shard props share no faces or edges with the body.
- The ratios of several hundred come from 3 degenerate edges, about 0.01 mm long at rest, near the left forearm.
  They stretch to 2-4 mm when posed, which is not visible.
- Nexis's mesh is therefore left unchanged.

`colt-pilot/` holds the scripts from the Colt Vesper pilot:
- the coat proxy cloth bake for Run and Idle, relative to the rest shape;
- the weight cleanup it was tuned on.

`colt_cloth_oneshots.py` extends that bake to Dash, Jump, Fall and Land.
