// Actual inline game source executed with deterministic DOM/canvas doubles.
// This is a script-level regression, not a real browser or full campaign test.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
function runCases(html, assert) {
 const js=html.match(/<script>([\s\S]*?)<\/script>/)[1];
 function boot(){
  const elements=new Map(), events=[], raf=[];
  const marks=[];
  const ctx=new Proxy({moveTo:(a,b)=>marks.push(['move',a,b]),translate:(a,b)=>marks.push(['translate',a,b])}, {get(o,k){return o[k]??(()=>{})}});
  const node=()=>({style:{},classList:{add(){},remove(){}},getContext:()=>ctx,addEventListener(){},focus(){}});
  const document={getElementById(id){if(!elements.has(id))elements.set(id,node());return elements.get(id)},querySelectorAll(){return[]}};
  const localStorage={getItem(){return null},setItem(){}};
  const window={localStorage,WWGInput:{is(){return false}}};
  const api=new Function("document","window","localStorage","parent","performance","navigator","addEventListener","requestAnimationFrame","setTimeout","innerWidth","innerHeight","devicePixelRatio",js+`
  return {pulseBurst,loop,wrappedDx,resetRun,setup(v){Object.assign(player,v.player||{});if(v.enemies)enemies=v.enemies;if(v.shots)shots=v.shots;if(v.enemyShots)enemyShots=v.enemyShots;if(v.pickups)pickups=v.pickups;if(v.sectorKills!==undefined)sectorKills=v.sectorKills;if(v.sector!==undefined)sector=v.sector;if(v.reactor!==undefined)reactor=v.reactor;if(v.hp!==undefined)hp=v.hp;if(v.bossSpawned!==undefined)bossSpawned=v.bossSpawned;},read(){return {score,hp,sector,sectorKills,won,over,reactor,enemies:enemies.length,clears:progress.clears}}};`)(document,window,localStorage,{postMessage:e=>events.push(e)},{now:()=>0},{getGamepads:()=>[]},()=>{},cb=>{raf.push(cb);return raf.length},()=>{},800,600,1);
  return {api,events,raf,marks};
 }
 const asteroid=(x=400,y=200)=>({type:"asteroid",x,y,r:14,hp:1,v:0,phase:0,worth:12,col:"#f00"});
 const core=()=>({type:"core",x:400,y:96,r:42,hp:1,maxHp:24,v:0,phase:0,worth:500,shotCd:1,col:"#fff"});
 const cases={
  "nearby hazards across each horizontal seam get a ship-side cue without changing shield"(){
   for(const side of [-1,1]){
    const {api,marks}=boot(),px=side<0?6:794,ex=side<0?791:9;
    api.setup({player:{x:px},enemyShots:[{x:ex,y:477,r:4,vy:0,vx:0}]});
    api.loop(0);
    assert.equal(api.read().hp,3);
    assert.ok(marks.some(([op,a,b])=>op==='move'&&a===(side<0?8:792)&&b===473),'cue on player side');
    assert.ok(marks.some(([op,a,b])=>op==='translate'&&a===-side*800&&b===0),'crossing ship drawn again');
   }
  },
  "wrapped hits still damage once during protection, while distant edge objects give no local cue"(){
   const {api,marks}=boot();api.setup({player:{x:6},enemyShots:[{x:791,y:100,r:4,vy:0,vx:0}]});api.loop(0);
   assert.ok(!marks.some(([op,a,b])=>op==='move'&&a===8&&b===96));
   api.setup({enemyShots:[{x:791,y:522,r:4,vy:0,vx:0}]});api.loop(0);assert.equal(api.read().hp,2);
   api.setup({enemyShots:[{x:791,y:522,r:4,vy:0,vx:0}]});api.loop(10);assert.equal(api.read().hp,2);
  },
  "pulse crosses sector with multiple enemies"(){const {api,events}=boot();api.setup({sectorKills:11,reactor:100,enemies:[asteroid(),asteroid(),asteroid()]});assert.equal(api.pulseBurst(),true);assert.equal(api.read().sector,1);assert.equal(api.read().score,162);assert.equal(api.read().enemies,0);assert.equal(events.filter(e=>e.event==="sector-complete").length,1)},
  "projectile crosses sector with another shot and enemy pending"(){const {api,events,raf}=boot();api.setup({sectorKills:11,enemies:[asteroid(200),asteroid(400)],shots:[{x:200,y:200,v:0},{x:400,y:200,v:0}]});api.loop(0);assert.equal(api.read().sector,1);assert.equal(api.read().score,162);assert.equal(events.filter(e=>e.event==="sector-complete").length,1);assert.equal(raf.length,2)},
  "fatal bolt takes precedence over same-frame final hit and pickup"(){const {api,events}=boot();api.setup({sector:2,bossSpawned:true,hp:1,enemies:[core()],shots:[{x:400,y:96,v:0}],enemyShots:[{x:400,y:522,r:4,vy:0}],pickups:[{type:"shield",x:400,y:522,r:10,v:0,a:0}]});api.loop(0);assert.equal(api.read().over,true);assert.equal(api.read().won,false);assert.equal(api.read().hp,0);assert.equal(api.read().score,0);assert.equal(events.filter(e=>e.event==="run-complete").length,1);assert.equal(events.filter(e=>e.event==="campaign-complete").length,0)},
  "core pulse does not score after campaign completion"(){const {api,events}=boot();api.setup({sector:2,bossSpawned:true,reactor:100,enemies:[asteroid(400,400),core()]});api.pulseBurst();assert.equal(api.read().won,true);assert.equal(api.read().score,1550);assert.equal(api.read().clears,1);assert.equal(events.filter(e=>e.event==="campaign-complete").length,1)},
  "wrapped distance is correct across multiple viewport widths"(){const {api}=boot();assert.equal(api.wrappedDx(1805,5),200);assert.equal(api.wrappedDx(-1800,0),200);assert.equal(api.wrappedDx(799,1),2)},
  "missed asteroid does not hurt shield"(){const {api,events}=boot();api.setup({enemies:[asteroid(400,650)]});api.loop(0);assert.equal(api.read().hp,3);assert.equal(api.read().enemies,0);assert.equal(events.length,0)},
  "direct contact damages shield and retry clears loss"(){const {api,events}=boot();api.setup({hp:1,enemies:[asteroid(400,522)]});api.loop(0);assert.equal(api.read().hp,0);assert.equal(api.read().over,true);assert.equal(events.filter(e=>e.event==="run-complete").length,1);api.resetRun();assert.equal(api.read().hp,3);assert.equal(api.read().over,false);assert.equal(api.read().sector,0)}
 };
 return cases;
}
const html=fs.readFileSync(path.join(__dirname,'../games/orbit-breaker/index.html'),'utf8');
for(const [name,fn] of Object.entries(runCases(html,assert)))test(name,fn);
