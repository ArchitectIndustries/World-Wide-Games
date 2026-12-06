# Integrated release candidate — 106 games

This candidate reconciles PRs #31 (Velocity Wilds and Royal Tactics), #34 (Nexus Fighters 4.0), #35 (Platform 2.0 foundation) and #36 (Space Pirate 0.1) on main after #33 (mobile layout) and #32 (Cipher Court). Each original feature commit is retained as a merge parent; no branch history is rewritten.

Conflict resolutions:
- Preserve Cipher Court 1.4, upgrade Nexus Fighters in place, append the three new registrations and check unique IDs.
- Carry the narrow-screen selector and action-control fixes forward into the expanded roster.
- Combine independent npm scripts without adding dependencies.
- Keep the explicit 106-game release invariant; browser catalog acceptance derives its count and exact IDs from the built release receipt, rather than a stale hard-coded count.
- Verify the service worker's sealed offline cache excludes Space Pirate and its streamed assets. Online launch and ordinary game interactions are checked in Chromium.
- Space Pirate movement and save, launch, moon-only starter fuel and return-reserve checks are covered; art and multiplayer are not claimed complete. Checkpoint fixtures supplement rather than replace model tests.
- Keep existing site release version conventions; the content fingerprint and commit receipt distinguish builds.

Release gate: exact candidate GitHub Actions and Vercel checks, then merge only if qualified. Do not deploy another project. Production receipt on the existing ThePlayingClub.com must identify the merged commit and catalog.
