/* Ashwood Basin — original authored world layout and reusable mesh assemblies.
   Collision proxies are deliberately separate from canopies and ground markings. */
(function(root){
'use strict';
const trees=[[-14,9,1.2],[-6,10,.9],[5,11,1.1],[14,7,1.3],[-5,5,1.2],[5,5,1.05],[-14,1,1.1],[14,0,1.2],[-5,-3,.95],[5,-3,1.25],[-15,-9,1.0],[14,-12,1.1],[-8,-12,1.2],[8,-13,.9],[-4,-15,1.0],[4,-15,1.3]];
const rocks=[[-12,5,1.6,2], [12,4,1.5,1.5],[-4,-7,2,1.7],[5,-11,1.8,1.6],[-14,-14,2,1.8]];
const ruins=[[-12,-7,2.4,1.4],[12,-5,2.2,1.4],[-4,-12,1.8,2.2]];
const walls=[...trees.map(([x,z,r])=>[x,z,r*.75,r*.75]),...rocks,...ruins];
const relays=[[-10,-4],[10,-8]],scrap=[[-9,3],[9,7]],enemies=[[-11,-1],[10,-5],[0,-7]],station={x:0,z:-12},cache={x:0,z:3},exit=[0,14];
const bark=[.28,.24,.17],moss=[.25,.36,.21],leaf=[.20,.34,.22],leaf2=[.31,.45,.28],stone=[.35,.39,.33],metal=[.28,.37,.36],amber=[.88,.62,.27],signal=[.26,.91,.75];
function drawWorld(draw){for(let z=-14;z<=14;z+=2){draw('box',0,.023,z,2.4,.024,1.65,[.35,.32,.23]);if(z%4===0)for(const sign of [-1,1])draw('box',sign*1.35,.03,z,.24,.025,.58,[.46,.43,.29]);}
for(let x=-14;x<=14;x+=2){draw('box',x,.019,-2,.95,.018,.66,[.21,.38,.36]);draw('box',x,.024,-2.5,1.5,.023,.12,[.33,.42,.37]);}
for(const [x,z,r] of trees){const v=3.3+r*1.2,angle=(x*z%11)*.17;draw('cylinder',x,v*.46,z,r*.65,v*.92,r*.65,bark,angle);draw('armor',x,.19,z,r*1.5,.36,r*1.4,moss,angle);for(let i=0;i<3;i++){const a=angle+i*2.094;draw('armor',x+Math.sin(a)*r*.62,v*.72+i*.34,z+Math.cos(a)*r*.62,r*2.5,2.15,r*2.3,i%2?leaf2:leaf,a);}draw('armor',x,v+.62,z,r*2.1,2.15,r*1.9,leaf2,angle);}
for(const [x,z,w,d] of rocks){draw('armor',x,.65,z,w,1.30,d,stone,.4,.12);draw('armor',x-.15,.97,z+.12,w*.86,.54,d*.88,moss,.6,-.12);}
for(const [x,z,w,d] of ruins){draw('box',x,.76,z,w,1.52,d,metal);draw('box',x,1.57,z,w+.16,.18,d+.18,[.47,.44,.32]);draw('box',x,1.17,z+d*.51,w*.72,.36,.05,[.12,.23,.22]);draw('box',x,1.20,z+d*.54,.32,.16,.06,amber,0,0,.45);draw('armor',x+.22,1.83,z,w*.75,.44,d*.78,moss);}
// Low, nonblocking ground detail clusters away from objective pads.
for(let i=0;i<36;i++){const x=((i*19)%31)-15,z=((i*11+4)%31)-15;if(Math.abs(x)<2||[...relays,[cache.x,cache.z],[station.x,station.z],exit].some(p=>Math.hypot(x-p[0],z-p[1])<2))continue;draw('armor',x,.09,z,.46,.17,.38,i%3===0?leaf2:moss,i*.9);}
}
function drawCache(draw,claimed,accord){const c=claimed?[.22,.34,.29]:accord==='restore'?signal:accord==='dismantle'?amber:[.58,.65,.45];draw('box',cache.x,.24,cache.z,.82,.48,.62,metal);draw('armor',cache.x,.52,cache.z,.91,.18,.7,c,0,claimed?.45:0,claimed?0:.6);draw('box',cache.x,.25,cache.z+.32,.35,.1,.045,c,0,0,.4);}
// The two receivers reuse the collision footprints of the ruined pump houses.
// Follow their flush service conduits from the survey plates to the uplink.
const graphite = [.12,.20,.20], porcelain = [.77,.79,.64], offline = [.32,.28,.19];
const mounts = [ruins[0],ruins[1]];
const conduitRuns = [
  [relays[0],[-12,-7],[-9.7,-10.6],[-1.25,-10.6],[-1.25,-12]],
  [relays[1],[12,-5],[12,-10.9],[9.5,-13.6],[1.25,-13.6],[1.25,-12]]
];

// Stamped concave dish, with separate front and rear surfaces and a closed rim.
// Local +Z is boresight. Successive rings follow z = 0.32r².
function makeReflector() {
  const vertices = [];
  const rings = 3, sectors = 14, tau = 2*Math.PI;
  function point(ring,sector,back) {
    const r=ring/rings, a=tau*sector/sectors;
    return [.5*r*Math.cos(a),.5*r*Math.sin(a),.32*r*r-(back ? .06 : 0)];
  }
  function triangle(a,b,c) {
    const u=b.map((v,i)=>v-a[i]), v=c.map((n,i)=>n-a[i]);
    const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
    const length=Math.hypot(...n), normal=n.map(k=>k/length);
    for(const p of [a,b,c]) vertices.push(...p,...normal);
  }
  for(let i=0;i<sectors;i++) {
    for(const back of [false,true]) {
      const face=back?(a,b,c)=>triangle(c,b,a):triangle;
      for(let ring=0;ring<rings;ring++) {
        const a=point(ring,i,back), b=point(ring+1,i,back);
        const c=point(ring+1,i+1,back), d=point(ring,i+1,back);
        face(a,b,c);
        if(ring>0) face(a,c,d);
      }
    }
    const front=point(rings,i,false), next=point(rings,i+1,false);
    const rear=point(rings,i,true), rearNext=point(rings,i+1,true);
    triangle(front,rear,next); triangle(next,rear,rearNext);
  }
  return new Float32Array(vertices);
}
const meshes = Object.freeze({reflector:makeReflector()});

function drawLink(draw,points,powered) {
  for(let i=1;i<points.length;i++) {
    const [x,z]=points[i-1], [nx,nz]=points[i];
    const dx=nx-x, dz=nz-z;
    draw('box',x+dx/2,.048,z+dz/2,.12,.022,Math.hypot(dx,dz),powered?signal:offline,Math.atan2(dx,dz),0,powered ? .62 : 0);
  }
}
function drawReceiver(draw,index,powered,time,reducedMotion) {
  const [x,z]=mounts[index], [px,pz]=relays[index];
  const aim=Math.atan2(station.x-x,station.z-z);
  const heading=powered?aim:aim+(index===0?1:-1)*(.85+(reducedMotion?0:.45*Math.sin(.42*time+index)));
  const tilt=powered?-.14:-.55, height=3.15;
  // Dish and feed horn pivot around the same gimbal at the crown of the mast.
  draw('cylinder',x,2.20,z,.33,1.28,.33,graphite);
  draw('cylinder',x,2.62,z,.52,.18,.52,amber);
  draw('armor',x,2.89,z,.57,.53,.53,metal,heading);
  draw('reflector',x,height,z,1.75,1.75,1.1,porcelain,heading,tilt);
  const sx=Math.sin(heading), cz=Math.cos(heading), ct=Math.cos(tilt), st=Math.sin(tilt);
  draw('cylinder',x+sx*ct*.29,height-st*.29,z+cz*ct*.29,.09,.61,.09,graphite,heading,tilt+Math.PI/2);
  draw('orb',x+sx*ct*.58,height-st*.58,z+cz*ct*.58,.19,.19,.19,powered?signal:amber,0,0,.90);
  // The recovered survey tag leaves an illuminated socket. The amber tag is
  // the walk-up target; the mast itself stands outside the approach radius.
  draw('cylinder',px,.06,pz,1.65,.12,1.65,metal);
  draw('cylinder',px,.14,pz,1.30,.08,1.30,powered?signal:graphite,0,0,powered ? .62 : 0);
  if(!powered) {
    draw('cylinder',px,.30,pz,.44,.36,.44,porcelain);
    draw('crystal',px,.87,pz,.57,.76,.57,amber,heading,0,.77);
  }
}

function drawNetwork(draw,cores,stationOnline,elapsed,reducedMotion) {
  const ready=cores.every(core=>core.got);
  for(let i=0;i<relays.length;i++) {
    const powered=cores[i].got;
    drawLink(draw,conduitRuns[i],powered);
    drawReceiver(draw,i,powered,elapsed,reducedMotion);
  }
  // Open-sided transmission arch. Two independent terminal lamps match the
  // incoming cables. The antenna extends when the operator starts the uplink.
  draw('box',station.x,.08,station.z,3.1,.16,1.65,metal);
  for(const [i,side] of [-1,1].entries()) {
    const x=station.x+side*1.25, z=station.z;
    draw('armor',x,.44,z,.53,.72,.48,graphite);
    draw('cylinder',x,1.67,z,.16,2.18,.16,metal);
    draw('box',x,1.05,z,.32,.32,.32,cores[i].got?signal:offline,0,0,cores[i].got ? .85 : 0);
  }
  draw('box',station.x,2.82,station.z,2.78,.20,.32,metal);
  draw('armor',station.x,2.95,station.z,.86,.46,.64,graphite);
  const rise=stationOnline ? .59 : 0;
  draw('cylinder',station.x,3.12+rise/2,station.z,.19,.45+rise,.19,porcelain);
  draw('orb',station.x,3.37+rise,station.z,.45,.43,.45,stationOnline?signal:ready?amber:offline,0,0,ready ? .85 : 0);
  // The return beacon stands beyond the southern walking limit. Low threshold
  // strips span the exit without adding solid obstructions to its approach.
  const [ex,ez]=exit;
  draw('cylinder',ex,.055,ez,2.78,.11,2.78,graphite);
  for(const side of [-1,1]) {
    draw('box',ex+side*.69,.12,ez,.18,.05,1.75,stationOnline?signal:offline,side*.30,0,stationOnline ? .8 : 0);
  }
  const bz=ez+3.5;
  draw('armor',ex,.45,bz,.87,.9,.79,metal);
  draw('cylinder',ex,1.75,bz,.20,2.25,.20,porcelain);
  draw('box',ex,2.91,bz,1.35,.20,.24,graphite);
  for(const side of [-1,1]) draw('orb',ex+side*.51,3.06,bz,.27,.32,.27,stationOnline?signal:offline,0,0,stationOnline ? .95 : 0);
}
root.IronfallAshwood=Object.freeze({walls,relays,scrap,enemies,station,cache,exit,meshes,drawWorld,drawCache,drawNetwork});
})(typeof window==='object'?window:globalThis);
