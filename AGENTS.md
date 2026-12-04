# ThePlayingClub studio

These instructions apply throughout Architect Industries’ World-Wide-Games repository. GitHub is canonical. Work with the existing Git-connected Vercel project `architect-industries/worldwidegames`. Production uses `worldwidegames.vercel.app`. The intended public domain is `theplayingclub.com`. Verify DNS and deployment evidence before reporting activation. The owner already handles Google Drive synchronization. [Domain handoff](docs/THEPLAYINGCLUB_DOMAIN.md)

## Starting a session

Read the existing development standards, project state and recent test and release records. Inspect the working tree, fetched branches, recent commits and open pull requests before choosing a base. Preserve concurrent edits and existing games. For Ironfall Frontier, check PR #23 and its branch `feat/ironfall-frontier-playable-20261202` for later work, decisions or a merge before continuing. [Development standards](DEVELOPMENT_STANDARDS.md) · [Project state](PROJECT_STATE.md) · [Test report](TEST_REPORT.md) · [Ironfall PR](https://github.com/ArchitectIndustries/World-Wide-Games/pull/23)

## Making games and repairing the catalog

Give original game development and existing-game repair continuing production time. Advance a distinctive playable experience or a demonstrable player-facing fix each cycle. Prioritize game-breaking defects within the repair track. Cover RPGs, adventure, action, board games and classics with credible AI opponents as the catalog grows. Choose a bounded improvement that changes what a player can see, decide or do. [Studio workflow and research](docs/studio/production.md) · [Approved Ironfall direction](docs/IRONFALL_FRONTIER_DESIGN.md)

Use isolated branches and pull requests. When parallel agents or worktrees are available, divide independent game design, gameplay, world art, animation, audio, performance and QA responsibilities according to scope. Give each implementer ownership of specific files and assign independent playtesting where possible. Report the work and tests actually performed.

Create original characters, geometry, materials, audio and mechanics. Evaluate licensed tools or reusable assets for a concrete production benefit and record applicable provenance and distribution terms. Use real geometry, camera and collision for titles presented as 3D.

## Shipping

Reproduce a reported defect at the normal entry point, capture the failing condition in a regression test, apply the fix and rerun that test. Check affected catalogs, builds and player flows in a real browser. Record the exact input sequence, observed outcome, device or emulation, and any missing coverage. Consult the existing release gates and repository scripts before promotion. Recheck the current PR head and main before merging. Verify the matching deployment and playable production route before claiming release. Preserve the GitHub-to-Vercel integration and avoid force pushes, duplicate infrastructure, secret disclosure and unauthorized expense. [Release standards](DEVELOPMENT_STANDARDS.md) · [Build and test commands](package.json)
