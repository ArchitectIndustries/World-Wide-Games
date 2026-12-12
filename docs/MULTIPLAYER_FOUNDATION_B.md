# Shared multiplayer foundation B — executable room service
Architect Industries | Platform 2.0 | development only

This milestone adds a reusable authoritative room hub and a real HTTP transport test. It runs with Node 22, no new dependency or cloud provider. It is separate from the static catalog and never emitted into dist. It does not turn the public Space Pirate prototype into a live MMO.

## Run and test
- `npm run test:multiplayer` executes deterministic server tests and actual independent HTTP clients.
- `npm run dev:multiplayer` starts a loopback-only service at http://127.0.0.1:8787. Set TPC_DEV_PORT for a different local port. Never expose this dev adapter to the public Internet or proxy it through a public host.
- POST /dev/session with JSON {} returns an ephemeral local-only bearer token and generated player ID. POST /room/join, /room/snapshot and /room/leave with JSON {gameId:"space-pirate",roomId:"sector-1"} and Authorization: Bearer <token>. POST /room/input adds command:{seq:1,x:1,z:0,action:"none",target:null}. For mine or claim set action and an existing target ID.
- Each command contains intention, never a position, inventory, damage, claimed ownership or another player's identity. Commands are processed at 20 Hz. One pending next-sequence command per player, duplicate retry is idempotent, conflicting retries rejected. Request snapshots for server acknowledgement before advancing seq. Motion is normalized and bounded; input does not persist after the tick. Sequence restarts if a player leaves or is evicted.
- Shared finite ore nodes and exclusive territory claims are server state. Three ore buy a claim if within range and unclaimed. The server serializes same-tick contention in join order; this deterministic prototype is not a production fairness policy. All state is ephemeral; room eviction or process restart loses it. There is no trading, combat, real-money or ranked system.

## Production requirements
Use a real verified identity provider and a durable account/planet/economy transaction store; use short-lived signed scoped game sessions and TLS; introduce authenticated WebSocket tick/snapshot transport, backpressure, reconnect leases, geographic simulation, anti-abuse, crash recovery and monitoring. The local HTTP adapter intentionally implements no publicly deployable guest auth. Local tokens are not player accounts. Keep existing browser local saves separate from authoritative world state; never accept them as multiplayer asset proof. Add client prediction/interpolation and the Space Pirate scene integration after the shared protocol is exercised. No production service or paid infrastructure is provisioned by this change.

## Integration
Server is private source under services/platform, excluded from public build. Existing 106 catalog entries and game assets are unchanged. Generic room engine config currently supports only a Space Pirate sector. New game types require validated server rules, not arbitrary client-supplied rules. Catalog QA automatically runs tests/qa-regression/*.test.cjs; the new room test includes two independently authenticated local HTTP clients.
