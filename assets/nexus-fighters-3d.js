'use strict';
window.TPC_NEXUS_3D=(function graphics(){
 const shapes={
 crest:[1,1,'crest','pauldron'],wing:[.84,.97,'wings','fins'],shield:[1.34,1.04,'shield','shield'],horn:[.96,1.06,'horns','cape'],veil:[.84,.93,'hood','cloak'],visor:[1.08,1.01,'visor','pauldron'],
 crown:[.90,1.03,'crown','fins'],forge:[1.35,1.04,'forge','pistons'],halo:[.86,1.03,'halo','rings'],blade:[.87,.96,'blade','blade'],monk:[.98,1.07,'hood','beads'],flare:[1.01,.98,'flare','fins'],dual:[.99,1.04,'dual','blade'],colossus:[1.48,1.09,'colossus','pistons'],fin:[.76,1.0,'wings','fins'],mask:[.93,1.01,'mask','cloak']
 };
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/(Math.hypot(...a)||1));
 function geometry(){
  const out={};let arr=[];
  const tri=(a,b,c)=>{const n=unit(cross(sub(b,a),sub(c,a)));if(Math.hypot(...n)<.5)return;for(const p of [a,b,c])arr.push(...p,...n);};
  const quad=(a,b,c,d)=>{tri(a,b,c);tri(a,c,d);};
  const save=k=>{out[k]=arr;arr=[];};
  const p=(x,y,z)=>[x*.5,y*.5,z*.5];
  for(const side of [[p(-1,-1,1),p(1,-1,1),p(1,1,1),p(-1,1,1)],[p(1,-1,-1),p(-1,-1,-1),p(-1,1,-1),p(1,1,-1)],[p(1,-1,1),p(1,-1,-1),p(1,1,-1),p(1,1,1)],[p(-1,-1,-1),p(-1,-1,1),p(-1,1,1),p(-1,1,-1)],[p(-1,1,1),p(1,1,1),p(1,1,-1),p(-1,1,-1)],[p(-1,-1,-1),p(1,-1,-1),p(1,-1,1),p(-1,-1,1)]])quad(...side);save('box');
  function lathe(key,rings,n){for(let j=0;j<rings.length-1;j++)for(let i=0;i<n;i++){const a=i*2*Math.PI/n,b=(i+1)*2*Math.PI/n,[y,r]=rings[j],[yy,rr]=rings[j+1];const at=(a,y,r)=>[r*Math.cos(a),y,r*Math.sin(a)];quad(at(a,y,r),at(a,yy,rr),at(b,yy,rr),at(b,y,r));}save(key);}
  lathe('plate',[[-.5,0],[-.5,.31],[-.37,.5],[.30,.5],[.5,.32],[.5,0]],8);
  lathe('cylinder',[[-.5,0],[-.5,.5],[.5,.5],[.5,0]],12);
  lathe('cone',[[-.5,0],[-.5,.5],[.5,0]],9);
  lathe('sphere',Array.from({length:11},(_,i)=>[-.5*Math.cos(i*Math.PI/10),.5*Math.sin(i*Math.PI/10)]),16);
  const N=20,M=8;for(let i=0;i<N;i++)for(let j=0;j<M;j++){const at=(i,j)=>{const t=i/N*2*Math.PI,u=j/M*2*Math.PI,R=.37+.105*Math.cos(u);return [R*Math.cos(t),.105*Math.sin(u),R*Math.sin(t)];};quad(at(i,j),at(i,j+1),at(i+1,j+1),at(i+1,j));}save('ring');
  // Authored, beveled cross sections. Use explicit flat caps instead of degenerate
  // zero-radius rings; smooth side normals use neighboring ring/tangent vectors.
  function sculpt(key,rings,n,exponent){
   const at=(j,i)=>{const row=rings[j],a=2*Math.PI*i/n,co=Math.cos(a),si=Math.sin(a);return [(row[3]||0)+row[1]*Math.sign(co)*Math.pow(Math.abs(co),exponent),row[0],(row[4]||0)+row[2]*Math.sign(si)*Math.pow(Math.abs(si),exponent)];};
   const normal=(j,i)=>{const v=unit(cross(sub(at(Math.min(j+1,rings.length-1),i),at(Math.max(j-1,0),i)),sub(at(j,i+1),at(j,i-1))));if(Math.hypot(...v)>.9)return v;return [Math.cos(2*Math.PI*i/n),0,Math.sin(2*Math.PI*i/n)];};
   const emit=(vertices,normals)=>{for(let k=0;k<3;k++)arr.push(...vertices[k],...normals[k]);};
   for(let j=0;j<rings.length-1;j++)for(let i=0;i<n;i++){const a=at(j,i),b=at(j+1,i),c=at(j+1,i+1),d=at(j,i+1),A=normal(j,i),B=normal(j+1,i),C=normal(j+1,i+1),D=normal(j,i+1);emit([a,b,c],[A,B,C]);emit([a,c,d],[A,C,D]);}
   for(const j of [0,rings.length-1]){const row=rings[j],center=[row[3]||0,row[0],row[4]||0],normal=[0,j===0?-1:1,0];for(let i=0;i<n;i++){const a=at(j,i),b=at(j,i+1);emit(j===0?[center,a,b]:[center,b,a],[normal,normal,normal]);}}
   if(!arr.every(Number.isFinite))throw Error('Nonfinite sculpt: '+key);save(key);
  }
  sculpt('cuirass',[[-.5,.26,.31],[-.43,.33,.40],[-.22,.38,.45],[.04,.43,.50],[.24,.50,.47],[.39,.47,.39],[.5,.27,.23]],20,.68);
  sculpt('abdomen',[[-.5,.36,.31],[-.34,.49,.45],[-.08,.43,.42],[.19,.45,.45],[.40,.5,.44],[.5,.36,.32]],16,.7);
  sculpt('helmet',[[-.5,.24,.28,0,.05],[-.37,.42,.40,0,.06],[-.14,.49,.45,0,.03],[.09,.5,.50],[.29,.44,.46,0,-.03],[.44,.33,.35,0,-.05],[.5,.13,.15,0,-.04]],20,.72);
  sculpt('visor',[[-.5,.32,.23],[-.28,.47,.44,0,.06],[.05,.5,.48,0,.07],[.30,.47,.39,0,.05],[.5,.32,.20]],16,.44);
  sculpt('pauldron',[[-.5,.35,.39],[-.31,.48,.49],[-.03,.5,.5],[.25,.42,.46],[.42,.25,.30],[.5,.09,.10]],16,.72);
  sculpt('gauntlet',[[-.5,.30,.28],[-.33,.38,.35],[-.07,.46,.45],[.23,.50,.49],[.41,.39,.40],[.5,.25,.25]],16,.59);
  sculpt('greave',[[-.5,.30,.36],[-.35,.34,.40],[-.05,.43,.46],[.24,.50,.50],[.43,.46,.40],[.5,.30,.28]],16,.62);
  sculpt('boot',[[-.5,.46,.44,.02,.015],[-.32,.50,.48,.02,.01],[.02,.48,.45],[.25,.37,.37,-.05,-.06],[.5,.30,.28,-.08,-.08]],16,.44);
  sculpt('crest',[[-.5,.43,.33],[-.18,.50,.45,-.03,0],[.16,.31,.38,-.09,0],[.43,.08,.17,-.17,0],[.5,.018,.025,-.22,0]],12,.58);
  sculpt('fabric',[[-.5,.50,.15],[-.2,.47,.25],[.15,.39,.37],[.5,.25,.5]],12,.66);
  return out;
 }
 const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t),ease=t=>{t=clamp(t,0,1);return t*t*(3-2*t);};
 // Analytic two-bone inverse kinematics. Clamp unreachable targets before solving.
 function solveIK(root,target,L1,L2,pole){
  const delta=sub(target,root),d0=Math.hypot(...delta),D=d0>1e-6?mul(delta,1/d0):[1,0,0],d=clamp(d0,Math.abs(L1-L2)+.01,L1+L2-.01),end=add(root,mul(D,d));
  let B=sub(pole,mul(D,dot(pole,D)));if(Math.hypot(...B)<1e-4)B=cross(D,Math.abs(D[2])>.9?[1,0,0]:[0,0,1]);B=unit(B);
  const a=(L1*L1-L2*L2+d*d)/(2*d),h=Math.sqrt(Math.max(0,L1*L1-a*a));
  return {root,joint:add(add(root,mul(D,a)),mul(B,h)),end};
 }
 function pose(f,tick){
  const a=f.attack,m=a?.data,k=a?.kind,walk=f.walk||0,style=f.style||'zone',heavy=style==='grapple',rush=style==='rush',stance=heavy?6:rush?-2:1,breath=Math.sin(tick*.09)*1.35,gait=Math.sin(walk),step=Math.cos(walk),travel=f.dash?1:.65;
  const idle={hip:[stance,65+breath,0],torso:[stance+3,100+breath,0],head:[stance+1,147+breath,1],hands:[[-17,104,-13],[25,116,15]],feet:[[-15-gait*11*travel,5+Math.max(0,-step)*5*travel,-10],[15+gait*11*travel,5+Math.max(0,step)*5*travel,12]]};
  const wind={hip:[-8,63,0],torso:[-9,98,-2],head:[-5,145,0],hands:[[-20,110,-12],[-24,115,16]],feet:[[-18,5,-10],[18,5,12]]};
  const hit={hip:[7,65,0],torso:[15,100,0],head:[13,146,1],hands:[[-7,112,-10],[66,110,14]],feet:[[-18,5,-10],[23,5,12]]};
  if(k==='light')hit.hands[1]=[59,112,14];
  if(k==='launcher'||m?.launch){hit.hands[1]=[47,169,13];hit.torso=[14,107,0];hit.head=[14,153,1];}
  if(k==='overhead'||m?.height==='high'){wind.hands[1]=[-2,166,16];hit.hands[1]=[61,101,15];hit.torso=[18,93,0];}
  if(k==='throw'||m?.height==='throw'){hit.hands=[[58,105,-12],[62,110,15]];hit.hip=[10,64,0];}
  if(k==='sweep'||m?.height==='low'){hit.feet[1]=[68,7,10];hit.hip=[11,55,0];hit.torso=[9,88,0];hit.hands[1]=[17,122,14];}
  if(k==='air'){hit.feet[1]=[66,43,10];hit.feet[0]=[-12,29,-12];hit.hands[1]=[19,123,15];}
  if(k==='special'||k==='technique'||k==='super'){if(m?.projectile)hit.hands=[[49,113,-9],[66,113,15]];else if(!m?.launch&&!['throw','low','high'].includes(m?.height))hit.hands[1]=[77,111,16];}
  let from=idle,to=idle,t=0;
  if(a){const start=m.start,active=m.active,recover=m.recover;if(a.t<start*.62){to=wind;t=ease(a.t/(start*.62));}else if(a.t<start){from=wind;to=hit;t=ease((a.t-start*.62)/(start*.38));}else if(a.t<start+active){from=hit;to=hit;}else{from=hit;to=idle;t=ease((a.t-start-active)/recover);}}
  else if(f.guard||f.parry){to={...idle,hands:[[-5,135,-12],[f.parry?46:29,142,15]],torso:[stance,96,0]};t=1;}
  else if(f.stun){to={...idle,hip:[-9,63,0],torso:[-20,96,0],head:[-22,142,0],hands:[[-31,89,-10],[-4,95,16]]};t=ease(f.stun/10);}
  else if(f.dash){to={...idle,hip:[8,62,0],torso:[22,93,0],head:[25,140,0],hands:[[-28,94,-14],[36,103,12]],feet:[[-30,6,-10],[27,10,12]]};t=ease(f.dash/4);}
  const result={hip:mix(from.hip,to.hip,t),torso:mix(from.torso,to.torso,t),head:mix(from.head,to.head,t),hands:from.hands.map((v,i)=>mix(v,to.hands[i],t)),feet:from.feet.map((v,i)=>mix(v,to.feet[i],t))};
  if(f.y>0&&!a){result.feet[0][1]+=18;result.feet[1][1]+=25;}return result;
 }
 function model(f,tick){
  const rig=pose(f,tick),[bulk,height,helmet,gear]=shapes[f.shape]||shapes.crest,dir=f.attack?.face||f.face||1,a=f.attack,m=a?.data,k=a?.kind;
  const active=!!(a&&a.t>=m.start&&a.t<m.start+m.active),phase=a?clamp(a.t/m.start,0,1):0,wind=a&&a.t<m.start,rec=a&&a.t>=m.start+m.active,low=f.crouch||k==='sweep',stride=Math.sin(f.walk||0)*(f.dash?15:8),lean=f.stun?-10:f.dash?14:active?10:wind?-6:0,base=f.y||0;
  const col=f.palette==='champion'?'#f5d48c':f.palette==='veteran'?'#e9eef5':f.accent,trim=f.palette==='champion'?'#fff3c9':f.trim,body=f.palette==='veteran'?'#42546e':f.dark;
  const cmds=[],to=p=>[f.x+p[0]*dir,base+(low?.72:1)*height*p[1],p[2]],sz=v=>[v[0],v[1]*(low?.72:1)*height,v[2]];
  function part(mesh,p,d,color,glow=0,angle=0){const c=Math.cos(angle*dir),s=Math.sin(angle*dir),d0=sz(d);cmds.push({mesh,o:to(p),x:[c*d0[0],s*d0[0],0],y:[-s*d0[1],c*d0[1],0],z:[0,0,d0[2]],color,glow});}
  function limb(a,b,width,color,depth=width,mesh='plate'){const A=to(a),B=to(b),d=sub(B,A),Y=unit(d),X=unit(cross(Y,Math.abs(Y[2])>.95?[1,0,0]:[0,0,1])),Z=unit(cross(X,Y));cmds.push({mesh,o:mul(add(A,B),.5),x:mul(X,width),y:mul(Y,Math.hypot(...d)+4),z:mul(Z,depth),color,glow:0});}
  const torso=rig.torso,hip=rig.hip,head=rig.head,shift=torso[0];
  const legs=rig.feet.map((foot,i)=>solveIK(add(hip,[(i?7:-7)*bulk,-2,i?10:-10]),foot,33,33,[i?1:-.65,.12,i?.18:-.16]));
  for(const {root,joint,end} of legs){limb(root,joint,17*bulk,body,18*bulk,'gauntlet');part('sphere',joint,[19*bulk,15,19],body);part('pauldron',add(joint,[3,0,7]),[14*bulk,13,12],col);limb(joint,end,15*bulk,col,17,'greave');part('boot',add(end,[6,0,0]),[28*bulk,13,23],body);part('plate',add(end,[10,2,7]),[16,5,12],trim,.15);}
  part('abdomen',hip,[35*bulk,25,29],body);
  part('cuirass',torso,[49*bulk,59,35*bulk],body,0,shift*.003);
  part('cuirass',add(torso,[5,6,10]),[36*bulk,39,20],f.hitFlash?'#fff2dc':col,.08);
  for(const z of [-1,1]){part('plate',add(torso,[z*10*bulk,-10,21]),[14*bulk,18,5],body,0,z*.19);part('plate',add(torso,[z*11*bulk,11,23]),[12*bulk,11,4],trim,.13,z*.25);}
  part('sphere',add(torso,[0,8,25]),[9,9,7],trim,.65);
  for(let j=0;j<3;j++)part('abdomen',[hip[0],hip[1]+9+j*6,8],[29*bulk-j,5,23],j%2?col:body,.02);
  part('box',[hip[0],hip[1]+3,15],[34*bulk,7,11],'#182833');part('plate',[hip[0],hip[1]+3,23],[12,10,6],trim,.12);
  const shoulders=[add(torso,[-17*bulk,21,-12]),add(torso,[17*bulk,21,12])];
  const arms=rig.hands.map((target,i)=>solveIK(shoulders[i],target,30,31,[i?1:-1,-.8,i?.18:-.3]));
  for(const {root,joint,end} of arms){limb(root,joint,14*bulk,body,15*bulk,'gauntlet');part('sphere',joint,[12*bulk,13,13],body);limb(joint,end,13*bulk,col,15,'gauntlet');part('gauntlet',end,[18*bulk,19,18],trim);for(let j=0;j<3;j++)part('box',add(end,[(j-1)*4,0,8]),[2,8,3],body);part('pauldron',root,[gear==='shield'||gear==='pistons'?35*bulk:26*bulk,24,29],col);}
  const hand=arms[1].end;
  part('cylinder',mix(torso,head,.67),[17,14,18],body);
  part('helmet',head,[helmet==='colossus'?42:34*bulk,36,32*bulk],body);
  part('visor',add(head,[7,2,10]),[25*bulk,20,17],col);
  part('visor',add(head,[10,4,20]),[25*bulk,8,5],'#152836');
  part('box',add(head,[13,5,23]),[17*bulk,3,2],trim,.9);
  for(const z of [-13,13])part('cylinder',add(head,[-3,-2,z]),[8,12,8],body);
  switch(helmet){
   case 'crest':part('crest',[head[0],head[1]+(23),0],[18,19,14],col);break;
   case 'wings':for(const z of [-13,13])part('crest',[head[0]-12,head[1]+(18),z],[13,29,10],trim,.1,-.65);break;
   case 'shield':case 'forge':case 'colossus':part('plate',[head[0]-2,head[1]+(12),0],[41*bulk,16,31],body);part('box',[head[0]+12,head[1]+(3),21],[28*bulk,4,4],col,.7);break;
   case 'horns':case 'crown':case 'dual':for(const z of [-12,12])part('crest',[head[0]-5,head[1]+(19),z],[13,25,12],col,.18,.45);if(helmet==='crown')part('crest',[head[0]+6,head[1]+(25),0],[12,22,12],trim,.2);break;
   case 'halo':part('ring',[head[0],head[1]+(18),0],[51,9,51],col,.7);break;
   case 'blade':case 'flare':part('crest',[head[0]-9,head[1]+(20),0],[14,29,18],col,.1,-.4);break;
   case 'hood':case 'mask':part('sphere',[head[0]-7,head[1]+(1),-1],[40*bulk,40,32],body);part('plate',[head[0]+10,head[1]+(1),16],[24,27,16],col);part('box',[head[0]+15,head[1]+(4),25],[18,4,2],trim,.8);break;
   case 'visor':part('box',[head[0]+6,head[1]+(6),19],[32,13,10],body);part('box',[head[0]+11,head[1]+(6),25],[25,4,3],col,.9);break;
  }
  if(gear==='shield')for(const z of [-19,19])part('plate',[head[0],120,z],[36*bulk,28,15],body);
  if(gear==='pistons')for(const z of [-20,20]){part('cylinder',[-17,112,z],[15,46,15],body);part('cylinder',[-17,133,z],[11,11,12],trim,.15);}
  if(gear==='fins'||gear==='blade')for(const z of [-20,20])part('crest',[-26,125,z],[14,41,10],col,.1,-.75);
  if(gear==='rings')for(const z of [-24,24])part('ring',[-15,112,z],[40,8,38],col,.5);
  if(gear==='beads')for(let j=0;j<5;j++)part('sphere',[-12+j*7,126,18],[7,7,7],trim,.2);
  if(gear==='cape'||gear==='cloak')for(let j=0;j<3;j++)part('fabric',[-22-j*5,115-j*16,-5],[17,40,25],body,0,-.28-Math.sin(tick*.08)*.07);
  if(f.parry||f.guard)part('ring',[31,106,18],[45,9,40],f.parry?'#fff2b0':col,f.parry?.9:.3,.8);
  if(a&&(k==='special'||k==='technique'||k==='super')&&wind){const size=11+phase*22;part('sphere',hand,[size,size,size],col,.9);}
  if(active&&(k==='special'||k==='technique'||k==='super')&&!m.projectile){const reach=m.reach*(f.reach||1),n=k==='super'?5:3;for(let j=0;j<n;j++){const x=40+(reach-40)*j/n;part('sphere',[x,m.height==='low'?13:m.launch?110+j*12:109,10],[k==='super'?35:20,18+j*2,20],col,.8);}}
  return cmds;
 }
 function scene(s,E){const a=E.arenas[s.arena],cmds=[],box=(mesh,o,d,color,glow=0)=>cmds.push({mesh,o,x:[d[0],0,0],y:[0,d[1],0],z:[0,0,d[2]],color,glow});
  box('box',[480,-10,0],[1000,20,310],a.near);box('box',[480,0,0],[980,4,145],'#42515c');for(let j=0;j<16;j++){box('box',[j*64,3,0],[2,1,145],a.glow,.12);box('box',[j*64,5,-75],[32,3,4],a.glow,.65);}
  box('box',[480,16,-116],[1000,30,18],a.near);box('box',[480,34,-116],[1000,3,6],a.glow,.7);
  for(let j=0;j<12;j++){const x=j*90-15,h=52+(j*53+s.arena*33)%165;box('box',[x,h/2,-280],[66,h,36],a.far);for(let k=0;k<4;k++)box('box',[x-15,h-12-k*10,-260],[8,3,1],a.glow,.35);}
  if(s.arena===0){for(let j=0;j<5;j++){const x=j*235-10;box('plate',[x,170,-170],[28,340,38],a.near);box('box',[x,177,-147],[5,300,5],a.glow,.5);}box('box',[480,331,-175],[1000,24,42],a.far);}
  else if(s.arena===1||s.arena===6){for(let j=0;j<6;j++){const x=j*180-5;box('plate',[x,160,-170],[38,320,42],a.near);box('cone',[x,340,-170],[75,46,62],a.far);box('box',[x,150,-145],[6,220,5],a.glow,.45);}}
  else if(s.arena===2||s.arena===7){for(let j=0;j<4;j++){box('ring',[480,210-j*10,-160],[160+j*115,12,140+j*35],a.glow,.32);}box('sphere',[480,215,-210],[130,130,130],a.far);box('sphere',[480,215,-200],[73,73,73],a.glow,.35);}
  else if(s.arena===3){for(let j=0;j<5;j++){const x=100+j*195;box('cylinder',[x,120,-160],[80,230,80],a.near);box('cylinder',[x,120,-155],[54,175,54],a.glow,.45);for(let k=0;k<5;k++)box('ring',[x,48+k*40,-155],[77,8,77],a.far);}}
  else if(s.arena===4){for(let j=0;j<6;j++){const x=j*175;box('plate',[x,120,-170],[95,240,54],a.near);box('cone',[x,270,-170],[100,68,72],a.far);box('plate',[x,150,-135],[16,90,5],a.glow,.5);}}
  else{for(let j=0;j<6;j++){const x=j*175;box('box',[x,65,-175],[110,130,80],a.far);box('box',[x,135,-175],[70,9,90],a.glow,.35);box('cylinder',[x+18,180,-190],[9,90,9],a.near);}}
  for(let j=0;j<9;j++){const x=j*112-4;box('plate',[x,18,-102],[30,26,26],a.far);box('box',[x,32,-90],[17,3,8],a.glow,.5);}
  for(let j=0;j<7;j++){const x=50+j*150;box('box',[x,-3,93],[45,3,12],a.near);box('box',[x,0,93],[37,2,3],a.glow,.45);}
  if(s.arena===5){for(let j=0;j<4;j++){const x=80+j*255;box('cylinder',[x,149,-212],[14,290,14],a.far);box('box',[x+48,285,-212],[110,9,16],a.far);box('box',[x+100,248,-212],[3,65,3],a.glow,.3);}}
  if(s.arena===7){for(let j=0;j<3;j++){const x=160+j*320;box('crest',[x,187,-195],[60,320,60],a.near);box('ring',[x,226,-175],[78,12,78],a.glow,.55);}}
  for(let i=0;i<2;i++){const f=s.fighters[i],spec=E.get(f.id);box('sphere',[f.x,3,0],[75,3,42],'#1a2933');cmds.push(...model({...spec,...f,palette:i===0?s.palette:'default'},s.tick));}
  return cmds;
 }
 const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
 const vert='attribute vec3 aPosition;attribute vec3 aNormal;uniform vec3 uO,uX,uY,uZ;varying vec3 vN,vP;void main(){vec3 p=uO+uX*aPosition.x+uY*aPosition.y+uZ*aPosition.z;vP=p;vN=normalize(uX*aNormal.x/dot(uX,uX)+uY*aNormal.y/dot(uY,uY)+uZ*aNormal.z/dot(uZ,uZ));gl_Position=vec4((p.x+p.z*.19)/480.0-1.0,(p.y-p.z*.25+100.0)/270.0-1.0,-p.z/550.0-p.y*.00011,1.0);}';
 const frag='precision mediump float;varying vec3 vN,vP;uniform vec3 uColor;uniform float uGlow;void main(){vec3 n=normalize(vN);vec3 key=normalize(vec3(-.48,.78,.65));vec3 fill=normalize(vec3(.8,.25,.35));vec3 back=normalize(vec3(.15,.55,-.8));float kd=max(0.,dot(n,key));float fd=max(0.,dot(n,fill));float rim=pow(1.-abs(n.z),2.8);float spec=pow(max(0.,dot(n,normalize(key+vec3(0.,.12,1.)))),27.);float metal=0.25+0.4*max(uColor.r,max(uColor.g,uColor.b));float detail=0.985+0.015*sin(vP.y*0.82+vP.x*0.14);vec3 col=uColor*(.30+.65*kd+.19*fd)*detail+vec3(.08,.15,.21)*rim+vec3(.12,.18,.24)*max(0.,dot(n,back))+mix(vec3(.55),uColor,metal)*spec*.55+uColor*uGlow*.58;float fog=clamp((-vP.z-90.)/520.,0.,.49);col=mix(col,vec3(.12,.18,.25),fog);gl_FragColor=vec4(pow(clamp(col,0.,1.),vec3(.94)),1.);}';
 // Seven vertex attributes fit WebGL 1's guaranteed minimum of eight.
 // Batch by mesh with per-instance transform and material, retaining uniform-based
 // drawing for devices without ANGLE_instanced_arrays or a working batch shader.
 const batchVert='attribute vec3 aPosition,aNormal,aO,aX,aY,aZ;attribute vec4 aMaterial;varying vec3 vN,vP;varying vec4 vMaterial;void main(){vec3 p=aO+aX*aPosition.x+aY*aPosition.y+aZ*aPosition.z;vP=p;vN=normalize(aX*aNormal.x/dot(aX,aX)+aY*aNormal.y/dot(aY,aY)+aZ*aNormal.z/dot(aZ,aZ));vMaterial=aMaterial;gl_Position=vec4((p.x+p.z*.19)/480.0-1.0,(p.y-p.z*.25+100.0)/270.0-1.0,-p.z/550.0-p.y*.00011,1.0);}';
 const batchFrag=frag.replace('uniform vec3 uColor;uniform float uGlow;','varying vec4 vMaterial;').replace('void main(){','void main(){vec3 uColor=vMaterial.rgb;float uGlow=vMaterial.a;');
 function create(canvas){let gl;try{gl=canvas.getContext('webgl',{alpha:false,antialias:true,depth:true,preserveDrawingBuffer:true});if(!gl||typeof gl.createShader!=='function')return null;}catch{return null;}let lost=false,program,buffers,loc,ext=null,instances=null,mode='uniform';
  function build(v,f){const shader=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){gl.deleteShader(s);throw Error('shader compile failed');}return s;};const vs=shader(gl.VERTEX_SHADER,v),fs=shader(gl.FRAGMENT_SHADER,f),p=gl.createProgram();gl.attachShader(p,vs);gl.attachShader(p,fs);gl.linkProgram(p);gl.deleteShader(vs);gl.deleteShader(fs);if(!gl.getProgramParameter(p,gl.LINK_STATUS)){gl.deleteProgram?.(p);throw Error('shader link failed');}return p;}
  function init(){ext=gl.getExtension?.('ANGLE_instanced_arrays')||null;mode='uniform';if(ext){try{program=build(batchVert,batchFrag);mode='instanced';}catch{ext=null;}}if(!ext)program=build(vert,frag);loc={};for(const k of mode==='instanced'?['aPosition','aNormal','aO','aX','aY','aZ','aMaterial']:['aPosition','aNormal'])loc[k]=gl.getAttribLocation(program,k);if(mode==='uniform')for(const k of ['uO','uX','uY','uZ','uColor','uGlow'])loc[k]=gl.getUniformLocation(program,k);buffers={};for(const [name,data] of Object.entries(geometry())){const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);buffers[name]={buffer,count:data.length/6};}instances=ext?gl.createBuffer():null;gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.clearDepth(1);lost=false;}
  try{init();}catch{return null;}
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();lost=true;});canvas.addEventListener('webglcontextrestored',()=>{try{init();}catch{lost=true;}});
  function bindMesh(b){gl.bindBuffer(gl.ARRAY_BUFFER,b.buffer);for(const [key,offset] of [['aPosition',0],['aNormal',12]]){gl.enableVertexAttribArray(loc[key]);gl.vertexAttribPointer(loc[key],3,gl.FLOAT,false,24,offset);if(ext)ext.vertexAttribDivisorANGLE(loc[key],0);}}
  function render(s,E){if(lost||gl.isContextLost())return false;const bg=hex(E.arenas[s.arena].sky[0]);gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(...bg,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.useProgram(program);const commands=scene(s,E);
   if(ext){const groups=new Map();for(const cmd of commands){if(!groups.has(cmd.mesh))groups.set(cmd.mesh,[]);groups.get(cmd.mesh).push(cmd);}for(const [name,list] of groups){const b=buffers[name],data=new Float32Array(list.length*16);let offset=0;for(const cmd of list){data.set([...cmd.o,...cmd.x,...cmd.y,...cmd.z,...hex(cmd.color),cmd.glow||0],offset);offset+=16;}bindMesh(b);gl.bindBuffer(gl.ARRAY_BUFFER,instances);gl.bufferData(gl.ARRAY_BUFFER,data,gl.DYNAMIC_DRAW);for(const [key,size,off] of [['aO',3,0],['aX',3,12],['aY',3,24],['aZ',3,36],['aMaterial',4,48]]){gl.enableVertexAttribArray(loc[key]);gl.vertexAttribPointer(loc[key],size,gl.FLOAT,false,64,off);ext.vertexAttribDivisorANGLE(loc[key],1);}ext.drawArraysInstancedANGLE(gl.TRIANGLES,0,b.count,list.length);}}
   else{let prev='';for(const cmd of commands){if(cmd.mesh!==prev){bindMesh(buffers[cmd.mesh]);prev=cmd.mesh;}for(const [k,v] of [['uO',cmd.o],['uX',cmd.x],['uY',cmd.y],['uZ',cmd.z],['uColor',hex(cmd.color)]])gl.uniform3fv(loc[k],v);gl.uniform1f(loc.uGlow,cmd.glow||0);gl.drawArrays(gl.TRIANGLES,0,buffers[cmd.mesh].count);}}
   return true;
  }
  return {render,canvas,get mode(){return mode;}};
 }
 return {geometry,model,scene,create,shapes,vert,frag,pose,solveIK};
})();
