# Space Pirate — 0.1 vertical slice
Architect Industries. A separately reviewable candidate, not a production release.

## Play
Open games/space-pirate/index.html in a built site, or game.html?id=space-pirate in the catalog. A network connection is needed for the streamed version once Platform 2.0 Foundation A is integrated. No external assets or runtime CDN; uses the existing pinned, self-hosted Three.js renderer and its software fallback.
- WASD/arrow keys or on-screen direction controls to move, E to interact, Space to pulse, P/Escape to pause.
- Kestrel: mine 12 ore, recover 4 alloy, extract 6 crystal; collect 6 fuel from two vents. Approach the pad and assemble, then launch. All six fuel units are consumed. No other destination is reachable before Selene.
- Selene: recover the power cell, restore the relay, defeat the security drone, then refuel at the depot. At the pad, select Rime IX or Vandal Reach. Fuel checks reserve the return trip.
- Rime IX: survey then claim locally. Vandal Reach: defeat an NPC drone then raid its cache. Return to the moon and refuel. These are solo simulations, not real players or persistent online ownership.
- The save schema persists only local progression. No online transfers, authentication or shared ownership. Death returns the player to the local landing pad with earned progression intact.
- Landings are scene transitions, not free-flight orbital physics. Geometry is original procedural blockout, not final Blender art. No audio yet. No controller qualification yet.

## Reusable toolkit
assets/wwg-world-core.js has a fixed-tick accumulator, deterministic random, normalized movement, distance, bounded values and fail-safe browser storage. Model and rendering are separate. Scene uses existing shared WebGL/software renderer. Final Blender assets replace primitive ship, suit, drone, depot, markers and terrain; do not embed proprietary artwork.

## Blender handoff
Use meters, Y-up in exported glTF, consistent pivot at base for props, ship forward -Z. Build rigged explorer, modular starter ship, security drone, abandoned lunar refinery, Rime research marker and Vandal outpost. Export GLB, separate compressed textures with KTX2 where supported; retain editable .blend outside public folders. Include animation clips Idle, Walk, Run, Interact, Pulse, Stagger, Recover; ship Idle, Launch, Land; drone Hover, Alert, Hit, Disabled. Maintain gameplay radii, clear silhouettes and resource colors. Final assets need a loader integration and material/animation optimization, not just a file extension allowlist.
 
## Multiplayer gate
Implement authenticated server-side action validation, a persistent transactional planet registry and authoritative resource balances separately. Do not trust local checkpoints or client positions as online economy proof. Preserve the exact starter fuel constraint. Real player visits/raids require consent or a clearly defined conflict ruleset, protected starter worlds and tested recovery. The next slice should add controllable ship flight, camera polish, animated rigs and region streaming before opening multiplayer.
 
## QA
Deterministic regression tests cover the recipe, initial fuel, moon gates, drone combat, reserve checks, both local frontier outcomes, save restore and recovery. Test source is included; run Node 22 via existing PR CI and perform full browser playthrough using built assets before merge. Production must remain unchanged until gates pass.
