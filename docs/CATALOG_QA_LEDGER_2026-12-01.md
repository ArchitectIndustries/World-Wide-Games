# ThePlayingClub catalog QA ledger — 2026-12-01

Baseline `6964c21ae9f8a85e9ac618e16c00f3da4e4bf0d3` (v499 plus later merges). 92 unique literal game IDs collected from `js/games.js` and `js/arcade-expansion.js`; repeated ID declarations for metadata/updates are not additional games. This is a source inventory, not an executed catalog registration check. No title is independently verified live in this run. Historical evidence is labeled and not treated as fresh. Update each row when new evidence becomes available; preserve older test records and exact SHAs. `Not yet examined` means not individually examined in this ledger, not necessarily never tested historically.

| Game ID | Evidence / status | Verified live this run |
| --- | --- | --- |
| aegis-verge | Historical v499 modeled and partial browser observations; specialist PRs separate | No |
| aetherfoil-circuit | PR #6 merged per prior review; no fresh gameplay run | No |
| aetherstead-colony | Not yet examined in this ledger | No |
| archive-alchemist | Not yet examined in this ledger | No |
| ashen-covenant | Not yet examined in this ledger | No |
| ashfall-caravan | Not yet examined in this ledger | No |
| astral-menagerie | Controller inspected; historical deterministic tests in #14 (merged); additional starter/input fix #18 (draft), 6/6 previously recorded; browser smoke authored, not executed | No |
| atlas-below | Not yet examined in this ledger | No |
| aurora-hockey | Corner-pin #13 merged; historical engine assertions and targeted simulations; no fresh gameplay run | No |
| bastion-bloom | Not yet examined in this ledger | No |
| blackglass-watch | Not yet examined in this ledger | No |
| chronofold-courier | Not yet examined in this ledger | No |
| cinderline-velocity | Not yet examined in this ledger | No |
| cipher-court | Not yet examined in this ledger | No |
| circuit-rush | Not yet examined in this ledger | No |
| cloudforge-pinball | Not yet examined in this ledger | No |
| command-bloom | Not yet examined in this ledger | No |
| crownline-tactics | Not yet examined in this ledger | No |
| cyber-wars | Historical v499 modeled and partial browser observations; authoritative Core separate | No |
| deepwater-signal | Not yet examined in this ledger | No |
| driftglass-links | Not yet examined in this ledger | No |
| echo-bazaar | Not yet examined in this ledger | No |
| echofall-caverns | Not yet examined in this ledger | No |
| emberdeck-pilgrim | Not yet examined in this ledger | No |
| emberfield-survival | Not yet examined in this ledger | No |
| fluxward-conclave | Not yet examined in this ledger | No |
| forgeflow | Not yet examined in this ledger | No |
| frostline-rescue | Not yet examined in this ledger | No |
| glasswild-ascent | Not yet examined in this ledger | No |
| glasswing-polo | Not yet examined in this ledger | No |
| glyphsmith | Not yet examined in this ledger | No |
| gravity-foundry | Not yet examined in this ledger | No |
| harbor-pulse | Not yet examined in this ledger | No |
| hearthline-kitchen | Not yet examined in this ledger | No |
| hexbound-tactics | Not yet examined in this ledger | No |
| hushwave-operator | Not yet examined in this ledger | No |
| iron-meridian | Not yet examined in this ledger | No |
| ironlight-breach | Not yet examined in this ledger | No |
| kiteglass-drift | Not yet examined in this ledger | No |
| lantern-line | Not yet examined in this ledger | No |
| lattice-armada | Controller inspected; historical menu repair retained; repeat-key fix #19 (draft), 5/5 previously recorded; browser smoke authored, not executed | No |
| lightline-circuit | Not yet examined in this ledger | No |
| lumen-relay | Not yet examined in this ledger | No |
| mirrormesh-relay | Not yet examined in this ledger | No |
| moonwake-angler | Not yet examined in this ledger | No |
| mosaic-memory | Not yet examined in this ledger | No |
| mosslight-vale | Not yet examined in this ledger | No |
| mothlight-museum | Not yet examined in this ledger | No |
| neon-serpent | Not yet examined in this ledger | No |
| neon-stack | Not yet examined in this ledger | No |
| orbit-breaker | Controller inspected; terminal ordering #11 merged; 7 prior deterministic cases; browser smoke authored, not executed | No |
| orchard-slice | Not yet examined in this ledger | No |
| parallax-accord | Not yet examined in this ledger | No |
| polyforge-studio | Not yet examined in this ledger | No |
| prism-duel | Not yet examined in this ledger | No |
| prismweave-atelier | Not yet examined in this ledger | No |
| pulse-archive | Not yet examined in this ledger | No |
| pulse-maze | Not yet examined in this ledger | No |
| pulsevine-parkour | Not yet examined in this ledger | No |
| quiet-protocol | Not yet examined in this ledger | No |
| railspire-dispatch | Not yet examined in this ledger | No |
| rift-relay | Not yet examined in this ledger | No |
| riftwake-regatta | Not yet examined in this ledger | No |
| rootsong-architect | Not yet examined in this ledger | No |
| rune-depths | Not yet examined in this ledger | No |
| runelight-locksmith | Not yet examined in this ledger | No |
| signal-choir | Not yet examined in this ledger | No |
| skyhook-sprint | Not yet examined in this ledger | No |
| skyline-hoops | Not yet examined in this ledger | No |
| skyvault-cartographer | Not yet examined in this ledger | No |
| solar-loom | Not yet examined in this ledger | No |
| solstice-wilds | Historical v499 modeled and partial browser observations; no fresh gameplay run | No |
| spanwright | Not yet examined in this ledger | No |
| spectra-safari | Not yet examined in this ledger | No |
| starfall-observatory | Not yet examined in this ledger | No |
| starweaver-drift | Not yet examined in this ledger | No |
| stoneveil-ascent | Not yet examined in this ledger | No |
| stormwake-rescue | Not yet examined in this ledger | No |
| strata-cipher | Not yet examined in this ledger | No |
| tabletop-commons | Not yet examined in this ledger | No |
| terrace-keeper | Not yet examined in this ledger | No |
| tessera-commons | Not yet examined in this ledger | No |
| tetherline-salvage | Not yet examined in this ledger | No |
| tidal-foundry | Not yet examined in this ledger | No |
| tideglass-surveyor | Not yet examined in this ledger | No |
| twinforge-expedition | Not yet examined in this ledger | No |
| vanta-frontline | Not yet examined in this ledger | No |
| vector-league | Not yet examined in this ledger | No |
| vector-shatter | Not yet examined in this ledger | No |
| verdant-circuit | Not yet examined in this ledger | No |
| verdant-echoes | Not yet examined in this ledger | No |
| windward-cargo | Not yet examined in this ledger | No |

## Candidate and acceptance

PR #20 adds the source-only workflow and six browser interaction cases for the three named regression titles. Browser script Git blob `5b5216c39f8cb4793de81443c9d2567be3b2c948`, SHA-256 `fcb09712f2c13267892ebdd47a58aba54ee3c1e18bb8e8224d636c29b3facd5b`. Local Python compile and CLI help passed. Scratch-server browser navigation failed before game content loaded with `ERR_BLOCKED_BY_ADMINISTRATOR`. Main GitHub Vercel status success; source checkout and public receipt inaccessible by DNS. No new gameplay patch, release, asset or measured graphics improvement in this candidate. CI was initially queued (run 46771490925 for initial PR head); recheck final head, CI results and preview before release. Keep #18/#19 separate until qualified; #1 agent pilot remains separate. Exact v500/v501 artifacts not found in targeted Library title search; no reconstruction claimed. Next: review actual CI results, address any smoke harness failures, then apply the reviewed gate to each gameplay candidate without bypassing preview, full release, or independent live qualification.
