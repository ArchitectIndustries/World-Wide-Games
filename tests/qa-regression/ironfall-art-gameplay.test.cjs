const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const base=path.resolve(__dirname,'../../games/ironfall-frontier');
const art=fs.readFileSync(path.join(base,'art.js'),'utf8');
const game=fs.readFileSync(path.join(base,'game.js'),'utf8');
// This mock verifies geometry and simulation wiring, not GPU compilation or browser visuals.
function harness(){
  const win={};new Function('window',art)(win);
  const calls={draw:0,invalid:0};
  const gl=new Proxy({getShaderParameter:()=>true,getProgramParameter:()=>true,getAttribLocation:(_,name)=>name==='a'?0:1,getUniformLocation:(_,name)=>name,drawArrays:(_,__,count)=>{calls.draw++;if(!(count>0&&count%3===0))calls.invalid++;},uniform3fv:(_,v)=>{if(v.length!==3||!v.every(Number.isFinite))calls.invalid++;},uniform1f:(_,v)=>{if(!Number.isFinite(v))calls.invalid++;}},{get:(o,k)=>k in o?o[k]:typeof k==='string'&&k===k.toUpperCase()?1:()=>({})});
  const elems={};const el=id=>elems[id]??={hidden:false,textContent:'',focus(){},addEventListener(){},clientWidth:1280,clientHeight:720,getContext:()=>gl};
  const doc={getElementById:el,querySelectorAll:()=>[],addEventListener(){},hidden:false};
  // Expose private state only inside the test copy, never in the public runtime.
  const instrumented=game.replace(/\}\)\(\);\s*$/,'window.testAPI={reset,play,tick,pulse,render,free,routeTo,clearLine,cameraDistance,keys,interact,missionStage,panel,get gateLift(){return gateLift},get scrap(){return scrap},get scrapCount(){return scrapCount},get player(){return player},get drones(){return drones},get cores(){return cores},get mode(){return mode},get health(){return health},get stamina(){return stamina},get gait(){return gait}};})();');
  assert.notEqual(instrumented,game);
  new Function('window','document','matchMedia','addEventListener','requestAnimationFrame','cancelAnimationFrame','devicePixelRatio',instrumented)(win,doc,()=>({matches:false}),()=>{},()=>1,()=>{},1);
  return {api:win.testAPI,meshes:win.IronfallArt.meshes,calls};
}
test('every mesh has finite positions and unit normals',()=>{const {meshes}=harness();assert.equal(Object.keys(meshes).length,5);for(const v of Object.values(meshes)){assert.equal(v.length%18,0);assert.ok(v.length>0);for(let i=0;i<v.length;i+=6){assert.ok(v.slice(i,i+6).every(Number.isFinite));assert.ok(Math.abs(Math.hypot(v[i+3],v[i+4],v[i+5])-1)<1e-5);}}});
test('mock renderer receives finite uniforms and valid geometry counts',()=>{const {api,calls}=harness();api.play();api.render();assert.ok(calls.draw>100);assert.equal(calls.invalid,0);});
test('every initial core and enemy spawn is clear',()=>{const {api}=harness();assert.ok(api.cores.concat(api.drones).every(p=>api.free(p.x,p.z)));});
function openGate(api){api.player.x=api.panel.x;api.player.z=api.panel.z;assert.equal(api.interact(),true);for(let i=0;i<15;i++)api.tick(.05);assert.equal(api.gateLift,1);}
test('all core routes are reachable after repair',()=>{const {api}=harness();api.play();openGate(api);assert.ok(api.cores.every(p=>api.routeTo(api.player,p).length>0));});
test('Sentinel is mechanically distinct',()=>{const {api}=harness();assert.equal(api.drones.find(d=>d.kind==='sentinel').hp,4);assert.ok(api.drones.filter(d=>d.kind==='tracker').every(d=>d.hp===2));});
test('sprint advances player and consumes stamina',()=>{const {api}=harness();api.play();api.keys.add('w');api.keys.add('shift');for(let i=0;i<15;i++)api.tick(.05);assert.ok(api.stamina<100&&api.player.z<12&&api.gait>.5);});
test('idle animation settles when movement stops',()=>{const {api}=harness();api.play();api.keys.add('w');for(let i=0;i<15;i++)api.tick(.05);api.keys.clear();for(let i=0;i<20;i++)api.tick(.05);assert.ok(api.gait<.01);});
test('collecting all cores then extracting wins',()=>{const {api}=harness();api.play();openGate(api);for(const d of api.drones)d.hp=0;for(const c of api.cores){api.player.x=c.x;api.player.z=c.z;api.tick(.01);}api.player.x=0;api.player.z=14;api.tick(.01);assert.equal(api.mode,'won');});
test('early extraction never wins',()=>{const {api}=harness();api.play();api.player.x=0;api.player.z=14;api.tick(.01);assert.equal(api.mode,'play');});

test('closed gate prevents northern routes and remote interaction',()=>{const {api}=harness();api.play();assert.equal(api.interact(),false);assert.equal(api.free(0,-7),false);assert.equal(api.routeTo(api.player,api.cores[0]).length,0);assert.ok(api.routeTo(api.player,api.panel).length>0);});
test('gate remains solid until visibly clear',()=>{const {api}=harness();api.play();api.player.x=api.panel.x;api.player.z=api.panel.z;assert.equal(api.interact(),true);api.tick(.25);assert.equal(api.free(0,-7),false);for(let i=0;i<10;i++)api.tick(.05);assert.equal(api.free(0,-7),true);});
test('optional salvage positions are clear and accessible before opening',()=>{const {api}=harness();assert.ok(api.scrap.every(p=>api.free(p.x,p.z)&&api.routeTo(api.player,p).length>0));});
test('salvage can only be collected once and requires proximity',()=>{const {api}=harness();api.play();assert.equal(api.interact(),false);api.player.x=api.scrap[0].x;api.player.z=api.scrap[0].z;assert.equal(api.interact(),true);assert.equal(api.scrapCount,1);assert.equal(api.interact(),false);assert.equal(api.scrapCount,1);});
test('Sentinel blocks victory even if cores recovered',()=>{const {api}=harness();api.play();openGate(api);for(const c of api.cores)c.got=true;api.player.x=0;api.player.z=14;api.tick(.01);assert.equal(api.mode,'play');assert.equal(api.missionStage(),'DISABLE SENTINEL');});
test('reset restores gate and salvage',()=>{const {api}=harness();api.play();openGate(api);api.player.x=api.scrap[0].x;api.player.z=api.scrap[0].z;api.interact();api.reset();assert.equal(api.gateLift,0);assert.equal(api.scrapCount,0);assert.equal(api.free(0,-7),false);assert.ok(api.scrap.every(c=>!c.got));});
