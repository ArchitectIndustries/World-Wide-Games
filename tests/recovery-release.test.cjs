const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..'),dist=path.join(root,'dist');
const read=p=>fs.readFileSync(path.join(dist,p),'utf8');
const release=JSON.parse(read('release.json'));
const ctx=vm.createContext({window:{},document:{getElementById:()=>null},console});
for(const p of ['js/games.js','js/event-rules.js','js/arcade-expansion.js'])vm.runInContext(read(p),ctx,{filename:p,timeout:3000});
const games=ctx.window.WWG_GAMES;
test('all 108 registrations and recovered tracks have executable files and covers',()=>{
  assert.equal(games.length,108);assert.equal(new Set(games.map(g=>g.id)).size,108);
  assert.equal(release.catalogCount,108);
  for(const game of games){assert.ok(fs.statSync(path.join(dist,game.path)).size>1000,game.id);assert.ok(fs.statSync(path.join(dist,game.cover)).size>0,game.id)}
  assert.equal(games.find(g=>g.id==='aegis-verge').version,'3.1');
  assert.equal(games.find(g=>g.id==='cyber-wars').version,'0.66');
  assert.equal(games.find(g=>g.id==='solstice-wilds').version,'1.1');
  for(const id of ['solstice-wilds','aegis-verge','cyber-wars'])assert.equal(games.find(g=>g.id===id).presentation,'world');
  assert.equal(games.find(g=>g.id==='mosaic-memory').version,'1.1');
  for(const id of ['stormwake-rescue','iron-meridian'])assert.equal(games.find(g=>g.id===id).version,'1.0');
});
test('published files match the release receipt and exclude engineering history',()=>{
  for(const [p,hash] of Object.entries(release.sha256))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(dist,p))).digest('hex'),hash,p);
  for(const p of ['tests','tools','services','.github','.git','README.md','PROJECT_STATE.md','TEST_REPORT.md','RELEASE_RECORD.json'])assert.equal(fs.existsSync(path.join(dist,p)),false,p);
});
test('cache inventory has unique existing paths and exact shell query variants',()=>{
  const sw=read('sw.js'),assets=JSON.parse(sw.match(/const ASSETS\s*=\s*(\[[\s\S]*?\]);/)[1]);
  assert.equal(assets.length,new Set(assets).size);assert.match(release.cache,/^wwg-v499-[0-9a-f]{12}$/);assert.ok(sw.includes("const CACHE='"+release.cache+"';"));
  for(const item of assets){const u=new URL(item,'https://worldwidegames.invalid/');let p=decodeURIComponent(u.pathname.slice(1));if(!p||p.endsWith('/'))p+='index.html';assert.ok(fs.existsSync(path.join(dist,p)),item)}
  for(const html of ['index.html','game.html'])for(const m of read(html).matchAll(/<script[^>]+src="([^"]+)"/g))assert.ok(assets.includes('./'+m[1]),html+' '+m[1]);
  assert.match(sw,/if\(!publicURLs\.has\(url\.href\)\)return/);
  assert.doesNotMatch(sw,/cache\.put|c\.put/);
});
test('arcade registry loads before platform boot and only earned outcomes clear games',()=>{
  for(const [html,boot] of [['index.html','js/app.js'],['game.html','js/game-page.js']]){
    const source=read(html);assert.ok(source.indexOf('js/arcade-expansion.js')<source.indexOf(boot));assert.ok(source.includes('js/arcade-expansion.js'));
  }
  for(const [id,event] of [['aurora-hockey','match-won'],['skyline-hoops','course-complete'],['lightline-circuit','circuit-complete'],['orchard-slice','harvest-survived'],['mosaic-memory','expedition-complete'],['tabletop-commons','match-won']])assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion(id,event),true);
  for(const [id,event] of [['aurora-hockey','match-complete'],['orchard-slice','harvest-complete']])assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion(id,event),false);
});
test('all published JavaScript and inline classic scripts parse',()=>{
  let checked=0;
  const parse=(source,filename,module=false)=>{
    if(module||/^\s*(?:export\s|import\s)/m.test(source))execFileSync(process.execPath,['--input-type=module','--check'],{input:source,stdio:['pipe','pipe','pipe']});
    else new vm.Script(source,{filename});
  };
  for(const p of Object.keys(release.sha256)){
    if(p.endsWith('.js')){parse(read(p),p,p.startsWith('assets/vendor/three-r187/')||p==='assets/wwg-three-scene.js'||p.startsWith('games/solstice-wilds/'));checked++}
    if(p.endsWith('.html'))for(const m of read(p).matchAll(/<script(?![^>]*\bsrc=)([^>]*)>([\s\S]*?)<\/script>/gi)){
      if(/type=["']application\/ld\+json["']/.test(m[1]))continue;
      if(/type=["']importmap["']/.test(m[1])){JSON.parse(m[2]);checked++;continue;}
      parse(m[2],p+' inline',/type=["']module["']/.test(m[1]));checked++;
    }
  }
  assert.ok(checked>170);
});

test('combined release retains every legacy ID and both expansion scoring contracts',()=>{
  const legacy=["aegis-verge","aetherfoil-circuit","aetherstead-colony","archive-alchemist","ashen-covenant","ashfall-caravan","astral-menagerie","atlas-below","aurora-hockey","bastion-bloom","blackglass-watch","chronofold-courier","cinderline-velocity","cipher-court","circuit-rush","cloudforge-pinball","command-bloom","crownline-tactics","cyber-wars","deepwater-signal","driftglass-links","echo-bazaar","echofall-caverns","emberdeck-pilgrim","emberfield-survival","fluxward-conclave","forgeflow","frostline-rescue","glasswild-ascent","glasswing-polo","glyphsmith","gravity-foundry","harbor-pulse","hearthline-kitchen","hexbound-tactics","hushwave-operator","iron-meridian","ironlight-breach","kiteglass-drift","lantern-line","lattice-armada","lightline-circuit","lumen-relay","mirrormesh-relay","moonwake-angler","mosaic-memory","mosslight-vale","mothlight-museum","neon-serpent","neon-stack","orbit-breaker","orchard-slice","parallax-accord","polyforge-studio","prism-duel","prismweave-atelier","pulse-archive","pulse-maze","pulsevine-parkour","quiet-protocol","railspire-dispatch","rift-relay","riftwake-regatta","rootsong-architect","rune-depths","runelight-locksmith","signal-choir","skyhook-sprint","skyline-hoops","skyvault-cartographer","solar-loom","solstice-wilds","spanwright","spectra-safari","starfall-observatory","starweaver-drift","stoneveil-ascent","stormwake-rescue","strata-cipher","tabletop-commons","terrace-keeper","tessera-commons","tetherline-salvage","tidal-foundry","tideglass-surveyor","twinforge-expedition","vanta-frontline","vector-league","vector-shatter","verdant-circuit","verdant-echoes","windward-cargo"];
  const classics=["mosaic-drop","lantern-labyrinth","ion-outpost","sproutbound","merge-foundry","number-sanctuary","crossway-rush","blast-borough","steel-rebellion","nexus-fighters","velocity-wilds","royal-tactics"];
  const byId=new Map(games.map(g=>[g.id,g]));
  assert.deepEqual([...byId.keys()].sort(),[...legacy,...classics,'ironfall-frontier','space-pirate','kestrel-passage','prism-exchange'].sort());
  assert.deepEqual(Array.from(release.games,g=>g.id).sort(),[...byId.keys()].sort());
  assert.equal(byId.get('quiet-protocol').version,"3.0");
  assert.equal(byId.get('quiet-protocol').description,"A 100-mission stealth campaign in ten chapters, with deterministic connected floor plans, clear numbered signals, continuous wall collision and occluded vision, escalating patrols and cameras, held hacking, cloak and jammers, earned mission selection and migrated local progress.");
  for(const id of classics){assert.ok(byId.get(id).genres.includes('Classic Arcade'),id);assert.equal(byId.get(id).path,id==='nexus-fighters'?'games/nexus-fighters/arena.html':'games/'+id+'/index.html');assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion(id,'run-ended'),false);}
  for(const id of ['kestrel-passage','prism-exchange']){assert.ok(byId.get(id).genres.includes('Classic Arcade'));assert.equal(byId.get(id).path,'games/'+id+'/index.html');assert.ok(byId.get(id).gamepad);}
  assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion('kestrel-passage','flight-ended'),false);
  assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion('prism-exchange','board-ended'),false);
  assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion('prism-exchange','prism-restored'),true);
  const ironfall=byId.get('ironfall-frontier');assert.equal(ironfall.path,'games/ironfall-frontier/index.html');assert.equal(ironfall.scoreMeta.direction,'low');assert.equal(ironfall.version,'0.8');
  for(const [id,event] of [["lantern-labyrinth","campaign-complete"],["ion-outpost","campaign-complete"],["sproutbound","campaign-complete"],["merge-foundry","campaign-complete"],["number-sanctuary","campaign-complete"],["crossway-rush","campaign-complete"],["blast-borough","campaign-complete"],["steel-rebellion","campaign-complete"],["nexus-fighters","campaign-complete"],["velocity-wilds","campaign-complete"],["royal-tactics","match-won"],["ironfall-frontier","ashwood-extracted"]]){assert.equal(ctx.window.WWG_EVENT_RULES.isMilestone(id,event),true);assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion(id,event),true);}
  assert.equal(ctx.window.WWG_EVENT_RULES.isMilestone('ironfall-frontier','foundry-extracted'),true);assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion('ironfall-frontier','foundry-extracted'),false);
  assert.equal(ctx.window.WWG_EVENT_RULES.isCompletion('mosaic-drop','campaign-complete'),false);
});

test('streamed Space Pirate remains in the release receipt but not the worker install',()=>{
  assert.equal(games.find(g=>g.id==='space-pirate').delivery,'streamed');
  assert.deepEqual(release.delivery.streamedGames,['space-pirate']);
  const assets=JSON.parse(read('sw.js').match(/const ASSETS\s*=\s*(\[[\s\S]*?\]);/)[1]);
  assert.ok(!assets.some(p=>p.startsWith('./games/space-pirate/')));
  assert.ok(assets.includes('./games/neon-serpent/index.html'));
  assert.ok(release.sha256['games/space-pirate/index.html']);
  assert.ok(release.delivery.precacheBytes<=release.delivery.maxPrecacheBytes);
  assert.equal(games.find(g=>g.id==='cipher-court').version,'1.4');
  assert.equal(games.find(g=>g.id==='nexus-fighters').version,'5.0');assert.equal(games.find(g=>g.id==='nexus-fighters').path,'games/nexus-fighters/arena.html');assert.ok(games.find(g=>g.id==='nexus-fighters').gamepad);assert.ok(fs.existsSync(path.join(dist,'games/nexus-fighters/index.html')));
});

test('Convergence GLBs are shipped and excluded from the installation cache',()=>{
 const files=Object.keys(release.sha256).filter(p=>p.startsWith('assets/nexus-convergence/')&&p.endsWith('.glb'));
 const drone='assets/nexus-convergence/archive-drone.glb';
 assert.ok(files.includes(drone),'the opt-in Archive drone must be published');
 const coffer='assets/nexus-convergence/archive-coffer.glb';
 assert.ok(files.includes(coffer),'the Archive coffer must be published');
 assert.equal(files.filter(p=>p!==drone&&p!==coffer).length,10,'the existing Convergence model inventory must be preserved');
 const entries=JSON.parse(read('sw.js').match(/const ASSETS\s*=\s*(\[[\s\S]*?\]);/)[1]);
 for(const f of files){assert.ok(!entries.includes('./'+f),f);assert.ok(fs.statSync(path.join(dist,f)).size>0,f)}
 assert.ok(release.sha256['games/nexus-fighters/arena.html']);
});
