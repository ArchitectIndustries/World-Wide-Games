import {createWorld} from './scene.js';
import {renderPacer} from './render-pacer.js';
import {fixedClock,safeSave,safeLoad,distance} from '../../assets/wwg-world-core.js';
import {AREAS,ROUTES,RECIPE,REACH,STARTER_FUEL,FUEL_CAP,newGame,restore,checkpoint,available,nearby,prompt,objective,missionSummary,missionTarget,missionCourse,THERMAL_RADIUS,thermalShelters,thermalStatus,pulseStatus,interact,travel,fire,step} from './model.js';
const $=id=>document.getElementById(id),KEY='tpc:space-pirate:0.1';
let storage=null;try{storage=localStorage}catch{}
let state=newGame(),saved=restore(safeLoad(storage,KEY)),world,active=false,paused=false,last=0,lastNotice='',lastView='',keys=new Set(),pointer=new Map(),plannedRoute=null;
const clock=fixedClock(),pacer=renderPacer(),map=$('map').getContext('2d'),motion=new URLSearchParams(location.search).get('motion')==='reduce'||matchMedia('(prefers-reduced-motion: reduce)').matches;
const COLORS={ore:'#ed994e',alloy:'#9bc1db',crystal:'#a695ff',fuel:'#78f19c',cell:'#6de8fb',relay:'#66dfef',depot:'#f4b85c',survey:'#b5e5ff',claim:'#8ef4c3',vault:'#f8ad75'};
function save(){saved=restore(checkpoint(state));const ok=safeSave(storage,KEY,checkpoint(state));$('saveNote').textContent=ok?'Checkpoint saved on this device.':'Browser save unavailable; progress is session-only.';return ok}
function clear(){keys.clear();pointer.clear();clock.reset()}
function setPause(v){if(!active)return;paused=v;clear();pacer.reset();$('paused').hidden=!v;if(v){save();$('continue').focus()}else world.canvas.focus()}
function title(){save();active=false;paused=false;clear();pacer.reset();$('paused').hidden=true;$('menu').hidden=false;$('resume').hidden=!saved;$('start').focus()}
function resetPlan(){plannedRoute=null;$('route-plan').value='auto'}
function start(useSave){
  resetPlan();
  state=useSave&&saved?restore(checkpoint(saved)):newGame();
  if(!state)state=newGame();active=true;paused=false;clear();pacer.reset();$('menu').hidden=true;$('paused').hidden=true;save();lastNotice='';lastView='';world.canvas.focus();
}
function act(){if(!active||paused)return;const old=JSON.stringify(checkpoint(state));interact(state);if(old!==JSON.stringify(checkpoint(state)))save()}
function shoot(){if(!active||paused)return;const old=JSON.stringify(checkpoint(state));fire(state);if(old!==JSON.stringify(checkpoint(state)))save()}
function jumpTo(id){if(!active||paused)return;const old=JSON.stringify(checkpoint(state));travel(state,id);if(state.area!=='moon')resetPlan();if(old!==JSON.stringify(checkpoint(state)))save();world.canvas.focus()}
function updateThermal(el,reading){
 el.hidden=!reading;
 el.textContent=reading;
 el.dataset.state=!reading?'off':reading.startsWith('THERMAL SHELTER')?'sheltered':reading.includes('CRITICAL:')?'critical':'exposed';
}
function update(){
 const loc=AREAS[state.area],fuelCap=state.area==='home'?STARTER_FUEL:FUEL_CAP;
 const target=missionTarget(state,plannedRoute),course=missionCourse(state,target),thermal=thermalStatus(state),combat=pulseStatus(state);
 const info=JSON.stringify([course,state.area,Math.ceil(state.health),state.fuel,state.inventory,state.ship,objective(state),prompt(state),missionSummary(state),thermal,combat]);
 if(info!==lastView){lastView=info;$('location').textContent=loc.name.toUpperCase()+' / SOLO';$('objective').textContent=objective(state);$('course').textContent=course;$('prompt').textContent=prompt(state);$('inventory').textContent=state.area==='home'&&state.ship?'SHIP ASSEMBLED · COLLECT STARTER FUEL':state.area==='home'?'ORE '+state.inventory.ore+'/'+RECIPE.ore+'  ·  ALLOY '+state.inventory.alloy+'/'+RECIPE.alloy+'  ·  CRYSTAL '+state.inventory.crystal+'/'+RECIPE.crystal:missionSummary(state)+' · LOCAL ONLY';updateThermal($('thermal-status'),thermal);$('combat-status').hidden=!combat;$('combat-status').textContent=combat;$('health').textContent=Math.ceil(state.health)+'%';$('healthbar').value=state.health;$('fuel').textContent=state.fuel+' / '+fuelCap;$('fuelbar').max=fuelCap;$('fuelbar').value=state.fuel}
 if(state.notice!==lastNotice){lastNotice=state.notice;$('notice').textContent=state.notice}
 $('flight').hidden=!active||paused||state.area!=='moon'||!state.refueled||distance(state.player,loc.pad)>REACH;
 for(const id of Object.keys(ROUTES))$(id).disabled=state.fuel<ROUTES[id].cost*2;
 if(!map)return;const w=150,scale=2.65,xy=p=>[75+p.x*scale,75+p.z*scale];
 map.fillStyle='#081725';map.fillRect(0,0,w,w);map.strokeStyle='#264658';map.strokeRect(10,10,130,130);map.beginPath();map.moveTo(75,10);map.lineTo(75,140);map.moveTo(10,75);map.lineTo(140,75);map.stroke();
 for(const shelter of thermalShelters(state)){const [sx,sy]=xy(shelter);map.strokeStyle='#78e8fa';map.lineWidth=1.5;map.beginPath();map.arc(sx,sy,THERMAL_RADIUS*scale,0,Math.PI*2);map.stroke();map.lineWidth=1}
 const [px,pz]=xy(loc.pad);map.strokeStyle='#d9f6ff';map.strokeRect(px-3,pz-3,6,6);
 for(const n of loc.nodes){if(!available(state,n))continue;const [x,y]=xy(n);map.fillStyle=COLORS[n.kind];map.beginPath();map.arc(x,y,3.2,0,Math.PI*2);map.fill()}
 if(state.enemy){const [x,y]=xy(state.enemy);map.strokeStyle='#ff6e63';map.beginPath();map.moveTo(x-3,y-3);map.lineTo(x+3,y+3);map.moveTo(x+3,y-3);map.lineTo(x-3,y+3);map.stroke()}
 if(target){const [tx,ty]=xy(target);map.strokeStyle='#fff1b2';map.lineWidth=1.6;map.strokeRect(tx-6,ty-6,12,12);map.lineWidth=1;}
 const [x,y]=xy(state.player);map.fillStyle='#fff';map.beginPath();map.moveTo(x,y-5);map.lineTo(x+4,y);map.lineTo(x,y+5);map.lineTo(x-4,y);map.closePath();map.fill();
}
const dirs={ArrowUp:'up',KeyW:'up',ArrowDown:'down',KeyS:'down',ArrowLeft:'left',KeyA:'left',ArrowRight:'right',KeyD:'right'};
function axis(){const all=new Set([...Array.from(keys,code=>dirs[code]),...pointer.values()]);return [(all.has('right')?1:0)-(all.has('left')?1:0),(all.has('down')?1:0)-(all.has('up')?1:0)]}
document.addEventListener('keydown',e=>{
 if(!active)return;
 if(e.target?.tagName==='SELECT')return;
 if(e.code==='KeyP'||e.code==='Escape'){e.preventDefault();if(!e.repeat)setPause(!paused);return}
 if(paused)return;
 if(dirs[e.code]){e.preventDefault();if(!e.repeat||keys.has(e.code))keys.add(e.code);return}
 if(e.target instanceof HTMLButtonElement&&(e.code==='Space'||e.code==='Enter'))return;
 if(e.code==='KeyE'||e.code==='Space'){e.preventDefault();if(!e.repeat)(e.code==='KeyE'?act:shoot)()}
});
document.addEventListener('keyup',e=>{if(dirs[e.code])keys.delete(e.code)});
for(const b of document.querySelectorAll('[data-dir]')){
 b.addEventListener('pointerdown',e=>{if(!active||paused)return;e.preventDefault();b.setPointerCapture(e.pointerId);pointer.set(e.pointerId,b.dataset.dir)});
 for(const event of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(event,e=>pointer.delete(e.pointerId));
}
$('act').onclick=act;$('fire').onclick=shoot;$('pause').onclick=()=>setPause(!paused);$('continue').onclick=()=>setPause(false);$('reset').onclick=title;
$('route-plan').addEventListener('focus',clear);
$('route-plan').addEventListener('change',()=>{
 const id=$('route-plan').value;
 plannedRoute=Object.hasOwn(ROUTES,id)?id:null;
 clear();
});
$('rime').onclick=()=>jumpTo('rime');$('vandal').onclick=()=>jumpTo('vandal');$('reload').onclick=()=>location.reload();
$('start').onclick=()=>{if(saved&&!confirm('Start a new expedition and replace your local save?'))return;start(false)};$('resume').onclick=()=>start(true);$('resume').hidden=!saved;
$('saveNote').textContent=saved?'Saved local expedition available.':'Progress saves at actions and pauses, on this device.';
window.addEventListener('blur',()=>{if(active&&!paused)setPause(true)});document.addEventListener('visibilitychange',()=>{if(document.hidden&&active&&!paused)setPause(true);last=0;pacer.reset()});window.addEventListener('pagehide',()=>{if(active)save();clear()});
function frame(now){
 const dt=last?Math.min(.1,(now-last)/1000):0;last=now;
 if(active&&!paused){const [x,z]=axis();clock.advance(dt,t=>{if(step(state,t,x,z)==='recovered')save()})}
 const visualDt=pacer.tick(now,world.mode==='software'||motion?30:60);
 if(visualDt!==null){world.render(state,paused||motion?0:visualDt,motion);update()}
 requestAnimationFrame(frame);
}
try{world=createWorld($('view'));$('renderer').textContent=world.mode==='software'?'3D SOFTWARE MODE':'WEBGL 3D';world.render(state,0);update();requestAnimationFrame(frame)}catch(e){$('menu').hidden=true;$('error').hidden=false;$('errorText').textContent='The 3D renderer could not initialize. Try a browser with WebGL support.';console.error(e)}
