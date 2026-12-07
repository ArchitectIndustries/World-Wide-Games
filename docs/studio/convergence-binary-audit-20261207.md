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
