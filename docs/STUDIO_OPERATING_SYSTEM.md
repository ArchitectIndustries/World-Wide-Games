# ThePlayingClub — AI game studio operating system

Status: proposed studio workflow on an isolated review branch. This is not a running multi-agent service or a production release. The public platform remains ThePlayingClub, owned by Architect Industries; use the existing GitHub and Vercel projects. GitHub main is canonical and automatically deploys through the existing Git integration. The authoritative production domain is https://theplayingclub.com/; verify its public /release.json and affected playable routes.

## Production lanes and authority

| Lane | Accountable owner | Boundary |
|---|---|---|
| Catalog creation and repair | Catalog Creation & QA task | Original new titles, existing gameplay, platform, verified PR integration |
| Flagship 3D | Flagship 3D task | One non-Cyber-Wars vertical slice; isolated candidates only |
| Cyber Wars | Unified Production task | Core canon, Browser, native UE and catalog integration; never redefine canon here |
| Release qualification | Independent reviewer / authorized release workflow | Exact commit, real tests, preview and production evidence |
| Recovery | Recovery Watch | Investigate existing hosting/access; never replace infrastructure |

Do not duplicate tasks or activate paused tasks without an authorized decision. Check current queue and exact revisions before starting. Do not create new projects to avoid access barriers.

## Reference-to-build contract

Use reference games as engineering and artistic benchmarks, not clones. Before a substantial new milestone record a specific playable or timestamped observation, source/date, provenance and evidence level (unverified lead / watched / played / source studied). Never infer gameplay from a cinematic, or a renderer or model from its marketing. Extract an observable target, technical mechanism, original expression and test scenario. For the creator's inaccessible Facebook reel, mark the observation unverified until actually viewed.

| Reference direction | Target to evaluate in original work |
|---|---|
| Crimson Desert | Spatial composition, believable environment interactions, readable motion and terrain |
| Elden Ring | Deliberate combat timing, telegraphs, recovery windows, exploratory payoff |
| Skyrim | Discoverable world, useful objects, progression and persistent world state |
| Fable | Explicit choices with observable downstream consequences |
| GTA / browser GTA | Vehicle handling, reactive world systems and coherent urban navigation |
| Fortnite | Responsive traversal, input feedback, readability and accessibility |
| ARC Raiders | Atmospheric level design, risk/reward, scavenging and extraction |
| Tweetcraft and AI-built browser games | Actual 3D browser interactivity, rapid loading, performance and playability |

These are design targets, not claims that a particular observed implementation or benchmark has been verified. Compare same-camera screenshots and matched gameplay scenarios; retain original assets and systems. Establish a baseline before changing an existing game. For an explicitly 3D game require actual geometry, 3D camera, depth and collisions. Reduce detail or resolution on lower tiers instead of silently replacing the requested 3D experience with pseudo-3D.

## Studio roles and execution

- Creative/world director: original design brief, art direction, coherent space, level pacing and benchmark-to-acceptance mapping.
- Gameplay/NPC engineer: controller, combat, physics, interactions, enemy tactics, quest and save-state semantics.
- Technical artist/rendering engineer: mesh/material/lighting/animation pipeline, original or license-verified assets, visible runtime results.
- Animation/audio engineer: state-driven animation, transitions, cues, environmental sound and accessibility.
- Performance engineer: frame time, startup, memory, browser tiers, profiling and fallback.
- Independent QA/security/provenance reviewer: reproduce defects, real input/play acceptance, rights, error/security checks.
- Release reviewer: independently qualify exact candidate SHA, preserve unrelated changes, coordinate authorized integration and production smoke.

Roles are assignments, not claims of launched agents. A compatible Codex session should read AGENTS.md, use scoped tasks and isolated worktrees/branches, give each worker owned paths, and gather actual diffs/test evidence before integration. Existing .github/agents files are specialist definitions for compatible runtimes, not a scheduler. The lead may perform roles sequentially when no delegation runtime is accessible; do not simulate multiple independent reviewers. No paid service activation or new charges without owner authorization.

## Definition of a milestone

1. Read current repo guidance, source, open PRs and release records; choose a player-facing acceptance objective and baseline SHA.
2. Design the core loop, level and visual intent. Document meaningful interactions, objectives, fail/retry, feedback, controls, progression and intended player experience. Aim for a coherent 10–15 minute flagship slice, not an empty scene or a collection of unrelated demos.
3. Implement actual code and assets in the isolated candidate. Use proven internal modules or vetted libraries; profile before engine rewrites. Require original or verified commercial-use art, materials, models, textures, rigs, animation and audio; keep file-level source/license/attribution.
4. Build, render, play, critique and refine. Compare a repeatable scene with baseline; test objectives, collision, NPC/physics, input/focus, pause/restart, persistence, win/loss, desktop and supported mobile/touch/controller. Capture real game frames, not concept art.
5. Independent review: verify candidate source and runnable tests; record exact head SHA, artifacts, device/browser/renderer, scene and test method. A green static test is not browser acceptance. Software-rendered CI is not hardware FPS certification. Target desktop 60 FPS and mobile 30 FPS only on explicitly defined tiers; report actual frame-time percentiles, load time, memory and limitations when measurable.
6. Integrate only when authorized release gates pass: current main/merge base, exact candidate build identity and affected gameplay (preview browser verification when authorized access is available; otherwise use actual built-candidate browser QA, with public production verification still mandatory), catalog regressions, license/security checks, rollback path and production receipt. A successful deployment build is not verified gameplay. Preserve candidate and continue unblocked work when a gate fails.

## Required durable evidence for every substantial change

Store a concise milestone record alongside the candidate or in its PR with:

- Lane, game, acceptance goal, base/head SHA, owned paths and concurrent work.
- Dated reference observations, targets, baseline and design decisions.
- Changed source/assets, provenance and reuse rights; exact pinned dependencies.
- Reproduction steps, pre/post behavior, commands and outcomes, browser/render screenshots and artifact digest/URL where available.
- Per-device test scenario, measured values and explicitly unmeasured targets; distinguish simulation, real browser smoke, full playthrough, preview, production.
- Independent reviewer or explicit absence; outstanding defects and release decision.
- Next creative and repair milestone, precise blockers and rollback.

Maintain the creative and repair lanes across runs; do not repeatedly spend whole runs on the same deployment blocker. A candidate is not merged, and merged is not necessarily live. Do not increase counts for shallow or duplicate games. Maintain versioned source and original canon.

## Existing game lifecycle and depth

Creation and improvement of existing titles are equally essential. Derive the current catalog from the exact main registry and public receipt. Maintain a per-game ledger of verified level/mission/mode counts, progression and replay systems, known defects, observed input/viewport support, evidence level, last reviewed SHA, next meaningful milestone, and candidate/merged/live status. Rotate the catalog by severity, least-tested titles and quality gaps; prioritize crashes, inaccessible objectives, soft-locks, scoring/save corruption and input failures. Fix reproduced defects with red/green regressions. After stabilization, deepen actual player experiences with original, validated solvable levels, escalating and varied mechanics, enemy tactics, missions/bosses, choices/progression, replayability, accessible controls and coherent art/audio as genre-appropriate. Avoid padding, arbitrary quotas, superficial reskins, or introducing mandatory levels into endless and board games. Preserve established saves, local score meaning and Cyber Wars Core authority. Verify Ghostline's creator-requested 100 accessible missions with route and extraction coverage. Record specific gameplay/level improvements and real tests; a generic boot scan is not a full playthrough. Keep development moving in both lanes, review independent PRs and coordinate registry edits instead of overwriting them.

## Owner-led art handoff (2026-12-06)
The owner and Claude using Blender lead production 3D models, rigs, animations and visual direction. Engineering specialists focus on mechanics, controllers, collision, state machines, model/animation integration contracts, asset loading and budgets, multiplayer and persistence, testing, security and release quality. Do not replace owner-produced art or assume a render is playable geometry. Agree on GLB/glTF asset manifests, scale, sockets, animation names, collision bounds and licensing before runtime integration. Space Pirate and Ironfall Frontier may both advance as distinct bounded slices; use the latest qualified main or explicit candidate for each.
