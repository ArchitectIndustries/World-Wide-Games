'use strict';
window.TPC_BOROUGH=(function borough(){
 const W=13,H=11,dirs=[[0,-1],[1,0],[0,1],[-1,0]],key=(x,y)=>y*W+x,inside=(x,y)=>x>=0&&x<W&&y>=0&&y<H;
 const pick=(a,r)=>a[Math.min(a.length-1,Math.floor(r()*a.length))];
 function make(stage=1,score=0,lives=3,rng=Math.random){
  const map=Array.from({length:H},(_,y)=>Array.from({length:W},(_,x)=>x===0||y===0||x===W-1||y===H-1||(x%2===0&&y%2===0)?2:0));
  const exits=[{x:11,y:9},{x:11,y:1},{x:1,y:9}],exit=exits[stage-1];
  const pads=[[11,9],[11,1],[1,9],[7,5],[9,7],[5,7]].filter(([x,y])=>x!==exit.x||y!==exit.y).slice(0,stage+2);
  const safe=(x,y)=>(x+y<=3)||Math.abs(x-exit.x)+Math.abs(y-exit.y)<=1||pads.some(([a,b])=>Math.abs(x-a)+Math.abs(y-b)<=1);
  for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++)if(!map[y][x]&&!safe(x,y)&&rng()<.30+stage*.08)map[y][x]=1;
  return {stage,score,lives,rng,map,exit,player:{x:1,y:1,range:2,capacity:1,immune:90,move:0},bots:pads.map(([x,y],i)=>({x,y,kind:i%2?'hunter':'scout',wait:40+i*9})),bombs:[],fire:new Map(),drops:new Map(),ticks:0,over:'',reason:''};
 }
 const bombAt=(s,x,y)=>s.bombs.some(b=>b.x===x&&b.y===y);
 const solid=(s,x,y)=>!inside(x,y)||s.map[y][x]!==0||bombAt(s,x,y);
 function cells(s,b){const out=[[b.x,b.y]];for(const [dx,dy] of dirs)for(let i=1;i<=b.range;i++){const x=b.x+dx*i,y=b.y+dy*i;if(!inside(x,y)||s.map[y][x]===2)break;out.push([x,y]);if(s.map[y][x]===1)break;}return out;}
 function danger(s,soon=Infinity){const d=new Set(s.fire.keys());for(const b of s.bombs)if(b.fuse<=soon)for(const [x,y] of cells(s,b))d.add(key(x,y));return d;}
 function drop(s){const p=s.player;if(s.over||bombAt(s,p.x,p.y)||s.bombs.length>=p.capacity)return false;s.bombs.push({x:p.x,y:p.y,fuse:108,range:p.range});return true;}
 function detonate(s,b){if(!s.bombs.includes(b))return;const area=cells(s,b);s.bombs.splice(s.bombs.indexOf(b),1);for(const [x,y] of area){const k=key(x,y);s.fire.set(k,24);if(s.map[y][x]===1){s.map[y][x]=0;s.score+=20;if(s.rng()<.30)s.drops.set(k,s.rng()<.55?'range':'capacity');}}for(const other of [...s.bombs])if(area.some(([x,y])=>other.x===x&&other.y===y))detonate(s,other);}
 function path(s,bot,target,unsafe){const start=key(bot.x,bot.y),q=[{x:bot.x,y:bot.y,first:null}],seen=new Set([start]);for(let i=0;i<q.length;i++){const n=q[i];if(n.x===target.x&&n.y===target.y)return n.first;for(const [dx,dy] of dirs){const x=n.x+dx,y=n.y+dy,k=key(x,y);if(solid(s,x,y)||seen.has(k)||unsafe.has(k))continue;seen.add(k);q.push({x,y,first:n.first||[x,y]});}}return null;}
 function ai(s,b){const unsafe=danger(s,b.kind==='hunter'?45:23),options=dirs.map(([dx,dy])=>[b.x+dx,b.y+dy]).filter(([x,y])=>!solid(s,x,y)&&!unsafe.has(key(x,y))&&!s.bots.some(o=>o!==b&&o.x===x&&o.y===y));if(!options.length)return;let next;if(b.kind==='hunter'){const p=path(s,b,s.player,unsafe);if(p&&options.some(([x,y])=>x===p[0]&&y===p[1]))next=p;}if(!next)next=pick(options,s.rng);[b.x,b.y]=next;}
 function hurt(s,reason){const p=s.player;if(p.immune||s.over)return false;s.lives--;s.reason=reason;if(!s.lives){s.over='lost';return true;}p.x=1;p.y=1;p.immune=120;p.move=0;s.bombs.length=0;s.fire.clear();return true;}
 function step(s,input={},frames=1){for(let f=0;f<frames;f++){if(s.over)return;s.ticks++;const p=s.player;if(p.immune)p.immune--;if(p.move)p.move--;
  for(const [k,t] of s.fire)if(t<=1)s.fire.delete(k);else s.fire.set(k,t-1);
  for(const b of s.bombs)b.fuse--;for(const b of [...s.bombs])if(b.fuse<=0)detonate(s,b);
  if(input.bomb&&f===0)drop(s);
  if(!p.move){const d=dirs.find(([x,y])=>x===input.dx&&y===input.dy);if(d){const x=p.x+d[0],y=p.y+d[1];if(!solid(s,x,y)){p.x=x;p.y=y;p.move=9;}}}
  const before=s.bots.length;s.bots=s.bots.filter(b=>!s.fire.has(key(b.x,b.y)));s.score+=(before-s.bots.length)*180;
  if(s.fire.has(key(p.x,p.y))&&hurt(s,'Caught in a pulse'))continue;
  for(const b of s.bots){if(--b.wait<=0){b.wait=Math.max(12,25-s.stage*3)+(b.kind==='scout'?4:0);ai(s,b);}}
  if(s.bots.some(b=>b.x===p.x&&b.y===p.y)&&hurt(s,'Drone contact'))continue;
  const k=key(p.x,p.y),item=s.drops.get(k);if(item&&!s.fire.has(k)){s.drops.delete(k);if(item==='range')p.range=Math.min(5,p.range+1);else p.capacity=Math.min(4,p.capacity+1);s.score+=40;}
  if(!s.bots.length&&p.x===s.exit.x&&p.y===s.exit.y){s.score+=500+s.stage*100;s.over=s.stage===3?'won':'next';}
 }}
 return {W,H,key,make,solid,cells,danger,drop,detonate,path,step};
})();
window.TPC_REBELLION=(function rebellion(){
 const W=760,H=460,G=398,END=2820,clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
 function make(stage=1,score=0,lives=3){
  const gaps=stage===1?[[610,710],[1460,1560]]:stage===2?[[470,570],[1120,1235],[1900,2015]]:[[540,655],[1250,1360],[1970,2090]];
  const ground=[];let last=0;for(const [a,b] of gaps){ground.push({x:last,y:G,w:a-last,h:62});last=b;}ground.push({x:last,y:G,w:END-last,h:62});
  const ledges=stage===1?[{x:310,y:300,w:120,h:18},{x:920,y:305,w:145,h:18},{x:1770,y:285,w:145,h:18}]:stage===2?[{x:240,y:290,w:150,h:18},{x:810,y:302,w:120,h:18},{x:1550,y:280,w:140,h:18}]:[{x:255,y:290,w:140,h:18},{x:870,y:277,w:140,h:18},{x:1580,y:300,w:150,h:18}];
  const enemies=[];for(const g of ground){for(let x=g.x+260;x<Math.min(g.x+g.w-80,END-430);x+=340){enemies.push({x,y:G-40,w:34,h:40,lo:g.x+55,hi:g.x+g.w-44,hp:stage===3?3:2,dir:-1,cd:120+enemies.length*12,wind:0,kind:enemies.length%2?'turret':'runner'});}}
  enemies.push({x:END-230,y:G-86,w:84,h:86,lo:END-310,hi:END-120,hp:10+stage*4,dir:-1,cd:150,wind:0,kind:'boss'});
  return {stage,score,lives,player:{x:65,y:G-42,w:30,h:42,vx:0,vy:0,on:true,face:1,hp:100,immune:60,cd:0},ground,ledges,platforms:[...ground,...ledges],enemies,shots:[],hostile:[],pickups:[],ticks:0,over:'',reason:'',jumpHeld:false};
 }
 function clearLine(s,x,y,nx,ny){const len=Math.hypot(nx-x,ny-y);for(let t=8;t<len;t+=8){const a=x+(nx-x)*t/len,b=y+(ny-y)*t/len;if(s.platforms.some(p=>a>=p.x&&a<=p.x+p.w&&b>=p.y&&b<=p.y+p.h))return false;}return true;}
 function hurt(s,damage,why){const p=s.player;if(s.over||p.immune)return false;p.hp-=damage;p.immune=70;s.reason=why;if(p.hp>0)return true;return loseLife(s,why);}
 function loseLife(s,why){const p=s.player;s.lives--;s.reason=why;if(s.lives<=0){p.hp=0;s.over='lost';return true;}p.x=65;p.y=G-p.h;p.vx=p.vy=0;p.hp=100;p.on=true;p.immune=120;p.cd=0;s.hostile=[];s.shots=[];return true;}
 function shoot(s,aim){const p=s.player;if(p.cd)return;const vertical=aim===-1;p.cd=11;s.shots.push({x:p.x+p.w/2,y:p.y+19,vx:vertical?0:p.face*9,vy:vertical?-9:0,life:96});}
 function segmentBox(x,y,nx,ny,b){let lo=0,hi=1;for(const [a,d,m,M] of [[x,nx-x,b.x,b.x+b.w],[y,ny-y,b.y,b.y+b.h]]){if(Math.abs(d)<1e-9){if(a<m||a>M)return null;}else{let u=(m-a)/d,v=(M-a)/d;if(u>v)[u,v]=[v,u];lo=Math.max(lo,u);hi=Math.min(hi,v);if(lo>hi)return null;}}return lo;}
 function projectiles(s,hostile){const list=hostile?s.hostile:s.shots,p=s.player,remain=[];for(const q of list){const nx=q.x+q.vx,ny=q.y+q.vy;let block=Infinity;for(const g of s.platforms){const t=segmentBox(q.x,q.y,nx,ny,g);if(t!==null)block=Math.min(block,t);}
  const targets=hostile?[p]:s.enemies.filter(e=>e.hp>0);let hit=null,first=block;for(const e of targets){const t=segmentBox(q.x,q.y,nx,ny,e);if(t!==null&&t<first){first=t;hit=e;}}
  if(hit){if(hostile){const lives=s.lives;hurt(s,q.damage||16,'Hit by an enemy bolt');if(s.over||lives!==s.lives)return;}else{hit.hp--;if(!hit.hp){s.score+=hit.kind==='boss'?900:120;if(hit.kind!=='boss')s.pickups.push({x:hit.x+hit.w/2,y:G-20,w:15,h:15});}}continue;}
  if(block<Infinity)continue;q.x=nx;q.y=ny;if(--q.life>0&&q.x>=0&&q.x<=END&&q.y>=0&&q.y<H)remain.push(q);
 }if(hostile)s.hostile=remain;else s.shots=remain;}
 function step(s,input={},frames=1){for(let f=0;f<frames;f++){if(s.over)return;s.ticks++;const p=s.player;p.immune=Math.max(0,p.immune-1);p.cd=Math.max(0,p.cd-1);
  const dx=(input.right?1:0)-(input.left?1:0);p.vx=dx*4.3;if(dx)p.face=dx;p.x=clamp(p.x+p.vx,0,END-p.w);
  const jump=!!input.jump;if(jump&&!s.jumpHeld&&p.on){p.vy=-11.8;p.on=false;}s.jumpHeld=jump;
  const before=p.y+p.h;p.vy+=.52;p.y+=p.vy;p.on=false;
  if(p.vy>=0){const g=s.platforms.filter(g=>p.x+p.w>g.x&&p.x<g.x+g.w&&before<=g.y+.1&&p.y+p.h>=g.y).sort((a,b)=>a.y-b.y)[0];if(g){p.y=g.y-p.h;p.vy=0;p.on=true;}}
  if(p.y>H+40){loseLife(s,'Fell into a gap');continue;}
  if(input.fire)shoot(s,input.up?-1:0);
  const lives=s.lives;for(const e of s.enemies){if(e.hp<=0)continue;const dist=p.x-e.x,visible=Math.abs(dist)<580;
   if(!visible){e.wind=0;continue;}
   if(e.kind==='runner'||e.kind==='boss'){const speed=e.kind==='boss'?(e.hp<=6?1.75:.9):1.05+s.stage*.2;e.x=clamp(e.x+Math.sign(dist)*speed,e.lo,e.hi);e.dir=dist<0?-1:1;}
   if(e.wind>0){if(--e.wind===0){const x=e.x+e.w/2,y=e.y+e.h*.42,tx=p.x+p.w/2,ty=p.y+p.h*.55;if(clearLine(s,x,y,tx,ty)){const a=Math.atan2(ty-y,tx-x),spread=e.kind==='boss'&&e.hp<=6?[-.16,0,.16]:[0];for(const d of spread)s.hostile.push({x,y,vx:Math.cos(a+d)*4.1,vy:Math.sin(a+d)*4.1,life:160,damage:e.kind==='boss'?23:15});}e.cd=e.kind==='boss'?(e.hp<=6?65:100):135;}}
   else if(--e.cd<=0)e.wind=e.kind==='boss'?36:32;
   if(overlap(p,e))hurt(s,e.kind==='boss'?30:20,'Contact damage');
   if(s.over)return;if(s.lives!==lives)break;
  }
  if(s.lives!==lives)continue;
  projectiles(s,false);projectiles(s,true);if(s.over)return;if(s.lives!==lives)continue;
  s.pickups=s.pickups.filter(k=>{if(overlap(p,k)){p.hp=Math.min(100,p.hp+15);s.score+=35;return false;}return true;});
  if(p.x>END-74&&p.on&&!s.enemies.some(e=>e.hp>0)){s.score+=700+s.stage*200+p.hp*2;s.over=s.stage===3?'won':'next';}
 }}
 return {W,H,G,END,make,step,clearLine,segmentBox};
})();
