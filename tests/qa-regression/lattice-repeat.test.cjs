'use strict';
// Focused event-handler regression. Actual source callbacks, modeled game actions;
// not browser rendering or a full gameplay simulation.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const html=fs.readFileSync(process.env.LATTICE_SOURCE||path.resolve(__dirname,'../../games/lattice-armada/index.html'),'utf8');
const clear=html.match(/^function clearHeld\(\)\{[^\n]+\}$/m)?.[0];
const handlers=html.match(/^addEventListener\('keydown',e=>.*?addEventListener\('keyup',e=>keys\[e.code\]=false\);$/m)?.[0];
assert.ok(clear&&handlers,'actual Lattice input handlers missing');
function boot(){
 const events={},calls={reset:0,start:[],pause:0,burst:0},env={calls,keys:{},focusPaused:false,gpPrevBurst:false,gpPrevStart:false,gpNeedsNeutral:false,meta:{bestSector:2},st:{},MAP:{secondary:'KeyE'},IN:{is:(e,a)=>({KeyW:'up',KeyA:'left',KeyD:'right',KeyS:'down',Space:'primary',KeyE:'secondary'})[e.code]===a},addEventListener:(n,f)=>events[n]=f,reset:()=>calls.reset++,start:n=>calls.start.push(n),fresh:n=>({sector:n}),togglePause:()=>calls.pause++,burst:()=>calls.burst++};
 vm.createContext(env);vm.runInContext(clear+'\n'+handlers,env);
 function key(code,repeat=false,type='keydown'){let prevented=false;events[type]({code,repeat,preventDefault(){prevented=true}});return prevented}
 return {env,calls,key,clear:()=>vm.runInContext('clearHeld()',env)};
}
test('holding restart triggers only one restart',()=>{const r=boot();r.key('KeyR');for(let i=0;i<30;i++)r.key('KeyR',true);assert.equal(r.calls.reset,1)});
test('holding an unlocked sector hotkey starts once; locked sector stays locked',()=>{const r=boot();r.key('Digit2');r.key('Digit2',true);r.key('Digit3');assert.deepEqual(r.calls.start,[1])});
test('repeat cannot revive movement after focus or pause clears held input',()=>{const r=boot();r.key('KeyW');assert.equal(r.env.keys.KeyW,true);r.clear();r.env.focusPaused=true;r.key('KeyW',true);r.env.focusPaused=false;assert.equal(r.key('KeyW',true),true);assert.equal(r.env.keys.KeyW,undefined);r.key('KeyW',false,'keyup');r.key('KeyW');assert.equal(r.env.keys.KeyW,true)});
test('repeat cannot revive firing after interruption',()=>{const r=boot();r.key('Space');r.clear();r.key('Space',true);assert.equal(r.env.keys.Space,undefined)});
test('ordinary held movement remains held until release; fresh commands still work',()=>{const r=boot();assert.equal(r.key('ArrowRight'),true);assert.equal(r.key('ArrowRight',true),true);assert.equal(r.env.keys.ArrowRight,true);r.key('ArrowRight',false,'keyup');assert.equal(r.env.keys.ArrowRight,false);r.key('KeyP');r.key('KeyP',true);r.key('KeyE');r.key('KeyE',true);assert.equal(r.calls.pause,1);assert.equal(r.calls.burst,1)});
