'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const modules = Promise.all([
  import('../../assets/nexus-convergence/sim.js'),
  import('../../assets/nexus-convergence/archive-stage.js'),
  import('../../assets/nexus-convergence/sanctum-layout.js'),
]);
const idle = {mx: 0, mz: 0};

test('Archive natural Resonance awards one closer fighter in either seat, and a dash can change the winner', async () => {
  const [sim, {ARCHIVE}] = await modules;
  for (const p1 of ['arcanon', 'raijin-kade']) {
    for (const dash of [false, true]) {
      const p2 = p1 === 'arcanon' ? 'raijin-kade' : 'arcanon';
      const s = sim.createMatch({p1, p2, seed: 7, layout: ARCHIVE});
      const input = (f, frame) => {
        const d = Math.hypot(f.x, f.z);
        const moving = frame >= 89 && d > .05;
        return {mx: moving ? -f.x / d : 0, mz: moving ? f.z / d : 0,
          dash: dash && frame === 126 && f.char === 'arcanon'};
      };
      for (let frame = 1; frame < 168; frame++) {
        sim.step(s, s.fighters.map(f => input(f, frame)));
      }
      assert.deepEqual(s.fighters.map(f => f.res), [0, 0]);
      assert.deepEqual(s.fragments.map(q => [q.value, q.age, q.x, q.z]), [[34, 19, 0, 0]]);
      const replay = sim.restore(sim.snapshot(s), ARCHIVE);
      const inputs = s.fighters.map(f => input(f, 168));
      sim.step(s, inputs);
      sim.step(replay, inputs);
      const winner = s.fighters.findIndex(f => f.char === (dash ? 'arcanon' : 'raijin-kade'));
      assert.ok(s.fighters.every(f => Math.hypot(f.x, f.z) < 1), 'both players eligible');
      for (const state of [s, replay]) {
        assert.deepEqual(state.events.filter(e => e.type === 'collect').map(e => e.who), [winner]);
        assert.deepEqual(state.fighters.map(f => f.res), winner === 0 ? [34, 0] : [0, 34]);
        assert.equal(state.fragments.length, 0);
      }
      assert.deepEqual(sim.snapshot(replay), sim.snapshot(s));
    }
  }
});

test('Archive tie keeps P1; grounded knock-loose shards, Training and Sanctum retain slot priority', async () => {
  const [sim, {ARCHIVE}, {SANCTUM}] = await modules;
  const cases = [
    {name: 'exact tie', layout: ARCHIVE, training: false, value: 34, xs: [-.5,.5]},
    {name: 'grounded heavy-hit shard', layout: ARCHIVE, training: false, value: 20, xs: [-.78,.14]},
    {name: 'Training', layout: ARCHIVE, training: true, value: 34, xs: [-.78,.14]},
    {name: 'Sanctum', layout: SANCTUM, training: false, value: 34, xs: [-.78,.14]},
  ];
  for (const {name, layout, training, value, xs} of cases) {
    const s = sim.createMatch({p1: 'arcanon', p2: 'arcanon', seed: 7, layout, training});
    for (let i = 0; i < 91; i++) sim.step(s, [idle, idle]);
    const y = s.fighters[0].y;
    s.fighters.forEach((f, i) => Object.assign(f, {x: xs[i], y, z: 0, vx: 0, vz: 0}));
    s.fragments = [{id: s.nextId++, x: 0, z: 0, y: y + .9, value, age: 19, vy: 0, dropped: false}];
    assert.equal(s.fragments[0].value, value, name);
    sim.step(s, [idle, idle]);
    assert.deepEqual(s.events.filter(e => e.type === 'collect').map(e => e.who), [0], name);
    assert.deepEqual(s.fighters.map(f => f.res), [value, 0], name);
    assert.equal(s.fragments.length, 0, name);
  }
});

test('Archive Rune Burst creates a grounded 20-point shard that still rewards follow-up after replay', async () => {
  const [sim, {ARCHIVE}] = await modules;
  const s = sim.createMatch({p1: 'arcanon', p2: 'raijin-kade', seed: 7, layout: ARCHIVE});
  const towards = (f, t) => {
    const x = t.x - f.x, z = t.z - f.z, d = Math.hypot(x, z);
    return d > .05 ? {mx: x / d, mz: -z / d} : idle;
  };
  const [a, b] = s.fighters;
  while (s.frame < 168) sim.step(s, [idle, s.frame >= 88 ? towards(b, {x: 0, z: 0}) : idle]);
  assert.deepEqual(s.events.filter(e => e.type === 'collect').map(e => e.who), [1]);
  assert.equal(b.res, 34);
  while (s.frame < 250 && Math.hypot(a.x - b.x, a.z - b.z) > 2.6) sim.step(s, [towards(a, b), idle]);
  sim.step(s, [{...towards(a, b), heavy: true}, idle]);
  while (s.frame < 275 && !s.events.some(e => e.type === 'dislodge')) sim.step(s, [idle, idle]);
  assert.deepEqual(s.events.filter(e => e.type === 'hit').map(e => [e.by, e.who, e.dmg]), [[0, 1, 13]]);
  assert.deepEqual(s.fragments.map(q => [q.value, q.age, q.dropped]), [[20, 1, false]]);
  const [shard] = s.fragments, replay = sim.restore(sim.snapshot(s), ARCHIVE), before = a.res;
  assert.equal(replay.fragments[0].value, 20);
  while (s.frame < 350 && !s.events.some(e => e.type === 'collect')) {
    const inputs = [towards(a, shard), idle];
    sim.step(s, inputs);
    sim.step(replay, inputs);
  }
  for (const state of [s, replay]) {
    assert.deepEqual(state.events.filter(e => e.type === 'collect').map(e => e.who), [0]);
    assert.ok(Math.abs(state.fighters[0].res - before - 20) < 1e-9);
    assert.equal(state.fighters[1].state, 'knockdown');
    assert.equal(state.fragments.length, 0);
  }
  assert.deepEqual(sim.snapshot(replay), sim.snapshot(s));
});
