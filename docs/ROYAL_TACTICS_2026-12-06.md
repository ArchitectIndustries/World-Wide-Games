# Royal Tactics 1.0

Original untimed classical chess game. Legal movement, king safety, castling, en passant, queen/rook/bishop/knight promotion, SAN history, PGN copy, checkmate, stalemate, common insufficient-material draws, current-position 3-fold/50-move claims, automatic 5-fold/75-move draws. No online multiplayer, clocks, prospective draw claims or exhaustive composed dead-position adjudication. Three bounded local search levels (1–3 plies, not Elo-rated); worker isolates calculations, is canceled on pause/reset, and timeout fallback is visibly unranked. Local matches unranked. Only solo checkmate wins award 100/250/500 points by difficulty. Original responsive SVG pieces and keyboard/touch board.

## Direct validation
1,301 assertions; 319,306 summed reference perft leaf nodes over four positions/depths, 400 seeded legal plies, terminal rules, AI mate-in-one and all special moves. Worker request/response tested directly in a simulated worker context. Chromium desktop and mobile tests authored, including Fool's Mate, illegal move rejection, flip, AI response, pause and reset; workflow execution remains outstanding.

## Integration
Continues PR #31, preserving Velocity Wilds and all 103 main titles. 105 unique registrations, 12 Classic Arcade entries. Both failed Velocity workflow jobs pointed at the old exact ID allowlist in recovery-release.test.cjs. Expanded explicit list to include Velocity Wilds and Royal Tactics, and independently evaluated exact equality against source registry; retained legacy IDs and scoring contracts. Re-run full CI before merge. No production deployment claimed.
