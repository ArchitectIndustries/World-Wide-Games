# ThePlayingClub agent coordination (proposal; PR only)
Three independent development tracks: Catalog Build & QA, Flagship 3D, and Cyber Wars Unified Production. This repository owns ThePlayingClub catalog, but does not become the canonical authority for Cyber Wars canon. An authorized independent release reviewer qualifies exact candidates for GitHub main. The existing Vercel Git integration deploys main automatically to ThePlayingClub.com; specialists do not promote or deploy from their branches. Verify the public /release.json receipt and production gameplay separately.

## Specialist ownership
- `catalog-qa`: game/platform QA, historical Astral Menagerie and Orbit Breaker defects, accessibility, scores, input and savings.
- `flagship-3d`: one original *non-Cyber-Wars* 3D vertical slice, dedicated renderer, assets, interaction and production pipeline. Do not use separate protected game assets or invent AAA fidelity.
- `browser-performance`: evidence-backed FPS/frame times, memory, startup, tiered fallback; no inference from script-smoke durations.
- `security-review`: persistence/input/score/release integrity and rights.

## Pilot: Flagship 3D
Ironfall Frontier and Space Pirate are distinct non-Cyber-Wars flagship tracks. Inspect each latest qualified source and gameplay evidence before extending it. Maintain a bounded slice for each active workstream, a coherent 10–15 minute playable target, reference scene benchmarks, original/licensed asset provenance, input/accessibility and measurable device tiers. Do not hardcode or inherit historical catalog counts; derive unique registrations from the exact candidate and verify against the public receipt after release.

## Build-only gate
1. Read DEVELOPMENT_STANDARDS.md, current main HEAD and the exact candidate SHA; report both. Candidate archives need SHA-256 and separate merge ancestry, not guessed Git history.
2. Pick one bounded objective; use isolated worktree/branch; record owned paths and source/provenance. Each specialist owns separate files until handoff; coordinator resolves conflicts.
3. Focused real-browser input, objective, save/reload and score tests plus catalog regressions; supply visual/gameplay + measured performance evidence when relevant.
4. Independently extract full final artifact; verify hashes and isolated exact-parent patch; prepare state/release documentation.
5. Submit draft PR or isolated ZIP for human/independent review. No direct canonical main writes, release tags, production deploy or secrets in agent code.
6. Release authority is independent: confirm the current authorized reviewer/workflow and task state rather than assuming a historical status. CI checks are useful quality gates but do not, by themselves, configure branch protection.

## Running the pilot
Use a compatible GitHub Copilot cloud/CLI or Codex client to select a specialist profile from .github/agents; only a session with actual execution permissions can run it. The mere presence of these files and .codex/config.toml does not schedule or execute agents. Run `node tools/agent-readiness.mjs` for static agent configuration; this is not game QA.
## Owner-led art handoff (2026-12-06)
The owner and Claude using Blender lead production 3D models, rigs, animations and visual direction. Engineering specialists focus on mechanics, controllers, collision, state machines, model/animation integration contracts, asset loading and budgets, multiplayer and persistence, testing, security and release quality. Do not replace owner-produced art or assume a render is playable geometry. Agree on GLB/glTF asset manifests, scale, sockets, animation names, collision bounds and licensing before runtime integration. Space Pirate and Ironfall Frontier may both advance as distinct bounded slices; use the latest qualified main or explicit candidate for each.
