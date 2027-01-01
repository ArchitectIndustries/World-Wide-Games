// Deterministic arena AI for Nexus Fighters: Convergence (original code).
// Reads only authoritative state and its own seeded generator, and returns the same
// input object a human produces. It collects fragments, uses objects, climbs to
// elevated fragments, keeps range as a caster, dodges projectiles and respects
// an opponent's Ascendant form instead of walking in and mashing.
import {FIGHTERS, groundAt, TICK} from './sim.js';
import {config as SENTINEL} from './archive-stage.js';

const LEVELS = {
  rookie: {react: 0.25, dodge: 0.15, guard: 0.1, aggression: 0.45, think: 14},
  standard: {react: 0.6, dodge: 0.45, guard: 0.35, aggression: 0.7, think: 8},
  master: {react: 0.9, dodge: 0.75, guard: 0.6, aggression: 0.85, think: 4},
};

export function createBrain(idx, level = 'standard', seed = 99) {
  return {idx, level: LEVELS[level] ? level : 'standard', a: (seed * 2654435761) >>> 0, plan: null, planT: 0, guardUntil: 0, escape: null, stuck: 0, lx: 0, lz: 0, tap: {}};
}

function r(b) {
  b.a = (b.a + 0x6D2B79F5) >>> 0;
  let t = b.a;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
const hyp = (x, z) => Math.sqrt(x * x + z * z);

// Pick a route OUT of a fixed telegraph, penalizing walls and the opponent's
// body. Commit to one lane instead of zig-zagging each time the opponent turns.
function exitLane(s, me, foe) {
  const mark = s.sentinel;
  let lane = null, best = Infinity;
  for (let i = 0; i < 12; i++) {
    const a = i * Math.PI / 6, r = SENTINEL.RADIUS + 1;
    const x = mark.x + Math.cos(a) * r, z = mark.z + Math.sin(a) * r;
    if (hyp(x, z) > s.layout.boundRadius - .25) continue;
    const dx = x - me.x, dz = z - me.z;
    const t = Math.min(1, Math.max(0, ((foe.x-me.x)*dx + (foe.z-me.z)*dz) / (dx*dx + dz*dz || 1)));
    const clear = hyp(me.x + dx*t - foe.x, me.z + dz*t - foe.z);
    const score = hyp(dx, dz) + 4 * Math.max(0, 1.1 - clear) - .3 * hyp(x - foe.x, z - foe.z);
    if (score < best) { best = score; lane = {x,z}; }
  }
  return lane;
}

const mobile = new Set(['guard', 'run', 'idle', 'jump', 'fall']);

export function think(b, s) {
  const L = LEVELS[b.level];
  const me = s.fighters[b.idx], foe = s.fighters[1 - b.idx];
  const out = {mx: 0, mz: 0};
  if (s.phase !== 'fight' || me.state === 'ko') {
    b.planT = b.guardUntil = 0;
    b.escape = null;
    return finish(b, out);
  }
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
  // The CPU only reacts to a visible marker. Slower levels wait longer and
  // may have to spend their dash or eat the strike while committed to a move.
  const mark = s.sentinel;
  const danger = mark?.target === b.idx && mark.warning > 0 &&
    mark.warning <= SENTINEL.WARN - L.think * 3;
  if (!danger) b.escape = null;
  if (!mobile.has(me.state)) {
    b.planT = 0;
    // Commit to a follow-up on contact, never mash while recovering.
    const mv = me.state === 'attack' && c.moves[me.move];
    if (!danger && mv?.next && me.moveHit.length && foe.state === 'hit' &&
        me.st === mv.startup + mv.active - 1 && d < mv.reach + .4 && r(b) < L.react)
      press('light');
    return finish(b, out);
  }
  if (danger) {
    const distance = hyp(me.x-mark.x, me.z-mark.z);
    if (distance < SENTINEL.RADIUS + .5) {
      if (!b.escape || me.blocked) b.escape = exitLane(s, me, foe);
      if (b.escape) {
        steer(b.escape.x, b.escape.z);
        const ticksToExit = (SENTINEL.RADIUS + .25 - distance) * TICK / c.speed;
        if (me.held < 0 && !me.dashCd && mark.warning < ticksToExit + 8) press('dash');
        b.planT = b.guardUntil = 0;
        return finish(b, out);
      }
    }
  }

  const enemyMove = foe.state === 'attack' && FIGHTERS[foe.char].moves[foe.move];
  const recovery = enemyMove && foe.st >= enemyMove.startup + enemyMove.active;
  if (me.held < 0 && me.grounded) {
    // Predict the intercept and make a single decision per projectile. Steering
    // is unit length, even for high-speed bullets. Barriers hold through impact.
    for (const p of s.projectiles) {
      if (p.owner === b.idx || p.id <= (b.seenShot || 0)) continue;
      const px = me.x - p.x, pz = me.z - p.z;
      const ux = p.vx / p.speed, uz = p.vz / p.speed;
      const ticks = TICK * ((px*ux + pz*uz) - p.r - .45) / p.speed;
      if (ticks > 8 || ticks < -2 || Math.abs(px*uz - pz*ux) > p.r + .6) continue;
      b.seenShot = p.id;
      if (r(b) >= L.dodge) continue;
      if (c.guardKind === 'barrier' || me.dashCd) b.guardUntil = s.frame + Math.ceil(ticks) + 3;
      else {
        const side = px*uz - pz*ux > 0 ? 1 : -1;
        out.mx = uz * side; out.mz = ux * side;
        press('dash');
        return finish(b, out);
      }
    }
    // Read a telegraphed attack once, just before the active window. A short
    // light may be too fast for Rookie. Guarding a transformed slam is unsafe.
    if (enemyMove && !enemyMove.proj && !recovery &&
        foe.st === Math.max(Math.ceil(L.think / 2), enemyMove.startup - 4) &&
        d <= (enemyMove.dashSpeed ? 10 : (enemyMove.aoe || enemyMove.reach) + .8)) {
      const unsafe = enemyMove.dashSpeed || (foe.asc && (enemyMove.kd || enemyMove.aoe));
      if (unsafe && !me.dashCd && r(b) < L.dodge) {
        out.mx = -dz / (d || 1); out.mz = -dx / (d || 1);
        press('dash');
        return finish(b, out);
      }
      if (!unsafe && r(b) < L.guard)
        b.guardUntil = s.frame + enemyMove.startup + enemyMove.active - foe.st - 1;
    }
    if (b.guardUntil > s.frame) {
      out.guard = true;
      return finish(b, out);
    }
  }
  // Re-plan on a fixed cadence and keep the chosen intent between decisions.
  if (--b.planT <= 0) {
    b.planT = L.think + Math.floor(r(b) * L.think);
    const remaining = recovery && enemyMove.startup + enemyMove.active + enemyMove.recovery - foe.st;
    if (me.held < 0 && remaining > c.moves.L1.startup && d < c.moves.L1.reach + .3 && r(b) < L.react)
      b.plan = {kind: 'punish'};
    else b.plan = choose(b, s, me, foe, d, L, c);
    // Pick a tactic once per decision, not once per frame. Leave a short
    // gap between CPU casts to let a human advance between volleys.
    if (['attack', 'kite', 'evade'].includes(b.plan.kind)) {
      const roll = r(b);
      b.plan.close = roll < (c.ai.closeHeavy || .18) ? 'heavy'
        : roll > .88 && !me.dashCd ? 'dash' : 'light';
      const p = c.ai.dashSpecial || c.ai.projSpecial;
      const chance = b.plan.kind === 'attack' ? p * 4 * L.aggression :
        b.plan.kind === 'evade' ? .4 : c.ai.kite ? .8 : .3;
      b.plan.cast = r(b) < chance && !me.cooldown && s.frame >= (b.castAfter || 0);
    }
  }
  const plan = b.plan;
  const spell = c.moves[me.asc ? 'AS' : 'S'];
  const castRange = spell.proj ? Math.min(13, spell.proj.life * spell.proj.speed / TICK) : 7.5;
  if (plan.cast && d > 3.5 && d < castRange && me.grounded) {
    steer(foe.x, foe.z);
    press('special');
    b.castAfter = s.frame + spell.startup + spell.active + spell.recovery + (c.ai.kite ? 18 : 36);
    return finish(b, out);
  }
  switch (plan.kind) {
    case 'punish':
      steer(foe.x, foe.z);
      press('light');
      b.planT = 0;
      break;
    case 'circle': {
      // Keep a useful distance while the opponent is protected on wake-up.
      const side = b.idx ? 1 : -1;
      const push = Math.min(1, Math.max(-1, d - (c.ai.kite ? 5 : 2.6)));
      steer(me.x + dx * push - dz * side, me.z + dz * push + dx * side);
      if (foe.state !== 'knockdown' && foe.invuln < 8) b.planT = 0;
      break;
    }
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
      if (d < 11) press('light');
      break;
    case 'kite':
      // Strafe at casting range instead of oscillating across a single cutoff.
      if (d > 4.5 && d < 7) steer(me.x - dz, me.z + dx);
      else steer(foe.x, foe.z, d < 6);
      if (d < 2.8) {
        if (plan.close !== 'dash') steer(foe.x, foe.z);
        press(plan.close);
      }
      break;
    case 'attack':
      steer(foe.x, foe.z);
      if (foe.y - me.y > 1.2 && d < 4 && me.grounded) press('jump');
      else if (d < c.ai.reach + .3) press(me.grounded ? plan.close : 'light');
      break;
    case 'evade':
      steer(foe.x, foe.z, true);
      if (d < 3 && !me.dashCd) press('dash');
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
  if (foe.state === 'knockdown' || foe.invuln > 7 && foe.state === 'getup') {
    const open = s.fragments.find(q => hyp(q.x - me.x, q.z - me.z) < 5);
    if (open && !me.asc && me.res < 100) return {kind:'fragment', id:open.id};
    return {kind: 'circle'};
  }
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
