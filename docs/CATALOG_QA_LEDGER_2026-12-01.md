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
| astral-menagerie | Exact #18 local-source browser acceptance passed (2 viewports); preview blocked; existing production baseline browser smoke passed in run 46818620703 | Yes - interaction smoke only, main 6964c21 |
| atlas-below | Not yet examined in this ledger | No |
| aurora-hockey | Corner-pin #13 merged; historical engine assertions and targeted simulations; 1,662 physics assertions passed again in run 46796673292, no fresh browser gameplay | No |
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
| lattice-armada | Exact #19 local-source browser acceptance passed (2 viewports); preview blocked; existing production baseline browser smoke passed in run 46818620703 | Yes - interaction smoke only, main 6964c21 |
| lightline-circuit | Not yet examined in this ledger | No |
| lumen-relay | Not yet examined in this ledger | No |
| mirrormesh-relay | Not yet examined in this ledger | No |
| moonwake-angler | Not yet examined in this ledger | No |
| mosaic-memory | Not yet examined in this ledger | No |
| mosslight-vale | Not yet examined in this ledger | No |
| mothlight-museum | Not yet examined in this ledger | No |
| neon-serpent | Not yet examined in this ledger | No |
| neon-stack | Not yet examined in this ledger | No |
| orbit-breaker | Merged #11; existing production baseline browser smoke passed in both viewports in run 46818620703 | Yes - interaction smoke only, main 6964c21 |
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

## December 2 acceptance update

Canonical main remains `6964c21ae9f8a85e9ac618e16c00f3da4e4bf0d3` (compare API identical). Vercel status success. At PR #20 head `950aaf626cdffffdafffe985e2056e3d56ea6870`, [Actions run 46796673292](https://github.com/ArchitectIndustries/World-Wide-Games/actions/runs/46796673292) completed both jobs successfully: 13 Node test cases passed, 93 HTML pages / 83 inline scripts / 164 local dependencies structurally checked, 1,662 Aurora physics assertions, all six browser scenarios passed using Chrome 158.0.8127.36. Browser job 143172384436 logs explicitly report six passes. This is baseline source smoke with service workers blocked, not proof of full campaigns, preview or production.

New harness extension `4b69b96e429d1aa6edfec82be408229dcf2bd862` adds repair-specific checks (mandatory Astral starter/inert controls/focus/repeat and Lattice repeated restart versus fresh restart), exact served HTML SHA-256, and deployed receipt commit/sourceDirty/catalog/hash checks. Workflow update `934fb8d8c9cac7dab23b69b7bd157f36cc6f9919` adds temporary PR-20-only acceptance lanes for the exact #18 head `4ae5e76b267b0f2b828276ebad62ec3392f6ec8e`, #19 head `b30d5f9fb59fbcda8a907742a4b4103f2a961421`, and pinned main production. Both existing repair branches remain untouched. The new tests have been authored and read back, not yet observed passing. No external runtime code, assets or dependencies added. Public repository standard runners only, no preview protection bypass. Remove the pinned temporary lanes after recording their results, retain the reusable harness options. Public web retrieval of the legacy receipt, custom domain and PR20 preview unsuccessful; v500/v501 branch and targeted Library searches returned no matches. No merge or live verification claimed. Next: inspect the new Actions job logs, resolve attributable failures, verify candidate preview and remaining release-critical gameplay/cache gates; do not conflate prior baseline pass with new acceptance.


## December 2, 2026 — exact repair acceptance and production smoke

Evidence: [Actions run 46818620703](https://github.com/ArchitectIndustries/World-Wide-Games/actions/runs/46818620703), QA head `59820ccfd09cd26dd5cc4d68b9e80ff7892616fa`. This supplements the dated inventory above, not a full-catalog playthrough.

- Production job 143246469806: public legacy host receipt matched main `6964c21ae9f8a85e9ac618e16c00f3da4e4bf0d3`; 92 unique game registrations, Cyber Wars present. Actual served game HTML SHA-256 matched exact checkout for Astral Menagerie, Lattice Armada and Orbit Breaker; all six desktop/narrow interaction scenarios passed. Service workers were blocked by the harness; full campaigns and physical mobile devices remain unverified.
- Astral PR #18 head `4ae5e76b267b0f2b828276ebad62ec3392f6ec8e`: job 143246469781 exact checkout, 7 Node subtests (including structural guard) and 2 actual local-source browser scenarios passed. Preview receipt failed JSON decoding before gameplay.
- Lattice PR #19 head `b30d5f9fb59fbcda8a907742a4b4103f2a961421`: job 143246469810 exact checkout, 6 Node subtests (including structural guard) and 2 actual local-source browser scenarios passed. Preview receipt failed JSON decoding before gameplay.
- Both preview failures remain release blockers; HTTP success alone is not identity. Protection/login redirect is a plausible cause, not established. Vercel project lookup under the existing team returned 404; no project, credentials, protection or domain settings changed.
- QA commit `f575cf8701c155f416bc3b0e47f0e4d270162035` improves receipt diagnostics: do not follow redirects, classify HTTP access failure versus non-JSON/malformed response without logging response bodies or headers containing secrets. Nine local simulated-response checks passed. Actual hosted rerun pending at this writing. Keep preview gates intact and do not merge either repair until qualified.
- Exact v500/v501 title and branch searches returned no match. No historical build reconstructed. New domain remains independently unverified.

Reference: Vercel deployment protection documentation (updated Jan 7, 2026), https://vercel.com/docs/deployment-protection. Its standard protection model may allow public production while requiring authorized preview access; no protection bypass has been configured.
