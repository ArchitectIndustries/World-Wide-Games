'use strict';
// Actual inline controller + shared remap helper, deterministic DOM/clock doubles.
// No rendering/browser claim. Run: node --test tests/qa-regression/orbit-input-lifecycle.test.cjs
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../../games/orbit-breaker/index.html'),'utf8');
const input=fs.readFileSync(path.join(__dirname,'../../assets/wwg-input.js'),'utf8');
const controller=html.match(/<script>([\s\S]*?)<\/script>/)[1];
function boot(){
 const listeners=new Map(),elements=new Map(),ctx=new Proxy({}, {get(o,k){return o[k]??(()=>{})}});let now=1000;
 const node=()=>({style:{},classList:{add(){},remove(){}},getContext:()=>ctx,addEventListener(){},focus(){}});
 const document={getElementById(id){if(!elements.has(id))elements.set(id,node());return elements.get(id)},querySelectorAll(){return[]}};
 const localStorage={getItem(){return null},setItem(){}},window={localStorage};
 new Function('window','localStorage',input)(window,localStorage);
 const api=new Function('document','window','localStorage','parent','performance','navigator','addEventListener','requestAnimationFrame','setTimeout','innerWidth','innerHeight','devicePixelRatio',controller+
 '\nreturn {read(){return {paused,score,over,x:player.x,v:player.v,right:!!keys.right,primary:!!keys.primary,shots:shots.length}},loop,openHelp,closeHelp,fixture(s){if(s.score!==undefined)score=s.score;if(s.over!==undefined)over=s.over;}};'
 )(document,window,localStorage,{postMessage(){}},{now:()=>now},{getGamepads:()=>[]},(name,fn)=>listeners.set(name,fn),()=>{},()=>{},800,600,1);
 function key(code,repeat=false,kind='keydown'){let prevented=false;listeners.get(kind)({code,repeat,preventDefault(){prevented=true}});return prevented}
 return {api,down:key,up:code=>key(code,false,'keyup'),blur:()=>listeners.get('blur')(),step(ms=200){now+=ms;api.loop(now)}};
}
test('holding pause does not toggle it repeatedly',()=>{const a=boot();a.down('KeyP');assert.equal(a.api.read().paused,true);assert.equal(a.down('KeyP',true),true);assert.equal(a.api.read().paused,true);a.up('KeyP');a.down('KeyP');assert.equal(a.api.read().paused,false)});
test('holding restart cannot reset a subsequent score',()=>{const a=boot();a.down('KeyR');a.api.fixture({score:42});a.down('KeyR',true);assert.equal(a.api.read().score,42);a.up('KeyR');a.down('KeyR');assert.equal(a.api.read().score,0)});
test('pause and resume clear movement and inertia; fresh movement still works',()=>{const a=boot();a.down('ArrowRight');a.step();assert.ok(a.api.read().v>0);a.down('KeyP');a.up('KeyP');a.down('KeyP');assert.equal(a.api.read().right,false);assert.equal(a.api.read().v,0);a.down('ArrowRight',true);assert.equal(a.api.read().right,false);a.up('ArrowRight');a.down('ArrowRight');a.step();assert.ok(a.api.read().v>0)});
test('blur prevents stale repeat movement and firing',()=>{const a=boot();a.down('ArrowRight');a.down('Space');a.step();a.blur();assert.equal(a.api.read().v,0);const count=a.api.read().shots;a.down('ArrowRight',true);a.down('Space',true);assert.equal(a.api.read().right,false);assert.equal(a.api.read().primary,false);assert.equal(a.api.read().shots,count);a.up('Space');a.down('Space');assert.equal(a.api.read().primary,true)});
test('fire-to-retry requires a fresh press before firing in the new run',()=>{const a=boot();a.api.fixture({over:true});a.down('Space');assert.equal(a.api.read().over,false);assert.equal(a.api.read().primary,false);a.step();a.down('Space',true);assert.equal(a.api.read().shots,0);a.up('Space');a.down('Space');assert.equal(a.api.read().shots,1)});
test('guide dismissal and ordinary continuous movement/fire retain their behavior',()=>{const a=boot();a.down('ArrowRight');a.api.openHelp();a.api.closeHelp();a.down('ArrowRight',true);assert.equal(a.api.read().right,false);a.up('ArrowRight');a.down('ArrowRight');a.down('Space');a.step();assert.ok(a.api.read().v>0);assert.ok(a.api.read().shots>0);a.up('ArrowRight');a.up('Space');assert.equal(a.api.read().right,false);assert.equal(a.api.read().primary,false)});
