# Catalog integration candidate — December 6, 2026

Baseline fd3018972b48e11e2d31ec9b2e699ec347c45927 (92 registered titles); Classic Arcade PR #27 pinned to 1f650f7ed91b2e786686149e9c53e05ded79ab7a, including Nexus Fighters; Ironfall Frontier PR #23 pinned to b8593157171f531dd4d67708e4cd9e99cdad6026. The original PRs remain in draft. AGENTS.md governance is deferred to PR #1 / governance review. No change to original branch heads or main. Inspect subsequent independent changes before promotion.

## Resolution
- Preserve all 92 baseline registry objects unchanged, including Quiet Protocol: Ghostline 3.0 and its 100-level source. Append ten original classic titles plus Ironfall Frontier 0.8; exact source evaluation yielded 103 unique registrations.
- Union earned milestone and completion event allowlists. Mosaic Drop remains score-only; Ironfall Foundry extraction is a milestone, and only Ashwood extraction completes the game with lower-is-better time.
- Keep original game-specific assets, implementation, and tests by Git blob identity. Retain Classic Arcade discovery, Nexus acceptance, and test:ghostline. Preserve latest main gameplay and QA. Build regenerates cache and release receipt.
- Add full source/build regression and browser acceptance jobs. Classic checks cover launch, controls, pause, restart, and discovery, not full playthroughs. Nexus and Ironfall have dedicated browser checks. CI results are not yet established.

Keep this coordinated candidate in draft until integrated checks and review of overlap succeed. Do not merge the original overlapping PRs independently. After approved merge, rely on existing GitHub-to-Vercel integration and verify https://theplayingclub.com/release.json.
