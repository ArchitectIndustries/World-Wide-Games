# Ironfall Frontier — approved creative direction

Architect Industries / ThePlayingClub. Existing candidate PR #23.
Creator approved the third-person open-zone action RPG direction in the December 2, 2026 conversation. This is an original IP; references inform techniques, not copied content.

## Studio handoff at v0.8

The playable candidate on PR #23 includes Haven’s guide and workshop, the Foundry’s bulkhead and guarded Sentinel, a persistent decision in *The Broken Accord*, faction equipment and the unlockable Ashwood survey mission. Its original procedural geometry, animation, lighting and synthesized sound are editable in the game sources. The milestone notes below the experience brief preserve earlier snapshots. Use the runtime and current PR checks for the latest state. [Candidate source at 86bfcfe](https://github.com/ArchitectIndustries/World-Wide-Games/tree/86bfcfe/games/ironfall-frontier) · [PR #23](https://github.com/ArchitectIndustries/World-Wide-Games/pull/23)

| Milestone | What to preserve in playtesting |
| --- | --- |
| [Broken Accord](IRONFALL_BROKEN_ACCORD.md) | After disabling the Sentinel, restore or dismantle the survey unit, extract and revisit Mara. |
| [Sentinel breach](IRONFALL_COMBAT_V05.md) | Read the committed strike, evade its sweep, recognize the vulnerable pose and land a pulse. |
| [Foundry atmosphere](IRONFALL_ENVIRONMENT_V06.md) | Reacquire the bulkhead after rounding cover. Keep attack warnings readable against fog, surface wear and machinery lighting, including with sound muted. |
| [Faction field kits](IRONFALL_FACTIONS_V07.md) | Use an earned faction alignment in Haven, buy and equip its kit and verify its tradeoff on the next expedition. |
| [The Silent Survey](IRONFALL_ASHWOOD_V08.md) | Complete a Foundry extraction, depart for Ashwood, restore both relays, activate the station and extract with the profile intact. |

At `86bfcfe`, all 53 source regressions passed locally with mocked DOM and WebGL. The browser suite includes a saved-profile fixture for Ashwood. Keep fixture-assisted results distinct from a continuous new-profile playthrough. Read the hosted result for the candidate being promoted and verify its corresponding Vercel deployment when releasing. [Mechanics suite](../tests/qa-regression/ironfall-art-gameplay.test.cjs) · [Browser suite](../tests/qa-regression/ironfall-browser.py) · [Hosted workflow](../.github/workflows/ironfall-qa.yml)

For subsequent visual work, inspect the actual third-person camera view during movement and combat. Check the Explorer’s foot contact, machine silhouettes at patrol distance, sight lines through openings and the width of traversable service aisles. Compare equivalent frames in Haven, the Foundry and Ashwood on the recorded device. Keep the roadmap for crafting, skill trees, additional regions and *The Last Reactor* distinct from the existing equipment system and Broken Accord choice.

## Experience
Explore a machine-haunted industrial frontier. Recover technology, restore infrastructure, improve equipment, and decide how human settlements and machine communities coexist. Environmental storytelling, responsive tactical combat, memorable geography, meaningful exploration and consequential choices are primary design pillars. Use real 3D geometry, not simulated camera layers. Build complete playable milestones before increasing geographic scope.

## Planned world
Haven Outpost (central settlement, workshop, NPCs, missions); The Foundry (industrial exploration, salvage, machinery); Ashwood Basin (reclaimed wilderness); Sunken District (flooded city); Blackrail Mines (subterranean hazards); Signal Tower (communications and faction missions); The Citadel (endgame machine stronghold). The repository design names Signal Tower as the seventh region. At v0.8, Haven, the Foundry and Ashwood have playable areas. The other four are on the roadmap.

## Planned progression
Upgradeable equipment, inventory, engineering/combat/reconnaissance/survival skills, faction relationships, persistent checkpoints and branching missions. The Last Reactor encounter should allow human-priority, machine-priority, or difficult repair-based outcomes. Balance values and outcomes are provisional, subject to playtesting. No multiplayer or paid services assumed.

## Initial candidate — Foundry visual reconstruction
- Original reusable box, faceted armor, cylinder, orb and crystal meshes with surface normals; articulated operator and quadruped machine assemblies in art.js.
- Directional/rim lighting, emissive accents, distance fog, camera clearance and movement-driven gait.
- Trackers: two pulse hits, quicker pursuit; Sentinel: four hits, slower pursuit, longer telegraphed strike and greater damage.
- Three reachable reactor cores and extraction objective retained.
- Source-level regression: tests/qa-regression/ironfall-art-gameplay.test.cjs. Nine cases passed in a JS isolate with Node adapters and mock WebGL/DOM; not a real browser or GPU test.
- Public runtime uses only original procedural geometry; no new external dependencies or third-party assets.
- Outstanding: actual shader compile and rendered visual review, full browser combat and win/loss, mobile and performance checks, deployment preview. Do not merge until release gates pass.

## Original Foundry milestone brief
A structured Foundry encounter: purposeful approaches with safe cover, a repairable power gate, optional salvage, a Sentinel encounter and meaningful extraction. Then Haven Outpost and workshop/equipment progression. Improve mesh detail and animation based on actual rendered evidence; evaluate an optimized Three.js/GLB pipeline if measured benefits justify it. Maintain existing candidate branch and do not overwrite concurrent changes.

## Foundry expansion — candidate v0.2
- A sealed north/south bulkhead, reachable maintenance console and animated gate now define the expedition sequence. Collision opens only after the lift animation finishes; enemy navigation invalidates its cached routes at clearance.
- Extraction requires an opened gate, three recovered reactor cores and a disabled Sentinel. Trackers can be avoided. Three optional one-use salvage pickups restore eight integrity each, capped at 100. Interact with E or the touch button. Final mission summary reports salvage and elapsed time.
- Six new source regression cases cover inaccessible north before repair, animation clearance, pickup reachability, duplicate salvage prevention, Sentinel victory gate and reset; the previous core route and completion cases now exercise the new requirements. First pass 14/15 identified a blocked salvage at (12,6); moved it to (11,6), then all 15 passed on exact fetched source in the JS isolate with Node adapters and mocked WebGL/DOM. These are not full playthrough or real GPU/browser evidence.
- Catalog entry advanced to candidate v0.2. Preview and real browser playthrough remain release blockers. No production merge or paid infrastructure change.
- Next: build a small safe Haven Outpost with a workshop and meaningful salvage-to-equipment decisions; integrate saved progression only after defining versioning, reset and anti-duplicate reward behavior. First qualify the existing Foundry slice in an actual browser, including gate animation, interaction, Sentinel combat, retry and touch.

## Haven Outpost — candidate v0.3
- Separate safe explorable 3D settlement: original shelters, workshop west, guide Mara east, Foundry departure north, range-based HUD wayfinding. E or touch interaction opens the workshop/guide or starts an expedition. Failed or completed missions return to Haven; pause preserves the current session.
- Local versioned profile (progression.js): successful extraction banks 3 salvage plus 0–3 optional pickups; armor rank 1/2 costs 5/8 and increases max integrity to 120/140; capacitor rank 1/2 costs 4/7 and reduces pulse cooldown to .68/.56 seconds. Equipped effects apply at departure. Death/reload forfeits unbanked salvage; local saved upgrades survive. Explicit reset preserves the serial to invalidate stale expedition identities. Sequential duplicate or superseded reward attempts are rejected; localStorage is not an atomic cross-tab transaction or server authority. Corrupt/unavailable read storage uses labeled session-only fallback, failed persistent writes fail closed. No account/cloud sync or mid-mission checkpoint yet.
- Nine added progression and Haven checks plus prior 15 passed (24/24) on exact source via JS isolate with Node adapters and mocked DOM/WebGL/storage. Targeted actual Chrome keyboard/touch smoke and pinned public-runner workflow added; results must be read back for the exact final candidate before release. No real GPU performance claim. Catalog metadata v0.3; PR #23 remains candidate, no merge.
- Next: qualify actual browser smoke and full Foundry combat/extraction, then add a meaningful first Haven contract and environmental story encounter with equipment decisions. Continue approved seven-region plan incrementally.
