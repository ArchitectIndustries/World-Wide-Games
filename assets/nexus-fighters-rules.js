'use strict';
window.TPC_NEXUS=(function engine(){
 const W=960,H=540,FLOOR=440,LEFT=62,RIGHT=898,ROUND=65*60,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 const roster=[
 {id:'vela',name:'Vela',role:'Balanced duelist',accent:'#64e1df',dark:'#26617b',trim:'#e8f7ec',hp:104,speed:4.15,power:1,reach:1,regen:.52,shape:'crest',bio:'Balanced reach, stamina and damage. A good first choice.'},
 {id:'kestrel',name:'Kestrel',role:'Swift striker',accent:'#e8cd73',dark:'#806843',trim:'#fff4ca',hp:92,speed:5.05,power:.88,reach:.94,regen:.66,shape:'wing',bio:'Fast movement and rapid stamina recovery. Lower hull strength.'},
 {id:'rampart',name:'Rampart',role:'Heavy guardian',accent:'#c893e4',dark:'#63517d',trim:'#f8e5ff',hp:124,speed:3.35,power:1.21,reach:1.06,regen:.40,shape:'shield',bio:'Heavy armor and powerful strikes. Slow recovery and movement.'},
 {id:'solenne',name:'Solenne',role:'Range specialist',accent:'#ed967f',dark:'#8b4a57',trim:'#ffe1bf',hp:100,speed:3.9,power:.97,reach:1.17,regen:.50,shape:'horn',bio:'Longer strike reach, with a less agile close-range style.'}
 ];
 const arenas=[{name:'Aurora Terminal',sky:['#11263d','#3c6173'],far:'#45687b',near:'#162c42',glow:'#73d6df'},{name:'Ember Viaduct',sky:['#35233c','#a46659'],far:'#75465b',near:'#372d40',glow:'#fac088'},{name:'Nexus Observatory',sky:['#101b39','#3e3c6e'],far:'#55548e',near:'#222a4b',glow:'#c6a8ff'}];
 const moves={light:{start:6,active:4,recover:13,damage:8,reach:66,vertical:43,stun:23,cost:8,guardCost:13,push:13,rank:1},heavy:{start:15,active:5,recover:22,damage:18,reach:91,vertical:48,stun:33,cost:20,guardCost:25,push:27,rank:2},special:{start:13,active:9,recover:29,damage:29,reach:146,vertical:64,stun:39,cost:19,guardCost:36,push:40,rank:3}};
 const diff={rookie:{interval:20,guard:.30,attack:.55,chain:.25},standard:{interval:12,guard:.58,attack:.76,chain:.60},master:{interval:7,guard:.80,attack:.91,chain:.84}};
 const get=id=>roster.find(f=>f.id===id)||roster[0],empty=()=>({axis:0,jump:false,guard:false,light:false,heavy:false,special:false});
 function fighter(id,x,face){const f=get(id);return {id:f.id,x,y:0,vy:0,face,hp:f.hp,stamina:100,meter:20,attack:null,stun:0,blockstun:0,guard:false,walk:0,hitFlash:0,combo:0,maxCombo:0,hits:0,ai:{wait:0,axis:0,guard:false}}}
 function create({mode='solo',p1='vela',p2='rampart',difficulty='standard',rng=Math.random}={}){
  const id=get(p1).id,opponents=roster.map(f=>f.id).filter(x=>x!==id);
  const s={mode:mode==='local'?'local':'solo',p1:id,p2:get(p2).id,difficulty:diff[difficulty]?difficulty:'standard',rng,opponents,stage:0,arena:0,phase:'fight',wins:[0,0],round:1,tick:0,roundTick:0,time:ROUND,result:'',winner:-1,score:0,totalHits:0,bestCombo:0,events:[],fighters:[]};resetRound(s);return s;
 }
 function resetRound(s){s.fighters=[fighter(s.p1,285,1),fighter(s.mode==='local'?s.p2:s.opponents[s.stage],675,-1)];s.phase='fight';s.result='';s.winner=-1;s.time=ROUND;s.roundTick=0;s.events=[];}
 function next(s){if(s.phase==='round-over'){s.round++;resetRound(s);return true;}if(s.phase==='match-over'&&s.mode==='solo'){s.stage++;s.arena=s.stage;s.wins=[0,0];s.round=1;resetRound(s);return true;}return false;}
 function endRound(s,winner,reason){if(s.phase!=='fight')return;s.winner=winner;s.result=reason;s.phase='round-over';if(winner!==-1)s.wins[winner]++;
  if(s.mode==='solo'&&winner===0)s.score+=Math.round(450+s.fighters[0].hp*5+s.time/60*3+s.fighters[0].maxCombo*100);
  if(s.wins.some(v=>v>=2)){if(s.mode==='local')s.phase='local-over';else if(winner===1)s.phase='failed';else if(s.stage===s.opponents.length-1)s.phase='complete';else s.phase='match-over';}
  s.events.push({type:'round',winner,reason,phase:s.phase});}
 function canStart(f,kind){const m=moves[kind];if(!m||f.stun||f.blockstun||f.stamina<m.cost||(kind==='special'&&f.meter<45))return false;if(!f.attack)return true;const a=f.attack,old=moves[a.kind];return a.confirmed&&a.t>=old.start+old.active&&m.rank>old.rank;}
 function begin(f,kind){if(!canStart(f,kind))return false;const m=moves[kind];f.stamina-=m.cost;if(kind==='special')f.meter-=45;f.attack={kind,t:0,hit:false,confirmed:false,face:f.face};f.guard=false;return true;}
 function inputForCPU(s,i,level=s.difficulty){
  const f=s.fighters[i],o=s.fighters[1-i],p=diff[level]||diff.standard,dist=Math.abs(o.x-f.x),dir=o.x>=f.x?1:-1,reach=get(f.id).reach,ai=f.ai,out=empty();
  if(s.phase!=='fight')return out;
  if(--ai.wait<=0){ai.wait=p.interval+Math.floor(s.rng()*4);ai.axis=0;ai.guard=false;
   const threat=o.attack&&!o.attack.hit&&dist<moves[o.attack.kind].reach*get(o.id).reach+37;
   if(f.stun||f.blockstun){ai.guard=true;}
   else if(f.attack){if(f.attack.confirmed&&s.rng()<p.chain){if(canStart(f,'special'))out.special=true;else if(canStart(f,'heavy'))out.heavy=true;}}
   else if(threat&&f.y<1&&f.stamina>15&&s.rng()<p.guard){ai.guard=true;}
   else if(dist>99*reach){ai.axis=dir;if(dist>185&&s.rng()<.13&&f.y===0)out.jump=true;}
   else if(f.stamina<16){ai.axis=-dir;ai.guard=s.rng()<.25;}
   else if(s.rng()<p.attack){if(f.meter>=45&&dist<144*reach&&s.rng()<.28)out.special=true;else if(dist>69*reach||s.rng()<.33)out.heavy=true;else out.light=true;}
   else {ai.axis=dist>70*reach?dir:-dir;ai.guard=s.rng()<.4;}
  }
  out.axis=ai.axis;out.guard=ai.guard;return out;
 }
 function step(s,inputs){
  if(s.phase!=='fight')return false;s.tick++;s.roundTick++;s.events=[];s.time=Math.max(0,s.time-1);
  const fs=s.fighters;
  for(let i=0;i<2;i++){const f=fs[i],o=fs[1-i],u=inputs[i]||empty(),spec=get(f.id);f.hitFlash=Math.max(0,f.hitFlash-1);f.stun=Math.max(0,f.stun-1);f.blockstun=Math.max(0,f.blockstun-1);
   if(f.attack){const a=f.attack,m=moves[a.kind];if(++a.t>=m.start+m.active+m.recover)f.attack=null;}
   if(!f.attack)f.face=o.x>=f.x?1:-1;
   const kind=u.special?'special':u.heavy?'heavy':u.light?'light':null;if(kind&&begin(f,kind))s.events.push({type:'attack',fighter:i,kind});
   f.guard=!!u.guard&&!f.attack&&!f.stun&&f.y<=0&&f.stamina>1;
   if(u.jump&&f.y<=0&&!f.attack&&!f.stun&&!f.blockstun&&!f.guard){f.vy=11.6;f.y=.01;}
   if(f.y>0||f.vy>0){f.y+=f.vy;f.vy-=.56;if(f.y<=0){f.y=0;f.vy=0;}}
   const axis=Number.isFinite(u.axis)?clamp(u.axis,-1,1):0,rate=f.stun||f.blockstun?0:f.attack?.16:f.guard?.22:1;
   f.x=clamp(f.x+axis*spec.speed*rate*(f.y>0?.87:1),LEFT,RIGHT);if(axis&&rate>0)f.walk+=Math.abs(axis)*rate*.24;
   if(!f.attack&&!f.stun&&!f.guard)f.stamina=clamp(f.stamina+spec.regen,0,100);
  }
  if(Math.abs(fs[0].y-fs[1].y)<62){const a=fs[0].x<=fs[1].x?fs[0]:fs[1],b=a===fs[0]?fs[1]:fs[0],gap=49;if(b.x-a.x<gap){let mid=(a.x+b.x)/2;mid=clamp(mid,LEFT+gap/2,RIGHT-gap/2);a.x=mid-gap/2;b.x=mid+gap/2;}}
  for(let i=0;i<2;i++)if(!fs[i].attack)fs[i].face=fs[1-i].x>=fs[i].x?1:-1;
  const hits=[];
  for(let i=0;i<2;i++){const f=fs[i],o=fs[1-i],a=f.attack;if(!a||a.hit)continue;const m=moves[a.kind],spec=get(f.id),dx=(o.x-f.x)*a.face;if(a.t<m.start||a.t>=m.start+m.active||dx<0||dx>m.reach*spec.reach||Math.abs(o.y-f.y)>m.vertical)continue;
   a.hit=true;const facing=(f.x-o.x)*o.face>0,blocked=o.guard&&facing&&o.stamina>=m.guardCost,guardBreak=o.guard&&facing&&!blocked,combo=blocked?0:o.stun>0?Math.min(6,f.combo+1):1;
   a.confirmed=!blocked;hits.push({i,f,o,a,m,blocked,guardBreak,combo,damage:Math.max(1,Math.round(m.damage*spec.power*(blocked?.15:Math.max(.65,1-(combo-1)*.09))))});
  }
  for(const h of hits){const {i,f,o,a,m,blocked,guardBreak,combo,damage}=h;const actual=Math.min(o.hp,damage);o.hp=clamp(o.hp-damage,0,get(o.id).hp);o.hitFlash=7;o.meter=clamp(o.meter+actual*.75,0,100);f.meter=clamp(f.meter+(blocked?2:actual*.85+5),0,100);
   if(blocked){o.stamina=Math.max(0,o.stamina-m.guardCost);o.blockstun=7;f.combo=0;}else{o.guard=false;o.stamina=guardBreak?0:o.stamina;o.stun=m.stun+(guardBreak?12:0);o.attack=null;f.combo=combo;f.maxCombo=Math.max(f.maxCombo,combo);f.hits++;if(i===0&&s.mode==='solo'){s.totalHits++;s.bestCombo=Math.max(s.bestCombo,combo);s.score+=actual*6+(combo>1?30*combo:0);}}
   o.x=clamp(o.x+a.face*m.push*(blocked?.45:1),LEFT,RIGHT);s.events.push({type:blocked?'block':guardBreak?'break':'hit',fighter:i,target:1-i,kind:a.kind,damage:actual,combo,x:o.x,y:FLOOR-o.y-79});
  }
  if(fs[0].hp<=0||fs[1].hp<=0){endRound(s,fs[0].hp===fs[1].hp?-1:fs[0].hp<=0?1:0,'Knockout');}
  else if(s.time===0){const a=fs[0].hp*get(fs[1].id).hp,b=fs[1].hp*get(fs[0].id).hp;endRound(s,a===b?-1:a>b?0:1,'Time');}
  return true;
 }
 return {W,H,FLOOR,LEFT,RIGHT,ROUND,roster,arenas,moves,diff,get,empty,create,next,step,inputForCPU,canStart};
})();
