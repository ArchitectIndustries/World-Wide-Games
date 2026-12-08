# Independent Convergence binary audit — 2026-12-07

Reviewed PR #49 exact head `8b79e34e9c5edddc8a6e9ca76214d631460998fa` directly from GitHub GLB bytes; no local Blender computation or artist asset changes. Static audit only. The initial connector attempt lacked TextDecoder; corrected portable UTF-8 parsing and reran. All file reads are exact-head snapshots, not live production.

## Findings

| Fighter | Bytes | Triangles (all nodes) | Exported weighted vertices | Actions | Binary audit |
|---|---:|---:|---:|---:|---|
| arcanon | 3256000 | 29406 | 31566 | 23 | PASS |
| raijin-kade | 2702772 | 27836 | 27918 | 23 | PASS |
| colt-vesper | 2491500 | 26657 | 24471 | 23 | PASS |
| aegis-9 | 2418692 | 27944 | 24259 | 23 | PASS |
| hex-volt | 2859080 | 26496 | 27862 | 23 | PASS |
| embermaw | 3063284 | 28309 | 30233 | 23 | PASS |
| nexis | 2900572 | 26120 | 28939 | 23 | PASS |
| xylar-voss | 2969596 | 26422 | 29997 | 23 | PASS |

Totals: 184 clips, 13065 animation channels, 225245 weighted vertex records, 108828 channel keyframe-time records. Exported vertex counts include duplicates across UV seams/material primitives, not unique artist vertices.

No binary audit violations detected for this exact snapshot.

Run: `node tools/audit-convergence-glb.cjs` or pass the directory containing the eight fighter GLBs. This audit checks GLB framing, buffer/accessor boundaries, indices, sparse morph data, finite positions/normals/UVs, skin weights/joint references, exact 23 action names, clip time/output layouts and sampled stored quaternion key values, embedded image references. It does not run skinning or interpolation at arbitrary poses or validate visual quality. No claim of exact mesh watertightness, successful browser playback or production release. Unsupported compressed geometry is reported rather than silently accepted.

## Next: pose-level quality gate

Use actual runtime GLTFLoader and AnimationMixer on all eight fighters, 23 actions each, at 0%, 25%, 50%, 75%, 99% of clip duration. 920 pose samples. Capture front, back, and gameplay-camera angle where appropriate, prioritizing Guard, Heavy, Special, AirAttack, Transform, Knockdown, Throw, KO, and Victory. Check fitted gaps under split parts, cloth/hair movement, weapon grip, intersections, face morphs, Ascendant visibility, nonfinite transforms and extreme deformed bounds. Manual review of images is necessary for holes and clipping; a finite vertex is not sufficient. Compare old and new parts against the same camera and action pose. Record candidate SHA, render evidence and defect notes. Keep the artist-owned Blender files and binary assets untouched. Re-run this audit after Claude pushes new regenerated pieces; do not assume it applies to a later head.

PR #48 precedes #49. Both reported all non-skipped CI jobs passing at review time; public receipt checks skipped. Keep release order and independent review; avoid merging a moving #49 head while Claude is regenerating. No production merge performed by this audit.

## 2026-12-08 refresh — independent exact-blob audit

PR #49 at `35dba13e9c2280110f6f0236d2c84f33fa4c0ebd` (including regenerated Raijin Kade katana); validator blob `c9b7b5d778740c5cbcc724cfd0e53e681c87d81b`. Re-read all eight raw GLBs through GitHub at this immutable commit, decoded the base64 bytes and executed the validator in an isolated JS harness. No artist assets modified. Eight of eight passed; no errors or warnings. The previous report above remains historical, not evidence for the changed revision.

| Fighter | Git blob SHA | Bytes | Triangles | Weighted vertex records | Actions | Result |
|---|---|---:|---:|---:|---:|---|
| arcanon | `020b799bf98caa0d62efe078b0c7b014f0507bef` | 3256000 | 29406 | 31566 | 23 | PASS |
| raijin-kade | `c9cd8609fed04e64acc47bc7f1aff0dc07570517` | 2858512 | 29684 | 29845 | 23 | PASS |
| colt-vesper | `52c3380c48723eb12ae00fff164d8406336c29b5` | 2491500 | 26657 | 24471 | 23 | PASS |
| aegis-9 | `d7414ae9f570b782b2c1a11a3e64b401c53bf04f` | 2418692 | 27944 | 24259 | 23 | PASS |
| hex-volt | `d4814a314990bdd4eadf15dc759a5ed8de76f958` | 2859080 | 26496 | 27862 | 23 | PASS |
| embermaw | `796c9f074b7f671e216b00bbad765def94d9f99d` | 3063284 | 28309 | 30233 | 23 | PASS |
| nexis | `75d10d78cf55667315c72c05c001c3660a4a15fb` | 2900572 | 26120 | 28939 | 23 | PASS |
| xylar-voss | `57147debe16cb1436496750368a8edf2b6cf988e` | 2969596 | 26422 | 29997 | 23 | PASS |

Totals: 227172 weighted vertex records, 184 animation clips, 13065 channels, 108828 channel keyframe-time records. All models below 4 MiB. Raijin's updated blade increases triangle count to 29,684; no binary errors. Static audit also passed all eight current main models at `ab778ac8e9bb0af0993aaa125bf49918a4c68ae4` (the expected pre-split warnings do not fail the validator). This is not a visual clearance or proof of physical-controller testing. The new dedicated read-only CI job runs the validator against the exact PR head on changes to fighter GLBs or the audit tooling. Preserve the full gameplay gates for #48 and #49. Visual pose/deformation and independent review remain required before merging artist assets.
