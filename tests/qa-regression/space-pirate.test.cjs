const {test}=require('node:test'),assert=require('node:assert/strict');
const path=require('node:path'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../..');
const model=import(pathToFileURL(path.join(root,'games/space-pirate/model.js')).href);
const core=import(pathToFileURL(path.join(root,'assets/wwg-world-core.js')).href);
function near(s,n){s.player={x:n.x,z:n.z}}
function enter(m,s,kind){const n=m.AREAS[s.area].nodes.find(n=>n.kind===kind);near(s,n);m.interact(s)}
function launch(m){
 const s=m.newGame();near(s,m.AREAS.home.pad);m.interact(s);assert.equal(s.ship,false);
 for(const n of m.AREAS.home.nodes){near(s,n);m.interact(s)}
 near(s,m.AREAS.home.pad);m.interact(s);assert.equal(s.ship,true);assert.equal(s.fuel,6);m.interact(s);assert.equal(s.area,'moon');assert.equal(s.fuel,0);return s
}
function unlock(m,s){
 enter(m,s,'depot');assert.equal(s.fuel,0);
 enter(m,s,'relay');assert.equal(s.relay,false);
 enter(m,s,'cell');enter(m,s,'relay');assert.equal(s.relay,true);
 enter(m,s,'depot');assert.equal(s.fuel,0);
 near(s,s.enemy);m.fire(s);assert.equal(s.enemy.hp,30);m.fire(s);assert.equal(s.enemy.hp,30);m.step(s,.1,0,0);m.step(s,.1,0,0);m.step(s,.1,0,0);m.step(s,.1,0,0);m.fire(s);assert.equal(s.moonDefeated,true);
 enter(m,s,'depot');assert.equal(s.fuel,20);assert.equal(s.refueled,true);
}
test('starter resources are finite, recipe required, fuel reaches only moon',async()=>{
 const m=await model,s=m.newGame();m.travel(s,'rime');assert.equal(s.area,'home');
 const n=m.AREAS.home.nodes[0];near(s,n);m.interact(s);m.interact(s);assert.equal(s.inventory.ore,3);
 const launched=launch(m);assert.equal(launched.ship,true);assert.deepEqual(launched.inventory,{ore:0,alloy:0,crystal:0});assert.equal(launched.area,'moon');
});
test('moon power, combat and refuel gates; round-trip reserves prevent stranding',async()=>{
 const m=await model,s=launch(m);m.travel(s,'rime');assert.equal(s.area,'moon');
 unlock(m,s);m.travel(s,'rime');assert.equal(s.area,'moon');near(s,m.AREAS.moon.pad);m.travel(s,'rime');assert.equal(s.area,'rime');assert.equal(s.fuel,13);
 enter(m,s,'claim');assert.equal(s.claimed,false);enter(m,s,'survey');enter(m,s,'claim');assert.equal(s.claimed,true);
 near(s,m.AREAS.rime.pad);m.interact(s);assert.equal(s.area,'moon');assert.equal(s.fuel,6);
 m.travel(s,'vandal');assert.equal(s.area,'moon');enter(m,s,'depot');near(s,m.AREAS.moon.pad);m.travel(s,'vandal');assert.equal(s.area,'vandal');assert.equal(s.fuel,11);
 enter(m,s,'vault');assert.equal(s.raided,false);near(s,s.enemy);
 for(let i=0;i<3;i++){m.fire(s);for(let j=0;j<4;j++)m.step(s,.1,0,0)}
 assert.equal(s.vandalDefeated,true);enter(m,s,'vault');assert.equal(s.raided,true);near(s,m.AREAS.vandal.pad);m.interact(s);assert.equal(s.fuel,2);assert.equal(s.area,'moon');
});
test('checkpoints retain completed progression and reject malformed/impossible saves',async()=>{
 const m=await model,s=launch(m);unlock(m,s);near(s,m.AREAS.moon.pad);m.travel(s,'rime');enter(m,s,'survey');enter(m,s,'claim');
 const c=m.checkpoint(s),restored=m.restore(c);assert.deepEqual(m.checkpoint(restored),c);
 for(const bad of [{...c,fuel:0},{...c,ship:false},{...c,harvested:['ore-1','ore-1']},{...c,player:{x:99,z:0}},{...c,surveyed:false},null])assert.equal(m.restore(bad),null);
});
test('movement bounded, diagonal normalized, enemy recovery stays playable',async()=>{
 const m=await model,s=m.newGame();const before={...s.player};m.step(s,.1,1,1);assert.ok(Math.abs(Math.hypot(s.player.x-before.x,s.player.z-before.z)-.72)<1e-8);
 for(let i=0;i<200;i++)m.step(s,.1,1,0);assert.equal(s.player.x,m.LIMIT);
 const moon=launch(m);near(moon,moon.enemy);moon.invulnerable=0;moon.health=.1;assert.equal(m.step(moon,.1,0,0),'recovered');assert.deepEqual(moon.player,m.AREAS.moon.spawn);assert.equal(moon.health,100);assert.equal(moon.fuel,0);
});
test('reusable fixed-step clock, seed and storage boundaries',async()=>{
 const c=await core,clock=c.fixedClock();let count=0;clock.advance(100,()=>count++);assert.equal(count,6);clock.reset();assert.equal(clock.advance(0,()=>count++),0);
 assert.deepEqual(Array.from({length:4},c.seeded(12)),Array.from({length:4},c.seeded(12)));
 assert.deepEqual(c.movement(Infinity,NaN),{x:0,z:0});assert.equal(c.safeSave(null,'x',{}),false);assert.equal(c.safeLoad({getItem(){throw Error('blocked')}},'x'),null);
});

test('frontier debrief requires both objectives and a physical return to the depot, either route order; persists and accepts legacy saves',async()=>{
 const m=await model;
 for(const order of [['rime','vandal'],['vandal','rime']]){
  const s=launch(m);unlock(m,s);
  assert.equal(s.debriefed,false);
  for(const id of order){
   enter(m,s,'depot');near(s,m.AREAS.moon.pad);m.travel(s,id);
   if(id==='rime'){enter(m,s,'survey');enter(m,s,'claim')}
   else{near(s,s.enemy);for(let i=0;i<3;i++){m.fire(s);for(let j=0;j<4;j++)m.step(s,.1,0,0)}enter(m,s,'vault')}
   assert.equal(s.debriefed,false);near(s,m.AREAS[id].pad);m.interact(s);
   assert.equal(s.debriefed,false);
  }
  assert.match(m.objective(s),/file your expedition report/);
  assert.equal(m.restore({...m.checkpoint(s),claimed:false,debriefed:true}),null);
  const old=m.checkpoint(s);delete old.debriefed;assert.equal(m.restore(old).debriefed,false);
  enter(m,s,'depot');assert.equal(s.debriefed,true);assert.match(m.objective(s),/Expedition complete/);
  assert.match(m.missionSummary(s),/RIME IX: CLAIMED.*VANDAL: CACHE RECOVERED.*DEBRIEF: COMPLETE/);
  assert.equal(m.restore(m.checkpoint(s)).debriefed,true);
  const done=m.checkpoint(s);enter(m,s,'depot');assert.deepEqual(m.checkpoint(s),done);
  const revisit=m.restore(m.checkpoint(s));near(revisit,m.AREAS.moon.pad);m.travel(revisit,'vandal');
  assert.equal(revisit.area,'vandal');assert.equal(revisit.fuel,11);
  const vault=m.AREAS.vandal.nodes.find(n=>n.kind==='vault');near(revisit,vault);
  assert.equal(m.available(revisit,vault),false);assert.equal(revisit.enemy,null);
  const beforeRaid=m.checkpoint(revisit);m.interact(revisit);assert.deepEqual(m.checkpoint(revisit),beforeRaid);
  assert.deepEqual(m.checkpoint(m.restore(beforeRaid)),beforeRaid);
  near(revisit,m.AREAS.vandal.pad);m.interact(revisit);assert.equal(revisit.fuel,2);assert.equal(revisit.area,'moon');
  near(s,m.AREAS.moon.pad);m.travel(s,'rime');assert.equal(s.debriefed,true);assert.equal(m.restore(m.checkpoint(s)).debriefed,true);
 }
});

test('Rime thermal shelters create a survivable walking route and recover stranded explorers without losing claims or fuel',async()=>{
 const m=await model,s=launch(m);unlock(m,s);near(s,m.AREAS.moon.pad);m.travel(s,'rime');
 const {pad,nodes}=m.AREAS.rime, survey=nodes.find(n=>n.kind==='survey'),claim=nodes.find(n=>n.kind==='claim');
 const walk=(target)=>{for(let i=0;i<200&&Math.hypot(target.x-s.player.x,target.z-s.player.z)>.25;i++){const dx=target.x-s.player.x,dz=target.z-s.player.z,d=Math.hypot(dx,dz);assert.notEqual(m.step(s,Math.min(.05,d/7.2),dx/d,dz/d),'recovered')}assert.ok(Math.hypot(target.x-s.player.x,target.z-s.player.z)<=.25)};
 assert.equal(m.thermalSheltered(s),true);assert.equal(m.thermalShelters(s).length,1);
 walk(survey);assert.ok(s.health<100&&s.health>0);assert.equal(m.thermalSheltered(s),false);m.interact(s);
 assert.equal(s.surveyed,true);assert.equal(m.thermalSheltered(s),true);assert.equal(m.thermalShelters(s).length,2);
 for(let i=0;i<100;i++)m.step(s,.05,0,0);assert.equal(s.health,100);
 walk(claim);m.interact(s);assert.equal(s.claimed,true);walk(survey);
 for(let i=0;i<100;i++)m.step(s,.05,0,0);assert.equal(s.health,100);
 walk(pad);assert.ok(s.health>0);m.interact(s);assert.equal(s.area,'moon');assert.equal(s.fuel,6);
 enter(m,s,'depot');near(s,m.AREAS.moon.pad);m.travel(s,'rime');walk(claim);
 let recovered=false;for(let i=0;i<300;i++)if(m.step(s,.05,0,0)==='recovered'){recovered=true;break}
 assert.equal(recovered,true);assert.deepEqual(s.player,m.AREAS.rime.spawn);assert.equal(s.health,100);assert.equal(s.fuel,13);assert.equal(s.claimed,true);assert.equal(m.restore(m.checkpoint(s)).surveyed,true);
 const home=m.newGame();for(let i=0;i<300;i++)m.step(home,.05,0,0);assert.equal(home.health,100);
});


test('thermal HUD names the nearest active shelter and warns before exposure becomes unrecoverable',async()=>{
 const m=await model,s=m.newGame();assert.equal(m.thermalStatus(s),'');s.area='rime';s.player={x:0,z:13};
 assert.match(m.thermalStatus(s),/THERMAL SHELTER.*ship/);
 s.player={x:-10,z:-8};s.health=24;assert.match(m.thermalStatus(s),/2s suit.*ship shelter.*CRITICAL/);
 s.surveyed=true;assert.match(m.thermalStatus(s),/THERMAL SHELTER.*survey/);
 s.player={x:9,z:-13};s.health=100;assert.match(m.thermalStatus(s),/8s suit.*survey shelter/);assert.ok(!m.thermalStatus(s).includes('CRITICAL'));
});

test('Vandal cache fallback stays open and empty after recovery, including reload',()=>{
 // Source-level visual fixture only: scene render and input still require Chromium.
 const fs=require('node:fs'),src=fs.readFileSync(path.join(root,'games/space-pirate/scene.js'),'utf8');
 const begin=src.indexOf(' function makeVault('),end=src.indexOf(' function makeNode(',begin);
 assert.ok(begin>=0&&end>begin);
 const mock=()=>({rotation:{x:0},visible:true});
 const {makeVault,updateVault}=new Function('mat','box','group',src.slice(begin,end)+';return {makeVault,updateVault};')(()=>({}),mock,mock);
 const vault=makeVault({},false);
 assert.equal(vault.open,0);assert.equal(vault.payload.visible,true);assert.equal(vault.latch.visible,true);
 updateVault(vault,true,.1);assert.ok(vault.open>0&&vault.open<1);assert.equal(vault.payload.visible,false);assert.equal(vault.latch.visible,false);
 for(let i=0;i<8;i++){const before=vault.lid.rotation.x;updateVault(vault,true,.1);assert.ok(vault.lid.rotation.x<=before)}
 assert.equal(vault.open,1);assert.ok(Math.abs(vault.lid.rotation.x+Math.PI*105/180)<1e-10);
 const restored=makeVault({},true);assert.equal(restored.open,1);assert.equal(restored.payload.visible,false);assert.equal(restored.lid.rotation.x,vault.lid.rotation.x);
 updateVault(restored,true,Infinity);assert.equal(restored.open,1);
 updateVault(vault,false,0);assert.equal(vault.open,0);assert.equal(vault.payload.visible,true);
 const reduced=makeVault({},false);
 updateVault(reduced,true,0,true);
 assert.equal(reduced.open,1,'reduced motion must immediately show the recovered lid');
 assert.equal(reduced.lid.rotation.x,restored.lid.rotation.x);
 assert.equal(reduced.payload.visible,false);assert.equal(reduced.latch.visible,false);
 const paused=makeVault({},false);
 updateVault(paused,true,.1);const partial=paused.open;
 updateVault(paused,true,0,false);assert.equal(paused.open,partial);
 assert.ok(src.includes('updateVault(vault,s.raided,dt,reducedMotion)'));
 const main=fs.readFileSync(path.join(root,'games/space-pirate/main.js'),'utf8');
 assert.ok(main.includes('world.render(state,paused||motion?0:visualDt,motion)'));
 assert.ok(src.includes('g.visible=!!vault||active'));assert.ok(src.includes('beacon.visible=ring.visible=active'));
});


test('field scanner supports two unseeded complete expedition orders without moving or saving for the player',async()=>{
 const m=await model;
 for(const order of [['rime','vandal'],['vandal','rime']]){
  const s=m.newGame(),visits=[];let lowest=100,recoveries=0,frames=0;
  while(!s.debriefed&&frames++<12000){
   const before=JSON.stringify(s),q=m.missionTarget(s);
   assert.ok(q&&m.missionCourse(s,q).startsWith(q.label));
   assert.equal(JSON.stringify(s),before,'scanner is read-only');
   const dx=q.x-s.player.x,dz=q.z-s.player.z,d=Math.hypot(dx,dz);
   const near=q.action==='pulse'?d<9.6:q.action==='warm'?d<3.8:d<1;
   if(near){
    if(q.action==='pulse'){if(s.cooldown<=0)m.fire(s)}
    else if(q.action==='travel'){const id=order.find(id=>id==='rime'?!s.claimed:!s.raided);assert.ok(id);m.travel(s,id);visits.push(id)}
    else if(q.action!=='warm')m.interact(s);
    if(m.step(s,1/60,0,0)==='recovered')recoveries++;
   }else if(m.step(s,1/60,dx/d,dz/d)==='recovered')recoveries++;
   lowest=Math.min(lowest,s.health);
  }
  assert.equal(s.debriefed,true);assert.deepEqual(visits,order);assert.equal(recoveries,0);assert.ok(lowest>0);
  assert.equal(s.fuel,20);assert.equal(m.restore(m.checkpoint(s)).debriefed,true);
 }
});

test('Rime thermal warning is independent of expedition history and clears on departure',async()=>{
 const fs=require('node:fs'),m=await model,src=fs.readFileSync(path.join(root,'games/space-pirate/main.js'),'utf8');
 const html=fs.readFileSync(path.join(root,'games/space-pirate/index.html'),'utf8');
 const fn=src.match(/function updateThermal\(el,reading\)\{[\s\S]*?\n\}/);
 assert.ok(fn,'separate thermal HUD adapter');
 const update=new Function(fn[0]+';return updateThermal;')();
 const el={hidden:true,textContent:'',dataset:{}},s=m.newGame();
 update(el,m.thermalStatus(s));assert.equal(el.hidden,true);assert.equal(el.dataset.state,'off');
 s.area='rime';s.player={x:5.76,z:7.12};s.health=12;s.surveyed=true;s.claimed=true;
 const before=JSON.stringify(s);update(el,m.thermalStatus(s));assert.equal(el.hidden,false);
 assert.equal(el.dataset.state,'critical');assert.match(el.textContent,/CRITICAL: retreat now/);assert.equal(JSON.stringify(s),before);
 s.health=100;update(el,m.thermalStatus(s));assert.equal(el.dataset.state,'exposed');
 s.player={...m.AREAS.rime.pad};update(el,m.thermalStatus(s));assert.equal(el.dataset.state,'sheltered');
 s.area='moon';update(el,m.thermalStatus(s));assert.equal(el.hidden,true);assert.equal(el.textContent,'');
 assert.ok(html.indexOf('id="course"')<html.indexOf('id="thermal-status"')&&html.indexOf('id="thermal-status"')<html.indexOf('id="notice"'));
 assert.match(src,/updateThermal\(\$\('thermal-status'\),thermal\)/);
 assert.ok(!src.includes("LOCAL ONLY'+(state.area"),'no duplicate warning');
});

test('physical movement aliases and repeat events retain independent ownership',()=>{
 const fs=require('node:fs'),src=fs.readFileSync(path.join(root,'games/space-pirate/main.js'),'utf8');
 const first=src.indexOf('const dirs='),last=src.indexOf("for(const b of document.querySelectorAll('[data-dir]'))");
 assert.ok(first>=0&&last>first);
 const handlers={},keys=new Set(),pointers=new Map();
 const axis=new Function('document','keys','pointer','active','paused','HTMLButtonElement',src.slice(first,last)+';return axis')({addEventListener:(k,v)=>handlers[k]=v},keys,pointers,true,false,function(){});
 let prevented=0;
 const event=(code,repeat=false,target=null)=>({code,repeat,preventDefault(){prevented++},target});
 const down=(code,repeat=false)=>handlers.keydown(event(code,repeat)),up=code=>handlers.keyup(event(code));
 for(const [a,b,dir] of [['ArrowRight','KeyD',[1,0]],['ArrowLeft','KeyA',[-1,0]],['ArrowUp','KeyW',[0,-1]],['ArrowDown','KeyS',[0,1]]]){
   for(const [one,two] of [[a,b],[b,a]]){down(one);down(two);up(one);assert.deepEqual(axis(),dir);up(two);assert.deepEqual(axis(),[0,0]);}
 }
 down('KeyW');keys.clear();down('KeyW',true);assert.deepEqual(axis(),[0,0]);
 up('KeyW');down('KeyW');assert.deepEqual(axis(),[0,-1]);up('KeyW');
 pointers.set(7,'right');down('KeyD');up('KeyD');assert.deepEqual(axis(),[1,0]);pointers.clear();
 down('KeyA');down('ArrowRight');assert.deepEqual(axis(),[0,0]);up('KeyA');assert.deepEqual(axis(),[1,0]);up('ArrowRight');assert.deepEqual(axis(),[0,0]);
 const nativeSelect={tagName:'SELECT'},previous=prevented;
 for(const code of ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyW','KeyD','Space','Enter','KeyE','KeyP','Escape']){
   handlers.keydown(event(code,false,nativeSelect));assert.deepEqual(axis(),[0,0]);
 }
 assert.equal(prevented,previous,'picker keys must reach native control');
 down('KeyD');handlers.keyup(event('KeyD',false,nativeSelect));assert.deepEqual(axis(),[0,0]);
 const changeStart=src.indexOf("$('route-plan').addEventListener('change',");
 const changeEnd=src.indexOf("\n$('rime').onclick",changeStart);
 assert.ok(changeStart>=0&&changeEnd>changeStart);
 const plan={value:'vandal'},hooks={};let resets=0,focuses=0;
 const readPlan=new Function('$','ROUTES','clear','world','let plannedRoute=null;'+src.slice(changeStart,changeEnd)+';return ()=>plannedRoute')(()=>({get value(){return plan.value},addEventListener:(k,v)=>hooks[k]=v}),{rime:{},vandal:{}},()=>resets++,{canvas:{focus:()=>focuses++}});
 hooks.change();assert.equal(readPlan(),'vandal');assert.equal(resets,1);assert.equal(focuses,0,'selection must not steal focus');
 plan.value='rime';hooks.change();assert.equal(readPlan(),'rime');assert.equal(focuses,0);
});

test('pulse computer is read-only and hit trace is transient, including finishing shots',async()=>{
 const m=await model,s=launch(m);
 const before=JSON.stringify(s);
 assert.match(m.pulseStatus(s),/DRONE 60\/60 · PULSE OUT OF RANGE/);
 assert.equal(JSON.stringify(s),before);
 m.fire(s);assert.equal(s.pulseFx,null);assert.equal(s.enemy.hp,60);
 s.player={x:s.enemy.x-10,z:s.enemy.z};
 assert.match(m.pulseStatus(s),/PULSE READY/);
 m.fire(s);
 assert.match(m.pulseStatus(s),/DRONE 30\/60 · PULSE RECHARGING/);
 const fx=structuredClone(s.pulseFx);
 assert.deepEqual(fx,{from:{...s.player},to:{x:s.enemy.x,z:s.enemy.z},ttl:.18});
 assert.equal(Object.hasOwn(m.checkpoint(s),'pulseFx'),false);
 assert.equal(m.restore(m.checkpoint(s)).pulseFx,null);
 m.fire(s);assert.deepEqual(s.pulseFx,fx);assert.equal(s.enemy.hp,30);
 m.step(s,.1,0,0);assert.deepEqual(s.pulseFx.from,fx.from);assert.deepEqual(s.pulseFx.to,fx.to);
 m.step(s,.1,0,0);assert.equal(s.pulseFx,null);assert.match(m.pulseStatus(s),/RECHARGING/);
 m.step(s,.1,0,0);m.step(s,.1,0,0);assert.match(m.pulseStatus(s),/READY/);
 m.fire(s);assert.equal(s.enemy,null);assert.equal(s.moonDefeated,true);assert.ok(s.pulseFx);assert.equal(m.pulseStatus(s),'');
 m.step(s,.1,0,0);m.step(s,.1,0,0);assert.equal(s.pulseFx,null);
 enter(m,s,'cell');enter(m,s,'relay');enter(m,s,'depot');
 near(s,m.AREAS.moon.pad);m.travel(s,'vandal');assert.equal(s.pulseFx,null);
 assert.match(m.pulseStatus(s),/DRONE 90\/90 · PULSE OUT OF RANGE/);
 near(s,s.enemy);m.fire(s);assert.ok(s.pulseFx);near(s,m.AREAS.vandal.pad);m.interact(s);
 assert.equal(s.area,'moon');assert.equal(s.pulseFx,null);assert.equal(m.pulseStatus(s),'');
 assert.equal(m.newGame().pulseFx,null);
});

test('explicit frontier flight plans guide fuel and destination without changing authority or checkpoints',async()=>{
 const m=await model,s=launch(m);
 assert.equal(m.missionTarget(s,'vandal').label,'Power cell');
 unlock(m,s);near(s,m.AREAS.moon.pad);
 for(const id of ['rime','vandal']){
  const route=m.ROUTES[id],required=2*route.cost;
  for(let fuel=0;fuel<=20;fuel++){
   s.fuel=fuel;const before=JSON.stringify(s);
   const q=m.missionTarget(s,id);
   assert.equal(q.action,fuel<required?'interact':'travel');
   assert.equal(q.label,fuel<required?'Refuel for '+route.label+' ('+(required-fuel)+' more fuel)':'Launch to '+route.label+' ('+(fuel-required)+' fuel after return)');
   assert.equal(JSON.stringify(s),before);
   const clone=m.restore(m.checkpoint(s));assert.ok(clone);
   m.travel(clone,id);
   assert.equal(clone.area,fuel<required?'moon':id);
   assert.equal(clone.fuel,fuel<required?fuel:fuel-route.cost);
  }
 }
 s.fuel=14;
 assert.equal(m.missionTarget(s,'auto').action,'travel');
 assert.equal(m.missionTarget(s,'vandal').label,'Refuel for Vandal Reach (4 more fuel)');
 assert.deepEqual(m.missionTarget(s,'__proto__'),m.missionTarget(s));
 s.surveyed=s.claimed=s.vandalDefeated=s.raided=true;
 assert.equal(m.missionTarget(s,'rime').label,'Expedition debrief');
 s.debriefed=true;assert.equal(m.missionTarget(s,'rime').action,'travel');
});

test('Selene refinery PC2 portable geometry preserves closed parts, orientation and landmark footprint',async()=>{
 const {REFINERY_PARTS,refineryTriangles}=await import(pathToFileURL(path.join(root,'games/space-pirate/refinery-geometry.js')).href);
 assert.equal(REFINERY_PARTS.length,4);
 const expected=[['Refinery_Graphite_Chassis',112,196],['Refinery_Pressure_Vessels',152,280],['Refinery_Amber_Bands',136,228],['Refinery_Service_Indicators',96,152]];
 let triangles=0,min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
 for(const [i,p] of REFINERY_PARTS.entries()){
  assert.equal(p.name,expected[i][0]);assert.equal(p.vertices.length,expected[i][1]);
  const edge=new Map();
  for(const f of p.faces){
   assert.ok(f.length>=3);assert.equal(new Set(f).size,f.length);
   for(let j=0;j<f.length;j++){
    const a=f[j],b=f[(j+1)%f.length];assert.ok(Number.isInteger(a)&&a>=0&&a<p.vertices.length);
    const k=Math.min(a,b)+':'+Math.max(a,b),e=edge.get(k)||[0,0];e[0]++;e[1]+=a<b?1:-1;edge.set(k,e);
   }
  }
  for(const e of edge.values())assert.deepEqual(e,[2,0]);
  const v=refineryTriangles(p);assert.equal(v.length/9,expected[i][2]);triangles+=v.length/9;
  let volume=0;
  for(let j=0;j<v.length;j+=3)for(let k=0;k<3;k++){
   assert.ok(Number.isFinite(v[j+k]));min[k]=Math.min(min[k],v[j+k]);max[k]=Math.max(max[k],v[j+k]);
  }
  for(let j=0;j<v.length;j+=9){
   const [ax,ay,az,bx,by,bz,cx,cy,cz]=v.slice(j,j+9);
   const nx=(by-ay)*(cz-az)-(bz-az)*(cy-ay),ny=(bz-az)*(cx-ax)-(bx-ax)*(cz-az),nz=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax);
   assert.ok(Math.hypot(nx,ny,nz)>1e-10);
   volume+=(ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx))/6;
  }
  assert.ok(volume>0);assert.ok(p.color.every(x=>x>=0&&x<=1));assert.ok(p.metalness>=0&&p.metalness<=1&&p.roughness>=0&&p.roughness<=1);
 }
 assert.equal(triangles,856);
 assert.ok(min[0]>=-1.2&&max[0]<=1.2&&Math.abs(min[1])<1e-8&&max[1]<=2&&min[2]>=-2.25&&max[2]<=.6);
 const m=await model,depots=Object.entries(m.AREAS).flatMap(([area,a])=>a.nodes.filter(n=>n.kind==='depot').map(n=>({area,x:n.x,z:n.z})));
 assert.deepEqual(depots,[{area:'moon',x:8,z:-15}]);
});
