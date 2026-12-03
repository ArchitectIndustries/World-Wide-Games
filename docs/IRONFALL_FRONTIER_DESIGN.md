# Ironfall Frontier — approved creative direction

Architect Industries / ThePlayingClub. Existing candidate PR #23.
Creator approved the third-person open-zone action RPG direction in the December 2, 2026 conversation. This is an original IP; references inform techniques, not copied content.

## Experience
Explore a machine-haunted industrial frontier. Recover technology, restore infrastructure, improve equipment, and decide how human settlements and machine communities coexist. Environmental storytelling, responsive tactical combat, memorable geography, meaningful exploration and consequential choices are primary design pillars. Use real 3D geometry, not simulated camera layers. Build complete playable milestones before increasing geographic scope.

## Planned world
Haven Outpost (central settlement, workshop, NPCs, missions); The Foundry (industrial exploration, salvage, machinery); Ashwood Basin (reclaimed wilderness); Sunken District (flooded city); Blackrail Mines (subterranean hazards); Signal Tower (communications and faction missions); The Citadel (endgame machine stronghold). These are planned, not yet implemented.

## Planned progression
Upgradeable equipment, inventory, engineering/combat/reconnaissance/survival skills, faction relationships, persistent checkpoints and branching missions. The Last Reactor encounter should allow human-priority, machine-priority, or difficult repair-based outcomes. Balance values and outcomes are provisional, subject to playtesting. No multiplayer or paid services assumed.

## Current candidate: Foundry visual reconstruction
- Original reusable box, faceted armor, cylinder, orb and crystal meshes with surface normals; articulated operator and quadruped machine assemblies in art.js.
- Directional/rim lighting, emissive accents, distance fog, camera clearance and movement-driven gait.
- Trackers: two pulse hits, quicker pursuit; Sentinel: four hits, slower pursuit, longer telegraphed strike and greater damage.
- Three reachable reactor cores and extraction objective retained.
- Source-level regression: tests/qa-regression/ironfall-art-gameplay.test.cjs. Nine cases passed in a JS isolate with Node adapters and mock WebGL/DOM; not a real browser or GPU test.
- Public runtime uses only original procedural geometry; no new external dependencies or third-party assets.
- Outstanding: actual shader compile and rendered visual review, full browser combat and win/loss, mobile and performance checks, deployment preview. Do not merge until release gates pass.

## Next playable milestone
A structured Foundry encounter: purposeful approaches with safe cover, a repairable power gate, optional salvage, a Sentinel encounter and meaningful extraction. Then Haven Outpost and workshop/equipment progression. Improve mesh detail and animation based on actual rendered evidence; evaluate an optimized Three.js/GLB pipeline if measured benefits justify it. Maintain existing candidate branch and do not overwrite concurrent changes.

## Foundry expansion — candidate v0.2
- A sealed north/south bulkhead, reachable maintenance console and animated gate now define the expedition sequence. Collision opens only after the lift animation finishes; enemy navigation invalidates its cached routes at clearance.
- Extraction requires an opened gate, three recovered reactor cores and a disabled Sentinel. Trackers can be avoided. Three optional one-use salvage pickups restore eight integrity each, capped at 100. Interact with E or the touch button. Final mission summary reports salvage and elapsed time.
- Six new source regression cases cover inaccessible north before repair, animation clearance, pickup reachability, duplicate salvage prevention, Sentinel victory gate and reset; the previous core route and completion cases now exercise the new requirements. First pass 14/15 identified a blocked salvage at (12,6); moved it to (11,6), then all 15 passed on exact fetched source in the JS isolate with Node adapters and mocked WebGL/DOM. These are not full playthrough or real GPU/browser evidence.
- Catalog entry advanced to candidate v0.2. Preview and real browser playthrough remain release blockers. No production merge or paid infrastructure change.
- Next: build a small safe Haven Outpost with a workshop and meaningful salvage-to-equipment decisions; integrate saved progression only after defining versioning, reset and anti-duplicate reward behavior. First qualify the existing Foundry slice in an actual browser, including gate animation, interaction, Sentinel combat, retry and touch.
