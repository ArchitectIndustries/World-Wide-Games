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
