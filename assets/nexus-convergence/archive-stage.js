// Isolated Archive prototype contract. One simulation tick is 1/60 s.
// State is numbers and booleans only; safe to store in an authoritative match snapshot.
export const ARCHIVE = Object.freeze({
  id:'the-archive',name:'The Archive',floorRadius:15,boundRadius:14.25,killY:-12,
  platforms:[],pillars:[],launchPads:[],crates:[[-2.4,0,1.8],[2.4,0,1.8]],urns:[],
  fragmentSpots:[[0,0,0],[-8,0,0],[8,0,0],[0,0,-8],[0,0,8]],
  spawns:[[-4.5,0,3.5,Math.PI/2],[4.5,0,3.5,-Math.PI/2]],
  sentinel:{x:0,z:-17}, innerCourtRadius:8.6, routeHalfWidth:2.5
});
const OPENING=120, WARN=72, COOLDOWN=720, RADIUS=1.85, DAMAGE=8;
export const config=Object.freeze({OPENING,WARN,COOLDOWN,RADIUS,DAMAGE});
export const newSentinel=()=>({cool:OPENING,warning:0,latest:-1,hitSerial:0,spentSerial:0,target:-1,x:0,z:0});

// Feed only a hit that reduced the opposing fighter's health after actual damage
// resolution. A damaging guard chip counts; a perfect block or parry does not.
export function creditOpponentHit(a,{attacker,victim,hpBefore,hpAfter}){
  if(![0,1].includes(attacker)||![0,1].includes(victim)||attacker===victim||!(hpAfter<hpBefore))return;
  a.latest=attacker;a.hitSerial++;
}
export function tickSentinel(a,phase,fighters,out,{paused=false}={}){
  if(paused||phase!=='fight')return;
  if(a.warning>0){
    if(--a.warning)return;
    const f=fighters[a.target];
    const eligible=f&&f.hp>0&&f.state!=='ko'&&(f.y??0)<1.5;
    const dodge=!eligible||Math.hypot(f.x-a.x,f.z-a.z)>RADIUS||f.invuln>0;
    const hp=f?.hp??0;
    if(!dodge)f.hp=Math.min(hp,Math.max(1,hp-DAMAGE));
    out.push({type:'archive-strike',target:a.target,x:a.x,z:a.z,dodged:dodge,damage:f?hp-f.hp:0});
    a.target=-1;a.cool=COOLDOWN;
    return;
  }
  if(a.cool>0&&--a.cool>0)return;
  if(a.hitSerial<=a.spentSerial)return;
  const f=fighters[a.latest];
  a.spentSerial=a.hitSerial;
  if(!f||f.hp<=0||f.state==='ko')return;
  Object.assign(a,{warning:WARN,target:a.latest,x:f.x,z:f.z});
  out.push({type:'archive-warning',target:a.target,x:a.x,z:a.z,ticks:WARN,radius:RADIUS});
}
export function sentinelHashFields(a){
  return [a.cool,a.warning,a.latest,a.hitSerial,a.spentSerial,a.target,a.x,a.z];
}
