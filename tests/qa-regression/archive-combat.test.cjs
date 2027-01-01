const test = require('node:test');
const assert = require('node:assert/strict');
const modules = Promise.all(['sim', 'ai', 'archive-stage'].map(k => import('../../assets/nexus-convergence/' + k + '.js')));

async function duel(options = {}) {
  const [sim, ai, {ARCHIVE}] = await modules;
  const s = sim.createMatch({layout: ARCHIVE, p1: 'arcanon', p2: 'arcanon', seed: 7, ...options});
  const tick = (a = {}, b = {}) => sim.step(s, [a,b]).events;
  while (s.phase === 'intro') tick();
  const [a,b] = s.fighters;
  a.x = -1; b.x = 1;
  return {s, a, b, tick, sim, ai};
}

test('equal lights trade, without a first-slot advantage or premature slash', async () => {
  const {a,b,tick} = await duel();
  tick({light:true}, {light:true});
  for (let i=0; i<6; i++) assert.ok(!tick().some(e=>e.type==='active'));
  const events = tick();
  assert.deepEqual(events.filter(e=>e.type==='active').map(e=>e.who), [0,1]);
  assert.equal(a.hp,101); assert.equal(b.hp,101);
  assert.equal(a.st,b.st);
});

test('last-tick guard, parry and dash work from either slot, including after retreat', async () => {
  for (const slot of [0,1]) for (const defense of ['guard','parry','dash']) {
    const {s,tick} = await duel(defense==='parry' ? {[slot?'p2':'p1']:'raijin-kade'} : {});
    const f=s.fighters[slot], hp=f.hp;
    const play=(self,foe)=>slot ? tick(foe,self) : tick(self,foe);
    play({}, {light:true});
    for(let i=0; i<6; i++) play({mx:slot?1:-1},{});
    const events=play(defense==='dash'?{dash:true,mz:1}:{guard:true},{});
    assert.ok(events.some(e=>e.type===defense && e.who===slot),slot+' '+defense);
    assert.equal(hp-f.hp,defense==='guard'?.75:0);
  }
});

test('guard chip cannot end training, and a directional dash can leave guard', async () => {
  const {s,a,tick} = await duel({training:true});
  a.hp=1;
  tick({guard:true},{heavy:true});
  for(let i=0;i<16;i++) tick({guard:true});
  assert.equal(a.hp,1); assert.equal(s.phase,'fight');
  tick({guard:true,dash:true,mz:1});
  assert.equal(a.state,'dash');
});

test('a grounded fighter cannot be knockdown-looped or hit again before wake-up', async () => {
  const {a,b,tick} = await duel();
  b.x = 13.8; a.x = 12;
  tick({heavy:true});
  for(let i=0;i<15;i++) tick();
  assert.equal(b.state,'knockdown');
  const hp=b.hp;
  for(let i=0;i<51;i++) tick({light:i%2===0,mx:1});
  assert.equal(b.hp,hp); assert.equal(b.state,'getup');
});

test('neutral projectiles acquire the opponent, cooldown inputs survive a brief early press', async () => {
  const {a,b,tick} = await duel();
  a.x=-4; b.x=4; a.facing=-Math.PI/2; a.cooldown=4;
  tick({special:true});
  for(let i=0;i<5;i++) tick();
  assert.equal(a.move,'S');
  for(let i=0;i<45;i++) tick();
  assert.equal(b.hp,97);
});

test('Sentinel escape is deterministic and releases an AI pinned at the wall', async () => {
  for(const side of [-1,1]) {
    const {s,a,b,tick,ai,sim}=await duel({p1:'aegis-9'});
    a.x=14*side; a.z=0; b.x=12*side; b.z=0;
    Object.assign(s.sentinel,{target:0,x:a.x,z:a.z,warning:72});
    const brain=ai.createBrain(0,'master',37), replay=sim.restore(sim.snapshot(s)), other=structuredClone(brain);
    let strike;
    for(let i=0;i<72;i++){
      const input=ai.think(brain,s);
      assert.deepEqual(input,ai.think(other,replay));
      sim.step(replay,[input,{}]);
      strike=tick(input).find(e=>e.type==='archive-strike');
    }
    assert.equal(strike.dodged,true);
    assert.equal(sim.hashState(s),sim.hashState(replay));
  }
});

test('CPU releases a coffer even at point-blank range',async()=>{
  const {s,a,tick,ai}=await duel();
  const crate=s.objects[0];
  Object.assign(crate,{x:a.x,z:a.z});
  tick({interact:true});
  for(let i=0;i<15;i++) tick();
  assert.equal(a.held,crate.id);
  const brain=ai.createBrain(0,'standard',7);
  for(let i=0;i<23;i++) tick(ai.think(brain,s));
  assert.equal(a.held,-1);
});

test('three confirmed light strikes end in knockdown, a held button never repeats', async () => {
  for (const held of [true,false]) {
    const {tick,b}=await duel();
    const moves=[];
    for (let frame=0; frame<36; frame++) {
      const events=tick({light:held || [0,8,18].includes(frame)});
      for (const e of events) if (e.type==='active') moves.push(e.move);
    }
    assert.deepEqual(moves,held?['L1']:['L1','L2','L3']);
    assert.equal(b.hp,held?101:86);
    if (!held) assert.equal(b.state,'knockdown');
  }
});

test('quick interrupted wind-up does not emit a delayed slash', async () => {
  const {tick}=await duel({p2:'raijin-kade'});
  tick({light:true},{heavy:true});
  for(let i=0;i<25;i++) assert.ok(!tick().some(e=>e.type==='active' && e.who===1));
});

test('Archive CPU league completes all ordered pairings and uses the arena', async (t) => {
  const [sim,ai,{ARCHIVE}]=await modules;
  const ids=Object.keys(sim.FIGHTERS);
  for (const level of ['rookie','standard','master']) {
    const counts={};
    for (const p1 of ids) for (const p2 of ids) {
      const s=sim.createMatch({p1,p2,layout:ARCHIVE,seed:7});
      const brains=[ai.createBrain(0,level,8),ai.createBrain(1,level,9)];
      // Five possible rounds with 99s clock, 90 intro and 150 end ticks.
      while (s.phase!=='matchEnd' && s.frame < 33000) {
        const inputs=brains.map(brain=>ai.think(brain,s));
        sim.step(s,inputs);
        for (const e of s.events) {
          const event=e.type==='archive-strike' ? (e.dodged?'escape':'struck') :
            e.type==='swing' ? e.move : e.type;
          counts[event]=(counts[event]||0)+1;
        }
      }
      assert.equal(s.phase,'matchEnd',level+' '+p1+' vs '+p2);
      assert.ok([0,1].includes(s.winner));
      for (const f of s.fighters) assert.ok([f.x,f.y,f.z,f.hp,f.res].every(Number.isFinite));
    }
    assert.equal(counts.match,ids.length**2);
    for (const event of ['escape','guard','throw','collect','ascend','ultimate','L3'])
      assert.ok(counts[event]>0,level+' '+event);
    t.diagnostic(level+' '+JSON.stringify(counts));
  }
});
