/* Architect Industries, original 3D relay stabilization signal.
 * Read-only projection of the real hold timer. It never affects capture,
 * collision, combat, scoring, achievements, or save state.
 */
(function(root){'use strict';
const HOLD_SECONDS=3,RADIUS=5,STEPS=16;
const finite=n=>Number.isFinite(n);
function observe(o){
 if(!o||!o.active||o.finished||o.defeated||o.hostiles>0||!o.target||!finite(o.target.x)||!finite(o.target.z)||!finite(o.player?.x)||!finite(o.player?.z))return null;
 const distance=Math.hypot(o.player.x-o.target.x,o.player.z-o.target.z);
 const fraction=Math.min(1,Math.max(0,(finite(o.capture)?o.capture:0)/HOLD_SECONDS));
 return Object.freeze({x:o.target.x,z:o.target.z,within:distance<RADIUS,distance,fraction,filled:Math.floor(fraction*STEPS+1e-7),relay:o.relay+1,warning:!!o.warning});
}
function geometry(s,low=false,calm=false){if(!s)return [];
 const pieces=[],stride=low||calm?2:1;
 for(let i=0;i<STEPS;i+=stride){
  const a=i*2*Math.PI/STEPS,lit=i<s.filled;
  // Arc segments sit BELOW existing gate threshold and above ground.
  // Fill is fixed to authoritative capture time; no fake success animation.
  pieces.push({x:s.x+Math.sin(a)*3.45,y:.225,z:s.z+Math.cos(a)*3.45,sx:low?.45:.62,sy:lit?.22:.12,sz:.19,yaw:a,color:lit?'#86efac':s.within?'#20526d':'#29404d',em:lit?.85:.10});
 }
 if(s.within&&s.filled>0){
  pieces.push({x:s.x,y:4.58,z:s.z,sx:.40+1.8*s.fraction,sy:.12,sz:.28,color:s.warning?'#fbbf24':'#86efac',yaw:0,em:.86});
 }
 return pieces;
}
function render(engine,s,low=false,calm=false){const p=geometry(s,low,calm);if(engine?.cubeBatch)engine.cubeBatch(p);return p.length;}
// Authored relay gateway: the outer radius denotes actual capture eligibility,
// the inner segmented gauge denotes elapsed hold time. The station is a projected
// beacon (not a solid obstacle); the collision system and capture timer stay authoritative.
function stationGeometry(q,index,relay,accent,low=false,calm=false){
 if(!Array.isArray(q)||!finite(q[0])||!finite(q[1]))return [];
 const [x,z]=q,done=index<relay,current=index===relay,col=done?'#34d399':current?accent:'#54677c';
 const parts=[];
 const part=(dx,y,dz,sx,sy,sz,color,em=0,shape=null,yaw=0)=>parts.push({x:x+dx,y,z:z+dz,sx,sy,sz,color,em,shape,yaw});
 // Thin deck and tapered emitter pylons. Reuse fixed mesh dimensions across all operations.
 part(0,.07,0,6,.12,2.4,'#172d38',0,'hull');
 for(const side of [-1,1]){
  part(side*2.7,.21,0,.98,.28,1.10,'#415969',0,'hull');
  part(side*2.7,1.91,0,.58,3.10,.76,'#253c4b',0,'hull');
  part(side*2.7,3.65,0,.90,.42,.94,'#70818a',0,'canopy');
  part(side*2.7,2.18,-.36,.20,2.34,.12,col,(current||done)? .72 : .12);
  if(!low){
   part(side*2.7,.64,0,.74,.22,.82,'#a1b1b5');
   part(side*2.7,3.05,0,.72,.18,.82,'#617782');
  }
 }
 part(0,4.13,0,6,.36,.78,'#344b59',0,'hull');
 part(0,4.34,0,2.2,.34,.75,'#82969b',0,'canopy');
 part(0,4.12,-.43,1.5,.18,.10,col,(current||done)? .78 : .10);
 // An unmistakable projection, not a wall: thin floating crystal at the crown.
 if(!low)part(0,4.83,0,.62,.52,.62,col,(current||done)? .75 : .15,'relay');
 if(current||done){
  const n=low||calm?12:24;
  for(let i=0;i<n;i++){
   const a=i*2*Math.PI/n;
   part(Math.sin(a)*RADIUS,.075,Math.cos(a)*RADIUS,low?.70:.88,.08,.16,col,.42,null,a);
  }
 }
 return parts;
}
function renderStation(engine,q,index,relay,accent,low=false,calm=false){
 const parts=stationGeometry(q,index,relay,accent,low,calm);
 if(!engine)return 0;
 const flat=[];
 for(const p of parts){
  if(p.shape&&typeof engine.faceted==='function')engine.faceted(p.shape,p.x,p.y,p.z,p.sx,p.sy,p.sz,p.color,p.yaw,p.em);
  else flat.push(p);
 }
 if(flat.length&&typeof engine.cubeBatch==='function')engine.cubeBatch(flat);
 return parts.length;
}
function label(s){if(!s)return '';
 const pct=Math.floor(s.fraction*100+1e-6);
 return s.within?`RELAY ${s.relay} STABILIZING · ${pct}% / HOLD POSITION`:`RELAY ${s.relay} CLEAR · ENTER BEACON (${Math.ceil(s.distance)}m)${pct?' · '+pct+'% RETAINED':''}`;
}
function announcement(s){if(!s)return '';
 if(!s.within)return `Relay ${s.relay} clear. Enter the perimeter to stabilize.`;
 // Screen-reader announcements stay to coarse steps rather than 60Hz updates.
 return `Relay ${s.relay} stabilizing: ${Math.floor(s.fraction*4+1e-6)*25} percent.`;
}
const api=Object.freeze({HOLD_SECONDS,RADIUS,STEPS,observe,geometry,render,stationGeometry,renderStation,label,announcement});
root.AegisRelayStabilization=api;if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof window==='object'?window:globalThis);
