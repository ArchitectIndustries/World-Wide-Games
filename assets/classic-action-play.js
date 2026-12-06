'use strict';
(function browser(){
 const $=id=>document.getElementById(id),id=document.body.dataset.game,isB=id==='blast-borough',R=isB?window.TPC_BOROUGH:window.TPC_REBELLION,cv=$('screen'),c=cv.getContext('2d'),info=$('info'),msg=$('message'),start=$('start'),pause=$('pause'),restart=$('restart'),mute=$('mute'),W=760,H=460;
 const keys=new Map(),touch=new Map(),edges=new Set(),accent=document.body.dataset.accent;
 let s,started=false,active=false,reported=false,muted=false,elapsed=0,last=0,acc=0,best=0,audio=null,lastScore=0;
 try{best=Math.max(0,Number(localStorage.getItem('tpc:classics:'+id))||0);}catch{}
 function beep(f=450){if(muted)return;try{const A=window.AudioContext||window.webkitAudioContext;if(!A)return;audio=audio||new A();if(audio.state==='suspended')audio.resume().catch(()=>{});const o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime;o.type='triangle';o.frequency.setValueAtTime(f,t);o.frequency.exponentialRampToValueAtTime(f*.7,t+.12);g.gain.setValueAtTime(.025,t);g.gain.exponentialRampToValueAtTime(.001,t+.13);o.connect(g);g.connect(audio.destination);o.start();o.stop(t+.14);}catch{}}
 function clear(){keys.clear();touch.clear();edges.clear();acc=0;}
 function reset(){s=R.make();started=false;active=false;reported=false;elapsed=0;lastScore=0;clear();update();}
 function begin(){if(s.over==='next'){s=isB?R.make(s.stage+1,s.score,s.lives,s.rng):R.make(s.stage+1,s.score,s.lives);lastScore=s.score;}else if(s.over)reset();started=active=true;clear();beep(550);update();cv.focus();}
 function setPause(){if(!started||s.over)return;active=!active;clear();update();if(active)cv.focus();}
 function report(){if(reported||!['won','lost'].includes(s.over))return;reported=true;active=false;if(s.score>best){best=s.score;try{localStorage.setItem('tpc:classics:'+id,String(best));}catch{}}if(window.parent!==window)window.parent.postMessage({type:'wwg:game-event',game:id,event:s.over==='won'?'campaign-complete':'run-ended',score:s.score,duration:Math.round(elapsed)},location.protocol==='file:'?'*':location.origin);}
 function update(){if(s.over){active=false;clear();report();}
  const alive=isB?s.bots.length:s.enemies.filter(e=>e.hp>0).length,p=s.player;
  info.textContent='Stage '+s.stage+'/3 · Lives '+s.lives+' · '+(isB?'Drones '+alive+' · Range '+p.range+' · Charges '+s.bombs.length+'/'+p.capacity:'Hull '+p.hp+'% · Hostiles '+alive)+' · Score '+s.score+' · Best '+best;
  start.hidden=started&&!s.over;start.textContent=s.over==='next'?'Next stage':s.over?'Play again':'Start game';pause.disabled=!started||!!s.over;pause.textContent=active?'Pause':'Resume';
  msg.textContent=s.over==='won'?'Campaign complete!':s.over==='lost'?'Run finished — '+s.score+' points.':s.over==='next'?'Stage cleared. Continue when ready.':!started?'Start when ready.':!active?'Paused — Resume or P.':s.reason||(!alive?'Exit unlocked!':isB?'Clear every drone to unlock the exit.':'Clear all hostiles and reach the extraction gate.');
 }
 const actions={ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down',a:'left',d:'right',w:'up',s:'down',' ':'fire',j:'fire',k:'jump',z:'jump'};
 function action(k){const a=actions[k];return isB&&a==='fire'?'bomb':a;}
 function down(a,from,map){if(!a||!active||map.has(from))return;map.set(from,a);edges.add(a);}
 function held(a){return [...keys.values(),...touch.values()].includes(a);}
 addEventListener('keydown',e=>{if(e.target instanceof HTMLButtonElement&&[' ','Enter'].includes(e.key))return;const k=e.key.length===1?e.key.toLowerCase():e.key;if(k==='p'||k==='Escape'){e.preventDefault();if(!e.repeat)setPause();return;}if(k==='r'){e.preventDefault();if(!e.repeat){reset();start.focus();}return;}const a=action(k);if(!a)return;e.preventDefault();if(!e.repeat)down(a,e.code||k,keys);});
 addEventListener('keyup',e=>keys.delete(e.code||e.key.toLowerCase()));
 function suspend(){if(active){active=false;clear();update();}else clear();}addEventListener('blur',suspend);document.addEventListener('visibilitychange',()=>{if(document.hidden)suspend();});
 start.addEventListener('click',begin);pause.addEventListener('click',setPause);restart.addEventListener('click',()=>{reset();start.focus();});mute.addEventListener('click',()=>{muted=!muted;mute.textContent=muted?'Sound off':'Sound on';mute.setAttribute('aria-pressed',String(muted));});
 for(const el of document.querySelectorAll('[data-action]')){const a=el.dataset.action;el.addEventListener('pointerdown',e=>{if(!active||e.button!==0)return;e.preventDefault();try{el.setPointerCapture(e.pointerId);}catch{}down(a,e.pointerId,touch);});for(const type of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(type,e=>touch.delete(e.pointerId));el.addEventListener('click',e=>{if(e.detail===0&&active)edges.add(a);});}
 const rect=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h);},line=(x,y,a,b,color,width=1)=>{c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(a,b);c.stroke();},circle=(x,y,r,color)=>{c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();},txt=(v,x,y,color='#f4f4ee',size=15,align='left')=>{c.fillStyle=color;c.font='700 '+size+'px system-ui';c.textAlign=align;c.fillText(v,x,y);};
 function tile(x,y,n,color){rect(x,y,n,n,'#101e29');rect(x+2,y+2,n-4,n-4,color);}
 function boroughDraw(){
  const n=39,ox=20,oy=15,p=s.player,theme=[['#30566a','#9a6c47','#62dbbd'],['#514a71','#94617a','#b6a4f5'],['#365b58','#a77842','#e8cd85']][s.stage-1];
  rect(0,0,W,H,'#0d1c2b');
  for(let y=0;y<R.H;y++)for(let x=0;x<R.W;x++){const X=ox+x*n,Y=oy+y*n,v=s.map[y][x];tile(X,Y,n,v===2?theme[0]:v===1?theme[1]:(x+y)%2?'#1a303e':'#203b47');if(v===2){rect(X+4,Y+4,n-8,6,'#ffffff20');rect(X+4,Y+n-10,n-8,5,'#00000030');line(X+7,Y+13,X+n-7,Y+13,'#142738',2);}if(v===1){rect(X+5,Y+5,n-10,n-10,'#633f3266');line(X+8,Y+9,X+n-8,Y+n-9,'#d7b18c',2);line(X+n-8,Y+9,X+8,Y+n-9,'#d7b18c',2);}}
  const ex=ox+s.exit.x*n,ey=oy+s.exit.y*n;rect(ex+5,ey+5,n-10,n-10,s.bots.length?'#405a68':'#76e9c5');rect(ex+10,ey+10,n-20,n-20,'#152b36');txt(s.bots.length?'×':'✓',ex+n/2,ey+26,s.bots.length?'#d7b4a0':'#8ff3d1',20,'center');
  for(const [k,item] of s.drops){const x=ox+(k%R.W)*n+n/2,y=oy+Math.floor(k/R.W)*n+n/2;circle(x,y,13,item==='range'?'#e4ac72':'#aab1ef');txt(item==='range'?'↔':'+',x,y+5,'#20333d',15,'center');}
  for(const b of s.bombs){const x=ox+b.x*n+n/2,y=oy+b.y*n+n/2;circle(x,y,15,'#111b26');circle(x,y,11,b.fuse<35?'#ef9262':'#c5e3de');circle(x,y,5,'#304450');c.strokeStyle='#f2d28a';c.lineWidth=2;c.beginPath();c.arc(x,y,16,-Math.PI/2,-Math.PI/2+Math.PI*2*b.fuse/108);c.stroke();}
  for(const [k,t] of s.fire){const x=ox+(k%R.W)*n,y=oy+Math.floor(k/R.W)*n;rect(x+3,y+3,n-6,n-6,'#efb968aa');circle(x+n/2,y+n/2,7+t/3,'#fff0b8');}
  for(const b of s.bots){const x=ox+b.x*n+n/2,y=oy+b.y*n+n/2;circle(x,y,14,'#0b1724');rect(x-12,y-10,24,19,b.kind==='hunter'?'#d47d96':'#bd9ae4');rect(x-8,y-5,16,6,'#243041');circle(x-4,y-2,2,'#fff5c8');circle(x+4,y-2,2,'#fff5c8');rect(x-10,y+8,6,6,'#647b8a');rect(x+4,y+8,6,6,'#647b8a');}
  const px=ox+p.x*n+n/2,py=oy+p.y*n+n/2;c.globalAlpha=p.immune&&Math.floor(p.immune/7)%2?.55:1;circle(px,py,15,theme[2]);rect(px-11,py-5,22,17,'#294d5c');rect(px-10,py-10,20,9,'#d7f2ea');rect(px-6,py-8,12,5,'#254255');c.globalAlpha=1;
  const names=['COPPER YARD','VIOLET DEPOT','MOSS QUARTER'];txt('BLAST BOROUGH',550,45,accent,16);txt(names[s.stage-1],550,72,'#c1d6de',15);line(550,86,740,86,'#526b77');txt('DRONES',550,122,'#9eb7c1',13);txt(s.bots.length,550,159,'#f3e9cf',32);txt('CHARGE RANGE',550,195,'#9eb7c1',13);for(let i=0;i<5;i++)rect(550+i*32,207,25,13,i<p.range?theme[2]:'#243b49');txt('CAPACITY '+p.capacity,550,250,'#c1d6de',15);txt(s.bots.length?'EXIT LOCKED':'EXIT OPEN',550,306,s.bots.length?'#d9a593':'#80efc6',17);txt('Plan. Plant. Retreat.',550,357,'#b1c4ce',15);txt('Pulse sparks last briefly.',550,382,'#91aab5',13);
 }
 function steelDraw(){
  const p=s.player,cam=Math.max(0,Math.min(R.END-W,p.x-210)),pal=[['#15354c','#638c8a','#45615e','#d3b382'],['#302944','#9a7276','#624e67','#f0bb8e'],['#152e3c','#567079','#3a5262','#8ed7cf']][s.stage-1];
  const sky=c.createLinearGradient(0,0,0,H);sky.addColorStop(0,pal[0]);sky.addColorStop(1,pal[1]);rect(0,0,W,H,sky);circle(610-cam*.06,83,45,pal[3]+'bb');
  for(let j=0;j<12;j++){const x=j*140-(cam*.24)%140,h=85+(j*47)%115;rect(x,340-h,105,h,pal[2]+'b8');rect(x+20,340-h-16,6,18,'#b6c6c0aa');for(let i=0;i<3;i++)rect(x+15+i*23,350-h,8,12,'#f1d6a555');}
  for(let j=0;j<10;j++){const x=j*180-(cam*.46)%180;rect(x,320,156,66,'#233c4b88');line(x,320,x+156,320,'#91b5bd77',2);}
  for(const g of s.platforms){const x=g.x-cam;if(x+g.w<0||x>W)continue;rect(x,g.y,g.w,g.h,'#243743');rect(x,g.y,g.w,6,pal[3]);for(let i=0;i<g.w;i+=36)line(x+i,g.y+7,x+i+14,g.y+g.h,'#52717b',1);}
  for(const k of s.pickups){const x=k.x-cam;rect(x,k.y,k.w,k.h,'#7ee6b5');txt('+',x+7,k.y+12,'#17483a',13,'center');}
  for(const e of s.enemies){if(e.hp<=0)continue;const x=e.x-cam,y=e.y,w=e.w,h=e.h;if(x+w<0||x>W)continue;const boss=e.kind==='boss';rect(x+2,y+8,w-4,h-8,boss?'#512f48':'#844d63');rect(x+5,y+4,w-10,h*.42,e.wind?'#f0c285':boss?'#b17c91':'#d08ca2');rect(x+w*.2,y+h*.18,w*.6,8,'#263342');rect(x+w*.42,y+h*.20,w*.16,5,e.wind?'#ffe7a9':'#ffb46f');rect(x+w*.12,y+h*.63,w*.25,h*.37,'#273745');rect(x+w*.62,y+h*.63,w*.25,h*.37,'#273745');rect(x+(e.dir<0?-8:w-4),y+h*.48,12,8,'#a2b1b3');if(e.wind){c.strokeStyle='#ffe1a7';c.lineWidth=2;c.beginPath();c.arc(x+w/2,y+h/2,w*.7,0,Math.PI*2);c.stroke();}if(boss){rect(x,y-12,w,5,'#26313a');rect(x,y-12,w*e.hp/(10+s.stage*4),5,'#ffd38d');}}
  for(const q of s.shots){line(q.x-cam-q.vx,q.y-q.vy,q.x-cam,q.y,'#a7f3d6',3);circle(q.x-cam,q.y,3,'#e5fff0');}for(const q of s.hostile)circle(q.x-cam,q.y,4,'#ffb283');
  const x=p.x-cam,y=p.y;c.globalAlpha=p.immune&&Math.floor(p.immune/6)%2?.55:1;rect(x+4,y+12,22,23,'#3b6e78');rect(x+6,y+2,18,15,'#cde0d8');rect(x+8,y+5,15,6,'#315764');rect(x+5,y+34,8,8,'#122631');rect(x+18,y+34,8,8,'#122631');rect(x+(p.face<0?-7:23),y+17,15,7,'#e7cf9e');if(p.cd>=9)circle(x+(p.face<0?-7:38),y+20,5,'#f4f4c3');c.globalAlpha=1;
  const gate=R.END-45-cam,cleared=s.enemies.every(e=>e.hp<=0);rect(gate,292,12,106,'#344654');rect(gate-28,290,65,12,cleared?'#80e5bf':'#c68983');txt(cleared?'EXIT':'LOCK',gate+4,282,'#eaf4ec',13,'center');
  rect(15,14,225,48,'#152836dd');txt(['ASH TERMINAL','DUSK VIADUCT','GLACIER ARRAY'][s.stage-1],27,33,'#eaf5e9',15);rect(27,43,195,8,'#334651');rect(27,43,195*p.hp/100,8,'#85e0bb');rect(535,16,210,34,'#172936dd');txt('EXTRACTION',547,30,'#cadcd9',12);rect(547,36,184,5,'#3c5863');rect(547,36,184*p.x/R.END,5,'#e8cb89');
 }
 function input(){const has=a=>held(a)||edges.has(a);let out;if(isB){const dirs=[['up',0,-1],['right',1,0],['down',0,1],['left',-1,0]],d=dirs.find(v=>has(v[0]));out={dx:d?d[1]:0,dy:d?d[2]:0,bomb:edges.has('bomb')};}else out={left:has('left'),right:has('right'),up:has('up'),jump:has('jump'),fire:has('fire')};edges.clear();return out;}
 function frame(t){const dt=last?Math.min(.1,(t-last)/1000):0;last=t;if(active){acc+=dt;while(acc>=1/60&&active){acc-=1/60;const prior=isB?s.bombs.length:s.shots.length;R.step(s,input());elapsed+=1/60;if(s.score!==lastScore){beep(s.score>lastScore+100?670:520);lastScore=s.score;}else if((isB?s.bombs.length:s.shots.length)>prior)beep(isB?320:260);if(s.over)update();}if(active)update();}if(isB)boroughDraw();else steelDraw();requestAnimationFrame(frame);}
 reset();requestAnimationFrame(frame);
})();
