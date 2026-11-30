'use strict';
// DOM/game-logic harness: verifies the actual controller, not a browser rendering.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = readFileSync(path.join(__dirname,'../../games/astral-menagerie/index.html'),'utf8');
const controller = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/gi)].at(-1)?.[1];
assert.ok(controller && controller.includes('function update(dt)'));

function setup() {
  const events = new Map(), nodes = new Map();
  function node(key) {
    if (!nodes.has(key)) {
      const set = new Set();
      nodes.set(key, {
        dataset:{}, textContent:'', innerHTML:'', style:{},
        classList:{add(s){set.add(s)},remove(s){set.delete(s)},contains(s){return set.has(s)}},
        getContext(){return null}
      });
    }
    return nodes.get(key);
  }
  const env = {
    document:{querySelector:node,getElementById:node,querySelectorAll(){return []},
      addEventListener(n,fn){events.set('document:'+n,fn)},hidden:false},
    performance:{now:()=>50},localStorage:{getItem:()=>null,setItem(){}},
    location:{reload(){}},parent:{postMessage(){}},requestAnimationFrame(){},
    addEventListener(n,fn){events.set(n,fn)},
    WWGInput:{is(e,a){return ({ArrowRight:'right',ArrowLeft:'left',ArrowUp:'up',ArrowDown:'down',Space:'primary'})[e.code]===a}},
    console
  };
  vm.createContext(env);
  const expose = "globalThis.audit={choose(){state.party=[creature(0,5)];closeOverlay()},get(){return {x:state.x,keys:{...keys},open:isOverlayOpen(),hp:battle?.wild?.hp}},right(){action('right',true)},step(dt){update(dt)},guide(){showGuide()},close(){closeOverlay()},battle(){startBattle('wild')},attack(){action('primary',true)}};";
  vm.runInContext(controller + '\n' + expose,env,{timeout:2000});
  return {...env,events,a:env.audit};
}

test('starter and guide overlays block movement and clear held input',()=>{
 const {a}=setup();const x=a.get().x;
 assert.equal(a.get().open,true);
 a.right();a.step(.5);assert.equal(a.get().x,x);
 a.choose();a.right();a.step(.1);assert.ok(a.get().x>x);
 a.guide();const p=a.get().x;a.step(.5);assert.equal(a.get().x,p);
 a.close();a.step(.5);assert.equal(a.get().x,p,'held movement cannot resume');
 a.right();a.step(.1);assert.ok(a.get().x>p,'fresh input still works');
});

test('blur and hidden-page transition clear sticky movement',()=>{
 const {a,events,document}=setup();a.choose();a.right();
 events.get('blur')();const p=a.get().x;a.step(.5);assert.equal(a.get().x,p);
 a.right();document.hidden=true;
 events.get('document:visibilitychange')();a.step(.5);
 assert.equal(a.get().x,p);assert.equal(a.get().keys.right,undefined);
});

test('guide cannot hide damage from player inputs in battle',()=>{
 const {a}=setup();a.choose();a.battle();const hp=a.get().hp;
 assert.ok(hp>0);a.guide();a.attack();assert.equal(a.get().hp,hp);
});

test('Escape closes guide but not mandatory starter choice',()=>{
 const {a,events}=setup();const esc={code:'Escape',preventDefault(){}};
 events.get('keydown')(esc);assert.equal(a.get().open,true);
 a.choose();a.guide();events.get('keydown')(esc);
 assert.equal(a.get().open,false);
});