export const W=960,H=540;
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)), dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const unit=(dx,dy)=>{const d=Math.hypot(dx,dy)||1;return [dx/d,dy/d]};
export const CORE={x:480,y:270};
export const LEVELS=[
 {name:'Outpost breach',count:14,interval:.85,types:['raider','raider','skirmisher']},
 {name:'Broken perimeter',count:23,interval:.95,types:['raider','gunner','skirmisher','gunner']},
 {name:'Meridian siege',count:32,interval:.72,types:['gunner','brute','skirmisher','raider','brute']}
];
export const COVER=[{x:243,y:150,w:92,h:31},{x:625,y:360,w:92,h:31},{x:625,y:149,w:31,h:88},{x:304,y:316,w:31,h:88}];
const kinds={raider:{hp:42,speed:72,damage:8,color:'#d27050'},skirmisher:{hp:25,speed:115,damage:5,color:'#e4a867'},gunner:{hp:52,speed:49,damage:9,color:'#c89aef'},brute:{hp:110,speed:39,damage:15,color:'#b54a51'}};
const touchesCover=(x,y,r=0)=>COVER.some(c=>x+r>c.x&&x-r<c.x+c.w&&y+r>c.y&&y-r<c.y+c.h);
function move(o,dx,dy,r=12){const x=clamp(o.x+dx,r,W-r),y=clamp(o.y+dy,r,H-r);if(!touchesCover(x,o.y,r))o.x=x;if(!touchesCover(o.x,y,r))o.y=y;}
const NAV=COVER.flatMap(c=>[[c.x-16,c.y-16],[c.x+c.w+16,c.y-16],[c.x-16,c.y+c.h+16],[c.x+c.w+16,c.y+c.h+16]].map(([x,y])=>({x,y})));
function clearSegment(a,b,pad=12){
  for(const c of COVER){
    let lo=0,hi=1,dx=b.x-a.x,dy=b.y-a.y;
    for(const [v,d,min,max] of [[a.x,dx,c.x-pad,c.x+c.w+pad],[a.y,dy,c.y-pad,c.y+c.h+pad]]){
      if(Math.abs(d)<1e-8){if(v<=min||v>=max){lo=2;break}}else{let l=(min-v)/d,h=(max-v)/d;if(l>h)[l,h]=[h,l];lo=Math.max(lo,l);hi=Math.min(hi,h);if(lo>=hi)break;}
    }
    if(lo<hi&&hi>1e-7&&lo<1-1e-7)return false;
  }return true;
}
const navEdges=NAV.map((a,i)=>NAV.map((b,j)=>i!==j&&clearSegment(a,b)?dist(a,b):Infinity));
function routeCorner(o,target){
  const n=NAV.length,cost=NAV.map(v=>clearSegment(o,v)?dist(o,v):Infinity),first=NAV.map((_,i)=>i),seen=new Set();let best=-1,bestCost=Infinity;
  for(let i=0;i<n;i++){let u=-1;for(let j=0;j<n;j++)if(!seen.has(j)&&(u<0||cost[j]<cost[u]))u=j;if(u<0||!Number.isFinite(cost[u]))break;seen.add(u);
    if(clearSegment(NAV[u],target)&&cost[u]+dist(NAV[u],target)<bestCost){bestCost=cost[u]+dist(NAV[u],target);best=first[u]}
    for(let j=0;j<n;j++)if(cost[u]+navEdges[u][j]<cost[j]){cost[j]=cost[u]+navEdges[u][j];first[j]=first[u]}
  }return best>=0?NAV[best]:null;
}
function approach(o,target,speed,dt,r=12){
  let next=target;
  if(!clearSegment(o,target)){let c=o.corner;if(!c||dist(o,c)<4||!clearSegment(o,c)||!o.navTarget||dist(target,o.navTarget)>45){o.corner=routeCorner(o,target);o.navTarget={x:target.x,y:target.y}}next=o.corner||target}else{o.corner=null}
  let [ux,uy]=unit(next.x-o.x,next.y-o.y);const d=Math.min(speed*dt,dist(o,next));move(o,ux*d,uy*d,r);
}
function nearest(o,arr,range=Infinity){let best=null,d=range;for(const t of arr){const n=dist(o,t);if(n<d){d=n;best=t}}return best}
export function setup(seed=701){return {seed:seed>>>0,phase:'battle',level:0,time:0,spawnIn:1.5,spawned:0,kills:0,totalKills:0,score:0,scrap:45,relay:100,player:{x:480,y:324,hp:100,angle:-Math.PI/2,cool:0,dash:0,inv:0},allies:[{x:418,y:232,hp:60,angle:0,cool:0,order:'defend',homeX:418,homeY:232},{x:542,y:232,hp:60,angle:0,cool:0,order:'defend',homeX:542,homeY:232}],enemies:[],shots:[],buff:{power:0,armor:0,allies:0},message:'Defend the relay. Move, shoot, reposition Sentinels.',serial:0}}
function random(s){s.seed=(Math.imul(s.seed,1664525)+1013904223)>>>0;return s.seed/4294967296}
function launch(s,from,angle,hostile,damage,speed){s.shots.push({x:from.x,y:from.y,vx:Math.cos(angle)*speed,vy:Math.sin(angle)*speed,ttl:1.7,hostile,damage});}
export function command(s,order,x,y){
 if(s.phase!=='battle'||!['follow','defend','hold'].includes(order))return false;
 for(const [i,a] of s.allies.entries()){a.order=order;if(order==='hold'){a.homeX=clamp(x??a.x,22,W-22);a.homeY=clamp(y??a.y,22,H-22);if(touchesCover(a.homeX,a.homeY,16)){a.homeX=a.x;a.homeY=a.y} if(Number.isFinite(x)&&Number.isFinite(y)&&i){a.homeX=clamp(a.homeX+32,22,W-22);if(touchesCover(a.homeX,a.homeY,16))a.homeX=a.x;}}}
 s.message='Sentinels: '+order;return true;
}
export function reinforce(s){if(s.phase!=='battle'||s.scrap<35||s.allies.length>=2+s.level+2)return false;const p=s.player;let pos=null;for(const [dx,dy] of [[34,0],[-34,0],[0,34],[0,-34],[45,45],[-45,-45]]){let x=clamp(p.x+dx,20,W-20),y=clamp(p.y+dy,20,H-20);if(!touchesCover(x,y,16)&&dist({x,y},CORE)>26&&s.allies.every(a=>dist(a,{x,y})>25)){pos={x,y};break}}if(!pos)return false;s.scrap-=35;s.allies.push({...pos,hp:60+s.buff.armor*10,angle:0,cool:0,order:'hold',homeX:pos.x,homeY:pos.y});s.message='Sentinel deployed · 35 scrap';return true;}
export function upgrade(s,choice){if(s.phase!=='upgrade'||!['power','armor','allies'].includes(choice))return false;s.buff[choice]++;if(choice==='allies')s.allies.push({x:510,y:320,hp:60+s.buff.armor*10,angle:0,cool:0,order:'defend',homeX:510,homeY:320});s.level++;s.phase='battle';s.spawned=0;s.kills=0;s.spawnIn=2;s.relay=Math.min(100,s.relay+20);s.player.hp=Math.min(100,s.player.hp+35);s.player.inv=0;s.shots=[];s.message=LEVELS[s.level].name;return true}
export function step(s,input={},dt=1/60){
 if(s.phase!=='battle')return;dt=clamp(dt,0,1/30);s.time+=dt;const p=s.player,l=LEVELS[s.level];p.cool=Math.max(0,p.cool-dt);p.dash=Math.max(0,p.dash-dt);p.inv=Math.max(0,p.inv-dt);
 let dx=clamp(Number(input.x)||0,-1,1),dy=clamp(Number(input.y)||0,-1,1),m=Math.max(1,Math.hypot(dx,dy));
 if(input.dash&&p.dash===0&&(dx||dy)){p.dash=2.3;p.inv=.24}
 let speed=p.inv>0?365:174;move(p,dx/m*speed*dt,dy/m*speed*dt);
 if(input.aim&&Number.isFinite(input.aim.x)&&Number.isFinite(input.aim.y))p.angle=Math.atan2(input.aim.y-p.y,input.aim.x-p.x);else{let target=nearest(p,s.enemies,420);if(target)p.angle=Math.atan2(target.y-p.y,target.x-p.x);else if(dx||dy)p.angle=Math.atan2(dy,dx)}
 if(input.fire&&p.cool===0){launch(s,p,p.angle,false,23+s.buff.power*7,440);p.cool=.22}
 if(dist(p,CORE)<47){p.hp=Math.min(100,p.hp+9*dt);if(s.scrap>0&&s.relay<100){s.relay=Math.min(100,s.relay+4*dt);s.scrap=Math.max(0,s.scrap-1.5*dt)}}
 s.spawnIn-=dt;if(s.spawned<l.count&&s.spawnIn<=0){const side=(s.spawned+Math.floor(random(s)*4)+s.level)%4;let x=side===0?18:side===1?W-18:50+random(s)*(W-100),y=side===2?18:side===3?H-18:40+random(s)*(H-80);let kind=l.types[s.spawned%l.types.length];const k=kinds[kind];s.enemies.push({id:++s.serial,x,y,kind,hp:k.hp,max:k.hp,angle:0,cool:.7+random(s)*.8,wind:0,targetX:x,targetY:y,...{speed:k.speed,damage:k.damage,color:k.color}});s.spawned++;s.spawnIn=l.interval}
 for(let i=0;i<s.allies.length;i++){let a=s.allies[i];if(a.hp<=0)continue;a.cool=Math.max(0,a.cool-dt);let home=a.order==='follow'?{x:p.x+(i%2?38:-38),y:p.y+(i<2?22:-25)}:a.order==='defend'?{x:CORE.x+78*Math.cos(i*2.4+2),y:CORE.y+78*Math.sin(i*2.4+2)}:{x:a.homeX,y:a.homeY};if(dist(home,a)>11)approach(a,home,99,dt);let t=nearest(a,s.enemies,185);if(t){a.angle=Math.atan2(t.y-a.y,t.x-a.x);if(a.cool===0){launch(s,a,a.angle,false,10+s.buff.power*3,350);a.cool=.78}}}
 for(const e of s.enemies){if(e.hp<=0)continue;const targets=[{...CORE,isCore:true},p,...s.allies.filter(a=>a.hp>0)];let target=nearest(e,targets)||CORE;let d=dist(e,target);e.cool=Math.max(0,e.cool-dt);e.angle=Math.atan2(target.y-e.y,target.x-e.x);if(e.kind==='gunner'){
  if(e.wind>0){e.wind-=dt;if(e.wind<=0){launch(s,e,Math.atan2(e.targetY-e.y,e.targetX-e.x),true,e.damage,220);e.cool=1.5;}}
  else if(d<235&&e.cool===0&&clearSegment(e,target,2)){e.wind=.48;e.targetX=target.x;e.targetY=target.y;}
  else if(d>170||!clearSegment(e,target,2)){approach(e,target,e.speed,dt);}
 }else if(d>28){approach(e,target,e.speed,dt);}else if(e.cool===0){if(target.isCore)s.relay-=e.damage;else if(target!==p||p.inv===0)target.hp-=e.damage;e.cool=.8}}
 for(const b of s.shots){let n=Math.max(1,Math.ceil(Math.hypot(b.vx,b.vy)*dt/5));for(let i=0;i<n&&b.ttl>0;i++){b.x+=b.vx*dt/n;b.y+=b.vy*dt/n;if(touchesCover(b.x,b.y,2)||b.x<0||b.x>W||b.y<0||b.y>H){b.ttl=0;break}let hit;if(b.hostile){let target=[p,...s.allies.filter(a=>a.hp>0)].find(a=>dist(b,a)<14);if(target){if(target!==p||p.inv===0)target.hp-=b.damage/(target===p?1+s.buff.armor*.18:1);hit=true}else if(dist(b,CORE)<23){s.relay-=b.damage;hit=true}}else{let target=s.enemies.find(e=>e.hp>0&&dist(b,e)<(e.kind==='brute'?20:14));if(target){target.hp-=b.damage;hit=true}}if(hit)b.ttl=0}b.ttl-=dt}
 s.shots=s.shots.filter(b=>b.ttl>0);for(const e of s.enemies)if(e.hp<=0){s.kills++;s.totalKills++;s.scrap=Math.min(300,s.scrap+(e.kind==='brute'?18:10));s.score+=e.kind==='brute'?180:100}
 s.enemies=s.enemies.filter(e=>e.hp>0);s.allies=s.allies.filter(a=>a.hp>0);p.hp=clamp(p.hp,0,100);s.relay=clamp(s.relay,0,100);
 if(!p.hp||!s.relay){s.phase='lost';s.message='The line fell. Retry the operation.'}else if(s.kills>=l.count){s.phase=s.level===LEVELS.length-1?'won':'upgrade';s.message=s.phase==='won'?'Meridian secured.':'Wave secured. Choose your upgrade.'}
}
