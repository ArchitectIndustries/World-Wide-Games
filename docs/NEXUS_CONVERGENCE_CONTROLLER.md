# Convergence default and standard controllers

Catalog ID nexus-fighters now resolves to arena.html (5.0). The direct index.html Legacy Classic page remains untouched and retains its progression and score contract. The new game does not post legacy scores. Standard Gamepad API: analog/D-pad with radial dead zone, stable slot assignment, neutral rearm after focus changes, menu navigation, fight, pause/resume, rematch and return. Includes the small-screen toolbar/overlay fix from draft #40; its outdated catalog navigation test is superseded. Platform catalog identifies explicitly advertised gamepad controls and shows connection status/iframe focus helper. No claim of support for unverified titles, physical devices or nonstandard mappings. Unit assertions: 13. Browser QA added; CI required.

## Native arcade controller rollout
Added dedicated native adapters for Mosaic Drop, Lantern Labyrinth, Ion Outpost, Sproutbound and Merge Foundry, with control guides. Each uses its existing game actions rather than synthetic keyboard events. Shared adapter tested for nonzero slots, direction edges and neutral rearming. Other compatible but unsupported titles remain follow-up work.

Native controller actions also added to Number Sanctuary, Crossway Rush, Blast Borough, Steel Rebellion and Velocity Wilds. Ten new controller-compatible arcade titles in this candidate, without remapping keyboard events. Browser smoke checks exercise start, pause and resume for all ten via mocked standard controller slots. Physical controller validation remains outstanding.
