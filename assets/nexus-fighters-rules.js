'use strict';
window.TPC_NEXUS=(function engine(){
 const W=960,H=540,FLOOR=440,LEFT=62,RIGHT=898,ROUND=65*60,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 const roster=[
 {id:'vela',name:'Vela',role:'Pulse duelist',accent:'#64e1df',dark:'#26617b',trim:'#e8f7ec',hp:104,speed:4.15,power:1,reach:1,regen:.52,shape:'crest',signature:'Pulse Lance',bio:'Controls mid-range with a traveling energy bolt.',style:'zone',faction:"Relay",origin:"A signal duelist who seeks the missing records of the first Nexus tournament."},
 {id:'kestrel',name:'Kestrel',role:'Rushdown striker',accent:'#e8cd73',dark:'#806843',trim:'#fff4ca',hp:92,speed:5.05,power:.88,reach:.94,regen:.66,shape:'wing',signature:'Gale Rush',bio:'Fast recovery and an advancing special for close pressure.',style:'rush',faction:"Verdant",origin:"A courier raised among independent wind farms, racing to free her guild."},
 {id:'rampart',name:'Rampart',role:'Armored grappler',accent:'#c893e4',dark:'#63517d',trim:'#f8e5ff',hp:124,speed:3.35,power:1.21,reach:1.06,regen:.40,shape:'shield',signature:'Citadel Crash',bio:'An armored special absorbs one normal strike; enhanced throws.',style:'grapple',faction:"Crown",origin:"A former royal guard now protecting civilians against his old masters."},
 {id:'solenne',name:'Solenne',role:'Reach specialist',accent:'#ed967f',dark:'#8b4a57',trim:'#ffe1bf',hp:100,speed:3.9,power:.97,reach:1.17,regen:.50,shape:'horn',signature:'Solar Skewer',bio:'Exceptional reach, strong spacing and long recovery.',style:'zone',faction:"Crown",origin:"A champion whose loyalty to the Crown is tested by the next generation."},
 {id:'nyx',name:'Nyx',role:'Evasive assassin',accent:'#9daeff',dark:'#3f4b88',trim:'#e1e6ff',hp:88,speed:4.8,power:.91,reach:1,regen:.60,shape:'veil',signature:'Phantom Step',bio:'A brief evasive window followed by a fast advancing slash.',style:'rush',faction:"Relay",origin:"A shadow operative carrying evidence that could dismantle the circuit."},
 {id:'orion',name:'Orion',role:'Counter fighter',accent:'#9ae5a6',dark:'#326952',trim:'#dff6ce',hp:108,speed:3.8,power:1.05,reach:1.03,regen:.49,shape:'visor',signature:'Skybreaker',bio:'High-reaching anti-air special launches opponents.',style:'counter',faction:"Verdant",origin:"A reactor defender pursuing a lasting accord between rival factions."},
 {"id":"astra","name":"Astra","role":"High guard breaker","accent":"#e6a7d1","dark":"#694467","trim":"#fff1df","hp":96,"speed":4.45,"power":1.02,"reach":1.06,"regen":0.54,"shape":"crown","signature":"Starfall","bio":"An overhead descending strike punishes crouch guard.","style":"rush","faction":"Crown","origin":"A former observatory champion challenging the Crown’s monopoly on the circuit."},
 {"id":"bront","name":"Bront","role":"Siege heavyweight","accent":"#ffb074","dark":"#7b493a","trim":"#ffdfbe","hp":132,"speed":3.15,"power":1.15,"reach":1.08,"regen":0.37,"shape":"forge","signature":"Faultline","bio":"A powerful low strike with unusually high guard cost.","style":"grapple","faction":"Forge","origin":"A viaduct engineer who built his own exoskeleton to protect his district."},
 {"id":"mirage","name":"Mirage","role":"Long-range tactician","accent":"#8ad8ff","dark":"#355b85","trim":"#e0f6ff","hp":90,"speed":4.05,"power":0.92,"reach":1.11,"regen":0.58,"shape":"halo","signature":"Prism Arc","bio":"A long-lived energy shot with generous vertical reach.","style":"zone","faction":"Relay","origin":"A signal archivist pursuing the truth behind the circuit’s founding."},
 {"id":"riven","name":"Riven","role":"Mobile breaker","accent":"#f08089","dark":"#742e4b","trim":"#ffe1df","hp":94,"speed":4.85,"power":1.01,"reach":0.96,"regen":0.55,"shape":"blade","signature":"Redline","bio":"A swift, committed forward lunge with high guard pressure.","style":"rush","faction":"Forge","origin":"An independent courier whose rival is the armored champion Rampart."},
 {"id":"sage","name":"Sage","role":"Defensive technician","accent":"#b5e1c1","dark":"#416957","trim":"#f5ffe1","hp":110,"speed":3.75,"power":0.96,"reach":1.08,"regen":0.7,"shape":"monk","signature":"Stillpoint","bio":"A low-cost armored counter strike; slower startup rewards anticipation.","style":"counter","faction":"Verdant","origin":"A reactor custodian who entered the tournament to negotiate peace."},
 {"id":"cinder","name":"Cinder","role":"Low-pressure specialist","accent":"#f5c85f","dark":"#855830","trim":"#fff0b0","hp":99,"speed":4.4,"power":1.04,"reach":1,"regen":0.48,"shape":"flare","signature":"Ember Slide","bio":"A fast low advancing attack that forces crouching defense.","style":"rush","faction":"Forge","origin":"A foundry prodigy whose inventions are outlawed by the Crown."},
 {"id":"equinox","name":"Equinox","role":"Stance disruptor","accent":"#b2a4ef","dark":"#4e477e","trim":"#f0eaff","hp":102,"speed":4.05,"power":1.03,"reach":1.12,"regen":0.53,"shape":"dual","signature":"Eclipse Heel","bio":"A wide overhead strike that launches a grounded opponent.","style":"counter","faction":"Relay","origin":"A former guard who deserted after learning the tournament’s hidden rules."},
 {"id":"titan","name":"Titan","role":"Power grappler","accent":"#c3b6a0","dark":"#545d68","trim":"#fff0c8","hp":138,"speed":3.05,"power":1.18,"reach":1.04,"regen":0.36,"shape":"colossus","signature":"Gravity Clamp","bio":"A close-range special throw, vulnerable to jumping or throw escapes.","style":"grapple","faction":"Crown","origin":"The Crown’s former enforcer seeking control of his own future."},
 {"id":"zephyr","name":"Zephyr","role":"Aerial skirmisher","accent":"#a6f2dd","dark":"#327b80","trim":"#e4fff4","hp":89,"speed":5,"power":0.9,"reach":1,"regen":0.63,"shape":"fin","signature":"Updraft","bio":"A long vertical anti-air launcher with rapid recovery.","style":"rush","faction":"Verdant","origin":"A wind-tunnel racer defending the reactor’s independent guild."},
 {"id":"umbra","name":"Umbra","role":"Evasive controller","accent":"#b597ce","dark":"#3d2e59","trim":"#efe2fa","hp":100,"speed":4.25,"power":1.02,"reach":1.1,"regen":0.5,"shape":"mask","signature":"Null Wave","bio":"A slow advancing phase strike with extended reach.","style":"zone","faction":"Relay","origin":"A masked challenger searching for the source of the Nexus signal."}
 ];
 const arenas=[{name:'Aurora Terminal',sky:['#11263d','#3c6173'],far:'#45687b',near:'#162c42',glow:'#73d6df'},{name:'Ember Viaduct',sky:['#35233c','#a46659'],far:'#75465b',near:'#372d40',glow:'#fac088'},{name:'Nexus Observatory',sky:['#101b39','#3e3c6e'],far:'#55548e',near:'#222a4b',glow:'#c6a8ff'},{name:'Verdant Reactor',sky:['#142f32','#4e8270'],far:'#436c5e',near:'#153c3c',glow:'#a0e6ad'},{name:'Obsidian Crown',sky:['#211c33','#69576f'],far:'#60506d',near:'#30283d',glow:'#ffbc88'},...[{"name":"Glass Harbor","sky":["#183443","#719aa8"],"far":"#506b82","near":"#26464e","glow":"#96f2e2"},{"name":"Iron Cathedral","sky":["#39292c","#896955"],"far":"#795e56","near":"#39313c","glow":"#ffd0a0"},{"name":"Eclipse Spire","sky":["#171c40","#584c80"],"far":"#4a4a72","near":"#27283e","glow":"#b9b1ff"}]];
 const moves={
 light:{start:6,active:4,recover:13,damage:8,reach:66,vertical:43,stun:23,cost:8,guardCost:13,push:13,rank:1,height:'mid'},
 heavy:{start:15,active:5,recover:22,damage:18,reach:91,vertical:48,stun:33,cost:20,guardCost:25,push:27,rank:2,height:'mid'},
 sweep:{start:11,active:5,recover:24,damage:13,reach:89,vertical:18,stun:29,cost:15,guardCost:19,push:17,rank:2,height:'low'},
 overhead:{start:19,active:5,recover:24,damage:19,reach:83,vertical:55,stun:31,cost:21,guardCost:24,push:22,rank:2,height:'high'},
 launcher:{start:12,active:5,recover:25,damage:12,reach:83,vertical:105,stun:38,cost:18,guardCost:22,push:9,rank:2,height:'mid',launch:7.2},
 air:{start:7,active:7,recover:15,damage:12,reach:78,vertical:92,stun:24,cost:11,guardCost:15,push:14,rank:1,height:'high'},
 throw:{start:9,active:3,recover:31,damage:18,reach:62,vertical:15,stun:36,cost:19,guardCost:0,push:30,rank:0,height:'throw'},
 special:{start:13,active:9,recover:29,damage:24,reach:146,vertical:76,stun:39,cost:19,meter:45,guardCost:36,push:32,rank:3,height:'mid'},
 technique:{start:12,active:5,recover:24,damage:15,reach:100,vertical:54,stun:30,cost:15,meter:20,guardCost:21,push:19,rank:2,height:'mid'},
 super:{start:17,active:9,recover:42,damage:41,reach:179,vertical:115,stun:52,cost:24,meter:100,guardCost:53,push:46,rank:4,height:'mid'}
 };
 const signatures={
 vela:{projectile:true,reach:130,damage:22,start:12,active:5,recover:26,vertical:52,stun:38},
 kestrel:{lunge:5.8,reach:90,damage:24,start:9,active:8,recover:19,vertical:65},
 rampart:{armor:true,reach:123,damage:32,start:19,active:7,recover:32,guardCost:51},
 solenne:{reach:190,damage:27,start:15,active:6,recover:35,vertical:85},
 nyx:{evade:true,lunge:6.4,reach:100,damage:23,start:11,active:6,recover:24},
 orion:{launch:9,reach:108,damage:26,start:10,active:7,recover:25,vertical:154},
 astra:{"height":"high","reach":116,"damage":26,"start":17,"active":6,"recover":24},
 bront:{"height":"low","armor":true,"reach":108,"damage":30,"start":20,"active":6,"recover":36,"guardCost":54,"vertical":24},
 mirage:{"projectile":true,"reach":155,"damage":21,"start":16,"active":6,"recover":30,"vertical":90,"speed":9,"life":65},
 riven:{"lunge":7,"reach":79,"damage":25,"start":12,"active":6,"recover":30,"guardCost":43},
 sage:{"armor":true,"cost":12,"meter":35,"reach":95,"damage":23,"start":18,"active":6,"recover":21},
 cinder:{"height":"low","lunge":5,"reach":92,"damage":22,"start":10,"active":6,"recover":27,"vertical":20},
 equinox:{"height":"high","launch":6.5,"reach":128,"damage":24,"start":18,"active":7,"recover":30},
 titan:{"height":"throw","reach":69,"damage":34,"start":13,"active":4,"recover":39,"vertical":15},
 zephyr:{"launch":10,"reach":94,"damage":20,"start":9,"active":7,"recover":19,"vertical":170},
 umbra:{"evade":true,"lunge":3.4,"reach":152,"damage":23,"start":15,"active":7,"recover":31}
 };
 const supers={"vela":{"name":"Aurora Break","damage":41,"reach":179,"vertical":115},"kestrel":{"name":"Tempest Run","lunge":6,"damage":35,"start":12,"reach":117,"recover":34},"rampart":{"name":"Fortress Ruin","armor":true,"damage":46,"start":24,"reach":157,"recover":49,"guardCost":65},"solenne":{"name":"Corona Spear","damage":39,"reach":226,"start":20,"recover":45},"nyx":{"name":"Midnight Passage","evade":true,"lunge":7,"damage":37,"start":13,"reach":120,"recover":40},"orion":{"name":"Heavenward","launch":12,"damage":38,"reach":135,"vertical":180,"start":15},"astra":{"name":"Falling Constellation","height":"high","damage":40,"reach":145,"start":19,"vertical":110},"bront":{"name":"Seismic Crown","height":"low","armor":true,"damage":44,"reach":144,"vertical":20,"start":26,"guardCost":62},"mirage":{"name":"Prismatic Horizon","projectile":true,"damage":36,"reach":150,"vertical":110,"start":20,"speed":17,"life":40},"riven":{"name":"Crimson Vector","lunge":8,"damage":38,"reach":105,"start":14,"guardCost":60},"sage":{"name":"Silent Mountain","armor":true,"damage":35,"reach":129,"start":17,"recover":29},"cinder":{"name":"Magma Traverse","height":"low","lunge":5,"damage":38,"reach":124,"start":16,"vertical":24},"equinox":{"name":"Total Eclipse","height":"high","launch":9,"damage":38,"reach":169,"start":23},"titan":{"name":"Event Horizon","height":"throw","damage":49,"reach":75,"vertical":15,"start":19,"recover":50},"zephyr":{"name":"Storm Ascendant","launch":13,"damage":35,"reach":124,"vertical":190,"start":12,"recover":34},"umbra":{"name":"Dark Meridian","evade":true,"lunge":4,"damage":40,"reach":168,"start":21,"recover":40}};
 const techniques={"vela":{"name":"Relay Spark","projectile":true,"damage":13,"start":10,"active":4,"recover":22,"reach":110,"vertical":45,"speed":11,"life":31},"kestrel":{"name":"Crosswind","lunge":5,"damage":15,"reach":83,"start":8,"active":5,"recover":19},"rampart":{"name":"Bulwark Bash","armor":true,"damage":18,"reach":88,"start":15,"active":5,"recover":24,"guardCost":32},"solenne":{"name":"Sun Needle","damage":15,"reach":143,"start":12,"active":4,"recover":27},"nyx":{"name":"Veil Slip","evade":true,"lunge":3.4,"damage":14,"reach":91,"start":10,"active":5,"recover":22},"orion":{"name":"Intercept","launch":6.4,"damage":14,"reach":92,"vertical":120,"start":9,"active":5,"recover":23},"astra":{"name":"Crescent Descent","height":"high","damage":16,"reach":96,"start":14,"active":5,"recover":24},"bront":{"name":"Forge Tremor","height":"low","damage":17,"reach":95,"vertical":20,"start":16,"active":6,"recover":28,"guardCost":34},"mirage":{"name":"Refraction","projectile":true,"damage":12,"reach":115,"vertical":75,"start":12,"active":4,"recover":23,"speed":8,"life":41},"riven":{"name":"Vector Cut","lunge":5.8,"damage":15,"reach":79,"start":9,"active":5,"recover":25},"sage":{"name":"Rooted Palm","armor":true,"damage":14,"reach":90,"start":13,"active":5,"recover":19,"meter":15,"cost":12},"cinder":{"name":"Coal Sweep","height":"low","lunge":3,"damage":15,"reach":90,"vertical":20,"start":10,"active":5,"recover":23},"equinox":{"name":"Twilight Arc","height":"high","damage":16,"reach":112,"start":15,"active":5,"recover":25},"titan":{"name":"Iron Clinch","height":"throw","damage":22,"reach":66,"vertical":15,"start":11,"active":4,"recover":30},"zephyr":{"name":"Jet Lift","launch":7.5,"damage":13,"reach":88,"vertical":132,"start":8,"active":5,"recover":19},"umbra":{"name":"Shadow Reach","evade":true,"damage":15,"reach":123,"start":14,"active":5,"recover":26}};
 const diff={rookie:{interval:20,guard:.28,attack:.58,chain:.24,advanced:.10},standard:{interval:11,guard:.57,attack:.76,chain:.60,advanced:.45},master:{interval:6,guard:.80,attack:.91,chain:.88,advanced:.82}};
 const get=id=>roster.find(f=>f.id===id)||roster[0],moveData=(f,k)=>k==='technique'?{...moves.technique,...techniques[f.id]}:k==='special'?{...moves.special,...signatures[f.id]}:k==='super'?{...moves.super,...supers[f.id]}:k==='throw'&&['rampart','titan','bront'].includes(f.id)?{...moves.throw,damage:f.id==='titan'?27:25,reach:70}:moves[k],
 empty=()=>({axis:0,jump:false,guard:false,crouch:false,light:false,heavy:false,special:false,launcher:false,throw:false,parry:false,dash:false,super:false,technique:false});
 function fighter(id,x,face){const f=get(id);return {id:f.id,x,y:0,vy:0,face,hp:f.hp,stamina:100,meter:20,attack:null,stun:0,blockstun:0,guard:false,crouch:false,walk:0,hitFlash:0,combo:0,maxCombo:0,hits:0,dash:0,dashDir:0,invuln:0,parry:0,parryLock:0,tech:0,buffer:null,armor:0,ai:{wait:0,axis:0,guard:false,crouch:false}};}
 function create({mode='solo',p1='vela',p2='rampart',difficulty='standard',arena=0,dummy='stand',rng=Math.random}={}){
  const id=get(p1).id,opponents=roster.map(f=>f.id).filter(x=>x!==id);
  const s={mode:['local','training'].includes(mode)?mode:'solo',p1:id,p2:get(p2).id,difficulty:diff[difficulty]?difficulty:'standard',dummy:['stand','guard','low','cpu'].includes(dummy)?dummy:'stand',rng,opponents,stage:0,arena:mode==='solo'?0:clamp(Number.isInteger(arena)?arena:0,0,arenas.length-1),phase:'fight',wins:[0,0],round:1,tick:0,roundTick:0,time:ROUND,result:'',winner:-1,score:0,totalHits:0,bestCombo:0,events:[],fighters:[],projectiles:[]};resetRound(s);return s;
 }
 function resetRound(s){s.fighters=[fighter(s.p1,285,1),fighter(s.mode==='solo'?s.opponents[s.stage]:s.p2,675,-1)];if(s.mode==='training')s.fighters.forEach(f=>f.meter=100);s.phase='fight';s.result='';s.winner=-1;s.time=ROUND;s.roundTick=0;s.events=[];s.projectiles=[];}
 function next(s){if(s.phase==='round-over'){s.round++;resetRound(s);return true;}if(s.phase==='match-over'&&s.mode==='solo'){s.stage++;s.arena=s.stage%arenas.length;s.wins=[0,0];s.round=1;resetRound(s);return true;}return false;}
 function endRound(s,winner,reason){if(s.phase!=='fight'||s.mode==='training')return;s.winner=winner;s.result=reason;s.phase='round-over';if(winner!==-1)s.wins[winner]++;
  if(s.mode==='solo'&&winner===0)s.score+=Math.round(450+s.fighters[0].hp*5+s.time/60*3+s.fighters[0].maxCombo*100);
  if(s.wins.some(v=>v>=2)){if(s.mode==='local')s.phase='local-over';else if(winner===1)s.phase='failed';else if(s.stage===s.opponents.length-1)s.phase='complete';else s.phase='match-over';}s.events.push({type:'round',winner,reason,phase:s.phase});}
 function canStart(f,kind){const m=moveData(f,kind);if(!m||f.stun||f.blockstun||f.dash||f.parry||f.parryLock||f.stamina<m.cost||f.meter<(m.meter||0))return false;if((m.height==='throw'||kind==='sweep'||kind==='overhead'||kind==='launcher')&&f.y>0)return false;if(kind==='air'&&f.y<=0)return false;
  if(!f.attack)return true;const a=f.attack,old=a.data;return a.confirmed&&a.t>=old.start+old.active&&m.rank>old.rank&&m.rank>0&&old.rank>0;}
 function begin(f,kind){if(!canStart(f,kind))return false;const m=moveData(f,kind);f.stamina-=m.cost;f.meter-=m.meter||0;f.attack={kind,data:m,t:0,hit:false,confirmed:false,face:f.face,spawned:false};f.guard=false;f.crouch=kind==='sweep';f.armor=m.armor?1:0;return true;}
 function kindFor(f,u){if(u.super)return 'super';if(u.throw)return 'throw';if(u.special)return 'special';if(u.technique)return 'technique';if(u.launcher)return 'launcher';if((u.light||u.heavy)&&f.y>0)return 'air';if(u.heavy)return u.crouch?'sweep':u.axis*f.face>.5?'overhead':'heavy';if(u.light)return 'light';return null;}
 function inputForCPU(s,i,level=s.difficulty){const f=s.fighters[i],o=s.fighters[1-i],p=diff[level]||diff.standard,dist=Math.abs(o.x-f.x),dir=o.x>=f.x?1:-1,reach=get(f.id).reach,style=get(f.id).style,ai=f.ai,out=empty();if(s.phase!=='fight')return out;
  if(--ai.wait<=0){ai.wait=p.interval+Math.floor(s.rng()*4);ai.axis=0;ai.guard=false;ai.crouch=false;const threat=o.attack&&!o.attack.hit&&dist<o.attack.data.reach*get(o.id).reach+35,bolt=s.projectiles.some(x=>x.owner!==i&&Math.abs(x.x-f.x)<100&&Math.sign(f.x-x.x)===Math.sign(x.vx)),adv=s.rng()<p.advanced;
   if(f.stun||f.blockstun){ai.guard=true;ai.crouch=o.attack?.data.height==='low';}
   else if(f.attack){if(f.attack.confirmed&&s.rng()<p.chain){if(canStart(f,'super'))out.super=true;else if(canStart(f,'special'))out.special=true;else if(canStart(f,'launcher')&&adv)out.launcher=true;else if(canStart(f,'heavy'))out.heavy=true;}}
   else if((threat||bolt)&&f.y<1&&f.stamina>15&&s.rng()<p.guard){if(adv&&threat&&o.attack.data.height!=='throw'&&o.attack.data.start-o.attack.t<=5&&o.attack.data.start-o.attack.t>=1)out.parry=true;else if(o.attack?.data.height==='throw'&&adv){ai.axis=-dir;out.dash=true;}else{ai.guard=true;ai.crouch=o.attack?.data.height==='low';}}
   else if(f.stamina<16){ai.axis=-dir;ai.guard=s.rng()<.20;}
   else if(signatures[f.id].projectile&&f.meter>=(signatures[f.id].meter||45)&&dist>160&&dist<480&&adv)out.special=true;
   else if(dist>100*reach){ai.axis=dir;if(dist>190&&adv&&style==='rush'&&f.stamina>35)out.dash=true;else if(dist>185&&s.rng()<.12&&f.y===0)out.jump=true;}
   else if(s.rng()<p.attack){if(o.guard&&dist<62&&adv)out.throw=true;else if(o.y>35&&adv)out.launcher=true;else if(f.meter>=100&&dist<145&&adv)out.super=true;else if(f.meter>=45&&dist<moveData(f,'special').reach&&s.rng()<.35)out.special=true;else if(adv&&o.guard){out.heavy=true;if(o.crouch)ai.axis=dir;else ai.crouch=true;}else if(dist>69*reach||s.rng()<.35)out.heavy=true;else out.light=true;}
   else{ai.axis=dist>75*reach?dir:-dir;ai.guard=s.rng()<.35;}
  }if(s.mode!=='local'&&out.heavy&&f.meter>=(techniques[f.id].meter||20)&&dist<=moveData(f,'technique').reach*reach&&s.rng()<p.advanced*.45){out.heavy=false;out.technique=true;}out.axis=ai.axis;out.guard=ai.guard;out.crouch=ai.crouch;return out;}
 function dummyInput(s){if(s.dummy==='cpu')return inputForCPU(s,1);return {...empty(),guard:s.dummy==='guard'||s.dummy==='low',crouch:s.dummy==='low'};}
 function separate(fs){if(Math.abs(fs[0].y-fs[1].y)<62){const a=fs[0].x<=fs[1].x?fs[0]:fs[1],b=a===fs[0]?fs[1]:fs[0],gap=49;if(b.x-a.x<gap){const mid=clamp((a.x+b.x)/2,LEFT+gap/2,RIGHT-gap/2);a.x=mid-gap/2;b.x=mid+gap/2;}}}
 function step(s,inputs){
  if(s.phase!=='fight')return false;s.tick++;s.roundTick++;s.events=[];if(s.mode!=='training')s.time=Math.max(0,s.time-1);const fs=s.fighters;
  for(let i=0;i<2;i++){const f=fs[i],o=fs[1-i],u=inputs[i]||empty(),spec=get(f.id),axis=Number.isFinite(u.axis)?clamp(u.axis,-1,1):0;
   for(const k of ['hitFlash','stun','blockstun','dash','invuln','parry','parryLock','tech'])f[k]=Math.max(0,f[k]-1);
   if(f.attack&&++f.attack.t>=f.attack.data.start+f.attack.data.active+f.attack.data.recover){f.attack=null;f.armor=0;}
   if(!f.attack&&!f.dash)f.face=o.x>=f.x?1:-1;
   if(u.throw)f.tech=7;
   if(f.buffer&&--f.buffer.life<=0)f.buffer=null;
   const kind=kindFor(f,u);if(kind)f.buffer={kind,life:8};
   const free=!f.attack&&!f.stun&&!f.blockstun&&!f.dash&&!f.parry&&!f.parryLock;
   if(free&&f.y<=0&&u.parry&&f.stamina>=12){f.stamina-=12;f.parry=6;f.parryLock=21;f.buffer=null;s.events.push({type:'parry-ready',fighter:i});}
   else if(free&&f.y<=0&&u.dash&&f.stamina>=15){f.stamina-=15;f.dash=13;f.dashDir=axis?Math.sign(axis):f.face;f.invuln=f.dashDir!==f.face?6:0;f.buffer=null;s.events.push({type:'dash',fighter:i});}
   if(f.buffer&&begin(f,f.buffer.kind)){s.events.push({type:'attack',fighter:i,kind:f.buffer.kind});f.buffer=null;}
   f.crouch=!!u.crouch&&f.y<=0&&!f.dash&&!f.stun&&!f.attack||f.attack?.kind==='sweep';
   f.guard=!!u.guard&&!f.attack&&!f.stun&&!f.dash&&!f.parry&&!f.parryLock&&f.y<=0&&f.stamina>1;
   if(u.jump&&f.y<=0&&!f.attack&&!f.stun&&!f.blockstun&&!f.guard&&!f.dash&&!f.parryLock){f.vy=12.5;f.y=.01;f.crouch=false;}
   if(f.y>0||f.vy>0){f.y+=f.vy;f.vy-=.56;if(f.y<=0){f.y=0;f.vy=0;}}
   const rate=f.stun||f.blockstun||f.parryLock?0:f.attack?.16:f.guard?.22:f.crouch?.40:1;let motion=axis*spec.speed*rate*(f.y>0?.87:1);
   if(f.dash)motion=f.dashDir*(spec.speed+6);if(f.attack?.data.lunge&&f.attack.t<=f.attack.data.start+3)motion+=f.attack.face*f.attack.data.lunge;
   f.x=clamp(f.x+motion,LEFT,RIGHT);if(Math.abs(motion)>.1)f.walk+=Math.abs(motion)*.06;
   if(!f.attack&&!f.stun&&!f.guard&&!f.dash&&!f.parryLock)f.stamina=clamp(f.stamina+spec.regen,0,100);
   if(f.attack?.data.projectile&&!f.attack.spawned&&f.attack.t>=f.attack.data.start){f.attack.spawned=true;s.projectiles.push({owner:i,x:f.x+f.attack.face*26,y:f.y,vx:f.attack.face*(f.attack.data.speed||13),life:f.attack.data.life||47,a:f.attack});s.events.push({type:'projectile',fighter:i});}
  }
  separate(fs);for(let i=0;i<2;i++)if(!fs[i].attack&&!fs[i].dash)fs[i].face=fs[1-i].x>=fs[i].x?1:-1;
  const hits=[];function contact(i,a,origin,projectile=false){const f=fs[i],o=fs[1-i],m=a.data;if(o.invuln||o.attack?.data.evade&&o.attack.t<7)return;
   const facing=(origin-o.x)*o.face>0,throwing=m.height==='throw',tech=throwing&&o.tech>0,parried=!throwing&&o.parry>0&&facing,compatible=m.height==='low'?o.crouch:m.height==='high'?!o.crouch:true,blocking=!throwing&&o.guard&&facing&&compatible,blocked=blocking&&o.stamina>=m.guardCost,guardBreak=blocking&&!blocked,armored=!throwing&&!blocked&&!parried&&o.armor>0&&o.attack?.data.armor&&o.attack.t<=o.attack.data.start+o.attack.data.active&&m.rank<3;
   const combo=blocked||parried||tech?0:o.stun>0?Math.min(6,f.combo+1):1,counter=!blocked&&!parried&&!tech&&!armored&&o.attack&&o.attack.t<o.attack.data.start;
   a.hit=true;a.confirmed=!blocked&&!parried&&!tech;hits.push({i,f,o,a,m,blocked,guardBreak,parried,tech,armored,counter,combo,projectile,damage:parried||tech?0:Math.max(1,Math.round(m.damage*get(f.id).power*(blocked?.15:armored?.55:(counter?1.15:1)*Math.max(.65,1-(combo-1)*.09))))});
  }
  for(let i=0;i<2;i++){const f=fs[i],o=fs[1-i],a=f.attack;if(!a||a.hit||a.data.projectile)continue;const m=a.data,dx=(o.x-f.x)*a.face;if(a.t<m.start||a.t>=m.start+m.active||dx<0||dx>m.reach*get(f.id).reach||Math.abs(o.y-f.y)>m.vertical||m.height==='throw'&&(o.y>0||f.y>0||o.stun>0))continue;contact(i,a,f.x);}
  for(const p of s.projectiles){p.x+=p.vx;p.life--;}
  for(let i=0;i<s.projectiles.length;i++)for(let j=i+1;j<s.projectiles.length;j++){const a=s.projectiles[i],b=s.projectiles[j];if(a.owner!==b.owner&&a.life>0&&b.life>0&&Math.abs(a.x-b.x)<27&&Math.abs(a.y-b.y)<42){a.life=b.life=0;s.events.push({type:'clash',fighter:a.owner,x:(a.x+b.x)/2,y:FLOOR-a.y-90});}}
  for(const p of s.projectiles){const o=fs[1-p.owner];if(p.life>0&&!p.a.hit&&Math.abs(p.x-o.x)<=23&&Math.abs(p.y-o.y)<=p.a.data.vertical){contact(p.owner,p.a,p.x-p.vx*2,true);if(p.a.hit)p.life=0;}}
  s.projectiles=s.projectiles.filter(p=>p.life>0&&p.x>=LEFT-40&&p.x<=RIGHT+40);
  for(const h of hits){const {i,f,o,a,m,blocked,guardBreak,parried,tech,armored,counter,combo,projectile,damage}=h;const actual=Math.min(o.hp,damage);
   if(parried||tech){o.parry=0;o.parryLock=0;o.meter=clamp(o.meter+(parried?18:5),0,100);f.combo=0;if(!projectile){f.stun=parried?22:17;f.attack=null;f.armor=0;}if(tech){o.attack=null;o.stun=Math.max(o.stun,14);}s.events.push({type:parried?'parry':'tech',fighter:i,target:1-i,kind:a.kind,damage:0,combo:0,x:o.x,y:FLOOR-o.y-85});continue;}
   o.hp=clamp(o.hp-damage,0,get(o.id).hp);o.hitFlash=7;o.meter=clamp(o.meter+actual*.75,0,100);f.meter=clamp(f.meter+(blocked?2:actual*.85+5),0,100);
   if(blocked){o.stamina=Math.max(0,o.stamina-m.guardCost);o.blockstun=7;f.combo=0;}
   else {if(armored){o.armor=0;}else{o.guard=false;o.stamina=guardBreak?0:o.stamina;o.stun=m.stun+(guardBreak?12:0)+(counter?5:0);o.attack=null;o.armor=0;o.parry=o.parryLock=o.dash=o.invuln=0;if(m.launch){o.vy=m.launch;o.y=Math.max(o.y,.01);}}f.combo=combo;f.maxCombo=Math.max(f.maxCombo,combo);f.hits++;if(i===0){s.totalHits++;s.bestCombo=Math.max(s.bestCombo,combo);if(s.mode==='solo')s.score+=actual*6+(combo>1?30*combo:0);}}
   o.x=clamp(o.x+a.face*m.push*(blocked?.45:armored?.1:1),LEFT,RIGHT);s.events.push({type:blocked?'block':guardBreak?'break':armored?'armor':counter?'counter':'hit',fighter:i,target:1-i,kind:a.kind,damage:actual,combo,x:o.x,y:FLOOR-o.y-79});
  }
  separate(fs);
  if(s.mode==='training'){for(const f of fs){if(f.hp<=0)f.hp=get(f.id).hp;if(!f.attack&&!f.stun&&!f.blockstun){f.meter=100;f.stamina=100;}}}
  else if(fs[0].hp<=0||fs[1].hp<=0)endRound(s,fs[0].hp===fs[1].hp?-1:fs[0].hp<=0?1:0,'Knockout');
  else if(s.time===0){const a=fs[0].hp*get(fs[1].id).hp,b=fs[1].hp*get(fs[0].id).hp;endRound(s,a===b?-1:a>b?0:1,'Time');}
  return true;
 }
 return {W,H,FLOOR,LEFT,RIGHT,ROUND,roster,arenas,moves,signatures,supers,techniques,diff,get,moveData,empty,create,next,step,inputForCPU,dummyInput,canStart,resetRound};
})();
