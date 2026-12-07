// Deterministic arena AI for Nexus Fighters: Convergence (original code).
// Reads only authoritative state and its own seeded generator, and returns the same
// input object a human produces. It collects fragments, uses objects, climbs to
// elevated fragments, keeps range as a caster, dodges projectiles and respects
// an opponent's Ascendant form instead of walking in and mashing.
import {FIGHTERS, groundAt} from './sim.js';

const LEVELS = {
  rookie: {react: 0.25, dodge: 0.15, guard: 0.1, aggression: 0.45, think: 14},
  standard: {react: 0.6, dodge: 0.45, guard: 0.35, aggression: 0.7, think: 8},
  master: {react: 0.9, dodge: 0.75, guard: 0.6, aggression: 0.85, think: 4},
};

export function createBrain(idx, level = 'standard', seed = 99) {
  return {idx, level: LEVELS[level] ? level : 'standard', a: (seed * 2654435761) >>> 0, plan: null, planT: 0, last: {}, stuck: 0, lx: 0, lz: 0, tap: {}};
}

function r(b) {
  b.a = (b.a + 0x6D2B79F5) >>> 0;
  let t = b.a;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
const hyp = (x, z) => Math.sqrt(x * x + z * z);

export function think(b, s) {
  const L = LEVELS[b.level];
  const me = s.fighters[b.idx], foe = s.fighters[1 - b.idx];
  const out = {mx: 0, mz: 0};
  if (s.phase !== 'fight' || me.state === 'ko') return out;
  const c = FIGHTERS[me.char];
  const dx = foe.x - me.x, dz = foe.z - me.z, d = hyp(dx, dz);
  const press = (btn) => { if (!b.tap[btn]) out[btn] = true; };
  const steer = (tx, tz, away = false) => {
    let vx = tx - me.x, vz = tz - me.z;
    const m = hyp(vx, vz) || 1;
    vx /= m; vz /= m;
    if (away) { vx = -vx; vz = -vz; }
    out.mx = vx; out.mz = -vz;
  };
  // re-plan on a fixed cadence (reaction time), keeping the current intent between
  if (--b.planT <= 0) {
    b.planT = L.think + Math.floor(r(b) * L.think);
    b.plan = choose(b, s, me, foe, d, L, c);
  }
  // defensive reflexes: dodge incoming projectiles / ultimate, guard close attacks
  for (const p of s.projectiles) {
    if (p.owner === b.idx) continue;
    const pd = hyp(p.x - me.x, p.z - me.z);
    const toward = (me.x - p.x) * p.vx + (me.z - p.z) * p.vz > 0;
    if (pd < 4.5 && toward && r(b) < L.dodge * 0.25) {
      const side = r(b) < 0.5 ? 1 : -1;
      out.mx = -p.vz * side; out.mz = -p.vx * side;
      if (c.guardKind === 'barrier' && r(b) < 0.5) out.guard = true; else press('dash');
      return finish(b, out);
    }
  }
  if (foe.state === 'attack' && FIGHTERS[foe.char].moves[foe.move]?.dashSpeed && foe.st < 12 && d < 10 && r(b) < L.dodge * 0.4) {
    out.mx = -dz / (d || 1); out.mz = -dx / (d || 1);
    press('dash');
    return finish(b, out);
  }
  if (foe.state === 'attack' && d < 3.2 && foe.st < 6 && me.held < 0 && r(b) < L.guard * 0.3) {
    out.guard = true;
    return finish(b, out);
  }
  const plan = b.plan;
  switch (plan.kind) {
    case 'ascend': press('ascend'); break;
    case 'ultimate': steer(foe.x, foe.z); if (d < 9) press('ascend'); break;
    case 'fragment': {
      const q = s.fragments.find((f) => f.id === plan.id);
      if (!q) { b.planT = 0; break; }
      steer(q.x, q.z);
      const ground = groundAt(s.layout, me.x, me.z, me.y);
      const qd = hyp(q.x - me.x, q.z - me.z);
      if (q.y - 0.9 > ground + 0.5 && qd < 4.5 && me.grounded) press('jump');
      break;
    }
    case 'pickup': {
      const o = s.objects.find((x) => x.id === plan.id && x.state === 'rest');
      if (!o) { b.planT = 0; break; }
      steer(o.x, o.z);
      if (hyp(o.x - me.x, o.z - me.z) < 1.3) press('interact');
      break;
    }
    case 'throw':
      steer(foe.x, foe.z);
      if (d < 11 && d > 2.5) press('light');
      break;
    case 'kite':
      steer(foe.x, foe.z, d < 6);
      if (d < 2.8 && r(b) < 0.35) press('heavy');
      else if (d < 3.5 && r(b) < 0.05) press('dash');
      if (d > 4 && d < 13 && me.cooldown === 0 && r(b) < 0.5) { steer(foe.x, foe.z); press('special'); }
      break;
    case 'attack': {
      steer(foe.x, foe.z);
      const P = c.ai || {}, reach = P.reach || 2.5;
      if (Math.abs(foe.y - me.y) > 1.2 && d < 4 && me.grounded) press('jump');
      if (P.closeHeavy && d < reach + 0.6 && r(b) < P.closeHeavy) { press('heavy'); break; }
      if (d < reach + 0.3) {
        const roll = r(b);
        if (roll < 0.62) press('light');
        else if (roll < 0.85) press('heavy');
        else press('dash');
      } else if (P.dashSpecial && d > 3.5 && d < 7.5 && me.cooldown === 0 && r(b) < P.dashSpecial * L.aggression) press('special');
      else if (P.projSpecial && d > 4 && me.cooldown === 0 && r(b) < P.projSpecial) press('special');
      break;
    }
    case 'evade':
      steer(foe.x, foe.z, true);
      if (d < 3 && r(b) < 0.1) press('dash');
      if (me.cooldown === 0 && d > 5 && r(b) < 0.05) { steer(foe.x, foe.z); press('special'); }
      break;
  }
  // unstick: if pushing into geometry, hop or slide sideways
  const moved = hyp(me.x - b.lx, me.z - b.lz);
  b.lx = me.x; b.lz = me.z;
  if ((out.mx || out.mz) && moved < 0.01 && me.grounded && (me.state === 'run' || me.state === 'idle')) {
    if (++b.stuck > 12) { press('jump'); b.stuck = 0; const t = out.mx; out.mx = -out.mz; out.mz = t; }
  } else b.stuck = 0;
  return finish(b, out);
}

function finish(b, out) {
  // buttons are edge-triggered in the sim: release before pressing again
  const tap = {};
  for (const k of ['jump', 'light', 'heavy', 'special', 'interact', 'dash', 'ascend']) tap[k] = !!out[k];
  b.tap = tap;
  return out;
}

function choose(b, s, me, foe, d, L, c) {
  if (me.held >= 0) return {kind: 'throw'};
  if (me.asc > 0 && me.res >= 40 && d < 9 && r(b) < 0.35 * L.aggression) return {kind: 'ultimate'};
  if (me.asc === 0 && me.res >= 100 && (d > 4.5 || r(b) < 0.3)) return {kind: 'ascend'};
  if (foe.asc > 0 && me.asc === 0) {
    const o = nearestObject(s, me, 7);
    if (o) return {kind: 'pickup', id: o.id};
    return {kind: 'evade'};
  }
  let best = null, bd = Infinity;
  for (const q of s.fragments) {
    const qd = hyp(q.x - me.x, q.z - me.z), fd = hyp(q.x - foe.x, q.z - foe.z);
    const score = qd - (fd < qd ? 2 : 0);
    if (score < bd) { bd = score; best = q; }
  }
  if (best && me.asc === 0 && (bd < d * 1.1 || d > 6 || r(b) < 0.3)) return {kind: 'fragment', id: best.id};
  if (d > 6 && r(b) < 0.35) {
    const o = nearestObject(s, me, 4);
    if (o) return {kind: 'pickup', id: o.id};
  }
  if (c.ai?.kite && r(b) < c.ai.kite) return {kind: 'kite'};
  return {kind: r(b) < L.aggression ? 'attack' : 'kite'};
}

function nearestObject(s, me, max) {
  let best = null, bd = max;
  for (const o of s.objects) {
    if (o.state !== 'rest' || Math.abs(o.y - me.y) > 0.8) continue;
    const od = hyp(o.x - me.x, o.z - me.z);
    if (od < bd) { bd = od; best = o; }
  }
  return best;
}
