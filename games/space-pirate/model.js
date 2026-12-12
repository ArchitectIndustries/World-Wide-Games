import {clamp,distance,movement} from '../../assets/wwg-world-core.js';
export const LIMIT=24,REACH=3.3,STARTER_FUEL=6,FUEL_CAP=20;
export const RECIPE=Object.freeze({ore:12,alloy:4,crystal:6});
export const ROUTES=Object.freeze({rime:{label:'Rime IX',cost:7},vandal:{label:'Vandal Reach',cost:9}});
const point=(id,x,z,kind,amount=0)=>Object.freeze({id,x,z,kind,amount});
export const AREAS=Object.freeze({
 home:{name:'Kestrel • starting planet',pad:point('pad',0,0,'pad'),spawn:{x:0,z:6},nodes:[
 point('ore-1',-8,8,'ore',3),point('ore-2',-15,-2,'ore',3),point('ore-3',11,10,'ore',3),point('ore-4',14,-10,'ore',3),
 point('alloy-1',-5,-11,'alloy',2),point('alloy-2',19,2,'alloy',2),
 point('crystal-1',5,13,'crystal',2),point('crystal-2',-18,12,'crystal',2),point('crystal-3',8,-15,'crystal',2),
 point('fuel-1',-16,-13,'fuel',3),point('fuel-2',18,15,'fuel',3)]},
 moon:{name:'Selene • abandoned moon base',pad:point('pad',0,13,'pad'),spawn:{x:0,z:13},nodes:[point('power-cell',-12,2,'cell'),point('relay',-9,-10,'relay'),point('depot',8,-15,'depot')],drone:{x:7,z:-5,hp:60}},
 rime:{name:'Rime IX • uncharted ice world',pad:point('pad',0,13,'pad'),spawn:{x:0,z:13},nodes:[point('survey',-10,-8,'survey'),point('claim',9,-13,'claim')]},
 vandal:{name:'Vandal Reach • NPC outpost',pad:point('pad',0,13,'pad'),spawn:{x:0,z:13},nodes:[point('vault',9,-12,'vault')],drone:{x:6,z:-6,hp:90}}
});
// Rime IX: the ship and a powered survey beacon are local thermal shelters.
// Suit integrity is transient (as in combat); no save schema migration is needed.
export const THERMAL_RADIUS=4, COLD_RATE=12, HEAT_RATE=20;
export function thermalShelters(s){
 if(s.area!=='rime')return [];
 return s.surveyed?[AREAS.rime.pad,AREAS.rime.nodes.find(n=>n.kind==='survey')]:[AREAS.rime.pad];
}
export function thermalSheltered(s){return thermalShelters(s).some(p=>distance(s.player,p)<=THERMAL_RADIUS)}
// A straight-line retreat estimate is a survival decision aid, not an auto-route.
export function thermalStatus(s){
 if(s.area!=='rime')return '';
 const nearest=thermalShelters(s).map(p=>({p,d:distance(s.player,p)})).sort((a,b)=>a.d-b.d)[0];
 const label=nearest.p.kind==='pad'?'ship':'survey';
 if(nearest.d<=THERMAL_RADIUS)return 'THERMAL SHELTER · '+label+' · suit recovering';
 const remaining=Math.max(0,Math.floor(s.health/COLD_RATE));
 const retreat=Math.ceil((nearest.d-THERMAL_RADIUS)/7.2);
 return 'COLD EXPOSURE · '+remaining+'s suit · '+label+' shelter '+Math.ceil(nearest.d-THERMAL_RADIUS)+'m'+(retreat>=remaining?' · CRITICAL: retreat now':'');
}
const ALL_RESOURCES=AREAS.home.nodes.map(n=>n.id);
const AREA_IDS=Object.keys(AREAS);
const status=(s,text)=>{s.notice=text;return true};
function place(s,area){
  s.area=area;s.player={...AREAS[area].spawn};s.health=100;s.cooldown=0;s.invulnerable=1.5;s.pulseFx=null;
  const spec=AREAS[area].drone;
  s.enemy=spec&&!(area==='moon'?s.moonDefeated:s.vandalDefeated)?{...spec,max:spec.hp,hit:0}:null;
}
export function newGame(){
  const s={area:'home',player:{x:0,z:6},health:100,inventory:{ore:0,alloy:0,crystal:0},fuel:0,harvested:[],ship:false,
    cell:false,relay:false,moonDefeated:false,refueled:false,surveyed:false,claimed:false,vandalDefeated:false,raided:false,debriefed:false,
    enemy:null,cooldown:0,invulnerable:0,pulseFx:null,notice:'Find the colored resource deposits. Approach and press E.'};
  return s;
}
const hasRecipe=s=>Object.entries(RECIPE).every(([k,v])=>s.inventory[k]>=v);
export function available(s,node){
  if(s.area==='home')return !s.harvested.includes(node.id);
  return !({cell:s.cell,relay:s.relay,survey:s.surveyed,claim:s.claimed,vault:s.raided}[node.kind]??false);
}
export function nearby(s){
  const a=AREAS[s.area],nodes=[a.pad,...a.nodes.filter(n=>available(s,n))];
  return nodes.filter(n=>distance(s.player,n)<=REACH).sort((a,b)=>distance(s.player,a)-distance(s.player,b))[0]||null;
}
// The field scanner highlights one actionable mission site; it does not choose a
// frontier destination, collect resources, change the save or move the player.
export function missionTarget(s,plannedRoute=null){
 const a=AREAS[s.area],site=kind=>a.nodes.find(n=>n.kind===kind);
 const mark=(p,label,action='interact')=>p?{x:p.x,z:p.z,label,action}:null;
 if(s.area==='home'){
  const missing=a.nodes.filter(n=>available(s,n)&&(n.kind==='fuel'?s.fuel<STARTER_FUEL:!s.ship&&s.inventory[n.kind]<RECIPE[n.kind]));
  if(missing.length){
   const n=missing.reduce((best,n)=>distance(s.player,n)<distance(s.player,best)?n:best);
   return mark(n,{ore:'Ore deposit',alloy:'Alloy salvage',crystal:'Crystal seam',fuel:'Fuel vent'}[n.kind]);
  }
  return mark(a.pad,s.ship?'Launch to Selene':'Assemble spacecraft');
 }
 if(s.area==='moon'){
  if(!s.cell)return mark(site('cell'),'Power cell');
  if(!s.relay)return mark(site('relay'),'Power relay');
  if(!s.moonDefeated)return mark(s.enemy,'Security drone','pulse');
  if(!s.refueled||s.claimed&&s.raided&&!s.debriefed)return mark(site('depot'),s.refueled?'Expedition debrief':'Fuel depot');
  // An explicit, session-only plan is a scanner preference, not travel authority.
  // The existing moon power, combat, refueling and final debrief take precedence.
  if(Object.hasOwn(ROUTES,plannedRoute)){
   const route=ROUTES[plannedRoute],required=2*route.cost;
   if(s.fuel<required)return mark(site('depot'),'Refuel for '+route.label+' ('+(required-s.fuel)+' more fuel)');
   return mark(a.pad,'Launch to '+route.label+' ('+(s.fuel-required)+' fuel after return)','travel');
  }
  const remaining=Object.entries(ROUTES).filter(([id])=>id==='rime'?!s.claimed:!s.raided);
  const routes=remaining.length?remaining:Object.entries(ROUTES);
  if(!routes.some(([,route])=>s.fuel>=2*route.cost))return mark(site('depot'),'Fuel depot');
  return mark(a.pad,'Choose frontier destination','travel');
 }
 if(s.area==='rime'){
  const next=!s.surveyed?site('survey'):!s.claimed?site('claim'):a.pad;
  // A powered shelter can be a useful waypoint on the return leg, without
  // changing the claim or travel rules. Hold until ready only while inside.
  const shelters=thermalShelters(s);
  const nearest=shelters.reduce((best,p)=>distance(s.player,p)<distance(s.player,best)?p:best);
  if(s.health<85&&distance(s.player,nearest)<=THERMAL_RADIUS&&distance(s.player,next)>REACH)return mark(nearest,'Warm suit in shelter','warm');
  if(!thermalSheltered(s)&&s.health<COLD_RATE*Math.max(0,distance(s.player,next)-REACH)/7.2+12&&distance(s.player,nearest)<distance(s.player,next))return mark(nearest,'Return to thermal shelter','warm');
  return mark(next,!s.surveyed?'Survey marker':!s.claimed?'Claim beacon':'Return to Selene');
 }
 if(!s.vandalDefeated)return mark(s.enemy,'Outpost drone','pulse');
 return mark(s.raided?a.pad:site('vault'),s.raided?'Return to Selene':'Supply cache');
}
export function missionCourse(s,target=missionTarget(s)){
 if(!target)return '';
 const dx=target.x-s.player.x,dz=target.z-s.player.z,d=Math.hypot(dx,dz);
 const bearing=['N','NE','E','SE','S','SW','W','NW'][((Math.round(Math.atan2(dx,-dz)/(Math.PI/4))%8)+8)%8];
 const reached=target.action==='pulse'?d<=10:target.action==='warm'?d<=THERMAL_RADIUS:d<=REACH;
 return target.label+' · '+(reached?(target.action==='warm'?'WARM UP':target.action==='pulse'?'IN PULSE RANGE':'IN RANGE'):bearing+' '+Math.ceil(d)+'m');
}

export function missionSummary(s){
  return 'RIME IX: '+(s.claimed?'CLAIMED':'PENDING')+' · VANDAL: '+(s.raided?'CACHE RECOVERED':'PENDING')+' · DEBRIEF: '+(s.debriefed?'COMPLETE':'PENDING');
}
export function objective(s){
  if(s.area==='home')return !s.ship?'Mine ore, alloy and crystal, collect 6 fuel, then assemble your ship on the landing pad.':s.fuel<STARTER_FUEL?'Collect the remaining fuel vents.':'Launch from the pad. Your fuel can reach Selene only.';
  if(s.area==='moon'){
    if(!s.cell)return 'Recover the power cell at the abandoned survey site.';
    if(!s.relay)return 'Install the cell at the relay to restore the fuel depot.';
    if(!s.moonDefeated)return 'Disable the security drone. Approach within range and use Space to fire.';
    if(!s.refueled)return 'Access the restored depot to refuel.';
    if(s.debriefed)return 'Expedition complete. Explore again or begin a fresh expedition from the title.';
    if(s.claimed&&s.raided)return 'Both frontier objectives secured. Return to the depot to file your expedition report.';
    if(s.claimed)return 'Rime IX claimed. Refuel and travel to Vandal Reach to recover its cache.';
    if(s.raided)return 'Vandal cache recovered. Refuel and travel to Rime IX to survey and claim it.';
    return 'Return to the landing pad and select a frontier world.';
  }
  if(s.area==='rime')return !s.surveyed?'Activate the ancient survey marker to establish a thermal shelter.':!s.claimed?'Warm up at the survey shelter, then establish a local claim.':'Claim established in this solo prototype. Return to the moon.';
  return !s.vandalDefeated?'Disable the outpost drone.':!s.raided?'Recover the sealed NPC supply cache.':'Raid complete. Return to Selene to refuel.';
}
export function prompt(s,n=nearby(s)){
  if(!n)return 'Approach a resource or marked location.';
  if(n.kind==='pad'){
    if(s.area==='home')return !s.ship?'E · Assemble ship':s.fuel===STARTER_FUEL?'E · Launch to Selene':'Collect more fuel before launch';
    return s.area==='moon'?'Choose a destination in the navigation panel':'E · Return to Selene';
  }
  if(n.kind==='depot'&&s.claimed&&s.raided&&!s.debriefed)return 'E · File expedition report and refuel';
  return 'E · '+({ore:'Mine ore',alloy:'Salvage alloy',crystal:'Extract crystal',fuel:'Collect fuel',cell:'Recover power cell',relay:'Restore relay',depot:'Refuel spacecraft',survey:'Survey marker',claim:'Claim planet (local)',vault:'Raid NPC supply cache'}[n.kind]||'Interact');
}
export function interact(s){
  const n=nearby(s);
  if(!n)return status(s,'Move closer to a marked site.');
  if(n.kind==='pad'){
    if(s.area==='home'){
      if(!s.ship){
        if(!hasRecipe(s))return status(s,'Assembly requires 12 ore, 4 alloy, 6 crystal.');
        for(const k of Object.keys(RECIPE))s.inventory[k]-=RECIPE[k];
        s.ship=true;return status(s,'Ship assembled. Collect 6 fuel and launch.');
      }
      if(s.fuel!==STARTER_FUEL)return status(s,'You need exactly six units of starter fuel.');
      s.fuel-=STARTER_FUEL;place(s,'moon');return status(s,'Landed on Selene. Fuel exhausted. Find the moon depot.');
    }
    if(s.area==='moon')return status(s,'Select Rime IX or Vandal Reach in the flight panel.');
    return returnMoon(s);
  }
  if(s.area==='home'){
    if(n.kind==='fuel')s.fuel=Math.min(STARTER_FUEL,s.fuel+n.amount);
    else s.inventory[n.kind]+=n.amount;
    s.harvested.push(n.id);return status(s,'Recovered '+n.amount+' '+n.kind+'.');
  }
  if(n.kind==='cell'){s.cell=true;return status(s,'Power cell recovered. Find the relay.')}
  if(n.kind==='relay'){
    if(!s.cell)return status(s,'Power cell required.');
    s.relay=true;return status(s,'Depot online. Disable the security drone before refueling.');
  }
  if(n.kind==='depot'){
    if(!s.relay||!s.moonDefeated)return status(s,'Restore power and disable the security drone first.');
    s.fuel=FUEL_CAP;s.refueled=true;
    if(s.claimed&&s.raided&&!s.debriefed){s.debriefed=true;return status(s,'EXPEDITION COMPLETE · Rime surveyed and claimed, Vandal cache secured. Expedition report filed.');}
    return status(s,s.debriefed?'Fuel tank full. Completed expedition · free exploration.':'Fuel tank full. The frontier is open.');
  }
  if(n.kind==='survey'){s.surveyed=true;return status(s,'Survey complete. Thermal shelter online. Claim beacon unlocked.')}
  if(n.kind==='claim'){
    if(!s.surveyed)return status(s,'Survey the world before claiming it.');
    s.claimed=true;return status(s,'Rime IX claimed in this local expedition. No online ownership awarded.');
  }
  if(n.kind==='vault'){
    if(!s.vandalDefeated)return status(s,'Disable the outpost drone before raiding.');
    s.raided=true;return status(s,'NPC cache recovered. No actual player was attacked.');
  }
  return false;
}
export function travel(s,destination){
  if(s.area!=='moon'||!Object.hasOwn(ROUTES,destination)||distance(s.player,AREAS.moon.pad)>REACH||!s.refueled)return status(s,'Reach the moon landing pad after refueling.');
  const cost=ROUTES[destination].cost;
  if(s.fuel<2*cost)return status(s,'Insufficient fuel for the round trip. Return to the depot.');
  s.fuel-=cost;place(s,destination);return status(s,'Landed on '+ROUTES[destination].label+'. Return fuel reserved.');
}
function returnMoon(s){
  const cost=ROUTES[s.area]?.cost;
  if(!cost||s.fuel<cost)return status(s,'Return fuel unavailable.');
  s.fuel-=cost;place(s,'moon');return status(s,'Returned to Selene. Refuel at the depot.');
}
// The pulse computer is a read-only decision aid. Its status remains useful
// even while the scanner is directing the pilot toward a different objective.
export function pulseStatus(s){
 const e=s.enemy;
 if(!e||e.hp<=0)return '';
 const d=distance(s.player,e);
 const state=s.cooldown>0?'RECHARGING':d<=10?'READY':'OUT OF RANGE';
 return 'DRONE '+e.hp+'/'+e.max+' · PULSE '+state+(d>10?' · '+Math.ceil(d)+'m / 10m':'');
}
export function fire(s){
  if(s.cooldown>0)return false;
  const e=s.enemy;
  if(!e||e.hp<=0||distance(s.player,e)>10)return status(s,'No target in pulse range (10m).');
  // Snapshot both endpoints at the confirmed hit, including a finishing hit.
  // This transient visual is never checkpointed and cannot affect combat.
  s.pulseFx={from:{...s.player},to:{x:e.x,z:e.z},ttl:.18};
  s.cooldown=.38;e.hp=Math.max(0,e.hp-30);e.hit=.18;
  if(!e.hp){
    if(s.area==='moon')s.moonDefeated=true;
    if(s.area==='vandal')s.vandalDefeated=true;
    s.enemy=null;return status(s,'Drone disabled.');
  }
  return status(s,'Pulse hit. Drone integrity '+e.hp+'/'+e.max+'.');
}
export function step(s,dt,x,z){
  dt=clamp(Number.isFinite(dt)?dt:0,0,.1);
  const v=movement(x,z);
  s.player.x=clamp(s.player.x+v.x*7.2*dt,-LIMIT,LIMIT);
  s.player.z=clamp(s.player.z+v.z*7.2*dt,-LIMIT,LIMIT);
  s.cooldown=Math.max(0,s.cooldown-dt);s.invulnerable=Math.max(0,s.invulnerable-dt);
  if(s.pulseFx){s.pulseFx.ttl=Math.max(0,s.pulseFx.ttl-dt);if(s.pulseFx.ttl<=0)s.pulseFx=null}
  if(s.area==='rime'){
    s.health=clamp(s.health+dt*(thermalSheltered(s)?HEAT_RATE:-COLD_RATE),0,100);
    if(s.health<=0){place(s,'rime');status(s,'Suit recovered at the ship shelter. Permanent progress and return fuel retained.');return 'recovered'}
  }
  const e=s.enemy;
  if(e){
    e.hit=Math.max(0,e.hit-dt);
    let d=distance(s.player,e);
    if(d<15&&d>2){e.x+=((s.player.x-e.x)/d)*3.1*dt;e.z+=((s.player.z-e.z)/d)*3.1*dt}
    d=distance(s.player,e);
    if(d<2.8&&s.invulnerable<=0)s.health=Math.max(0,s.health-dt*22);
    if(s.health<=0){place(s,s.area);status(s,'Suit recovered at the landing pad. Permanent progress retained.');return 'recovered'}
  }
  return null;
}
export function checkpoint(s){
  return {schema:1,area:s.area,player:{...s.player},harvested:[...s.harvested],fuel:s.fuel,ship:s.ship,cell:s.cell,relay:s.relay,
    moonDefeated:s.moonDefeated,refueled:s.refueled,surveyed:s.surveyed,claimed:s.claimed,vandalDefeated:s.vandalDefeated,raided:s.raided,debriefed:s.debriefed};
}
export function restore(c){
  if(!c||c.schema!==1||!AREA_IDS.includes(c.area)||!Array.isArray(c.harvested)||new Set(c.harvested).size!==c.harvested.length||!c.harvested.every(id=>ALL_RESOURCES.includes(id))||
    !Number.isInteger(c.fuel)||c.fuel<0||c.fuel>FUEL_CAP||!c.player||!Number.isFinite(c.player.x)||!Number.isFinite(c.player.z)||Math.abs(c.player.x)>LIMIT||Math.abs(c.player.z)>LIMIT)return null;
  const flags=['ship','cell','relay','moonDefeated','refueled','surveyed','claimed','vandalDefeated','raided'];
  if(!flags.every(k=>typeof c[k]==='boolean'))return null;
  if(Object.hasOwn(c,'debriefed')&&typeof c.debriefed!=='boolean')return null;
  if(c.debriefed&&(!c.claimed||!c.raided||!c.refueled||c.area==='home'))return null;
  const s=newGame();s.harvested=[...c.harvested];
  let starter=0;
  for(const n of AREAS.home.nodes)if(s.harvested.includes(n.id)){if(n.kind==='fuel')starter+=n.amount;else s.inventory[n.kind]+=n.amount}
  if(c.ship){if(!hasRecipe(s))return null;for(const k of Object.keys(RECIPE))s.inventory[k]-=RECIPE[k]}
  if(c.area==='home'&&(c.fuel!==starter||flags.slice(1).some(k=>c[k])))return null;
  if(c.area!=='home'&&(!c.ship||starter!==STARTER_FUEL))return null;
  if((c.relay&&!c.cell)||(c.refueled&&(!c.relay||!c.moonDefeated))||(!c.refueled&&c.area!=='home'&&(c.fuel!==0||c.area!=='moon'||c.surveyed||c.claimed||c.vandalDefeated||c.raided))||
    (c.claimed&&!c.surveyed)||(c.raided&&!c.vandalDefeated))return null;
  if(Object.hasOwn(ROUTES,c.area)&&(!c.refueled||c.fuel<ROUTES[c.area].cost||c.fuel>FUEL_CAP-ROUTES[c.area].cost))return null;
  for(const k of flags)s[k]=c[k];s.debriefed=c.debriefed??false;s.fuel=c.fuel;place(s,c.area);s.player={...c.player};s.notice='Local expedition restored.';return s;
}
