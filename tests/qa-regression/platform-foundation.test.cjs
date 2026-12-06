const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../..');
const service=import(pathToFileURL(path.join(root,'services/platform/save-service.mjs')).href);
function fixture(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'tpc-stream-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const write=(p,s)=>{const full=path.join(dir,p);fs.mkdirSync(path.dirname(full),{recursive:true});fs.writeFileSync(full,s)};
  write('tools/build-public.mjs',fs.readFileSync(path.join(root,'tools/build-public.mjs')));
  write('tools/fetch-public-assets.mjs','export async function prepareAssets(){}');
  write('sw.js',fs.readFileSync(path.join(root,'sw.js')));
  write('package.json','{"version":"499.0.0"}');
  for(const p of ['LICENSE','THIRD_PARTY_NOTICES.md','manifest.webmanifest'])write(p,'{}');
  write('index.html','<script src="js/games.js?v499"></script>');
  write('game.html','<script src="js/games.js?v499"></script>');
  write('js/games.js','window.WWG_GAMES=[{id:"old",title:"Old",description:"Old",controls:["A"],path:"games/old/index.html",cover:"covers/old.svg"},{id:"world",title:"World",description:"World",controls:["W"],path:"games/world/index.html",cover:"covers/world.svg",delivery:"streamed"}];');
  for(const p of ['js/event-rules.js','js/arcade-expansion.js'])write(p,'');
  for(const p of ['covers/old.svg','covers/world.svg','assets/app-icon.svg'])write(p,'<svg/>');
  write('games/old/index.html','<script src="game.js?v1"></script>');
  write('games/old/game.js','// legacy runtime');
  write('games/world/index.html','<script src="game.js?v1"></script><a href="stream/model.gltf?rev=1">Model</a>');
  write('games/world/game.js','// streamed runtime');
  for(const p of ['games/world/stream/model.gltf','games/world/stream/model.bin','games/world/stream/world.json','assets/stream/texture.ktx2','games/old/model.glb'])write(p,'fixture asset');
  const run=()=>spawnSync(process.execPath,[path.join(dir,'tools/build-public.mjs')],{cwd:dir,encoding:'utf8',timeout:20000,env:{...process.env,VERCEL_GIT_COMMIT_SHA:'1'.repeat(40)}});
  const read=p=>fs.readFileSync(path.join(dir,'dist',p),'utf8');
  return {dir,write,run,read};
}
test('streamed game and modern assets ship in receipt, not installation cache; legacy stays offline',t=>{
  const f=fixture(t),r=f.run();assert.equal(r.status,0,r.stderr);
  const receipt=JSON.parse(f.read('release.json'));
  const cache=JSON.parse(f.read('sw.js').match(/const ASSETS\s*=\s*(\[[\s\S]*?\]);/)[1]);
  assert.equal(receipt.catalogCount,2);
  for(const p of ['games/world/index.html','games/world/game.js','games/world/stream/model.gltf','games/world/stream/model.bin','games/world/stream/world.json','assets/stream/texture.ktx2','games/old/model.glb']){
    assert.ok(receipt.sha256[p],p);assert.ok(!cache.some(x=>x.startsWith('./'+p)),p);assert.ok(fs.existsSync(path.join(f.dir,'dist',p)));
  }
  for(const p of ['./','./games/old/index.html','./games/old/game.js?v1','./covers/world.svg','./js/games.js?v499'])assert.ok(cache.includes(p),p);
  assert.deepEqual(receipt.delivery.streamedGames,['world']);
  assert.equal(receipt.delivery.streamedFileCount,7);
  assert.equal(receipt.delivery.precacheURLs,cache.length);
  assert.ok(receipt.delivery.precacheBytes<receipt.delivery.maxPrecacheBytes);
  assert.doesNotMatch(f.read('sw.js'),/cache\.put|c\.put/);
});
test('unreviewed public data, Blender source files and missing model assets fail the build',t=>{
  const f=fixture(t);
  for(const p of ['assets/private.json','assets/data.bin','games/world/scene.blend']){
    f.write(p,'not public');
    const r=f.run();assert.notEqual(r.status,0);assert.match(r.stderr,/Unreviewed public file/);
    fs.rmSync(path.join(f.dir,p));
  }
  fs.rmSync(path.join(f.dir,'games/world/stream/model.gltf'));
  const r=f.run();assert.notEqual(r.status,0);assert.match(r.stderr,/Missing HTML asset/);
});
test('precache budget rejects oversized legacy files but allows explicit streamed payload',t=>{
  const f=fixture(t);f.write('games/old/huge.png','');fs.truncateSync(path.join(f.dir,'games/old/huge.png'),4*1024*1024+1);
  const r=f.run();assert.notEqual(r.status,0);assert.match(r.stderr,/Precache file exceeds 4 MiB/);
  fs.mkdirSync(path.join(f.dir,'games/old/stream'));
  fs.renameSync(path.join(f.dir,'games/old/huge.png'),path.join(f.dir,'games/old/stream/huge.png'));
  const ok=f.run();assert.equal(ok.status,0,ok.stderr);
  assert.ok(JSON.parse(f.read('release.json')).sha256['games/old/stream/huge.png']);
});
test('server-scoped saves are revision checked, isolated and idempotent',async()=>{
  const {createSaveService,MemorySaveStore}=await service;
  const api=createSaveService({store:new MemorySaveStore(),allowedGameIds:['space-pirate','cyber-wars']});
  const alice={playerId:'alice'},bob={playerId:'bob'};
  const q={gameId:'space-pirate',slot:'story'};
  const c={...q,requestId:'unique-request-0001',expectedRevision:0,payload:{chapter:1}};
  assert.deepEqual(await api.read(alice,q),{revision:0,payload:null});
  assert.deepEqual(await api.write(alice,c),{revision:1,replayed:false});
  assert.deepEqual(await api.write(alice,c),{revision:1,replayed:true});
  await assert.rejects(api.write(alice,{...c,payload:{chapter:9}}),{code:'IDEMPOTENCY_CONFLICT'});
  await assert.rejects(api.write(alice,{...c,requestId:'unique-request-0002'}),{code:'REVISION_CONFLICT'});
  const next={...c,requestId:'unique-request-0003',expectedRevision:1,payload:{chapter:2}};
  const race=await Promise.allSettled([api.write(alice,next),api.write(alice,{...next,requestId:'unique-request-0004'})]);
  assert.equal(race.filter(x=>x.status==='fulfilled').length,1);
  assert.equal(race.filter(x=>x.status==='rejected')[0].reason.code,'REVISION_CONFLICT');
  assert.deepEqual(await api.read(alice,q),{revision:2,payload:{chapter:2}});
  assert.deepEqual(await api.read(bob,q),{revision:0,payload:null});
  assert.deepEqual(await api.read(alice,{...q,gameId:'cyber-wars'}),{revision:0,payload:null});
  assert.deepEqual(await api.write(alice,c),{revision:1,replayed:true});
});
test('save service rejects spoofed identity, invalid scope, oversized or malformed payloads',async()=>{
  const {createSaveService,MemorySaveStore}=await service;
  const api=createSaveService({store:new MemorySaveStore(),allowedGameIds:['space-pirate']});
  const p={playerId:'alice'},c={gameId:'space-pirate',slot:'story',requestId:'unique-request-0001',expectedRevision:0,payload:{}};
  await assert.rejects(api.write(null,c),{code:'UNAUTHENTICATED'});
  await assert.rejects(api.write(p,{...c,playerId:'bob'}),{code:'INVALID_COMMAND'});
  await assert.rejects(api.write(p,{...c,gameId:'unknown'}),{code:'INVALID_SCOPE'});
  await assert.rejects(api.write(p,{...c,expectedRevision:-1}),{code:'INVALID_COMMAND'});
  await assert.rejects(api.write(p,{...c,payload:{x:NaN}}),{code:'INVALID_PAYLOAD'});
  await assert.rejects(api.write(p,{...c,payload:JSON.parse('{"__proto__":{"x":1}}')}),{code:'INVALID_PAYLOAD'});
  await assert.rejects(api.write(p,{...c,payload:{x:'x'.repeat(70000)}}),{code:'PAYLOAD_TOO_LARGE'});
  assert.equal((await api.read(p,c)).revision,0);
});
