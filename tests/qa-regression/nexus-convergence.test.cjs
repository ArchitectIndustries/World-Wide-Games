'use strict';
// Nexus Fighters: Convergence arena simulation checks (deterministic, no browser).
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const root = path.resolve(__dirname, '../..');
const load = (p) => import(pathToFileURL(path.join(root, p)).href);
const mods = Promise.all([load('assets/nexus-convergence/sim.js'), load('assets/nexus-convergence/ai.js'), load('assets/nexus-convergence/sanctum-layout.js')]);

const idle = {mx: 0, mz: 0};
function run(sim, s, n, a = () => idle, b = () => idle) { for (let i = 0; i < n; i++) sim.step(s, [a(s, i), b(s, i)]); return s; }
function fight(sim, opts = {}) { const s = sim.createMatch({seed: 3, ...opts}); run(sim, s, 91); assert.equal(s.phase, 'fight'); return s; }
function tap(btn, extra = {}) { let on = false; return () => { on = !on; return {...idle, ...extra, [btn]: on}; }; }

test('free 360-degree movement on X and Z with facing following input', async () => {
  const [sim] = await mods;
  const s = fight(sim);
  const f = s.fighters[0], x0 = f.x, z0 = f.z;
  run(sim, s, 40, () => ({mx: 0.7, mz: 0.7}));
  assert.ok(f.x > x0 + 2, 'moved right');
  assert.ok(f.z < z0 - 2, 'moved up-screen (toward -Z)');
  assert.ok(Math.abs(f.facing - Math.atan2(0.7, -0.7)) < 0.05, 'faces travel direction');
  assert.equal(f.state, 'run');
  run(sim, s, 30);
  assert.equal(f.state, 'idle');
});

test('jumping, landing on a raised dais and platform sides blocking', async () => {
  const [sim, , {SANCTUM}] = await mods;
  const s = fight(sim);
  const f = s.fighters[0];
  const dais = SANCTUM.platforms.find((p) => p.id === 'west-dais');
  Object.assign(f, {x: dais.x + dais.w / 2 + 1.2, z: dais.z, facing: -Math.PI / 2});
  run(sim, s, 40, () => ({mx: -1, mz: 0}));
  assert.ok(f.x >= dais.x + dais.w / 2 + 0.44, 'wall blocks walking into the dais side');
  assert.equal(f.y, 0);
  let k = 0;
  run(sim, s, 50, () => ({mx: -1, mz: 0, jump: k++ === 0}));
  assert.equal(f.y, dais.h, 'standing on dais top');
  assert.ok(f.grounded);
  run(sim, s, 60, () => ({mx: -1, mz: 0}));
  assert.ok(f.x < dais.x, 'walks across the top');
});

test('Ley Spring launch pads launch fighters toward the high altar', async () => {
  const [sim, , {SANCTUM}] = await mods;
  const s = fight(sim);
  const f = s.fighters[0], pad = SANCTUM.launchPads[0];
  Object.assign(f, {x: pad.x + 1.8, z: pad.z});
  let peak = 0;
  run(sim, s, 50, (st) => { peak = Math.max(peak, st.fighters[0].y); return {mx: -1, mz: 0}; });
  assert.ok(peak > 3, 'pad launch apex clears the 2.8 m altar: ' + peak.toFixed(2));
});

test('Nexus Fragments fill Resonance, Ascendant form activates, drains and reverts', async () => {
  const [sim] = await mods;
  const s = fight(sim);
  const f = s.fighters[0];
  for (let i = 0; i < 3; i++) {
    s.fragments.push({id: 900 + i, x: f.x, y: f.y + 0.9, z: f.z, vy: 0, value: 34, age: 30});
    run(sim, s, 1);
  }
  assert.equal(f.res, 100);
  run(sim, s, 2, tap('ascend'));
  assert.equal(f.state, 'transform');
  run(sim, s, 40);
  assert.ok(f.asc > 0, 'ascended');
  assert.ok(s.events.length >= 0);
  run(sim, s, 12 * 60 + 5);
  assert.equal(f.asc, 0, 'reverts when energy is spent');
  assert.equal(f.res, 0);
});

test('a hit during transformation interrupts it and costs Resonance', async () => {
  const [sim] = await mods;
  const s = fight(sim);
  const [a, b] = s.fighters;
  Object.assign(a, {x: 0, z: 0, res: 100});
  Object.assign(b, {x: 1.2, z: 0, facing: -Math.PI / 2});
  run(sim, s, 2, tap('ascend'), tap('light'));
  run(sim, s, 30);
  assert.notEqual(a.state, 'transform');
  assert.equal(a.asc, 0);
  assert.ok(a.res < 100);
});

test('pick up a crate, throw it at the opponent, it breaks and later respawns', async () => {
  const [sim] = await mods;
  const s = fight(sim);
  const [a, b] = s.fighters;
  const crate = s.objects.find((o) => o.kind === 'crate');
  Object.assign(a, {x: crate.x - 1, z: crate.z, y: crate.y, facing: Math.PI / 2});
  Object.assign(b, {x: crate.x + 5, z: crate.z, y: crate.y});
  run(sim, s, 2, tap('interact'));
  run(sim, s, 16);
  assert.equal(crate.state, 'held');
  assert.equal(a.held, crate.id);
  const hp = b.hp;
  run(sim, s, 2, tap('light'));
  run(sim, s, 40);
  assert.equal(crate.state, 'broken');
  assert.ok(b.hp < hp, 'thrown crate damaged the opponent');
  assert.equal(b.state === 'knockdown' || b.state === 'getup', true);
  run(sim, s, 8 * 60 + 2);
  assert.equal(crate.state, 'rest');
});

test('dash invulnerability evades an attack; strong hits dislodge carried energy', async () => {
  const [sim] = await mods;
  const s = fight(sim);
  const [a, b] = s.fighters;
  Object.assign(a, {x: 0, z: 0, facing: Math.PI / 2});
  Object.assign(b, {x: 1.5, z: 0, facing: -Math.PI / 2, res: 60});
  run(sim, s, 2, tap('heavy'));
  run(sim, s, 6);
  run(sim, s, 9, () => idle, () => ({mx: 1, mz: 0, dash: true}));
  run(sim, s, 30);
  assert.equal(b.hp, sim.FIGHTERS[b.char].hp, 'dashing away with i-frames avoided the Rune Burst');
  Object.assign(b, {x: 1.5, z: 0, state: 'idle', invuln: 0, res: 60});
  Object.assign(a, {x: 0, z: 0, state: 'idle', facing: Math.PI / 2});
  const dropped = () => s.fragments.filter((q) => q.value === 20).length, before = dropped();
  run(sim, s, 2, tap('heavy'));
  run(sim, s, 30);
  assert.ok(b.hp < sim.FIGHTERS[b.char].hp);
  assert.ok(Math.abs(b.res - 43.9) < 1e-9, 'gained 3.9 from the hit, lost 20 to the dislodged fragment');
  assert.equal(dropped(), before + 1, 'one 20-point fragment knocked loose');
});

test('deterministic replay, snapshot/restore and AI matches complete for every pairing', async () => {
  const [sim, ai] = await mods;
  const ids = Object.keys(sim.FIGHTERS);
  const pairs = [['arcanon', 'raijin-kade'], ['raijin-kade', 'arcanon'], ['arcanon', 'arcanon'], ['raijin-kade', 'raijin-kade']];
  // every other fighter meets the next one in the roster, and itself, at one CPU level each
  ids.slice(2).forEach((id, i) => pairs.push([id, ids[(i + 3) % ids.length]], [id, id]));
  for (const [k, [p1, p2]] of pairs.entries()) for (const level of k < 4 ? ['rookie', 'standard', 'master'] : ['standard']) {
    const s = sim.createMatch({p1, p2, seed: 11});
    const br = [ai.createBrain(0, level, 4), ai.createBrain(1, level, 9)];
    const log = [];
    let frames = 0, snap = null, snapAt = 0, snapBrains = null;
    while (s.phase !== 'matchEnd' && frames < 60 * 400) {
      const ins = [sim.encodeInput(ai.think(br[0], s)), sim.encodeInput(ai.think(br[1], s))];
      log.push(ins);
      sim.step(s, ins);
      frames++;
      if (frames === 900) { snap = sim.snapshot(s); snapAt = frames; snapBrains = JSON.stringify(br); }
      for (const f of s.fighters) for (const k of ['x', 'y', 'z', 'hp', 'res']) assert.ok(Number.isFinite(f[k]), `${k} finite`);
    }
    assert.equal(s.phase, 'matchEnd', `${p1} vs ${p2} (${level}) finished`);
    assert.ok(s.winner === 0 || s.winner === 1);
    const replay = sim.createMatch({p1, p2, seed: 11});
    for (const ins of log) sim.step(replay, ins);
    assert.equal(sim.hashState(replay), sim.hashState(s), 'input replay reproduces the match');
    const resumed = sim.restore(snap);
    for (const ins of log.slice(snapAt)) sim.step(resumed, ins);
    assert.equal(sim.hashState(resumed), sim.hashState(s), 'snapshot/restore resumes identically');
  }
});

test('every fragment spot sits on reachable ground', async () => {
  const [sim, , {SANCTUM}] = await mods;
  for (const [x, y, z] of SANCTUM.fragmentSpots) assert.equal(sim.groundAt(SANCTUM, x, z, y), y, `spot ${x},${z}`);
  for (const p of SANCTUM.launchPads) assert.ok((p.vy * p.vy) / (2 * 28) > Math.max(...SANCTUM.platforms.map((q) => q.h)));
});

// Runtime art contract: the Blender-exported fighter GLBs the arena loads.
function readGlb(file) {
  const buf = require('node:fs').readFileSync(path.join(root, 'assets/nexus-convergence', file));
  assert.equal(buf.toString('ascii', 0, 4), 'glTF');
  const len = buf.readUInt32LE(12);
  return {bytes: buf.length, json: JSON.parse(buf.toString('utf8', 20, 20 + len))};
}
const ACTIONS = ['Idle', 'Run', 'Jump', 'Fall', 'Land', 'Dash', 'Light1', 'Light2', 'Light3', 'Heavy', 'Special', 'AirAttack', 'Guard', 'Hit', 'Knockdown', 'GetUp', 'Pickup', 'Carry', 'Throw', 'Transform', 'AscIdle', 'Victory', 'KO'];

test('fighter GLBs carry every action, textured materials and a hideable Ascendant mesh', () => {
  const arena = require('node:fs').readFileSync(path.join(root, 'assets/nexus-convergence/arena.js'), 'utf8');
  const NAMES = {'arcanon': 'Arcanon', 'raijin-kade': 'RaijinKade', 'colt-vesper': 'ColtVesper', 'aegis-9': 'Aegis9', 'hex-volt': 'HexVolt', 'embermaw': 'Embermaw', 'nexis': 'Nexis', 'xylar-voss': 'XylarVoss'};
  for (const [id, name] of Object.entries(NAMES)) {
    const file = `${id}.glb`;
    assert.ok(require('node:fs').existsSync(path.join(root, 'assets/nexus-convergence/renders', `${id}-portrait.webp`)), `${id} portrait`);
    const {bytes, json} = readGlb(file);
    assert.ok(bytes < 4 * 1024 * 1024, `${file} fits the 4 MB precache file limit (${bytes})`);
    assert.deepEqual(ACTIONS.filter((a) => !json.animations.some((x) => x.name === a)), [], `${file} actions`);
    // Two art sources are accepted: the procedural Blender build (many textured materials) and the
    // TRELLIS.2 image-to-3D model, retopologised in Blender with colour, ORM and normal maps baked
    // from the HD mesh into one skin material.
    const baked = json.materials.some((m) => m.pbrMetallicRoughness?.baseColorTexture && m.pbrMetallicRoughness?.metallicRoughnessTexture && m.normalTexture);
    assert.ok(json.images.length >= (baked ? 3 : 8), `${file} has Blender-generated texture images`);
    assert.ok(baked || json.materials.filter((m) => m.pbrMetallicRoughness?.baseColorTexture).length >= 6, `${file} textured materials`);
    assert.ok(json.materials.some((m) => m.normalTexture), `${file} normal maps`);
    const asc = json.meshes.find((m) => m.name === `${name}_Ascendant`);
    assert.ok(asc, `${file} Ascendant mesh`);
    // several materials -> several primitives -> several three.js meshes; all must hide together
    if (asc.primitives.length > 1) assert.match(arena, /ascParts\.push/);
  }
});

const padQA=function padQA(G,assert){let n=0;const ok=(b,m)=>{assert(b,m);n++;};const mk=index=>({index,mapping:"standard",connected:true,axes:[0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))}),a=mk(3),b=mk(5),s=G.slots();a.axes[0]=.9;ok(!s.read([a])[0].ready,"held on connect blocked");a.axes[0]=0;ok(s.read([a])[0].ready,"neutral rearm");a.axes[1]=-.8;a.buttons[2].pressed=true;const q=s.read([a])[0];ok(q.mz>.6&&q.pressed[2]&&G.actions(q).light,"analog plus attack");ok(!s.read([a])[0].pressed[2],"no repeated menu action");a.axes[1]=0;a.buttons[2].pressed=false;s.read([a,b]);b.buttons[0].pressed=true;ok(s.read([a,b])[1].pressed[0],"P2 jump");const z=s.read([b]);ok(!z[0].connected&&z[1].connected,"disconnect does not transfer P2");s.clear();ok(!s.read([b])[1].ready,"held across pause blocked");b.buttons[0].pressed=false;ok(s.read([b])[1].ready,"neutral resume");const x=G.combine({mx:1,mz:0,light:true},s.read([b])[1]);ok(x.mx===1&&x.light,"neutral gamepad does not cancel keyboard");b.buttons[14].pressed=true;b.buttons[12].pressed=true;const d=s.read([b])[1];ok(Math.abs(Math.hypot(d.mx,d.mz)-1)<1e-9&&d.mx<0&&d.mz>0,"normalized diagonal dpad");ok(G.connected({getGamepads:()=>[null,a,{...b,mapping:''}]}).length===1,"standard mapping only");ok(G.connected({getGamepads(){throw Error('policy')}}).length===0,"blocked API safe");ok(G.advertised({controls:["Standard controller: A jump"]})&&G.advertised({gamepad:true,controls:[]})&&!G.advertised({controls:["Traffic controller directs ships"]}),"honest discovery");return n;};
test('Convergence standard gamepad slots, analog and dpad, edge input and neutral focus rearm',()=>{const w={};new Function('window',require('node:fs').readFileSync(path.join(root,'assets/wwg-gamepad.js'),'utf8'))(w);assert.equal(padQA(w.TPC_GAMEPAD,(v,m)=>assert.ok(v,m)),13);});

test('Shared native arcade controller adapter emits one directional edge and clears held input',()=>{const w={};new Function('window',require('node:fs').readFileSync(path.join(root,'assets/wwg-gamepad.js'),'utf8'))(w);const pad={index:5,mapping:'standard',connected:true,axes:[0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))},p=w.TPC_GAMEPAD.reader({getGamepads:()=>[null,pad]});assert.ok(p.poll().ready);pad.axes[0]=.8;assert.equal(p.poll().directionPressed,'right');assert.equal(p.poll().directionPressed,'');p.clear();assert.equal(p.poll().ready,false);pad.axes[0]=0;assert.ok(p.poll().ready);});

const combatInput=load('assets/nexus-convergence/combat-input.js');
test('Combat taps survive between fixed ticks and repeated attacks receive a release tick',async()=>{const {combatBuffer}=await combatInput;const b=combatBuffer(['light','heavy','guard']);b.press(0,'light');assert.equal(b.consume(0,{}).light,true);assert.equal(b.consume(1,{}).light,false);b.press(0,'light');assert.equal(b.consume(0,{}).light,false);assert.equal(b.consume(0,{}).light,true);assert.equal(b.consume(0,{}).light,false);b.press(0,'heavy');b.clear();assert.equal(b.consume(0,{}).heavy,false);assert.equal(b.consume(0,{guard:true}).guard,true);assert.equal(b.consume(0,{guard:true}).guard,true);assert.equal(b.consume(0,{}).guard,false);});
test('Explicit compatible layout fallback never guesses a short unmapped device',()=>{const w={};new Function('window',require('node:fs').readFileSync(path.join(root,'assets/wwg-gamepad.js'),'utf8'))(w);const pad={index:2,connected:true,mapping:'',axes:[0,0],buttons:Array(16).fill({pressed:false,value:0})};const nav={getGamepads:()=>[null,pad]};assert.equal(w.TPC_GAMEPAD.available(nav).length,1);assert.equal(w.TPC_GAMEPAD.connected(nav).length,0);assert.equal(w.TPC_GAMEPAD.connected(nav,true).length,1);pad.buttons.length=7;assert.equal(w.TPC_GAMEPAD.connected(nav,true).length,0);});

test('Archive preserves target and warning through snapshot/restore', async () => {
  const [sim] = await mods;
  const arc = await load('assets/nexus-convergence/archive-stage.js');
  const s = fight(sim,{layout:arc.ARCHIVE,training:true});
  const [a,b]=s.fighters;
  Object.assign(a,{x:0,z:0,facing:Math.PI/2}); Object.assign(b,{x:1.5,z:0,facing:-Math.PI/2});
  run(sim,s,120,(_,i)=>({light:i===0}));
  assert.ok(s.sentinel.hitSerial>0,'a real light hit was credited');
  assert.equal(s.sentinel.target,0);
  const snap=sim.snapshot(s), copy=sim.restore(snap);
  assert.equal(copy.layout.id,'the-archive');
  assert.equal(sim.hashState(copy),sim.hashState(s));
  const changed=sim.restore(snap); changed.sentinel.target=1;
  assert.notEqual(sim.hashState(changed),sim.hashState(s));
  assert.ok(s.sentinel.warning>0 && s.sentinel.warning<=arc.config.WARN);
  const trace=[];
  while(s.sentinel.warning>0){sim.step(s,[{mx:-1},idle]);sim.step(copy,[{mx:-1},idle]);trace.push(...s.events);}
  assert.equal(sim.hashState(copy),sim.hashState(s));
  const strike=trace.find(e=>e.type==='archive-strike');
  assert.equal(strike.dodged,true);
  assert.equal(strike.target,0);
  assert.equal(a.hp,sim.FIGHTERS[a.char].hp);
});

test('Archive mirror-match cues distinguish player slots and wake/reset without gameplay mutation', () => {
  const src=require('node:fs').readFileSync(path.join(root,'assets/nexus-convergence/arena.js'),'utf8');
  const code=src.slice(src.indexOf('function resetArchiveCue'),src.indexOf('function setupArena'));
  const object=()=>({visible:false,position:{y:0,set(){}},rotation:{set(x,y,z){Object.assign(this,{x,y,z});}},userData:{}});
  const ring=object(),head=object(),status={textContent:''};
  ring.userData.teeth=Array.from({length:8},(_,i)=>({m:object(),t:i*Math.PI/4}));
  head.userData.book=object();
  const {resetArchiveCue,syncArchiveCue}=new Function('warningRing','sentinelHead','archiveStatus','stage','ARCHIVE_RULES','FIGHTERS',code+';return {resetArchiveCue,syncArchiveCue}')(ring,head,status,{sentinel:{x:0,z:-17}},{RADIUS:1.85,WARN:72},{same:{name:'Same'}});
  const g={reduced:false,s:{phase:'fight',fighters:[{char:'same'},{char:'same'}],sentinel:{warning:72,target:0,x:0,z:0}}};
  const before=JSON.stringify(g.s);syncArchiveCue(g);
  assert.equal(JSON.stringify(g.s),before);assert.match(status.textContent,/P1 · SAME/);
  g.s.sentinel.target=1;syncArchiveCue(g);assert.match(status.textContent,/P2 · SAME/);
  g.s.sentinel.warning=54;syncArchiveCue(g);assert.ok(Math.abs(head.position.y-3.55)<1e-9);
  g.reduced=true;g.s.sentinel.warning=72;syncArchiveCue(g);assert.ok(Math.abs(head.position.y-3.55)<1e-9);
  g.s.sentinel.warning=0;syncArchiveCue(g);assert.equal(head.position.y,3.2);
  assert.equal(status.textContent,'');assert.equal(ring.visible,false);assert.ok(ring.userData.teeth.every(t=>!t.m.visible));
  resetArchiveCue();
});

test('Archive drone export has five original uncompressed mesh parts', () => {
  const glb=require('node:fs').readFileSync(path.join(root,'assets/nexus-convergence/archive-drone.glb'));
  assert.equal(glb.toString('ascii',0,4),'glTF');
  assert.equal(glb.readUInt32LE(4),2);
  assert.equal(glb.readUInt32LE(8),glb.length);
  assert.ok(glb.length<200*1024);
  const document=JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12)));
  assert.equal(document.meshes.length,5);
  assert.equal(document.materials.length,5);
  assert.equal(document.nodes.filter(n=>typeof n.mesh==='number').length,5);
  assert.deepEqual(document.extensionsRequired??[],[]);
  assert.equal(document.meshes.reduce((n,m)=>n+m.primitives.reduce((a,p)=>a+document.accessors[p.attributes.POSITION].count/3,0),0),2400);
});


test('Archive portrait camera retains both conservative fighter envelopes, including transforms', () => {
  const src=require('node:fs').readFileSync(path.join(root,'assets/nexus-convergence/arena.js'),'utf8');
  const start=src.indexOf('function archivePortraitDistance('), end=src.indexOf('function updateCamera(',start);
  assert.ok(start>=0&&end>start,'portrait fit helper is present');
  const fit=new Function(src.slice(start,end)+';return archivePortraitDistance')();
  const n=Math.hypot(.55,.85),tan=Math.tan(42*Math.PI/360);
  function extent(fs,t,aspect,d) {
    let m=0;
    for(const f of fs)for(const x of [f.x-1.1,f.x+1.1])for(const y of [f.y,f.y+3])for(const z of [f.z-.85,f.z+.85]){
      const dy=y-t.y,dz=z-t.z,depth=n*d-(.55*dy+.85*dz)/n,vertical=(.85*dy-.55*dz)/n;
      assert.ok(depth>0);
      m=Math.max(m,Math.abs(x-t.x)/(depth*tan*aspect),Math.abs(vertical)/(depth*tan));
    }
    return m;
  }
  for(const aspect of [390/844,390/650,540/720,.99])for(const spread of [1,4.5,8,13])for(const z of [-6,0,3.5,6])for(const jump of [0,3])for(const focus of [false,true]){
    const fs=[{x:-spread,y:0,z},{x:spread,y:jump,z:-z}],t={x:0,y:jump/2+1.1,z:0};
    const base=Math.min(22,Math.max(8.5,6.5+(Math.hypot(2*spread,2*z)+jump*.8)*.8))*1.35;
    assert.ok(extent(fs,t,aspect,fit(fs,t,aspect,42,base))<=.900001);
    if(focus) { const lag={x:fs[0].x,y:1.3,z:fs[0].z};assert.ok(extent(fs,lag,aspect,fit(fs,lag,aspect,42,base))<=.900001); }
  }
  assert.match(src,/isArchive && aspect > 0 && aspect < 1/);
  assert.match(src,/focus && !g.reduced && !portrait/);
});

test('Archive Catalogue Coffers are symmetric and use the original throw-to-Sentinel loop', async () => {
  const [sim] = await mods, {ARCHIVE}=await load('assets/nexus-convergence/archive-stage.js');
  assert.equal(ARCHIVE.crates.length,2);
  assert.deepEqual(ARCHIVE.crates[0],[-ARCHIVE.crates[1][0],ARCHIVE.crates[1][1],ARCHIVE.crates[1][2]]);
  for (const slot of [0,1]) {
    const s=fight(sim,{seed:7,p1:'arcanon',p2:'raijin-kade',layout:ARCHIVE});
    const f=s.fighters[slot], foe=s.fighters[1-slot], hp=f.hp, foeHP=foe.hp, [x,,z]=ARCHIVE.crates[slot];
    const events=[];
    const tick=(input=idle)=>{sim.step(s,slot?[idle,input]:[input,idle]);events.push(...s.events.map(e=>({...e})));};
    const until=(ready,input,limit,label)=>{for(let i=0;!ready()&&i<limit;i++)tick(typeof input==='function'?input():input);assert.ok(ready(),label);};
    const distance=()=>Math.hypot(f.x-x,f.z-z);
    until(()=>distance()<1.25,()=>({mx:(x-f.x)/distance(),mz:(f.z-z)/distance()}),70,'approached coffer under normal movement');
    tick({interact:true});
    until(()=>f.held>=0&&f.state==='idle',idle,25,'picked up coffer');
    tick({interact:true});
    until(()=>foe.hp<foeHP,idle,100,'coffer throw landed');
    assert.equal(foeHP-foe.hp,14);
    until(()=>s.sentinel.warning>0,idle,90,'sentinel marked a fighter');
    assert.equal(s.sentinel.target,slot);
    until(()=>s.sentinel.warning===0,{mx:slot?1:-1,mz:0},75,'sentinel struck after dodge');
    assert.equal(f.hp,hp);
    const strike=events.find(e=>e.type==='archive-strike');
    assert.equal(strike.dodged,true);
    assert.equal(events.filter(e=>e.type==='pickup'&&e.kind==='crate').length,1);
  }
});

test('Archive coffer portable GLB has three original materials and no required decoder', () => {
  const glb=require('node:fs').readFileSync(path.join(root,'assets/nexus-convergence/archive-coffer.glb'));
  assert.equal(glb.toString('ascii',0,4),'glTF');
  assert.equal(glb.readUInt32LE(8),glb.length);
  const json=JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12)));
  assert.equal(json.meshes.length,3);
  assert.equal(json.materials.length,3);
  assert.deepEqual(json.extensionsRequired??[],[]);
  assert.ok(glb.length<64*1024);
});


test('performance HUD refresh stays at 30-frame intervals after the rolling window fills', () => {
  const fs = require('node:fs');
  const vm = require('node:vm');
  const source = fs.readFileSync(path.join(root, 'assets/nexus-convergence/arena.js'), 'utf8');
  const loopStart = source.indexOf('function loop(now) {');
  const loopEnd = source.indexOf('\nfunction resize()', loopStart);
  assert.ok(loopStart >= 0 && loopEnd > loopStart, 'actual arena loop is present');
  assert.match(source, /frameTimes: \[\], perfFrames: 0/, 'new matches reset the refresh counter');
  let frame = 0, rendered = 0, stepped = 0;
  const refreshed = [];
  const game = {last: 0, acc: 0, paused: false, frameTimes: [], perfFrames: 0, s: {}};
  const noop = () => {};
  const ctx = {game, TICK: 60, inputsFor: () => [], encodeInput: noop, step: () => stepped++,
    handleEvents: noop, syncWorld: noop, syncArchiveCue: noop, syncArchiveDrone: noop,
    updateFx: noop, updateCamera: noop, updateHud: noop, updateHitboxes: noop,
    scene: {}, camera: {}, renderer: {render: () => rendered++, info: {render: {calls: 1, triangles: 1000}}},
    $: (id) => { assert.equal(id, 'perf'); return {set textContent(value) { assert.match(value, /fps/); refreshed.push(frame); }}; }};
  vm.createContext(ctx);
  vm.runInContext(source.slice(loopStart, loopEnd), ctx);
  for (frame = 1; frame <= 600; frame++) {
    game.paused = frame > 300 && frame <= 330;
    ctx.loop(frame * 1000 / 60);
    assert.ok(game.frameTimes.length <= 120);
  }
  assert.deepEqual(refreshed, Array.from({length: 20}, (_, i) => (i + 1) * 30));
  assert.equal(rendered, 600, 'render cadence unchanged');
  assert.ok(stepped >= 569 && stepped <= 570, 'simulation steps unaffected by display throttling');
  assert.equal(game.frameTimes.length, 120);
  assert.equal(game.perfFrames, 0);
});

test('Archive reduced motion keeps natural Resonance visuals still without changing other fragments', () => {
  const fs = require('node:fs');
  const vm = require('node:vm');
  const source = fs.readFileSync(path.join(root, 'assets/nexus-convergence/arena.js'), 'utf8');
  const first = source.indexOf('  // fragments\n');
  const last = source.indexOf('  // projectiles\n', first);
  assert.ok(first >= 0 && last > first);
  // syncWorld runs inside a function scope each frame; mirror that lexical scope here.
  const block = new vm.Script('{\n' + source.slice(first, last) + '\n}');
  for (const isArchive of [false, true]) for (const reduced of [false, true]) for (const value of [20, 34]) {
    const q = {id: 7, x: 3, y: 0.9, z: -4, value};
    const m = {position: {set(...v) { this.v = v; }}, rotation: {}};
    const g = {reduced, frags: new Map([[q.id, m]])};
    const s = {fragments: [q]};
    const ctx = vm.createContext({s, g, isArchive, time: 0, scene: {remove() { throw Error('unexpected remove'); }}});
    const before = JSON.stringify(s);
    for (const time of [0.5, 1.75, 4.1]) {
      ctx.time = time;
      block.runInContext(ctx);
      const still = isArchive && reduced && value === 34;
      assert.deepEqual(m.position.v, [q.x, q.y + (still ? 0 : 0.12 * Math.sin(time * 3 + q.id)), q.z]);
      assert.equal(m.rotation.y, still ? q.id : time * 2 + q.id);
      assert.equal(JSON.stringify(s), before, 'render must not mutate simulation state');
    }
  }
});
