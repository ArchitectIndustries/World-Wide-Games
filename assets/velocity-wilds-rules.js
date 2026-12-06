'use strict';
window.TPC_VELOCITY=(function engine(){
 const W=960,H=540,COURSES=5,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
 const themes=[
 {name:'Fernwake Coast',sky:['#163d57','#a4d9bd'],far:'#568c85',near:'#2f665d',soil:'#304d45',grass:'#86df9c',accent:'#f7df8e',islands:3,gap:155,target:9},
 {name:'Amber Railworks',sky:['#553b46','#e7b68b'],far:'#ad7c6c',near:'#78514b',soil:'#55484d',grass:'#f4c17b',accent:'#ffe6a4',islands:3,gap:180,target:10},
 {name:'Cloudglass Ridge',sky:['#234563','#c6e4ee'],far:'#7195a5',near:'#496c86',soil:'#31465d',grass:'#a1e5f5',accent:'#e7f4ff',islands:4,gap:195,target:13},
 {name:'Violet Ravine',sky:['#352a51','#ad8aa9'],far:'#83678d',near:'#554d78',soil:'#3d3754',grass:'#c5b0f4',accent:'#f8ce9a',islands:4,gap:225,target:14},
 {name:'Solar Meridian',sky:['#183546','#f0b975'],far:'#9f7767',near:'#69515b',soil:'#393e47',grass:'#fbd188',accent:'#a1f6dd',islands:5,gap:245,target:19}
 ];
 const empty=()=>({axis:0,jump:false,boost:false,brake:false});
 function groundY(g,x){for(let j=1;j<g.pts.length;j++){const [a,y]=g.pts[j-1],[b,z]=g.pts[j];if(x<=b)return y+(z-y)*clamp((x-a)/(b-a),0,1);}return g.pts[g.pts.length-1][1];}
 function layout(i){
  const theme=themes[i],ground=[],platforms=[],shards=[],hazards=[],pads=[],checkpoints=[];let x=0,id=0;
  for(let j=0;j<theme.islands;j++){
   const len=1460+(j%2)*90+i*30,base=365+((i+j)%3-1)*15,amp=30+i*5,sign=(i+j)%2?1:-1;
   const pts=[[x,base],[x+135,base],[x+270,base+sign*amp],[x+425,base+sign*amp],[x+575,base-sign*amp],[x+730,base-sign*amp],[x+875,base],[x+1000,base],[x+1125,base+amp*.55],[x+1260,base],[x+len,base]];
   ground.push({id:'g'+j,x,end:x+len,pts});if(j)checkpoints.push({x:x+75,y:base,island:j});
   const y=base+sign*amp-94;platforms.push({id:'p'+j,x:x+300,end:x+565,y});
   // A second raised route lets careful jumps bypass the low obstacle.
   platforms.push({id:'q'+j,x:x+920,end:x+1110,y:base-88});
   for(let k=0;k<5;k++)shards.push({id:id++,x:x+330+k*50,y:y-24,upper:true});
   for(let k=0;k<3;k++)shards.push({id:id++,x:x+945+k*65,y:base-112,upper:true});
   for(let k=0;k<8;k++){let xx=x+110+k*145;shards.push({id:id++,x:xx,y:groundY(ground[j],xx)-22,upper:false});}
   pads.push({x:x+175,type:'boost',id:'b'+j},{x:x+350,type:'spring',id:'s'+j});
   hazards.push({x:x+660+(j%2)*20,w:26+i*7,id:'h'+j});
   if(i>=2)hazards.push({x:x+240,w:24+i*4,id:'k'+j});
   x+=len+(j===theme.islands-1?0:theme.gap+(j%2)*20);
  }
  return {i,theme,ground,platforms,shards,hazards,pads,checkpoints,end:x,goal:x-90};
 }
 function supports(l,x){return [...l.ground.filter(g=>x>=g.x&&x<=g.end).map(g=>({id:g.id,y:groundY(g,x),g})),...l.platforms.filter(p=>x>=p.x&&x<=p.end).map(p=>({id:p.id,y:p.y,p}))].sort((a,b)=>a.y-b.y);}
 function create(i=0){i=clamp(Number.isInteger(i)?i:0,0,COURSES-1);const l=layout(i),p={x:65,y:groundY(l.ground[0],65),vx:0,vy:0,on:'g0',face:1,coyote:6,buffer:0,charge:60,immune:0,checkpoint:0};return {l,p,ticks:0,penalty:0,shards:new Set(),usedPads:new Set(),falls:0,hits:0,phase:'run',events:[],upper:0,peak:0,boostFrames:0};}
 function time(s){return (s.ticks+s.penalty)/60;}
 function medal(s){const t=time(s),target=s.l.theme.target;return t<=target?'Gold':t<=target*1.45?'Silver':'Bronze';}
 function score(s){return s.phase==='done'?Math.max(100,Math.round(1200+s.shards.size*45+Math.max(0,s.l.theme.target-time(s))*70-s.falls*120-s.hits*25)):0;}
 function respawn(s){const p=s.p,cp=p.checkpoint?s.l.checkpoints[p.checkpoint-1]:{x:65,y:groundY(s.l.ground[0],65),island:0};s.falls++;s.penalty+=180;Object.assign(p,{x:cp.x,y:cp.y,vx:0,vy:0,on:'g'+cp.island,face:1,coyote:6,buffer:0,charge:Math.max(40,p.charge),immune:75});s.events.push({type:'fall'});}
 function step(s,u=empty()){
  if(s.phase!=='run')return false;s.ticks++;s.events=[];const p=s.p,l=s.l,axis=Number.isFinite(u.axis)?clamp(u.axis,-1,1):0;
  p.immune=Math.max(0,p.immune-1);p.buffer=u.jump?7:Math.max(0,p.buffer-1);p.coyote=p.on?6:Math.max(0,p.coyote-1);
  if(axis)p.face=Math.sign(axis);
  const support=supports(l,p.x).find(a=>a.id===p.on),slope=support?.g?(groundY(support.g,p.x+4)-groundY(support.g,p.x-4))/8:0;
  const boosting=!!u.boost&&p.charge>0&&(Math.abs(p.vx)>1||axis!==0);
  if(boosting){p.charge=Math.max(0,p.charge-.78);s.boostFrames++;}else p.charge=clamp(p.charge+(p.on?.28:.12),0,100);
  const cap=boosting?16.5:12.2,accel=p.on?.48:.26;
  if(axis){const old=p.vx;p.vx+=axis*(boosting?.83:accel);if(Math.abs(p.vx)>cap&&Math.sign(p.vx)===axis)p.vx=Math.sign(p.vx)*Math.max(cap,Math.abs(old)*.978);}else p.vx*=p.on?.94:.991;
  if(p.on)p.vx+=slope*.46;if(u.brake)p.vx*=.76;
  p.vx=clamp(p.vx,-17,17);if(Math.abs(p.vx)<.035)p.vx=0;
  if(p.buffer&&p.coyote){p.on=null;p.coyote=0;p.buffer=0;p.vy=-14.5;p.y-=.1;s.events.push({type:'jump'});}
  const ox=p.x,oy=p.y,oldOn=p.on;p.x=clamp(p.x+p.vx,22,l.end-22);
  const list=supports(l,p.x),same=list.find(a=>a.id===oldOn);
  if(oldOn&&same){p.y=same.y;p.vy=0;}
  else {p.on=null;p.vy=Math.min(20,p.vy+.56);p.y+=p.vy;
   if(p.vy>=0){for(const a of list){const oldY=a.g&&ox>=a.g.x&&ox<=a.g.end?groundY(a.g,ox):a.y;if(oy<=oldY+.2&&p.y>=a.y){p.y=a.y;p.vy=0;p.on=a.id;p.coyote=6;s.events.push({type:'land',upper:a.id[0]!=='g'});break;}}}
  }
  if(p.on&&p.on[0]!=='g')s.upper++;
  for(const cp of l.checkpoints)if(p.on==='g'+cp.island&&p.x>=cp.x&&p.checkpoint<cp.island){p.checkpoint=cp.island;s.events.push({type:'checkpoint'});}
  for(const pad of l.pads){const g=l.ground.find(g=>pad.x>=g.x&&pad.x<=g.end);if(!p.on||p.on!==g.id||Math.abs(p.x-pad.x)>17||s.usedPads.has(pad.id))continue;s.usedPads.add(pad.id);
   if(pad.type==='boost'){p.vx=p.face*Math.max(13,Math.abs(p.vx));p.charge=Math.min(100,p.charge+30);}else{p.on=null;p.coyote=0;p.vy=-15.5;p.y-=.2;}s.events.push({type:pad.type});
  }
  for(const q of l.shards)if(!s.shards.has(q.id)&&Math.abs(p.x-q.x)<24&&Math.abs(p.y-23-q.y)<27){s.shards.add(q.id);p.charge=Math.min(100,p.charge+4);s.events.push({type:'shard'});}
  if(!p.immune)for(const h of l.hazards){const g=l.ground.find(g=>h.x>=g.x&&h.x<=g.end),y=groundY(g,h.x);if(Math.abs(p.x-h.x)<h.w/2+12&&Math.abs(p.y-y)<23){p.immune=85;p.vx*=.45;p.charge=Math.max(0,p.charge-15);p.vy=-6;p.on=null;p.y-=.2;s.hits++;s.penalty+=45;s.events.push({type:'hit'});break;}}
  s.peak=Math.max(s.peak,Math.abs(p.vx));if(p.y>H+80){respawn(s);return true;}
  if(p.x>=l.goal&&p.on==='g'+(l.ground.length-1)){s.phase='done';s.events.push({type:'finish'});}
  return true;
 }
 function readProgress(raw){const out={unlocked:0,best:Array(COURSES).fill(null),bestScore:0};if(!raw||typeof raw!=='object')return out;out.unlocked=Number.isInteger(raw.unlocked)?clamp(raw.unlocked,0,COURSES-1):0;for(let i=0;i<COURSES;i++){const x=raw.best?.[i];if(Number.isFinite(x)&&x>0&&x<3600)out.best[i]=x;}while(out.unlocked>0&&out.best[out.unlocked-1]===null)out.unlocked--;if(Number.isSafeInteger(raw.bestScore)&&raw.bestScore>=0)out.bestScore=raw.bestScore;return out;}
 function award(progress,s){if(s.phase!=='done'||s.l.i>progress.unlocked)return false;let i=s.l.i,t=Math.round(time(s)*100)/100;progress.best[i]=progress.best[i]===null?t:Math.min(t,progress.best[i]);progress.unlocked=Math.max(progress.unlocked,Math.min(COURSES-1,i+1));return true;}
 return {W,H,COURSES,themes,empty,layout,groundY,supports,create,step,time,medal,score,readProgress,award,respawn};
})();
