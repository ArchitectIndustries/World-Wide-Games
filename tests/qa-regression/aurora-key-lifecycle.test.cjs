'use strict';
// Execute the shipped input callbacks and input mapping in a deterministic VM.
// Lifecycle calls are modeled; this is not a browser or physics playthrough.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = readFileSync(path.join(__dirname, '../../games/aurora-hockey/game.js'), 'utf8');
const start = source.indexOf('const directional = new Set(');
const end = source.indexOf('function showToast(', start);
assert.ok(start >= 0 && end > start, 'input controller not found');
const controller = source.slice(start, end);
function setup(mode = 'cpu') {
  const events = new Map();
  const env = {
    window: { addEventListener: (name, fn) => events.set(name, fn) },
    document: { hidden: false, addEventListener: (name, fn) => events.set(name, fn) },
    HTMLElement: class {}, view: 'play', match: { mode }, keys: new Set(),
    pointerTargets: [null, null], lastFrame: 0,
    clearInput() { env.keys.clear(); env.pointerTargets.fill(null); },
    pauseMatch() { env.clearInput(); env.view = 'paused'; },
    resumeMatch() { env.clearInput(); env.view = 'play'; },
    startMatch() { env.clearInput(); env.view = 'play'; env.restarts++; },
    restarts: 0,
  };
  vm.createContext(env);
  vm.runInContext(controller, env, { timeout: 1000 });
  return {
    env, down(code, repeat = false) { const e = { code, repeat, preventDefault() { this.prevented = true; } }; events.get('keydown')(e); return e; },
    up(code) { events.get('keyup')({ code }); },
    blur() { events.get('blur')(); },
    hide() { env.document.hidden = true; events.get('visibilitychange')(); env.document.hidden = false; },
    inputs() { return JSON.parse(JSON.stringify(env.getInputs())); },
  };
}
test('held arrows cannot revive motion after pause and resume', () => {
  const h = setup(); h.down('ArrowRight'); h.down('KeyP'); h.down('KeyP');
  assert.equal(h.env.view, 'play');
  assert.equal(h.down('ArrowRight', true).prevented, true);
  assert.equal(h.inputs()[0], null);
  h.up('ArrowRight'); h.down('ArrowRight'); assert.deepEqual(h.inputs()[0], { dx: 1, dy: 0 });
});
test('held WASD cannot revive movement or erase pointer target after restart', () => {
  const h = setup(); h.down('KeyW'); h.down('KeyR');
  h.env.pointerTargets[0] = { x: 250, y: 600 };
  h.down('KeyW', true); assert.deepEqual(h.inputs()[0], { x: 250, y: 600 });
  h.up('KeyW'); h.down('KeyW'); assert.deepEqual(h.inputs()[0], { dx: 0, dy: -1 });
});
test('local coral remains neutral after blur or hidden-page pause', () => {
  for (const interrupt of ['blur', 'hide']) {
    const h = setup('local'); h.down('KeyA'); h[interrupt](); h.down('KeyP');
    h.down('KeyA', true); assert.equal(h.inputs()[1], null);
    h.up('KeyA'); h.down('KeyA'); assert.deepEqual(h.inputs()[1], { dx: -1, dy: 0 });
  }
});
test('normal held movement and two-player release remain independent', () => {
  const h = setup('local'); h.down('ArrowRight'); h.down('KeyW'); h.down('ArrowRight', true);
  assert.deepEqual(h.inputs(), [{ dx: 1, dy: 0 }, { dx: 0, dy: -1 }]);
  h.up('ArrowRight'); assert.deepEqual(h.inputs(), [null, { dx: 0, dy: -1 }]);
  h.up('KeyW'); assert.deepEqual(h.inputs(), [null, null]);
  h.down('KeyR'); h.down('KeyR', true); assert.equal(h.env.restarts, 1);
});
