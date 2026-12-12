/* Original Ironfall Frontier procedural geometry and articulated visual assemblies.
   No external assets; local units are meters. Geometry uses interleaved positions/normals. */
(function(root){
'use strict';
const T=Math.PI*2;
function mesh(tris){const out=[];for(const [a,b,c] of tris){const u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],len=Math.hypot(...n);if(len<1e-8)continue;for(const p of [a,b,c])out.push(...p,...n.map(x=>x/len));}return new Float32Array(out);}
function lathe(profile,sides){const t=[];const p=(r,y,i)=>[r*Math.cos(i*T/sides),y,r*Math.sin(i*T/sides)];for(let k=0;k<profile.length-1;k++){const [y,r]=profile[k],[Y,R]=profile[k+1];for(let i=0;i<sides;i++){const a=p(r,y,i),b=p(r,y,i+1),c=p(R,Y,i+1),d=p(R,Y,i);t.push([a,d,c],[a,c,b]);}}return mesh(t);}
const v=[[-.5,-.5,-.5],[.5,-.5,-.5],[.5,.5,-.5],[-.5,.5,-.5],[-.5,-.5,.5],[.5,-.5,.5],[.5,.5,.5],[-.5,.5,.5]];
const tri=[0,2,1,0,3,2,4,5,6,4,6,7,0,5,4,0,1,5,3,7,6,3,6,2,0,4,7,0,7,3,1,2,6,1,6,5];
function sweepOutline(halfAngle){
  const segments=32;
  const point=(i,r)=>{const a=(2*i/segments-1)*halfAngle;return [Math.sin(a)*r,0,Math.cos(a)*r];};
  const triangles=[];
  for(let i=0;i<segments;i++){
    const a=point(i,1),b=point(i+1,1),c=point(i+1,.96),d=point(i,.96);
    triangles.push([a,b,c],[a,c,d]);
  }
  return mesh(triangles);
}
const sweepHalfAngle=Math.PI/3;
const meshes={...root.IronfallSentinelMeshes,sweepOutline:sweepOutline(sweepHalfAngle),box:mesh(Array.from({length:12},(_,i)=>tri.slice(i*3,i*3+3).map(j=>v[j]))),
armor:lathe([[-.5,0],[-.5,.30],[-.34,.49],[.32,.48],[.5,.31],[.5,0]],8),
cylinder:lathe([[-.5,0],[-.5,.5],[.5,.5],[.5,0]],12),
orb:lathe([[-.5,0],[-.43,.25],[-.25,.43],[0,.5],[.25,.43],[.43,.25],[.5,0]],12),
crystal:lathe([[-.5,0],[-.21,.5],[.24,.5],[.5,0]],6)};
const steel=[.31,.37,.36],dark=[.13,.19,.21],rust=[.63,.32,.13],teal=[.12,.48,.51],brass=[.79,.60,.32],glow=[.20,.94,.82];
function person(draw,p){const s=Math.sin(p.phase)*p.gait, c=Math.cos(p.phase)*p.gait,bob=p.gait*.035*(1-Math.cos(p.phase*2));
const part=(m,x,y,z,w,h,d,col,tilt=0,em=0)=>{const cy=Math.cos(p.heading),sy=Math.sin(p.heading);draw(m,p.x+x*cy+z*sy,y+bob,p.z+z*cy-x*sy,w,h,d,col,p.heading,tilt,em);};
part('armor',0,.93,0,.55,.38,.40,dark);part('armor',0,1.28,0,.73,.65,.48,teal,-p.lean);
part('armor',0,1.32,.17,.59,.43,.16,steel,-p.lean);part('armor',0,1.3,-.30,.48,.56,.29,brass);
part('box',0,1.43,-.47,.34,.08,.04,glow,0,.8);part('armor',0,1.78,.015,.44,.43,.43,dark);
part('armor',0,1.83,.16,.38,.14,.23,glow,0,.65);part('box',.23,1.67,-.06,.045,.28,.05,brass);
for(const side of [-1,1]){const sw=side*s,sc=side*c;
part('armor',side*.43,1.42,0,.30,.29,.38,steel);part('armor',side*.43,1.18,sw*.14,.22,.42,.22,dark,sw*.38);
part('armor',side*.43,.91,sw*.25,.21,.34,.21,teal,sw*.30);
part('armor',side*.18,.68,-sw*.15,.28,.44,.30,steel,-sw*.4);
part('orb',side*.18,.49,-sw*.24,.25,.22,.25,dark);
part('armor',side*.18,.29,-sw*.15,.24,.39,.26,dark,sw*.33);
part('armor',side*.18,.11,-sw*.12+.10,.29,.19,.44,steel);}
if(p.kit==='relay'){for(const side of [-1,1]){part('cylinder',side*.25,1.38,-.40,.16,.62,.17,[.20,.45,.54]);part('box',side*.25,1.57,-.49,.10,.16,.04,[.32,.96,1],0,.9);}part('orb',0,1.37,-.48,.25,.25,.15,[.33,.9,1],0,.85);}else if(p.kit==='guild'){for(const side of [-1,1]){part('armor',side*.30,1.10,-.30,.22,.48,.25,[.80,.43,.17]);part('box',side*.30,1.04,-.45,.16,.17,.06,[1,.70,.26],0,.7);}}if(p.pulse>0){part('cylinder',.43,1.05,.32,.15,.17,.15,glow,Math.PI/2,.9);}
}
function machine(draw,d,time,reduced=false){const heavy=d.kind==='sentinel',scale=heavy?1.3:1,eye=d.windup>0?[1,.63,.08]:d.alert>0?[1,.17,.06]:[.18,.7,1];const bob=d.moving?.04*Math.sin(time*5+d.phase):0;
const part=(m,x,y,z,w,h,dep,col,tilt=0,em=0)=>{const cy=Math.cos(d.heading),sy=Math.sin(d.heading);draw(m,d.x+scale*(x*cy+z*sy),scale*y+bob,d.z+scale*(z*cy-x*sy),scale*w,scale*h,scale*dep,col,d.heading,tilt,em);};
part(heavy?'sentinelChassis':'armor',0,.83,0,heavy?1.22:.86,heavy?.78:.58,heavy?1.18:.98,rust);part('armor',0,1.11,0,.75,.23,.83,steel);
part('armor',0,.96,.54,.62,.35,.34,dark);part('orb',0,.98,.71,.24,.21,.18,eye,0,.9);
for(const side of [-1,1]){part('cylinder',side*.49,.71,0,.23,.26,.23,brass);
for(const fore of [-1,1]){const gait=Math.sin(d.phase+time*7+side*fore*1.8)*(d.moving?.16:0);part('armor',side*.65,.49,fore*.34+gait,.19,.55,.23,steel,fore*.18);part('armor',side*.69,.15,fore*.37+gait,.29,.18,.33,dark);}}
if(heavy){
  const open=d.recover>0&&d.exposed;
  const charge=d.windup>0?1-d.windup:0;
  for(const side of [-1,1]){
    part('armor',side*(open?.56:.27),1.24+charge*.13,0,.42,.28,.82,
      charge>0?[.88,.42,.13]:steel,open?side*.44:-charge*.38,charge*.55);
    part('box',side*.43,.94,-.33,.09,.15,.42,brass);
  }
  const angle=d.windup>0
    ? d.attackYaw-sweepHalfAngle
    : d.recover>0 ? d.attackYaw+sweepHalfAngle*Math.min(1,d.recover*4) : d.heading;
  const reach=d.windup>0||d.recover>0?.78:.47;
  draw('sentinelActuator',d.x+Math.sin(angle)*reach,1.19,d.z+Math.cos(angle)*reach,
    1,.8,d.windup>0?1.35:1,charge>0?brass:steel,angle,reduced?0:-charge*.24,charge*.65);
  part('orb',0,1.34,.12,.31,.24,.37,open?glow:dark,0,open?.95:0);
  part('cylinder',0,1.38,.47,.19,.68,.19,dark,Math.PI/2);
  part('box',0,1.24,-.5,.30,.08,.05,eye,0,.8);
}
}
function foundry(draw,walls){for(const [x,z,w,d] of walls){draw('box',x,1.6,z,w,3.2,d,steel);
// Weathered cladding, rooftop stacks and braced machinery within original footprints.
for(const side of [-1,1]){draw('box',x,1.13,z+side*d/2,w*.86,.11,.035,rust);draw('box',x,2.56,z+side*d/2,w*.9,.13,.035,dark);for(let j=-w/2+.55;j<w/2-.2;j+=1.6){draw('box',x+j,1.86,z+side*d/2,.83,1.02,.025,[.26,.31,.30]);for(let k=0;k<3;k++)draw('box',x+j,1.55+k*.22,z+side*(d/2+.02),.62,.065,.035,[.10,.17,.18]);}}
const roof=Math.min(w,d)*.31;draw('cylinder',x,3.6,z,roof,.65,roof,steel);draw('cylinder',x,3.99,z,roof*.78,.22,roof*.78,brass);draw('cylinder',x,4.7,z,roof*.46,1.35,roof*.46,dark);draw('cylinder',x,5.39,z,roof*.70,.14,roof*.70,rust);
draw('box',x,3.27,z,w+.18,.18,d+.18,rust);
for(const side of [-1,1]){for(let j=-d/2+.5;j<d/2;j+=1.4){draw('box',x+side*w/2,1.6,z+j,.13,3,.18,dark);}
draw('cylinder',x+side*(w/2-.2),3.55,z,.34,d,.34,rust,0,Math.PI/2);
for(let j=-d/2+.5;j<d/2;j+=2){draw('box',x+side*(w/2-.2),3.51,z+j,.49,.48,.17,steel);}}
for(const side of [-1,1])for(let j=-w/2+.5;j<w/2;j+=1.2)draw('box',x+j,.65,z+side*d/2,.24,.12,.03,brass);
}
// Floor-level cable routes and safety marks, flush with the terrain.
for(const side of [-1,1]){for(let z=-15;z<=15;z+=2){draw('box',side*1.75,.026,z,.15,.016,1.25,[.45,.39,.22]);}for(let x=5;x<=15;x+=2){draw('box',x*side,.025,-5.75,.77,.015,.18,[.63,.46,.21],side*.6);}}
for(let i=-14;i<=14;i+=7){draw('cylinder',i,2,-16,.36,4,.36,steel);draw('armor',i,4,-16,.77,.35,.77,brass);draw('orb',i,4,-15.7,.29,.25,.12,[1,.65,.22],0,0,.85);}
}
function haven(draw,walls,workshop,guide,departure){
const sand=[.43,.42,.30],canvas=[.45,.48,.37],amber=[1,.67,.23];
for(const [x,z,w,d] of walls){draw('box',x,1.05,z,w,2.1,d,steel);draw('box',x,2.18,z,w+.35,.22,d+.35,canvas);for(const side of [-1,1]){draw('box',x+side*(w/2-.35),1.12,z+d/2+.03,.45,1.6,.12,rust);draw('box',x+side*(w/2-.85),1.45,z+d/2+.04,.55,.45,.1,glow,0,0,.5);}draw('box',x,.12,z,w+.15,.24,d+.15,sand);draw('box',x,2.42,z,w*.83,.33,d*.85,[.49,.39,.24]);draw('box',x,2.63,z,w*.65,.12,d*.75,[.22,.32,.32]);for(const side of [-1,1]){draw('box',x+side*(w*.24),2.75,z,.55,.2,d*.52,[.16,.37,.40]);draw('box',x+side*(w*.24),2.86,z,.55,.025,d*.52,[.38,.60,.55]);}draw('box',x,1.15,z+d/2,.72,1.55,.03,dark);draw('box',x,.34,z+d/2,w*.86,.07,.04,brass);}
for(let z=-8;z<=8;z+=2){draw('box',0,.025,z,2.2,.05,1.82,sand);for(const side of [-1,1])draw('box',side*1.03,.054,z,.085,.012,1.3,brass);}
// Inlaid circular meeting/work areas; no new movement collision.
for(const p of [workshop,guide]){draw('cylinder',p.x,.024,p.z,2.8,.036,2.8,[.21,.28,.26]);for(let i=0;i<8;i++){const a=i*T/8;draw('box',p.x+1.30*Math.sin(a),.051,p.z+1.30*Math.cos(a),.22,.025,.13,brass,a);}}
for(const [x,z] of [[-3,-3],[3,-3],[-3,4],[3,4]]){draw('cylinder',x,1.3,z,.13,2.6,.13,dark);draw('armor',x,2.55,z,.4,.25,.4,brass);draw('orb',x,2.42,z,.22,.15,.22,amber,0,0,.9);}
for(const side of [-1,1]){draw('box',side*2,.9,departure.z,.55,1.8,.55,steel);draw('orb',side*2,1.9,departure.z,.35,.35,.35,amber,0,0,.8);}
draw('box',0,2.45,departure.z,4.5,.42,.48,rust);draw('box',0,.06,departure.z,3.3,.12,2.1,brass);
draw('box',workshop.x,.08,workshop.z,2.3,.16,2.3,teal);draw('box',workshop.x,.74,workshop.z-1,.95,.8,.45,steel);draw('box',workshop.x,1.2,workshop.z-1,1.22,.12,.66,brass);draw('armor',workshop.x,1.44,workshop.z-1,.38,.44,.4,glow,0,0,.75);
draw('box',guide.x,.06,guide.z,1.7,.12,1.7,sand);person(draw,{x:guide.x,z:guide.z,heading:0,phase:0,gait:0,lean:0,pulse:0});draw('orb',guide.x,2.33,guide.z,.2,.2,.2,amber,0,0,.9);
}
root.IronfallArt=Object.freeze({meshes,person,machine,foundry,haven,sweepHalfAngle});
})(typeof window==='object'?window:globalThis);
