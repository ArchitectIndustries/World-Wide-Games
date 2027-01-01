// Nexus Fighters: Convergence. Authoritative, fixed-step 3D arena simulation.
// Original Architect Industries code. No DOM, no rendering, no wall-clock time:
// the same seed and input stream always produce the same match (see hashState).
// Space: +Y up, meters. Screen-up input moves toward -Z (fixed arena camera).
import {SANCTUM} from './sanctum-layout.js';
import {ARCHIVE,newSentinel,creditOpponentHit,tickSentinel,sentinelHashFields} from './archive-stage.js';

export const TICK = 60;
const DT = 1 / TICK;
const GRAVITY = 28;
const RADIUS = 0.45;
const ROUND_FRAMES = 99 * TICK;
const FRAG_VALUE = 34, DROP_VALUE = 20, FRAG_MAX = 3, FRAG_EVERY = 4 * TICK;
const ASC_FRAMES = 12 * TICK, ULT_COST = 40;
export const BUTTONS = ['jump', 'light', 'heavy', 'special', 'interact', 'dash', 'guard', 'ascend'];

// ------------------------------------------------------------------ fighters
const M = (o) => Object.assign({startup: 6, active: 4, recovery: 12, dmg: 0, reach: 2, arc: 90, kb: 3, kby: 0, stun: 18, kd: false, lunge: 0, cancel: 99}, o);
export const FIGHTERS = {
  arcanon: {
    id: 'arcanon', name: 'Arcanon', title: 'Arcane Battle Wizard', ascendant: 'Astral Archmage', color: '#a978ff',
    hp: 106, speed: 5.5, jump: 10.6, model: 'arcanon.glb', guardKind: 'barrier',
    ai: {reach: 2.2, closeHeavy: 0.3, projSpecial: 0.06, kite: 0.45},
    bio: 'A master of Nexus sorcery who bends energy, space and fate to his will.',
    moves: {
      L1: M({anim: 'Light1', startup: 6, active: 4, recovery: 12, dmg: 5, reach: 2.4, arc: 60, kb: 3, stun: 18, next: 'L2', cancel: 9}),
      L2: M({anim: 'Light2', startup: 6, active: 5, recovery: 12, dmg: 6, reach: 2.4, arc: 120, kb: 3, stun: 18, next: 'L3', cancel: 9}),
      L3: M({anim: 'Light3', startup: 10, active: 4, recovery: 22, dmg: 9, reach: 2.3, arc: 70, kb: 8, kby: 4, kd: true}),
      H: M({anim: 'Heavy', startup: 14, active: 6, recovery: 24, dmg: 13, aoe: 3.0, kb: 9, kby: 5, kd: true, label: 'Rune Burst'}),
      S: M({anim: 'Special', startup: 12, active: 1, recovery: 18, cooldown: 32, proj: {speed: 17, dmg: 9, life: 70, r: 0.5, count: 1, spread: 0, homing: 0.014, kind: 'bolt'}, label: 'Arcane Bolt'}),
      A: M({anim: 'AirAttack', startup: 5, active: 10, recovery: 8, dmg: 7, reach: 1.5, arc: 360, kb: 6, kby: 2, stun: 22}),
      AH: M({anim: 'Heavy', startup: 16, active: 8, recovery: 24, dmg: 19, aoe: 4.2, kb: 11, kby: 6, kd: true, label: 'Astral Nova'}),
      AS: M({anim: 'Special', startup: 10, active: 1, recovery: 16, cooldown: 34, proj: {speed: 16, dmg: 8, life: 80, r: 0.5, count: 3, spread: 0.24, homing: 0.035, kind: 'bolt'}, label: 'Astral Volley'}),
      U: M({anim: 'Transform', startup: 30, active: 1, recovery: 24, proj: {speed: 10, dmg: 24, life: 130, r: 0.9, count: 1, spread: 0, homing: 0.08, kind: 'prison', trap: 80}, label: 'Dimensional Prison'}),
    },
  },
  'raijin-kade': {
    id: 'raijin-kade', name: 'Raijin Kade', title: 'Futuristic Samurai', ascendant: 'Thunder Sovereign', color: '#ff3b4a',
    hp: 96, speed: 6.0, jump: 10.8, model: 'raijin-kade.glb', guardKind: 'parry',
    ai: {reach: 2.5, dashSpecial: 0.08},
    bio: 'A storm-forged duelist whose energy blade strikes between heartbeats.',
    moves: {
      L1: M({anim: 'Light1', startup: 6, active: 4, recovery: 10, dmg: 5, reach: 2.4, arc: 100, kb: 3, stun: 16, lunge: 3, next: 'L2', cancel: 8}),
      L2: M({anim: 'Light2', startup: 6, active: 4, recovery: 10, dmg: 5, reach: 2.4, arc: 90, kb: 3, stun: 16, lunge: 3, next: 'L3', cancel: 8}),
      L3: M({anim: 'Light3', startup: 9, active: 4, recovery: 20, dmg: 9, reach: 2.6, arc: 60, kb: 8, kby: 3, kd: true, lunge: 4}),
      H: M({anim: 'Heavy', startup: 14, active: 6, recovery: 24, dmg: 12, reach: 2.5, arc: 130, kb: 4, kby: 11, kd: true, label: 'Rising Storm'}),
      S: M({anim: 'Special', startup: 10, active: 12, recovery: 18, cooldown: 75, dmg: 8, reach: 1.7, arc: 360, kb: 7, kby: 2, stun: 24, dashSpeed: 30, label: 'Lightning Dash'}),
      A: M({anim: 'AirAttack', startup: 4, active: 10, recovery: 8, dmg: 7, reach: 1.9, arc: 140, kb: 6, kby: 2, stun: 22}),
      AH: M({anim: 'Heavy', startup: 14, active: 8, recovery: 24, dmg: 18, aoe: 4.0, kb: 10, kby: 9, kd: true, label: 'Sovereign Storm'}),
      AS: M({anim: 'Special', startup: 7, active: 14, recovery: 14, cooldown: 45, dmg: 14, reach: 2.0, arc: 360, kb: 9, kby: 4, kd: true, dashSpeed: 38, label: 'Thunder Step'}),
      U: M({anim: 'Special', startup: 26, active: 12, recovery: 26, dmg: 24, reach: 2.2, arc: 360, kb: 12, kby: 7, kd: true, dashSpeed: 42, seek: true, label: 'Precision Strike'}),
    },
  },
  // The six fighters below use TRELLIS.2 image-to-3D models fitted in Blender (see fit_trellis.py).
  'colt-vesper': {
    id: 'colt-vesper', name: 'Colt Vesper', title: 'Rift Gunslinger', ascendant: 'Dead-Eye Phantom', color: '#ffb347',
    hp: 94, speed: 6.0, jump: 10.6, model: 'colt-vesper.glb', guardKind: 'parry',
    ai: {reach: 2.3, projSpecial: 0.1, kite: 0.5},
    bio: 'A drifter with two rift-forged revolvers who never draws second.',
    moves: {
      L1: M({anim: 'Light1', startup: 5, active: 4, recovery: 10, dmg: 4, reach: 2.3, arc: 80, kb: 3, stun: 16, next: 'L2', cancel: 8}),
      L2: M({anim: 'Light2', startup: 5, active: 4, recovery: 11, dmg: 5, reach: 2.3, arc: 100, kb: 3, stun: 16, next: 'L3', cancel: 8}),
      L3: M({anim: 'Light3', startup: 9, active: 4, recovery: 20, dmg: 8, reach: 2.4, arc: 80, kb: 8, kby: 3, kd: true, lunge: 2}),
      H: M({anim: 'Heavy', startup: 12, active: 1, recovery: 22, cooldown: 20, proj: {speed: 30, dmg: 12, life: 40, r: 0.35, count: 1, spread: 0, homing: 0, kind: 'bolt'}, label: 'Dead-Eye Shot'}),
      S: M({anim: 'Special', startup: 8, active: 1, recovery: 16, cooldown: 34, proj: {speed: 24, dmg: 5, life: 45, r: 0.35, count: 3, spread: 0.2, homing: 0, kind: 'bolt'}, label: 'Fan the Hammer'}),
      A: M({anim: 'AirAttack', startup: 5, active: 8, recovery: 8, dmg: 6, reach: 1.7, arc: 180, kb: 6, kby: 2, stun: 20}),
      AH: M({anim: 'Heavy', startup: 10, active: 1, recovery: 20, cooldown: 16, proj: {speed: 34, dmg: 16, life: 40, r: 0.45, count: 1, spread: 0, homing: 0.01, kind: 'bolt'}, label: 'Phantom Round'}),
      AS: M({anim: 'Special', startup: 7, active: 1, recovery: 14, cooldown: 30, proj: {speed: 26, dmg: 5, life: 50, r: 0.35, count: 5, spread: 0.16, homing: 0.01, kind: 'bolt'}, label: 'Ghost Volley'}),
      U: M({anim: 'Transform', startup: 24, active: 1, recovery: 22, proj: {speed: 28, dmg: 8, life: 60, r: 0.5, count: 6, spread: 0.12, homing: 0.03, kind: 'bolt'}, label: 'High Noon'}),
    },
  },
  'aegis-9': {
    id: 'aegis-9', name: 'Aegis-9', title: 'Guardian War Frame', ascendant: 'Bastion Prime', color: '#7fd8ff',
    hp: 124, speed: 4.7, jump: 9.8, model: 'aegis-9.glb', guardKind: 'barrier',
    ai: {reach: 2.4, closeHeavy: 0.25, projSpecial: 0.04},
    bio: 'A combat robot built to hold the line, whose piston fists end arguments.',
    moves: {
      L1: M({anim: 'Light1', startup: 8, active: 4, recovery: 14, dmg: 7, reach: 2.4, arc: 70, kb: 4, stun: 20, next: 'L2', cancel: 11}),
      L2: M({anim: 'Light2', startup: 8, active: 4, recovery: 14, dmg: 7, reach: 2.4, arc: 70, kb: 4, stun: 20, next: 'L3', cancel: 11}),
      L3: M({anim: 'Light3', startup: 13, active: 5, recovery: 24, dmg: 12, reach: 2.5, arc: 80, kb: 10, kby: 3, kd: true, lunge: 2}),
      H: M({anim: 'Heavy', startup: 18, active: 6, recovery: 28, dmg: 16, aoe: 3.2, kb: 10, kby: 6, kd: true, label: 'Piston Slam'}),
      S: M({anim: 'Special', startup: 14, active: 1, recovery: 22, cooldown: 50, proj: {speed: 15, dmg: 11, life: 60, r: 0.6, count: 1, spread: 0, homing: 0.01, kind: 'bolt'}, label: 'Rocket Fist'}),
      A: M({anim: 'AirAttack', startup: 7, active: 10, recovery: 10, dmg: 9, reach: 1.8, arc: 360, kb: 8, kby: -2, stun: 24}),
      AH: M({anim: 'Heavy', startup: 18, active: 8, recovery: 26, dmg: 21, aoe: 4.2, kb: 12, kby: 7, kd: true, label: 'Bastion Quake'}),
      AS: M({anim: 'Special', startup: 12, active: 1, recovery: 18, cooldown: 44, proj: {speed: 17, dmg: 9, life: 70, r: 0.6, count: 2, spread: 0.3, homing: 0.02, kind: 'bolt'}, label: 'Twin Rockets'}),
      U: M({anim: 'Transform', startup: 30, active: 1, recovery: 26, proj: {speed: 13, dmg: 26, life: 100, r: 1.0, count: 1, spread: 0, homing: 0.05, kind: 'bolt'}, label: 'Overdrive Cannon'}),
    },
  },
  'hex-volt': {
    id: 'hex-volt', name: 'Hex Volt', title: 'Drone Hacker', ascendant: 'Swarm Architect', color: '#29f0ff',
    hp: 98, speed: 5.8, jump: 10.8, model: 'hex-volt.glb', guardKind: 'barrier',
    ai: {reach: 2.2, projSpecial: 0.08, kite: 0.45},
    bio: 'A street tech who fights through a swarm of hijacked combat drones.',
    moves: {
      L1: M({anim: 'Light1', startup: 6, active: 4, recovery: 12, dmg: 5, reach: 2.3, arc: 80, kb: 3, stun: 18, next: 'L2', cancel: 9}),
      L2: M({anim: 'Light2', startup: 6, active: 4, recovery: 12, dmg: 5, reach: 2.3, arc: 100, kb: 3, stun: 18, next: 'L3', cancel: 9}),
      L3: M({anim: 'Light3', startup: 10, active: 4, recovery: 20, dmg: 9, reach: 2.4, arc: 90, kb: 8, kby: 4, kd: true}),
      H: M({anim: 'Heavy', startup: 14, active: 6, recovery: 24, dmg: 12, aoe: 2.9, kb: 8, kby: 5, kd: true, label: 'Overload Field'}),
      S: M({anim: 'Special', startup: 11, active: 1, recovery: 18, cooldown: 36, proj: {speed: 15, dmg: 6, life: 80, r: 0.45, count: 2, spread: 0.35, homing: 0.03, kind: 'bolt'}, label: 'Drone Strike'}),
      A: M({anim: 'AirAttack', startup: 5, active: 10, recovery: 8, dmg: 7, reach: 1.6, arc: 360, kb: 6, kby: 2, stun: 22}),
      AH: M({anim: 'Heavy', startup: 14, active: 8, recovery: 24, dmg: 17, aoe: 4.0, kb: 10, kby: 6, kd: true, label: 'Blackout Pulse'}),
      AS: M({anim: 'Special', startup: 9, active: 1, recovery: 16, cooldown: 32, proj: {speed: 16, dmg: 6, life: 90, r: 0.45, count: 3, spread: 0.3, homing: 0.04, kind: 'bolt'}, label: 'Hive Barrage'}),
      U: M({anim: 'Transform', startup: 28, active: 1, recovery: 24, proj: {speed: 14, dmg: 7, life: 120, r: 0.5, count: 5, spread: 0.25, homing: 0.06, kind: 'bolt'}, label: 'Swarm Protocol'}),
    },
  },
  embermaw: {
    id: 'embermaw', name: 'Embermaw', title: 'Dragonblood Warlord', ascendant: 'Cinder Tyrant', color: '#ff6a1a',
    hp: 118, speed: 5.0, jump: 10.0, model: 'embermaw.glb', guardKind: 'barrier',
    ai: {reach: 2.6, closeHeavy: 0.2, projSpecial: 0.05},
    bio: 'A winged dragon warrior who scorches the field and rakes what is left.',
    moves: {
      L1: M({anim: 'Light1', startup: 7, active: 5, recovery: 13, dmg: 6, reach: 2.6, arc: 110, kb: 4, stun: 18, next: 'L2', cancel: 10}),
      L2: M({anim: 'Light2', startup: 7, active: 5, recovery: 13, dmg: 6, reach: 2.6, arc: 110, kb: 4, stun: 18, next: 'L3', cancel: 10}),
      L3: M({anim: 'Light3', startup: 12, active: 5, recovery: 22, dmg: 11, reach: 2.7, arc: 120, kb: 9, kby: 5, kd: true, lunge: 2}),
      H: M({anim: 'Heavy', startup: 16, active: 6, recovery: 26, dmg: 14, aoe: 3.4, kb: 11, kby: 5, kd: true, label: 'Wing Buffet'}),
      S: M({anim: 'Special', startup: 12, active: 1, recovery: 20, cooldown: 40, proj: {speed: 13, dmg: 5, life: 32, r: 0.6, count: 4, spread: 0.18, homing: 0, kind: 'bolt'}, label: 'Fire Breath'}),
      A: M({anim: 'AirAttack', startup: 6, active: 10, recovery: 10, dmg: 8, reach: 1.9, arc: 200, kb: 7, kby: 2, stun: 22}),
      AH: M({anim: 'Heavy', startup: 16, active: 8, recovery: 26, dmg: 20, aoe: 4.4, kb: 12, kby: 7, kd: true, label: 'Cinder Storm'}),
      AS: M({anim: 'Special', startup: 10, active: 1, recovery: 18, cooldown: 36, proj: {speed: 14, dmg: 6, life: 40, r: 0.7, count: 5, spread: 0.16, homing: 0, kind: 'bolt'}, label: 'Inferno Breath'}),
      U: M({anim: 'Special', startup: 26, active: 12, recovery: 26, dmg: 26, reach: 2.6, arc: 360, kb: 13, kby: 8, kd: true, dashSpeed: 36, seek: true, label: 'Meteor Dive'}),
    },
  },
  nexis: {
    id: 'nexis', name: 'Nexis', title: 'Living Rift', ascendant: 'Singularity', color: '#6a5cff',
    hp: 92, speed: 5.6, jump: 11.2, model: 'nexis.glb', guardKind: 'barrier',
    ai: {reach: 2.2, closeHeavy: 0.2, projSpecial: 0.08, kite: 0.45},
    bio: 'A consciousness born inside the Nexus, wearing light and crystal as a body.',
    moves: {
      L1: M({anim: 'Light1', startup: 6, active: 5, recovery: 12, dmg: 5, reach: 2.3, arc: 120, kb: 3, stun: 18, next: 'L2', cancel: 9}),
      L2: M({anim: 'Light2', startup: 6, active: 5, recovery: 12, dmg: 5, reach: 2.3, arc: 120, kb: 3, stun: 18, next: 'L3', cancel: 9}),
      L3: M({anim: 'Light3', startup: 10, active: 5, recovery: 20, dmg: 9, reach: 2.4, arc: 140, kb: 8, kby: 4, kd: true}),
      H: M({anim: 'Heavy', startup: 14, active: 6, recovery: 24, dmg: 12, aoe: 3.2, kb: 9, kby: 5, kd: true, label: 'Rift Pulse'}),
      S: M({anim: 'Special', startup: 10, active: 1, recovery: 18, cooldown: 32, proj: {speed: 18, dmg: 5, life: 70, r: 0.4, count: 3, spread: 0.3, homing: 0.02, kind: 'bolt'}, label: 'Shard Volley'}),
      A: M({anim: 'AirAttack', startup: 5, active: 10, recovery: 8, dmg: 7, reach: 1.7, arc: 360, kb: 6, kby: 2, stun: 22}),
      AH: M({anim: 'Heavy', startup: 14, active: 8, recovery: 24, dmg: 18, aoe: 4.2, kb: 10, kby: 6, kd: true, label: 'Event Horizon'}),
      AS: M({anim: 'Special', startup: 9, active: 1, recovery: 16, cooldown: 30, proj: {speed: 18, dmg: 5, life: 80, r: 0.4, count: 5, spread: 0.24, homing: 0.03, kind: 'bolt'}, label: 'Crystal Storm'}),
      U: M({anim: 'Transform', startup: 30, active: 1, recovery: 24, proj: {speed: 10, dmg: 22, life: 130, r: 0.9, count: 1, spread: 0, homing: 0.08, kind: 'prison', trap: 70}, label: 'Collapse'}),
    },
  },
  'xylar-voss': {
    id: 'xylar-voss', name: 'Xylar Voss', title: 'Void Stalker', ascendant: 'Apex Predator', color: '#4dff6a',
    hp: 100, speed: 6.3, jump: 11.0, model: 'xylar-voss.glb', guardKind: 'parry',
    ai: {reach: 2.5, projSpecial: 0.07},
    bio: 'An alien hunter who stalks low, strikes with claw and tail, and never misses twice.',
    moves: {
      L1: M({anim: 'Light1', startup: 5, active: 4, recovery: 10, dmg: 5, reach: 2.4, arc: 100, kb: 3, stun: 16, lunge: 3, next: 'L2', cancel: 8}),
      L2: M({anim: 'Light2', startup: 5, active: 4, recovery: 10, dmg: 5, reach: 2.4, arc: 100, kb: 3, stun: 16, lunge: 3, next: 'L3', cancel: 8}),
      L3: M({anim: 'Light3', startup: 9, active: 4, recovery: 20, dmg: 9, reach: 2.6, arc: 80, kb: 8, kby: 3, kd: true, lunge: 4}),
      H: M({anim: 'Heavy', startup: 13, active: 6, recovery: 24, dmg: 12, reach: 2.8, arc: 170, kb: 6, kby: 8, kd: true, label: 'Tail Reaper'}),
      S: M({anim: 'Special', startup: 10, active: 1, recovery: 18, cooldown: 36, proj: {speed: 16, dmg: 10, life: 70, r: 0.6, count: 1, spread: 0, homing: 0.025, kind: 'bolt'}, label: 'Plasma Orb'}),
      A: M({anim: 'AirAttack', startup: 4, active: 10, recovery: 8, dmg: 7, reach: 1.9, arc: 160, kb: 6, kby: 2, stun: 22}),
      AH: M({anim: 'Heavy', startup: 13, active: 8, recovery: 24, dmg: 18, reach: 3.0, arc: 360, kb: 10, kby: 8, kd: true, label: 'Void Reaper'}),
      AS: M({anim: 'Special', startup: 8, active: 1, recovery: 16, cooldown: 32, proj: {speed: 17, dmg: 8, life: 80, r: 0.6, count: 2, spread: 0.25, homing: 0.04, kind: 'bolt'}, label: 'Twin Orbs'}),
      U: M({anim: 'Special', startup: 24, active: 12, recovery: 26, dmg: 24, reach: 2.4, arc: 360, kb: 12, kby: 7, kd: true, dashSpeed: 44, seek: true, label: 'Apex Hunt'}),
    },
  },
};

// ------------------------------------------------------------------ helpers
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const wrapAngle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const hyp = (x, z) => Math.sqrt(x * x + z * z);

/** Ground height under (x,z) for a body at height y (only surfaces at or below y+step count). */
export function groundAt(layout, x, z, y = Infinity, step = 0.35) {
  let g = hyp(x, z) <= layout.floorRadius ? 0 : -Infinity;
  for (const p of layout.platforms) {
    if (Math.abs(x - p.x) <= p.w / 2 && Math.abs(z - p.z) <= p.d / 2 && p.h <= y + step && p.h > g) g = p.h;
  }
  for (const p of layout.pillars) {
    if (hyp(x - p.x, z - p.z) <= p.r && p.h <= y + step && p.h > g) g = p.h;
  }
  return g;
}

function blockers(layout, f) {
  // Push a fighter (or object) out of platform sides and pillars it is beside, not above.
  for (const p of layout.platforms) {
    if (f.y >= p.h - 0.3) continue;
    const hx = p.w / 2 + RADIUS, hz = p.d / 2 + RADIUS, dx = f.x - p.x, dz = f.z - p.z;
    if (Math.abs(dx) < hx && Math.abs(dz) < hz) {
      const px = hx - Math.abs(dx), pz = hz - Math.abs(dz);
      if (px < pz) f.x = p.x + Math.sign(dx || 1) * hx; else f.z = p.z + Math.sign(dz || 1) * hz;
      f.blocked = true;
    }
  }
  for (const p of layout.pillars) {
    if (f.y >= p.h - 0.3) continue;
    const dx = f.x - p.x, dz = f.z - p.z, d = hyp(dx, dz), min = p.r + RADIUS;
    if (d < min) {
      const k = d > 1e-6 ? min / d : 1;
      f.x = p.x + (d > 1e-6 ? dx * k : min);
      f.z = p.z + (d > 1e-6 ? dz * k : 0);
      f.blocked = true;
    }
  }
  const r = hyp(f.x, f.z);
  if (r > layout.boundRadius) {
    f.x *= layout.boundRadius / r;
    f.z *= layout.boundRadius / r;
    f.blocked = true;
  }
}

// ------------------------------------------------------------------ setup
function makeFighter(idx, charId, spawn) {
  const c = FIGHTERS[charId];
  return {
    idx, char: charId, x: spawn[0], y: spawn[1], z: spawn[2], vx: 0, vy: 0, vz: 0, facing: spawn[3],
    hp: c.hp, res: 0, asc: 0, state: 'idle', st: 0, move: null, moveHit: [], combo: null, stun: 0,
    invuln: 0, grounded: true, held: -1, cooldown: 0, dashCd: 0, guardAt: -99, buf: null, bufT: 0,
    prev: 0, wins: 0, padCd: 0, trapped: 0, blocked: false, stuckT: 0, lastHit: -1,
  };
}

export function createMatch({p1 = 'arcanon', p2 = 'raijin-kade', seed = 1, rounds = 2, layout = SANCTUM, training = false} = {}) {
  const s = {
    layout, seed, rounds, training, frame: 0, round: 1, timer: ROUND_FRAMES, phase: 'intro', phaseT: 90, winner: -1, roundWinner: -1,
    fighters: [makeFighter(0, p1, layout.spawns[0]), makeFighter(1, p2, layout.spawns[1])],
    objects: [], projectiles: [], fragments: [], fragT: 60, events: [], nextId: 1, rnd: seed >>> 0,
  };
  if (layout.id === ARCHIVE.id) s.sentinel = newSentinel();
  resetObjects(s);
  return s;
}

function resetObjects(s) {
  s.objects = [];
  for (const [kind, list] of [['crate', s.layout.crates], ['urn', s.layout.urns]]) {
    for (const p of list) s.objects.push({id: s.nextId++, kind, home: p, x: p[0], y: p[1], z: p[2], vx: 0, vy: 0, vz: 0, state: 'rest', holder: -1, thrower: -1, respawn: 0, life: 0});
  }
}

function resetRound(s) {
  if (s.sentinel) s.sentinel = newSentinel();
  s.fighters = s.fighters.map((f, i) => Object.assign(makeFighter(i, f.char, s.layout.spawns[i]), {wins: f.wins}));
  s.projectiles = [];
  s.fragments = [];
  s.fragT = 60;
  s.timer = ROUND_FRAMES;
  s.phase = 'intro';
  s.phaseT = 90;
  resetObjects(s);
}

function rand(s) {
  // Match RNG lives in the state so snapshots and rollback reproduce it.
  s.rnd = (s.rnd + 0x6D2B79F5) >>> 0;
  let t = s.rnd;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

// ------------------------------------------------------------------ input
/** Inputs: {mx, mz in [-1,1], jump, light, heavy, special, interact, dash, guard, ascend}. Quantized for determinism. */
export function encodeInput(i = {}) {
  const q = (v) => clamp(Math.round((v || 0) * 15), -15, 15) + 15;
  let bits = 0;
  BUTTONS.forEach((b, k) => { if (i[b]) bits |= 1 << k; });
  return q(i.mx) | (q(i.mz) << 5) | (bits << 10);
}
export function decodeInput(code) {
  const o = {mx: ((code & 31) - 15) / 15, mz: (((code >> 5) & 31) - 15) / 15};
  BUTTONS.forEach((b, k) => { o[b] = !!((code >> 10) & (1 << k)); });
  return o;
}

// ------------------------------------------------------------------ fighter logic
const BUSY = new Set(['attack', 'hit', 'knockdown', 'getup', 'dash', 'pickup', 'throw', 'transform', 'ko', 'victory', 'trapped', 'land']);

function setState(f, state) { f.state = state; f.st = 0; }

function startMove(s, f, key, foe, aim = null) {
  const c = FIGHTERS[f.char];
  const mv = c.moves[key];
  f.move = key;
  f.moveHit = [];
  setState(f, 'attack');
  // Neutral attacks face the duel target even after a retreat. A deliberate
  // direction outside the assist cone keeps manual aim, including dash attacks.
  if (aim !== null) f.facing = aim;
  const dx = foe.x - f.x, dz = foe.z - f.z, d = hyp(dx, dz), ang = Math.atan2(dx, dz);
  if (foe.state !== 'ko' && (d < 6 || mv.proj || mv.seek) && (aim === null || Math.abs(wrapAngle(ang - f.facing)) < 1.9 || mv.seek || d < 2.5)) f.facing = ang;
  if (mv.cooldown) f.cooldown = mv.cooldown;
  s.events.push({type: 'swing', who: f.idx, move: key, label: mv.label || null});
}

function moveOf(f) { return FIGHTERS[f.char].moves[f.move]; }

function tryDamage(s, att, def, mv, ox, oz, isProj) {
  // A grounded heavy finisher guarantees an escape. Do not restart knockdown
  // (or the KO countdown) by repeatedly hitting a defenseless fighter.
  if (s.phase !== 'fight' || def.hp <= 0 || def.state === 'knockdown' || def.state === 'ko' || def.invuln > 0) return false;
  const c = FIGHTERS[def.char];
  let dmg = mv.dmg * (att && att.asc > 0 ? 1.25 : 1) * (def.asc > 0 ? 0.8 : 1);
  const facingHit = Math.cos(wrapAngle(Math.atan2(ox - def.x, oz - def.z) - def.facing)) > -0.2;
  if (def.state === 'guard' && facingHit) {
    if (c.guardKind === 'parry' && s.frame - def.guardAt <= 8 && !isProj && att) {
      s.events.push({type: 'parry', who: def.idx, x: def.x, y: def.y + 1.2, z: def.z});
      setState(att, 'hit');
      att.stun = 45;
      att.move = null;
      def.res = Math.min(100, def.res + 8);
      return true;
    }
    const guardBreak = att && att.asc > 0 && (mv.kd || mv.aoe);
    if (!guardBreak) {
      const chip = isProj && c.guardKind === 'barrier' ? 0 : dmg * 0.15;
      const hpBefore = def.hp;
      def.hp = Math.max(s.training ? 1 : 0, def.hp - chip);
      if (s.sentinel) creditOpponentHit(s.sentinel,{attacker:att?.idx,victim:def.idx,hpBefore,hpAfter:def.hp});
      def.vx += Math.sin(Math.atan2(def.x - ox, def.z - oz)) * 2;
      def.vz += Math.cos(Math.atan2(def.x - ox, def.z - oz)) * 2;
      s.events.push({type: 'guard', who: def.idx, x: def.x, y: def.y + 1.1, z: def.z});
      return true;
    }
    s.events.push({type: 'guardbreak', who: def.idx});
  }
  const hpBefore = def.hp;
  def.hp = Math.max(s.training ? 1 : 0, def.hp - dmg);
  if (s.sentinel) creditOpponentHit(s.sentinel,{attacker:att?.idx,victim:def.idx,hpBefore,hpAfter:def.hp});
  const away = Math.atan2(def.x - ox, def.z - oz);
  def.vx = Math.sin(away) * mv.kb;
  def.vz = Math.cos(away) * mv.kb;
  if (mv.kby) { def.vy = mv.kby; def.grounded = false; }
  if (att) att.res = Math.min(100, att.res + (att.asc > 0 ? 0 : dmg * 0.6));
  if (def.asc === 0) def.res = Math.min(100, def.res + dmg * 0.3);
  dropHeld(s, def);
  // Strong hits dislodge carried Nexus energy.
  if (dmg >= 12 && def.asc === 0 && def.res >= DROP_VALUE) {
    def.res -= DROP_VALUE;
    s.fragments.push({id: s.nextId++, x: def.x, y: def.y + 0.6, z: def.z, vy: 6, value: DROP_VALUE, age: 0, dropped: true});
    s.events.push({type: 'dislodge', who: def.idx});
  }
  if (def.state === 'transform') { def.res = Math.max(0, def.res - 30); s.events.push({type: 'interrupt', who: def.idx}); }
  def.move = null;
  if (mv.trap) { setState(def, 'trapped'); def.trapped = mv.trap; def.vx = def.vz = 0; }
  else if (mv.kd || def.hp <= 0) setState(def, 'knockdown');
  else { setState(def, 'hit'); def.stun = mv.stun; }
  def.lastHit = att ? att.idx : -1;
  s.events.push({type: 'hit', who: def.idx, by: att ? att.idx : -1, dmg: Math.round(dmg * 10) / 10, x: def.x, y: def.y + 1.1, z: def.z, heavy: dmg >= 12 || !!mv.kd});
  return true;
}

function dropHeld(s, f) {
  if (f.held < 0) return;
  const o = s.objects.find((q) => q.id === f.held);
  if (o) { o.state = 'thrown'; o.thrower = -1; o.vx = 0; o.vz = 0; o.vy = 2; o.holder = -1; }
  f.held = -1;
}

function meleeHits(s, {f, foe, mv, facing, moveHit}) {
  if (moveHit.includes(foe.idx)) return;
  const dx = foe.x - f.x, dz = foe.z - f.z, dy = foe.y - f.y, d = hyp(dx, dz);
  if (Math.abs(dy) > (mv.aoe ? 2.2 : 1.6)) return;
  if (mv.aoe) { if (d > mv.aoe + RADIUS) return; }
  else {
    if (d > mv.reach + RADIUS) return;
    if (mv.arc < 360 && d > 0.6 && Math.abs(wrapAngle(Math.atan2(dx, dz) - facing)) > (mv.arc * Math.PI / 360)) return;
  }
  if (tryDamage(s, f, foe, mv, f.x, f.z, false)) moveHit.push(foe.idx);
}

function spawnProjectiles(s, f, foe, mv) {
  const p = mv.proj;
  for (let k = 0; k < p.count; k++) {
    const a = f.facing + (k - (p.count - 1) / 2) * p.spread;
    s.projectiles.push({id: s.nextId++, owner: f.idx, kind: p.kind, x: f.x + Math.sin(a) * 0.8, y: f.y + 1.25, z: f.z + Math.cos(a) * 0.8,
      vx: Math.sin(a) * p.speed, vz: Math.cos(a) * p.speed, speed: p.speed, life: p.life, r: p.r, homing: p.homing, mv});
  }
  s.events.push({type: 'cast', who: f.idx, kind: p.kind});
}

function updateFighter(s, f, foe, inp, prevBits, strikes) {
  const c = FIGHTERS[f.char];
  const pressed = (b) => inp[b] && !(prevBits & (1 << BUTTONS.indexOf(b)));
  const L = s.layout;
  f.st++;
  if (f.invuln > 0) f.invuln--;
  if (f.cooldown > 0) f.cooldown--;
  if (f.dashCd > 0) f.dashCd--;
  if (f.padCd > 0) f.padCd--;
  // Ascendant energy drains over time; reversion when empty.
  if (f.asc > 0) {
    f.res = Math.max(0, f.res - 100 / ASC_FRAMES);
    f.asc--;
    if (f.res <= 0 || f.asc <= 0) { f.asc = 0; f.res = 0; s.events.push({type: 'revert', who: f.idx}); }
  }
  // Input buffer (8 frames) for attacks pressed during busy states.
  for (const b of ['light', 'heavy', 'special', 'dash', 'jump', 'interact', 'ascend']) if (pressed(b)) { f.buf = b; f.bufT = 8; }
  if (f.bufT > 0) f.bufT--; else f.buf = null;
  if (pressed('guard')) f.guardAt = s.frame;
  const speedMul = (f.asc > 0 ? 1.15 : 1) * (f.held >= 0 ? 0.8 : 1);
  let mx = inp.mx, mz = -inp.mz;
  const mag = hyp(mx, mz);
  if (mag > 1) { mx /= mag; mz /= mag; }
  const moving = mag > 0.2;
  const take = (b) => { if (f.buf === b) { f.buf = null; f.bufT = 0; return true; } return false; };

  if (s.phase !== 'fight') {
    if (f.state !== 'ko' && f.state !== 'victory') { if (f.grounded && !BUSY.has(f.state)) setState(f, 'idle'); }
    f.vx *= 0.8; f.vz *= 0.8;
  } else switch (f.state) {
    case 'idle': case 'run': case 'jump': case 'fall': case 'guard': {
      const air = !f.grounded;
      const roll = f.buf === 'dash' && f.dashCd === 0;
      if (f.state === 'guard' && (!inp.guard || roll)) setState(f, 'idle');
      if (!air && inp.guard && !roll && f.held < 0 && f.state !== 'guard') {
        // Orient once on entry. Crossing behind a held guard still works.
        f.facing = Math.atan2(foe.x - f.x, foe.z - f.z);
        setState(f, 'guard');
      }
      if (f.state === 'guard') { f.vx *= 0.7; f.vz *= 0.7; break; }
      // movement
      const sp = c.speed * speedMul * (air ? 0.95 : 1);
      const tvx = moving ? mx * sp : 0, tvz = moving ? mz * sp : 0;
      const accel = air ? 0.12 : 0.35;
      f.vx += (tvx - f.vx) * accel;
      f.vz += (tvz - f.vz) * accel;
      if (moving) {
        const target = Math.atan2(mx, mz), diff = wrapAngle(target - f.facing);
        f.facing = wrapAngle(f.facing + clamp(diff, -0.35, 0.35));
      }
      if (!air) setState2(f, moving ? 'run' : 'idle');
      else setState2(f, f.vy > 0 ? 'jump' : 'fall');
      const attack = key => startMove(s, f, key, foe, moving ? Math.atan2(mx, mz) : null);
      // actions (held object first)
      if (f.held >= 0) {
        if (take('light') || take('heavy') || take('interact') || take('special')) { setState(f, 'throw'); f.thrown = false; }
        else if (!air && take('jump')) { f.vy = c.jump * 0.9; f.grounded = false; s.events.push({type: 'jump', who: f.idx}); }
        break;
      }
      if (take('ascend')) {
        if (f.asc === 0 && f.res >= 100 && !air) { setState(f, 'transform'); f.vx = f.vz = 0; s.events.push({type: 'transform', who: f.idx}); break; }
        if (f.asc > 0 && f.res >= ULT_COST) { f.res -= ULT_COST; attack('U'); f.ult = true; s.events.push({type: 'ultimate', who: f.idx, label: c.moves.U.label}); break; }
      }
      if (f.dashCd === 0 && take('dash')) { setState(f, 'dash'); f.dashCd = 30; const a = moving ? Math.atan2(mx, mz) : f.facing; f.dashA = a; f.invuln = 10; s.events.push({type: 'dash', who: f.idx}); break; }
      if (air) {
        if ((take('light') || take('heavy')) && !f.airUsed) { f.airUsed = true; attack('A'); }
        break;
      }
      if (take('jump')) { f.vy = c.jump; f.grounded = false; setState(f, 'jump'); s.events.push({type: 'jump', who: f.idx}); break; }
      if (take('interact')) {
        let best = null, bd = 1.6;
        for (const o of s.objects) {
          if (o.state !== 'rest') continue;
          const d = hyp(o.x - f.x, o.z - f.z);
          if (d < bd && Math.abs(o.y - f.y) < 0.8) { bd = d; best = o; }
        }
        if (best) { setState(f, 'pickup'); f.target = best.id; f.vx = f.vz = 0; f.facing = Math.atan2(best.x - f.x, best.z - f.z); break; }
      }
      if (take('light')) { attack('L1'); break; }
      if (take('heavy')) { attack(f.asc > 0 ? 'AH' : 'H'); break; }
      if (f.cooldown === 0 && take('special')) { attack(f.asc > 0 ? 'AS' : 'S'); break; }
      break;
    }
    case 'attack': {
      const mv = moveOf(f);
      const t = f.st;
      const inActive = t > mv.startup && t <= mv.startup + mv.active;
      if (mv.dashSpeed) {
        if (t === mv.startup + 1 && mv.seek) f.facing = Math.atan2(foe.x - f.x, foe.z - f.z);
        if (inActive) { f.vx = Math.sin(f.facing) * mv.dashSpeed; f.vz = Math.cos(f.facing) * mv.dashSpeed; f.invuln = Math.max(f.invuln, 2); }
        else { f.vx *= 0.6; f.vz *= 0.6; }
      } else if (mv.lunge && t <= mv.startup + 2) { f.vx = Math.sin(f.facing) * mv.lunge; f.vz = Math.cos(f.facing) * mv.lunge; }
      else if (f.grounded) { f.vx *= 0.75; f.vz *= 0.75; }
      if (inActive) {
        if (mv.proj) { if (t === mv.startup + 1) spawnProjectiles(s, f, foe, mv); }
        else {
          if (!mv.aoe && t === mv.startup + 1) s.events.push({type: 'active', who: f.idx, move: f.move});
          // Store the active swing, even if a cancel queues the next attack below.
          strikes.push({f, foe, mv, facing: f.facing, moveHit: f.moveHit});
        }
        if (mv.aoe && t === mv.startup + 1) s.events.push({type: 'aoe', who: f.idx, r: mv.aoe, x: f.x, y: f.y, z: f.z, asc: f.asc > 0});
        if (t === mv.startup + 1) breakCratesNear(s, f, mv);
      }
      if (mv.next && t >= mv.startup + mv.cancel && f.buf === 'light' && f.moveHit.length) { f.buf = null; startMove(s, f, mv.next, foe); break; }
      if (mv.next && t >= mv.startup + mv.active && t <= mv.startup + mv.active + 8 && f.buf === 'light') { f.buf = null; startMove(s, f, mv.next, foe); break; }
      if (f.move === 'A' && f.grounded && t > 2) { setState(f, 'land'); f.move = null; break; }
      if (t >= mv.startup + mv.active + mv.recovery) { f.move = null; f.ult = false; setState(f, f.grounded ? 'idle' : 'fall'); }
      break;
    }
    case 'dash': {
      const sp = 13 * (1 - f.st / 18) + 3;
      f.vx = Math.sin(f.dashA) * sp;
      f.vz = Math.cos(f.dashA) * sp;
      if (f.grounded) f.facing = f.dashA;
      if (f.st >= 14) setState(f, f.grounded ? 'idle' : 'fall');
      break;
    }
    case 'hit': f.vx *= 0.88; f.vz *= 0.88; if (f.st >= f.stun) setState(f, f.grounded ? 'idle' : 'fall'); break;
    case 'trapped': f.vx = f.vz = 0; if (f.st >= f.trapped) { setState(f, 'knockdown'); } break;
    case 'knockdown':
      f.vx *= f.grounded ? 0.85 : 0.99; f.vz *= f.grounded ? 0.85 : 0.99;
      if (f.hp <= 0 && f.grounded && f.st > 20) { setState(f, 'ko'); break; }
      if (f.st >= 48 && f.grounded) { setState(f, 'getup'); f.invuln = 30; }
      break;
    case 'getup': if (f.st >= 20) setState(f, 'idle'); break;
    case 'land': f.vx *= 0.7; f.vz *= 0.7; if (f.st >= 6) setState(f, 'idle'); break;
    case 'pickup': {
      if (f.st === 8) {
        const o = s.objects.find((q) => q.id === f.target && q.state === 'rest');
        if (o) { o.state = 'held'; o.holder = f.idx; f.held = o.id; s.events.push({type: 'pickup', who: f.idx, kind: o.kind}); }
      }
      if (f.st >= 14) setState(f, 'idle');
      break;
    }
    case 'throw': {
      if (f.st === 5) {
        const o = s.objects.find((q) => q.id === f.held);
        const d = hyp(foe.x - f.x, foe.z - f.z);
        if (d < 14 && foe.state !== 'ko') f.facing = Math.atan2(foe.x - f.x, foe.z - f.z);
        if (o) {
          o.state = 'thrown'; o.holder = -1; o.thrower = f.idx;
          o.vx = Math.sin(f.facing) * 17; o.vz = Math.cos(f.facing) * 17; o.vy = 3.5 + Math.max(0, (foe.y - f.y)) * 0.8;
          o.y = f.y + 1.9;
          s.events.push({type: 'throw', who: f.idx, kind: o.kind});
        }
        f.held = -1;
      }
      if (f.st >= 14) setState(f, 'idle');
      break;
    }
    case 'transform':
      if (f.st >= 40) { f.asc = ASC_FRAMES; f.res = 100; setState(f, 'idle'); s.events.push({type: 'ascend', who: f.idx, name: FIGHTERS[f.char].ascendant}); }
      break;
    case 'ko': f.vx *= 0.8; f.vz *= 0.8; break;
    case 'victory': f.vx = f.vz = 0; break;
  }
  physics(s, f);
}

function setState2(f, st) { if (f.state !== st) setState(f, st); }

function breakCratesNear(s, f, mv) {
  if (!mv.kd && !mv.aoe) return;
  const reach = mv.aoe || mv.reach;
  for (const o of s.objects) {
    if (o.state !== 'rest' || o.kind !== 'crate') continue;
    if (hyp(o.x - f.x, o.z - f.z) < reach + 0.5 && Math.abs(o.y - f.y) < 1.2) breakObject(s, o);
  }
}

function physics(s, f) {
  const L = s.layout;
  const wasGrounded = f.grounded;
  f.x += f.vx * DT;
  f.z += f.vz * DT;
  f.blocked = false;
  blockers(L, f);
  const g = groundAt(L, f.x, f.z, f.y);
  if (f.grounded && f.y - g > 0.05 && f.y - g < 0.6 && f.vy <= 0 && f.state !== 'knockdown') {
    // stepped off a ledge: start falling
    f.grounded = false;
  }
  if (!f.grounded || f.y > g) {
    f.grounded = false;
    if (!(f.state === 'trapped')) f.vy -= GRAVITY * DT;
    f.y += f.vy * DT;
    if (f.y <= g && f.vy <= 0) {
      f.y = g; f.vy = 0; f.grounded = true; f.airUsed = false;
      if (['jump', 'fall'].includes(f.state)) { setState(f, 'land'); s.events.push({type: 'land', who: f.idx}); }
    }
  } else { f.y = g; f.vy = 0; f.grounded = true; f.airUsed = false; }
  if (f.y < L.killY) { f.x = L.spawns[f.idx][0]; f.z = L.spawns[f.idx][2]; f.y = 3; f.vy = 0; f.hp = Math.max(0, f.hp - 10); }
  // launch pads (Ley Springs)
  if (f.grounded && f.padCd === 0 && f.y < 0.2 && f.state !== 'ko') {
    for (const p of L.launchPads) {
      if (hyp(f.x - p.x, f.z - p.z) < p.r) {
        f.vy = p.vy; f.grounded = false; f.padCd = 30; if (!BUSY.has(f.state)) setState(f, 'jump');
        s.events.push({type: 'launch', who: f.idx, x: p.x, z: p.z});
      }
    }
  }
  // fighter-fighter separation
  if (wasGrounded === undefined) return;
}

function separate(a, b) {
  const dx = b.x - a.x, dz = b.z - a.z, d = hyp(dx, dz), min = RADIUS * 2;
  if (d < min && Math.abs(a.y - b.y) < 1.5) {
    const push = (min - d) / 2, nx = d > 1e-6 ? dx / d : 1, nz = d > 1e-6 ? dz / d : 0;
    a.x -= nx * push; a.z -= nz * push; b.x += nx * push; b.z += nz * push;
  }
}

// ------------------------------------------------------------------ objects, projectiles, fragments
function breakObject(s, o) {
  if (o.kind === 'urn') {
    s.events.push({type: 'explode', x: o.x, y: o.y + 0.5, z: o.z});
    const blast = {dmg: 12, kb: 10, kby: 6, kd: true, stun: 0};
    for (const f of s.fighters) {
      if (hyp(f.x - o.x, f.z - o.z) < 2.6 && Math.abs(f.y - o.y) < 2) tryDamage(s, o.thrower >= 0 ? s.fighters[o.thrower] : null, f, blast, o.x, o.z, true);
    }
  } else s.events.push({type: 'break', kind: o.kind, x: o.x, y: o.y + 0.45, z: o.z});
  o.state = 'broken'; o.respawn = 8 * TICK; o.holder = -1; o.thrower = -1;
}

function updateObjects(s) {
  const L = s.layout;
  for (const o of s.objects) {
    if (o.state === 'broken') {
      if (--o.respawn <= 0) { Object.assign(o, {x: o.home[0], y: o.home[1], z: o.home[2], vx: 0, vy: 0, vz: 0, state: 'rest'}); s.events.push({type: 'respawn', kind: o.kind}); }
      continue;
    }
    if (o.state === 'held') {
      const h = s.fighters[o.holder];
      if (!h || h.held !== o.id) { o.state = 'thrown'; o.thrower = -1; continue; }
      o.x = h.x; o.y = h.y + 1.95; o.z = h.z;
      continue;
    }
    if (o.state === 'thrown') {
      o.vy -= GRAVITY * DT;
      o.x += o.vx * DT; o.y += o.vy * DT; o.z += o.vz * DT;
      let impact = false;
      for (const f of s.fighters) {
        if (f.idx === o.thrower || f.state === 'ko') continue;
        if (o.thrower >= 0 && hyp(f.x - o.x, f.z - o.z) < 0.95 && o.y > f.y - 0.3 && o.y < f.y + 2.1) {
          if (o.kind === 'crate') tryDamage(s, s.fighters[o.thrower], f, {dmg: 14, kb: 9, kby: 5, kd: true, stun: 0}, o.x - o.vx * .05, o.z - o.vz * .05, true);
          impact = true;
        }
      }
      const probe = {x: o.x, y: o.y, z: o.z, blocked: false};
      blockers(L, probe);
      const g = groundAt(L, o.x, o.z, o.y);
      if (probe.blocked) impact = true;
      if (o.y <= g) {
        o.y = g;
        if (o.thrower >= 0 || Math.abs(o.vy) > 6) impact = true;
        else { o.state = 'rest'; o.vx = o.vz = o.vy = 0; }
      }
      if (o.y < L.killY) impact = true;
      if (impact) breakObject(s, o);
    }
  }
}

function updateProjectiles(s) {
  const L = s.layout;
  s.projectiles = s.projectiles.filter((p) => {
    const foe = s.fighters[1 - p.owner];
    if (p.homing && foe.state !== 'ko') {
      const want = Math.atan2(foe.x - p.x, foe.z - p.z), cur = Math.atan2(p.vx, p.vz);
      const a = cur + clamp(wrapAngle(want - cur), -p.homing, p.homing);
      p.vx = Math.sin(a) * p.speed; p.vz = Math.cos(a) * p.speed;
    }
    p.x += p.vx * DT; p.z += p.vz * DT;
    const ty = foe.y + 1.1;
    if (p.homing) p.y += clamp(ty - p.y, -0.06, 0.06);
    if (--p.life <= 0) { s.events.push({type: 'fizzle', x: p.x, y: p.y, z: p.z, kind: p.kind}); return false; }
    if (hyp(foe.x - p.x, foe.z - p.z) < p.r + RADIUS && p.y > foe.y - 0.2 && p.y < foe.y + 2.1 && foe.invuln === 0 && foe.state !== 'ko') {
      tryDamage(s, s.fighters[p.owner], foe, p.mv.proj.trap ? Object.assign({}, p.mv, {dmg: p.mv.proj.dmg, trap: p.mv.proj.trap, kb: 0}) : Object.assign({}, p.mv, {dmg: p.mv.proj.dmg, kb: 5, kby: 1, stun: 20}), p.x - p.vx * .05, p.z - p.vz * .05, true);
      return false;
    }
    const probe = {x: p.x, y: p.y, z: p.z, blocked: false};
    blockers(L, probe);
    if (probe.blocked) { s.events.push({type: 'fizzle', x: p.x, y: p.y, z: p.z, kind: p.kind}); return false; }
    for (const o of s.objects) {
      if (o.state === 'rest' && hyp(o.x - p.x, o.z - p.z) < 0.7 && p.y < o.y + 1) { o.thrower = p.owner; breakObject(s, o); return false; }
    }
    return true;
  });
}

function updateFragments(s) {
  const L = s.layout;
  if (s.phase === 'fight' && --s.fragT <= 0) {
    s.fragT = FRAG_EVERY;
    const any = s.fighters.some((f) => f.asc > 0);
    if (s.fragments.length < FRAG_MAX && !any) {
      const spots = L.fragmentSpots.filter((p) => !s.fragments.some((q) => hyp(q.x - p[0], q.z - p[2]) < 1));
      if (spots.length) {
        const p = spots[Math.floor(rand(s) * spots.length)];
        s.fragments.push({id: s.nextId++, x: p[0], y: p[1] + 0.9, z: p[2], vy: 0, value: FRAG_VALUE, age: 0});
        s.events.push({type: 'fragment', x: p[0], y: p[1] + 0.9, z: p[2]});
      }
    }
  }
  s.fragments = s.fragments.filter((q) => {
    q.age++;
    if (q.dropped) {
      q.vy -= GRAVITY * DT; q.y += q.vy * DT;
      const g = groundAt(L, q.x, q.z, q.y) + 0.9;
      if (q.y <= g) { q.y = g; q.vy = 0; q.dropped = false; }
    }
    if (q.age < 20) return true;
    // Only scheduled 34-point Archive fragments use nearest-player collection.
    // `dropped` tracks falling physics and clears on landing, not shard origin.
    const contest = L.id === ARCHIVE.id && !s.training && q.value === FRAG_VALUE;
    let winner = null, best = Infinity;
    for (const f of s.fighters) {
      if (f.state === 'ko' || f.state === 'knockdown' || f.asc > 0) continue;
      const dist = hyp(f.x - q.x, f.z - q.z);
      if (dist < 1.0 && q.y > f.y - 0.2 && q.y < f.y + 2.4 && dist < best - 0.000001) {
        winner = f; best = dist;
        // On an exact or near-exact tie, keep the earlier slot as before.
        if (!contest) break;
      }
    }
    if (winner) {
      winner.res = Math.min(100, winner.res + q.value);
      s.events.push({type: 'collect', who: winner.idx, x: q.x, y: q.y, z: q.z, full: winner.res >= 100});
      return false;
    }
    return q.age < 30 * TICK;
  });
}

// ------------------------------------------------------------------ step
/** Advance one fixed tick. inputs = [code|object, code|object]. Returns state (mutated). */
export function step(s, inputs) {
  s.events = [];
  s.frame++;
  const ins = inputs.map((i) => (typeof i === 'number' ? decodeInput(i) : decodeInput(encodeInput(i))));
  if (s.phase === 'intro') { if (--s.phaseT <= 0) { s.phase = 'fight'; s.events.push({type: 'fight', round: s.round}); } }
  else if (s.phase === 'fight' && !s.training) { if (--s.timer <= 0) endRound(s, 'time'); }
  else if (s.phase === 'roundEnd') { if (--s.phaseT <= 0) { if (s.winner >= 0) { s.phase = 'matchEnd'; s.events.push({type: 'match', winner: s.winner}); } else { s.round++; resetRound(s); s.events.push({type: 'round', round: s.round}); } } }
  const [a, b] = s.fighters;
  // Resolve both defensive inputs before either fighter's melee can connect.
  // Equal-tick swings trade, and P2 has the same parry window as P1.
  const strikes = [];
  updateFighter(s, a, b, ins[0], a.prev, strikes);
  updateFighter(s, b, a, ins[1], b.prev, strikes);
  for (const swing of strikes) meleeHits(s, swing);
  a.prev = encodeInput(ins[0]) >> 10;
  b.prev = encodeInput(ins[1]) >> 10;
  separate(a, b);
  updateObjects(s);
  updateProjectiles(s);
  updateFragments(s);
  if (s.training) for (const f of s.fighters) if (f.state === 'idle' && f.st > 90) { f.hp = FIGHTERS[f.char].hp; if (f.idx === 1) f.res = 0; }
  if (s.phase === 'fight') {
    const ko = s.fighters.filter((f) => f.state === 'ko' || (f.hp <= 0 && f.state !== 'knockdown'));
    if (ko.length) endRound(s, 'ko');
    else if (s.sentinel) tickSentinel(s.sentinel,s.phase,s.fighters,s.events);
  }
  return s;
}

function endRound(s, why) {
  const [a, b] = s.fighters;
  let w = -1;
  if (a.hp > b.hp) w = 0; else if (b.hp > a.hp) w = 1;
  s.roundWinner = w;
  if (w >= 0) { s.fighters[w].wins++; setState(s.fighters[w], 'victory'); }
  for (const f of s.fighters) if (f.hp <= 0) { setState(f, 'ko'); f.hp = 0; }
  s.phase = 'roundEnd';
  s.phaseT = 150;
  if (w >= 0 && s.fighters[w].wins >= s.rounds) s.winner = w;
  else if (s.round >= s.rounds * 2 + 1) s.winner = a.wins >= b.wins ? 0 : 1;
  s.events.push({type: 'roundEnd', winner: w, why});
}

// ------------------------------------------------------------------ snapshots
export function snapshot(s) {
  return JSON.parse(JSON.stringify({...s, ...(s.sentinel ? {stageId:s.layout.id} : {}), layout:undefined, events:[]}));
}
export function restore(snap, layout = snap.stageId === ARCHIVE.id ? ARCHIVE : SANCTUM) {
  if (snap.stageId && snap.stageId !== layout.id) throw new Error('Snapshot stage mismatch');
  return {...JSON.parse(JSON.stringify(snap)),layout};
}

/** FNV-1a hash over rounded authoritative state, for replay and desync checks. */
export function hashState(s) {
  let h = 0x811c9dc5;
  const mix = (v) => {
    const n = Math.round(v * 1000) | 0;
    for (let k = 0; k < 4; k++) { h ^= (n >>> (k * 8)) & 255; h = Math.imul(h, 16777619); }
  };
  mix(s.frame); mix(s.timer); mix(s.rnd);
  if (s.sentinel) { for (const ch of s.layout.id) mix(ch.charCodeAt(0)); sentinelHashFields(s.sentinel).forEach(mix); }
  for (const f of s.fighters) [f.x, f.y, f.z, f.vx, f.vy, f.vz, f.facing, f.hp, f.res, f.asc, f.st, f.held, f.wins].forEach(mix);
  for (const o of s.objects) [o.x, o.y, o.z, o.respawn].forEach(mix);
  for (const p of s.projectiles) [p.x, p.z, p.life].forEach(mix);
  for (const q of s.fragments) [q.x, q.y, q.z].forEach(mix);
  return (h >>> 0).toString(16).padStart(8, '0');
}

/** Animation request for renderers: which Blender action to show and its progress. */
export function animFor(f) {
  const mv = f.move ? FIGHTERS[f.char].moves[f.move] : null;
  switch (f.state) {
    case 'attack': return {clip: mv.anim, t: Math.min(1, f.st / (mv.startup + mv.active + mv.recovery)), loop: false};
    case 'run': return {clip: f.held >= 0 ? 'Carry' : 'Run', loop: true};
    case 'idle': return {clip: f.held >= 0 ? 'Carry' : (f.asc > 0 ? 'AscIdle' : 'Idle'), loop: true, still: f.held >= 0};
    case 'jump': return {clip: 'Jump', t: Math.min(1, f.st / 20), loop: false};
    case 'fall': return {clip: 'Fall', loop: true};
    case 'land': return {clip: 'Land', t: f.st / 6, loop: false};
    case 'dash': return {clip: 'Dash', t: f.st / 14, loop: false};
    case 'guard': return {clip: 'Guard', loop: true};
    case 'hit': return {clip: 'Hit', t: Math.min(1, f.st / Math.max(8, f.stun)), loop: false};
    case 'trapped': return {clip: 'Hit', t: 0.3, loop: false};
    case 'knockdown': return {clip: 'Knockdown', t: Math.min(1, f.st / 30), loop: false};
    case 'getup': return {clip: 'GetUp', t: f.st / 20, loop: false};
    case 'pickup': return {clip: 'Pickup', t: f.st / 14, loop: false};
    case 'throw': return {clip: 'Throw', t: f.st / 14, loop: false};
    case 'transform': return {clip: 'Transform', t: f.st / 40, loop: false};
    case 'ko': return {clip: 'KO', t: Math.min(1, f.st / 40), loop: false};
    case 'victory': return {clip: 'Victory', loop: true};
    default: return {clip: 'Idle', loop: true};
  }
}
