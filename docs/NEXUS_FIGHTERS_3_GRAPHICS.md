# Nexus Fighters 3.0 — WebGL 2.5D and mastery

Actual native WebGL triangle meshes, depth buffer, directional/rim/specular shader lighting, articulated part rigs, 16 character silhouettes and 8 3D stage compositions. 2D compatibility fallback retained. Six primitive mesh types, generated locally, no external runtime libraries or assets. Original SVG portraits for ten additional fighters; not skinned imported character meshes, photorealism or AAA art. 15-rival solo campaign, three alternative rival ordering routes, local mastery and two earned color palettes per fighter, challenge counters. All 16 fighters initially available. Five-rival-normalized score emitted to existing platform contract, full score stored separately in v3 local best. No online multiplayer, ranked matchmaking, rollback, cinematic or voiced narrative. Real-browser WebGL and performance verification remain required.

Geometry/profile test: {"checks":166029,"scenes":896,"parts":162816,"triangles":766}
2D mocked input and render: {"smoke":{"checks":10,"renderFrames":177},"visual":{"checks":652,"renderFrames":9945,"gradientCalls":147066,"combats":128}}

## Campaign and super expansion
16 named super profiles, each with tuned properties (including throws, launches, armor, low/high attacks, projectiles and lunges). Every character has a faction and origin. After the fifth and tenth rival, the player may change the story route, altering the remaining rival ordering while preserving all prior wins and all unplayed rivals. Three route-dependent endings, not a cinematic narrative. 40 super/route assertions, expanded combat suite {"checks":77778,"simulated":38421,"matchups":48,"events":{"attack":866,"hit":238,"block":123,"counter":128,"projectile":22,"armor":11,"round":48,"dash":28,"break":42,"parry-ready":55,"parry":42}}. WebGL binding mock: {"checks":29,"draws":1620,"uploads":12}; actual GPU/Chromium still requires CI. Original v3 scene/profile and 2D regression remain included.

Final super-aware geometry readback: {"checks":165989,"scenes":896,"parts":162776,"triangles":766}. Story branch selector defaults to current route.
