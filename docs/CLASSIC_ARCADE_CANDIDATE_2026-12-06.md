# Classic Arcade candidate — December 6, 2026

Base: 6964c21ae9f8a85e9ac618e16c00f3da4e4bf0d3 (v499 source). Five additive original games; expected catalog 97 from the documented 92. No existing game executable is changed. No production promotion or full build has been performed.

| Game | Reference genre | Original contribution |
| --- | --- | --- |
| Mosaic Drop | Puzzle | A relaxed 8×8 block-placement puzzle with three-piece trays, simultaneous row and column clears, escalating combo bonuses, legal-placement previews and an honest no-move ending. |
| Lantern Labyrinth | Maze Chase | An original three-stage maze chase with connected randomized corridors, two or three differently behaving sentries, light wells that reverse the chase, and three lives. |
| Ion Outpost | Shooter | An original retro first-person raycast shooter with wall occlusion, directional movement, hostile security constructs, three sectors, and an energy pulse with a firing cooldown. |
| Sproutbound | Platformer | An original side-scrolling platform adventure with three stages, one-way ledges, gaps, roaming creatures, collectible seeds, and a gate that opens only after every seed is collected. |
| Merge Foundry | Puzzle | An independently written four-by-four number-merging puzzle with directional slides, single-merge-per-turn rules, meaningful new-tile spawning, and a 2048 target. |

## Licensing
All code, SVG covers, canvas artwork and synthesized sound are independently authored for this collection. No third-party game code, ROM, trademarked character, commercial level map, sprite, soundtrack or external download is used. The repository's existing MIT software license applies. The mechanics are genre references, not claims of public-domain commercial releases. U.S. Copyright Office guidance: https://www.copyright.gov/register/tx-games.html and https://www.copyright.gov/help/faq/faq-duration.html. 2048 upstream is MIT-licensed (https://github.com/gabrielecirulli/2048); Merge Foundry is a separate implementation, not an import.

## Candidate validation
41 deterministic rule assertions passed during source construction; reproducible via node --test tests/classic-arcade.test.cjs. Includes simultaneous clears, invalid placements, one-merge rule, no-spawn invalid movement, 12 seeded maze connectivity checks, fatal contact precedence, shooter collision/occlusion/cooldown/exit lock, platform landing and objective gate. Not a full playthrough. Browser rendering, real keyboard and touch interaction, browser storage, package build, generated worker inventory, platform regression suite and production receipt are still release gates. Source worker is intentionally unchanged; regenerate with the existing build tool at release gate, resolving the separately tracked stale analytics precache path. The recovery release test now expects 97 registrations; the existing v499 historical release records are not rewritten as validated evidence.

New games submit local scores only at run end; campaign wins use campaign-complete; endless puzzle loss is not a win. No new service, dependency or online leaderboard. No controller support claimed. Keyboard and touch are designed but not yet hardware-verified.

## Before merge
Run node --test tests/classic-arcade.test.cjs, npm run build, npm run test:release, npm run test:arcade, npm run test:player, npm run test:3d and real browser playthroughs. Inspect compact layouts and sound. Regenerate source worker inventory and publish only after verifying exact Vercel production receipt. Keep concurrent changes intact.
