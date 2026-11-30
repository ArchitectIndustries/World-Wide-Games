'use strict';
// PR #6: exercise the private controller in a deterministic isolated test VM,
// without restoring a production debug API. This is logic QA, not browser QA.
const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {resolve} = require('node:path');
const vm = require('node:vm');
const html = readFileSync(resolve(__dirname, '../games/aetherfoil-circuit/index.html'), 'utf8');
const controllers = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script\s*>/gi)]
  .map(m => m[1]).filter(s => s.includes('function resolveAttack('));
assert.equal(controllers.length, 1, 'expected exactly one duel controller');
const controller = controllers[0], DT = 1/60;

function setup() {
  const nodes = new Map(), data = new Map();
  const node = key => {
    if (!nodes.has(key)) {
      const classes = new Set();
      nodes.set(key, {style:{}, dataset:{}, textContent:'',
        getContext:()=>({}), getBoundingClientRect:()=>({width:960,height:540}),
        focus(){}, addEventListener(){},
        classList:{add:x=>classes.add(x),remove:x=>classes.delete(x),contains:x=>classes.has(x)}});
    }
    return nodes.get(key);
  };
  const sandbox = {
    window:{}, document:{getElementById:node,querySelector:node,querySelectorAll:()=>[],
      addEventListener(){},hidden:false},
    localStorage:{getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)},
    location:{search:'?muted=1'}, URLSearchParams, performance:{now:()=>0},devicePixelRatio:1,
    navigator:{getGamepads:()=>[]},parent:{postMessage(){}},addEventListener(){},requestAnimationFrame(){}
  };
  const tail = /\}\)\(\);\s*$/;
  assert.ok(tail.test(controller), 'controller closure changed; update test instrumentation');
  function hook() {
    window.__test = {
      start:restartCircuit, continueFlow, step,
      move(right){keys.right=right}, attack(){return attack(player,true)},
      state(){return {ps,rs,phase,boutIndex,parries,campaignScore,exchangeDelay,exchangeResetIn,
        rankedRun,chainWins,player:{...player},rival:{...rival}}},
      stage(){
        Object.assign(player,{x:350,vx:0,attack:.2,attackResolved:false,parry:0,hitstun:0});
        Object.assign(rival,{x:440,vx:0,attack:.2,attackResolved:false,parry:0,hitstun:0});
      },
      rearmLate(side){
        const f=side==='player'?player:rival,d=f===player?rival:player;
        f.attack=.2; f.attackResolved=false; d.parry=.2;
      },
      resolve(side){if(side==='player')resolveAttack(player,rival,true);else resolveAttack(rival,player,false)}
    };
  }
  vm.runInNewContext(controller.replace(tail,()=> '('+hook.toString()+')();\n})();'),sandbox,{timeout:2000});
  return sandbox.window.__test;
}
function ticks(a,n){for(let i=0;i<n;i++)a.step(DT)}
function score(a,side){const s=a.state();return side==='player'?s.ps:s.rs}
function ready(a){ticks(a,42);assert.equal(a.state().exchangeDelay,0)}
function resetAndReady(a){
  ticks(a,42);const s=a.state();
  assert.equal(s.exchangeResetIn,0,'halt must reset fighters');
  assert.equal(s.player.attack,0);assert.equal(s.rival.attack,0);ready(a);
}

for(const first of ['player','rival']){
  const second=first==='player'?'rival':'player';
  test(first+' touch cancels both lunges and the next exchange scores',()=>{
    const a=setup();a.start();ready(a);a.stage();a.resolve(first);
    assert.equal(score(a,first),1);assert.equal(score(a,second),0);
    const after=a.state();
    assert.ok(after.exchangeResetIn>0,'first touch opens the halt');
    assert.equal(after.player.attackResolved,true);assert.equal(after.rival.attackResolved,true);
    a.resolve(second);ticks(a,6);
    assert.equal(score(a,first),1);assert.equal(score(a,second),0,'late lunge cannot score');
    assert.equal(a.state().campaignScore,after.campaignScore);assert.equal(a.state().parries,after.parries);
    resetAndReady(a);
    assert.equal(a.attack(),true,'new attacks accepted after reset');
    a.stage();a.resolve(second);
    assert.equal(score(a,first),1);assert.equal(score(a,second),1,'next legal touch scores');
  });
  test(first+' touch rejects even a rearmed late strike/parry',()=>{
    const a=setup();a.start();ready(a);a.stage();a.resolve(first);const before=a.state();
    a.rearmLate(second);a.resolve(second);const after=a.state();
    assert.equal(after[second].attackResolved,false,'halt rejects resolution before strike/parry');
    assert.equal(after.ps,before.ps);assert.equal(after.rs,before.rs);
    assert.equal(after.parries,before.parries);assert.equal(after.campaignScore,before.campaignScore);
  });
}
test('third touch ends the bout without a second score and preserves ranked continuation',()=>{
  const a=setup();a.start();ready(a);
  for(let i=0;i<3;i++){
    a.stage();a.resolve('player');assert.equal(a.state().ps,i+1);
    a.resolve('rival');assert.equal(a.state().rs,0);
    if(i<2)resetAndReady(a);
  }
  const s=a.state();assert.equal(s.phase,'between-win');assert.equal(s.chainWins,1);
  assert.equal(s.rankedRun,true);a.continueFlow();
  const n=a.state();assert.equal(n.phase,'play');assert.equal(n.boutIndex,1);
  assert.equal(n.ps,0);assert.equal(n.rs,0);assert.equal(n.rankedRun,true);
});
for(const every of [3,7,11])for(const trade of [false,true]){
  test('seeded play: every='+every+', trade='+trade,()=>{
    const a=setup();a.start();let prev=a.state(),lastTouch=-Infinity,time=0,touches=0;
    for(let i=0;i<60*240;i++){
      const s=a.state();
      if(s.phase!=='play'){
        if(s.phase==='campaign')break;
        a.move(false);a.continueFlow();lastTouch=-Infinity;prev=a.state();continue;
      }
      const gap=s.rival.x-s.player.x;a.move(gap>150);
      if((gap<170&&i%every===0)||(trade&&s.rival.attack>0))a.attack();
      a.step(DT);time+=DT;const n=a.state();
      if(n.ps!==prev.ps||n.rs!==prev.rs){
        assert.equal((n.ps-prev.ps)+(n.rs-prev.rs),1,'one touch per step');
        assert.ok(time-lastTouch>=.65-1e-9,'no second touch during the 650ms halt');
        lastTouch=time;touches++;
      }
      prev=n;
    }
    assert.ok(touches>=3,'simulation must exercise real scoring');
  });
}
