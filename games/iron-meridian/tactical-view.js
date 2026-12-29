import {W,H,CORE,COVER,LEVELS,setup,step,command,reinforce,upgrade} from './tactical-engine.js';
const $=id=>document.getElementById(id),cv=$('field'),ctx=cv.getContext('2d'),keys=new Set(),touch=new Map(),q=new URLSearchParams(location.search);let s=setup(),running=false,paused=false,manual=false,aim=null,heldPointer=null,last=performance.now(),lag=0,prevPhase='battle',prevPad={},padArmed=false,padConnected=false,padIndex=null;
function clear(){keys.clear();touch.clear();heldPointer=null;lag=0;padArmed=false;}
function show(title,detail,buttons){$('heading').textContent=title;$('detail').textContent=detail;let c=$('choices');c.replaceChildren();for(const [label,fn,id] of buttons){let b=document.createElement('button');b.textContent=label;b.className='primary';if(id)b.id=id;b.addEventListener('click',fn);c.append(b)}$('overlay').hidden=false;c.firstChild?.focus()}
function begin(){s=setup();running=true;paused=false;prevPhase='battle';clear();$('pause').textContent='Pause';$('overlay').hidden=true;cv.focus()}
$('start').onclick=begin;
function togglePause(){if(!running||s.phase!=='battle')return;paused=!paused;clear();if(paused)show('Operation paused','The battlefield is frozen.',[['Resume',togglePause,'resume'],['Restart',begin,'restart']]);else{$('overlay').hidden=true;cv.focus()}$('pause').textContent=paused?'Resume':'Pause'}
$('pause').onclick=togglePause;
function onCommand(order){if(running&&!paused)command(s,order,s.player.x,s.player.y)}
document.querySelectorAll('[data-order]').forEach(b=>b.onclick=()=>onCommand(b.dataset.order));
$('build').onclick=()=>{if(running&&!paused)reinforce(s)};
$('aim').onclick=()=>{manual=!manual;$('aim').textContent=manual?'Aim: pointer':'Aim: assisted';cv.focus()};
function keydown(e){const allowed=['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyW','KeyA','KeyS','KeyD','Space','ShiftLeft','ShiftRight','KeyE','KeyF','KeyG','KeyH','KeyP'];if(!allowed.includes(e.code)||!running||s.phase!=='battle')return;if(document.activeElement?.tagName==='BUTTON'&&e.code==='Space')return;e.preventDefault();if(!e.repeat){if(e.code==='KeyP'){togglePause();return}if(!paused){if(e.code==='KeyE')reinforce(s);if(e.code==='KeyF')onCommand('follow');if(e.code==='KeyG')onCommand('defend');if(e.code==='KeyH')onCommand('hold')}}if(!paused)keys.add(e.code)}
addEventListener('keydown',keydown);addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>{clear();if(running&&!paused&&s.phase==='battle')togglePause()});document.addEventListener('visibilitychange',()=>{if(document.hidden){clear();if(running&&!paused&&s.phase==='battle')togglePause()}});
function pointer(e){const r=cv.getBoundingClientRect();aim={x:(e.clientX-r.x)*W/r.width,y:(e.clientY-r.y)*H/r.height}}
cv.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'||e.pointerId===heldPointer)pointer(e)});cv.addEventListener('pointerdown',e=>{if(!running||paused||s.phase!=='battle')return;cv.focus();pointer(e);heldPointer=e.pointerId;cv.setPointerCapture(e.pointerId)});for(const k of ['pointerup','pointercancel','lostpointercapture'])cv.addEventListener(k,e=>{if(e.pointerId===heldPointer)heldPointer=null});
document.querySelectorAll('[data-key]').forEach(b=>{b.addEventListener('pointerdown',e=>{e.preventDefault();if(!running||paused||s.phase!=='battle')return;b.setPointerCapture(e.pointerId);touch.set(e.pointerId,b.dataset.key)});for(const k of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(k,e=>touch.delete(e.pointerId))});
const on=(...args)=>args.some(k=>keys.has(k)||[...touch.values()].includes(k));
function padInput(){
 const blank={x:0,y:0,fire:false,dash:false};let pads;
 try{pads=Array.from(navigator.getGamepads?.()||[])}catch{pads=[]}
 const pad=pads.find(p=>p&&p.index===padIndex)||pads.find(Boolean);
 if(!pad){
  if(padConnected){padConnected=false;padIndex=null;padArmed=false;prevPad={};if(running&&!paused&&s.phase==='battle')togglePause()}
  return blank;
 }
 if(!padConnected||padIndex!==pad.index){if(padConnected&&running&&!paused&&s.phase==='battle')togglePause();padConnected=true;padIndex=pad.index;padArmed=false;prevPad={}}
 const a=pad.axes||[],b=pad.buttons||[],axis=n=>Math.abs(a[n]||0)>.2?a[n]:0,button=n=>!!b[n]?.pressed;
 const nav={left:button(14)||axis(0)<-.55,up:button(12)||axis(1)<-.55,right:button(15)||axis(0)>.55,down:button(13)||axis(1)>.55};
 const current={...Object.fromEntries(b.map((x,i)=>[i,!!x.pressed])),...nav},edge=n=>!!current[n]&&!prevPad[n];
 const neutral=!b.some(x=>x.pressed||x.value>.2)&&!a.some(x=>Math.abs(x)>.2);
 if(!padArmed){prevPad=current;if(neutral)padArmed=true;return blank}
 if(!$('overlay').hidden){
   const options=Array.from($('choices').querySelectorAll('button:not(:disabled)'));
   if(options.length){let i=options.indexOf(document.activeElement);if(i<0)i=0;
     if(edge('left')||edge('up')){i=(i+options.length-1)%options.length;options[i].focus()}
     else if(edge('right')||edge('down')){i=(i+1)%options.length;options[i].focus()}
     else if(edge(0)||edge(9)){prevPad=current;options[i].click();padArmed=false;return blank}
   }
   prevPad=current;return blank;
 }
 if(edge(9)&&running&&s.phase==='battle'){togglePause();prevPad=current;return blank}
 if(!paused&&running&&s.phase==='battle'){if(edge(2))reinforce(s);if(edge(4))onCommand('follow');if(edge(5))onCommand('defend');if(edge(3))onCommand('hold')}
 prevPad=current;let ax=axis(2),ay=axis(3);
 return{x:axis(0)+Number(button(15))-Number(button(14)),y:axis(1)+Number(button(13))-Number(button(12)),fire:button(7)||button(0),dash:button(1),aim:ax||ay?{x:s.player.x+ax*150,y:s.player.y+ay*150}:null}
}
function input(pad){return{x:Number(on('ArrowRight','KeyD'))-Number(on('ArrowLeft','KeyA'))+pad.x,y:Number(on('ArrowDown','KeyS'))-Number(on('ArrowUp','KeyW'))+pad.y,fire:on('Space')||heldPointer!==null||pad.fire,dash:on('ShiftLeft','ShiftRight')||pad.dash,aim:pad.aim||(manual||heldPointer!==null?aim:null)}}
function hud(){cv.dataset.playerX=s.player.x.toFixed(2);cv.dataset.playerY=s.player.y.toFixed(2);cv.dataset.phase=s.phase;let l=LEVELS[s.level];$('wave').textContent=(s.level+1)+'/3 · '+l.name;$('suit').textContent='Suit '+Math.ceil(s.player.hp)+'%';$('relay').textContent='Relay '+Math.ceil(s.relay)+'%';$('scrap').textContent='Scrap '+Math.floor(s.scrap);$('sentinels').textContent='Sentinels '+s.allies.length;$('hostiles').textContent='Hostiles '+s.kills+'/'+l.count;$('status').textContent=s.message+' · Score '+s.score;$('build').disabled=paused||s.phase!=='battle'||s.scrap<35||s.allies.length>=s.level+4;}
function path(points,fill,stroke){ctx.beginPath();for(const [i,p] of points.entries())i?ctx.lineTo(...p):ctx.moveTo(...p);ctx.closePath();ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1.6;ctx.stroke()}}
function body(o,kind){ctx.save();ctx.translate(o.x,o.y);ctx.fillStyle='#050b0d88';ctx.beginPath();ctx.ellipse(3,7,18,11,0,0,Math.PI*2);ctx.fill();ctx.rotate(o.angle||0);const a=kind==='commander',ally=kind==='sentinel',big=kind==='brute',c=a?'#c8e8d0':ally?'#16b5b2':o.color,outline=a?'#efffe7':ally?'#9cf7f2':'#ffd0c1';if(big)ctx.scale(1.35,1.35);path([[-13,-11],[6,-14],[17,-5],[14,9],[-10,13],[-17,2]],'#24353c',outline);path([[-8,-9],[7,-11],[13,-3],[8,10],[-10,8]],c,outline);path([[2,-8],[9,-5],[9,4],[2,8],[-3,4],[-3,-4]],'#16333c');ctx.fillStyle=c;ctx.fillRect(7,-3,18,6);ctx.fillStyle='#ebf9e0';ctx.fillRect(22,-2,4,4);if(ally){ctx.fillStyle='#75ffef';ctx.fillRect(-15,-9,5,5);ctx.fillRect(-15,6,5,5)}if(kind==='gunner'&&o.wind>0){ctx.strokeStyle='#ffbe78';ctx.lineWidth=2;ctx.beginPath();ctx.arc(0,0,23,0,Math.PI*2);ctx.stroke()}ctx.restore();if(a||ally){ctx.fillStyle='#071c22';ctx.fillRect(o.x-15,o.y-24,30,5);ctx.fillStyle=a?'#d0ed9a':'#5ad6c5';ctx.fillRect(o.x-15,o.y-24,30*Math.max(0,o.hp)/(a?100:60+s.buff.armor*10),5)}}
function draw(){let g=ctx.createLinearGradient(0,0,W,H);g.addColorStop(0,'#253f43');g.addColorStop(.5,'#172a31');g.addColorStop(1,'#243b3a');ctx.fillStyle=g;ctx.fillRect(0,0,W,H);ctx.strokeStyle='#809a9320';ctx.lineWidth=1;for(let x=0;x<W;x+=48){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke()}for(let y=0;y<H;y+=48){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke()}ctx.strokeStyle='#e5c67555';ctx.lineWidth=3;ctx.setLineDash([13,8]);ctx.strokeRect(28,28,W-56,H-56);ctx.setLineDash([]);ctx.textAlign='center';ctx.fillStyle='#a8c9bc';ctx.font='bold 12px system-ui';ctx.fillText('NORTH ACCESS',W/2,48);ctx.fillText('SOUTH ACCESS',W/2,H-27);
 for(const c of COVER){ctx.fillStyle='#06101499';ctx.fillRect(c.x+6,c.y+7,c.w,c.h);ctx.fillStyle='#536269';ctx.fillRect(c.x,c.y,c.w,c.h);ctx.strokeStyle='#92aea5';ctx.strokeRect(c.x+.5,c.y+.5,c.w-1,c.h-1);ctx.fillStyle='#e2b264';ctx.fillRect(c.x+3,c.y+3,c.w-6,4);ctx.strokeStyle='#22353d';for(let x=c.x+12;x<c.x+c.w;x+=12){ctx.beginPath();ctx.moveTo(x,c.y+8);ctx.lineTo(x, c.y+c.h-3);ctx.stroke()}}
 ctx.save();ctx.translate(CORE.x,CORE.y);ctx.fillStyle='#80efd222';ctx.beginPath();ctx.arc(0,0,47,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#99f3d0';ctx.lineWidth=2;ctx.stroke();path([[-25,-19],[25,-19],[32,0],[25,19],[-25,19],[-32,0]],'#446b60','#a0e1bd');path([[-15,-10],[15,-10],[21,0],[15,10],[-15,10],[-21,0]],'#ccf6bf','#ffffff');ctx.fillStyle='#e0f3de';ctx.font='700 12px system-ui';ctx.fillText('RELAY',0,34);ctx.restore();
 for(const a of s.allies)body(a,'sentinel');for(const e of s.enemies){if(e.wind>0){ctx.strokeStyle='#fab3627c';ctx.setLineDash([5,6]);ctx.beginPath();ctx.moveTo(e.x,e.y);ctx.lineTo(e.targetX,e.targetY);ctx.stroke();ctx.setLineDash([])}body(e,e.kind)}body(s.player,'commander');for(const b of s.shots){ctx.strokeStyle=b.hostile?'#ff9a5e':'#d1fff0';ctx.lineWidth=b.hostile?4:3;ctx.beginPath();ctx.moveTo(b.x,b.y);ctx.lineTo(b.x-b.vx*.026,b.y-b.vy*.026);ctx.stroke()}if(manual&&aim){ctx.strokeStyle='#d6f6e7';ctx.lineWidth=1;ctx.strokeRect(aim.x-7,aim.y-7,14,14)}
}
function phase(){if(prevPhase===s.phase)return;prevPhase=s.phase;clear();if(s.phase==='upgrade')show('Sector held','Choose the next upgrade. The next assault introduces a tougher enemy mix.',[['Power · stronger fire',()=>next('power')],['Armor · reduce damage',()=>next('armor')],['Reinforcement · +1 Sentinel',()=>next('allies')]]);if(s.phase==='lost'||s.phase==='won')show(s.phase==='won'?'Meridian secured':'Operation lost',s.message+' Score '+s.score,[['New expedition',begin,'restart']])}
function next(choice){if(upgrade(s,choice)){prevPhase='battle';$('overlay').hidden=true;clear();cv.focus()}}
function frame(now){let dt=Math.min(.1,Math.max(0,(now-last)/1000));last=now;const pad=padInput();if(running&&!paused&&s.phase==='battle'){lag+=dt;while(lag>=1/60&&s.phase==='battle'){step(s,input(pad));lag-=1/60}phase()}else lag=0;hud();draw();requestAnimationFrame(frame)}requestAnimationFrame(frame);
