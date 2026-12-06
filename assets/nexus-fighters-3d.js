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
  const N=20,M=8;for(let i=0;i<N;i++)for(let j=0;j<M;j++){const at=(i,j)=>{const t=i/N*2*Math.PI,u=j/M*2*Math.PI,R=.37+.105*Math.cos(u);return [R*Math.cos(t),.105*Math.sin(u),R*Math.sin(t)];};quad(at(i,j),at(i,j+1),at(i+1,j+1),at(i+1,j));}save('ring');return out;
 }
 function model(f,tick){
  const [bulk,height,helmet,gear]=shapes[f.shape]||shapes.crest,dir=f.attack?.face||f.face||1,a=f.attack,m=a?.data,k=a?.kind;
  const active=!!(a&&a.t>=m.start&&a.t<m.start+m.active),phase=a?clamp(a.t/m.start,0,1):0,wind=a&&a.t<m.start,rec=a&&a.t>=m.start+m.active,low=f.crouch||k==='sweep',stride=Math.sin(f.walk||0)*(f.dash?15:8),lean=f.stun?-10:f.dash?14:active?10:wind?-6:0,base=f.y||0;
  const col=f.palette==='champion'?'#f5d48c':f.palette==='veteran'?'#e9eef5':f.accent,trim=f.palette==='champion'?'#fff3c9':f.trim,body=f.palette==='veteran'?'#42546e':f.dark;
  const cmds=[],to=p=>[f.x+p[0]*dir,base+(low?.72:1)*height*p[1],p[2]],sz=v=>[v[0],v[1]*(low?.72:1)*height,v[2]];
  function part(mesh,p,d,color,glow=0,angle=0){const c=Math.cos(angle*dir),s=Math.sin(angle*dir),d0=sz(d);cmds.push({mesh,o:to(p),x:[c*d0[0],s*d0[0],0],y:[-s*d0[1],c*d0[1],0],z:[0,0,d0[2]],color,glow});}
  function limb(a,b,width,color,depth=width){const A=to(a),B=to(b),d=sub(B,A),Y=unit(d),X=unit(cross(Y,Math.abs(Y[2])>.95?[1,0,0]:[0,0,1])),Z=unit(cross(X,Y));cmds.push({mesh:'plate',o:mul(add(A,B),.5),x:mul(X,width),y:mul(Y,Math.hypot(...d)+4),z:mul(Z,depth),color,glow:0});}
  const torso=[lean,98+Math.sin(tick*.08)*1.3,0],hip=[lean*.4,64,0],head=[lean,146,1];
  const feet=[[-13-stride,5,-9],[14+stride,5,11]],knees=[[-16-stride*.5,34,-9],[17+stride*.5,34,11]];
  if(f.y>0){feet[0][1]+=12;feet[1][1]+=23;}if(active&&(k==='sweep'||k==='air')){feet[1]=[65,k==='air'?42:5,10];knees[1]=[34,k==='air'?52:14,10];}
  for(let i=0;i<2;i++){limb(hip,knees[i],16*bulk,body,17*bulk);part('sphere',knees[i],[18*bulk,15,19],col);limb(knees[i],feet[i],14*bulk,col,16);part('plate',add(feet[i],[6,0,0]),[28*bulk,12,22],body);part('box',add(feet[i],[10,1,0]),[18,3,23],trim,.15);}
  part('plate',hip,[35*bulk,20,26],body);part('plate',torso,[45*bulk,57,31*bulk],body,0,lean*.004);part('plate',add(torso,[5,7,8]),[33*bulk,36,24],f.hitFlash?'#fff2dc':col,.08);part('sphere',add(torso,[10,7,21]),[9,9,8],trim,.65);part('box',[lean,73,15],[34*bulk,7,11],'#182833');part('plate',[lean,72,23],[11,9,6],trim,.12);
  let el=[20,86,12],hand=[15,76,16];if(wind){el=[-5,125,11];hand=[-21,110,14];}else if(active){if(k==='launcher'||k==='overhead'){el=[29,132,12];hand=[48,165,14];}else if(k==='sweep'||k==='air'){el=[10,106,14];hand=[-13,112,16];}else{el=[36,112,13];hand=[k==='throw'?65:k==='special'||k==='super'?72:k==='heavy'?66:51,111,16];}}else if(rec){el=[21,98,12];hand=[30,91,15];}
  if(f.guard||f.parry){el=[28,119,12];hand=[f.parry?43:23,139,17];}
  const shoulders=[[-16*bulk+lean,120,-12],[16*bulk+lean,120,12]];
  limb(shoulders[0],[-26,91,-12],12*bulk,body);limb([-26,91,-12],[-5,80,-9],11*bulk,col);part('plate',[-5,80,-9],[16,15,15],trim);
  limb(shoulders[1],el,14*bulk,body);limb(el,hand,12*bulk,col);part('plate',hand,[18*bulk,18,17],trim);
  for(const sh of shoulders)part('plate',sh,[gear==='shield'||gear==='pistons'?35*bulk:25*bulk,21,26],col);
  part('cylinder',[lean,130,0],[17,14,18],body);
  part('plate',head,[helmet==='colossus'?42:33*bulk,34,30*bulk],body);part('plate',[lean+7,148,10],[24*bulk,18,17],col);part('box',[lean+10,150,20],[25*bulk,7,5],'#152836');part('box',[lean+13,150,23],[17*bulk,3,2],trim,.9);
  switch(helmet){
   case 'crest':part('cone',[lean,169,0],[18,19,14],col);break;
   case 'wings':for(const z of [-13,13])part('cone',[lean-12,164,z],[13,29,10],trim,.1,-.65);break;
   case 'shield':case 'forge':case 'colossus':part('plate',[lean-2,158,0],[41*bulk,16,31],body);part('box',[lean+12,149,21],[28*bulk,4,4],col,.7);break;
   case 'horns':case 'crown':case 'dual':for(const z of [-12,12])part('cone',[lean-5,165,z],[13,25,12],col,.18,.45);if(helmet==='crown')part('cone',[lean+6,171,0],[12,22,12],trim,.2);break;
   case 'halo':part('ring',[lean,164,0],[51,9,51],col,.7);break;
   case 'blade':case 'flare':part('cone',[lean-9,166,0],[14,29,18],col,.1,-.4);break;
   case 'hood':case 'mask':part('sphere',[lean-7,147,-1],[40*bulk,40,32],body);part('plate',[lean+10,147,16],[24,27,16],col);part('box',[lean+15,150,25],[18,4,2],trim,.8);break;
   case 'visor':part('box',[lean+6,152,19],[32,13,10],body);part('box',[lean+11,152,25],[25,4,3],col,.9);break;
  }
  if(gear==='shield')for(const z of [-19,19])part('plate',[lean,120,z],[36*bulk,28,15],body);
  if(gear==='pistons')for(const z of [-20,20]){part('cylinder',[-17,112,z],[15,46,15],body);part('cylinder',[-17,133,z],[11,11,12],trim,.15);}
  if(gear==='fins'||gear==='blade')for(const z of [-20,20])part('cone',[-26,125,z],[14,41,10],col,.1,-.75);
  if(gear==='rings')for(const z of [-24,24])part('ring',[-15,112,z],[40,8,38],col,.5);
  if(gear==='beads')for(let j=0;j<5;j++)part('sphere',[-12+j*7,126,18],[7,7,7],trim,.2);
  if(gear==='cape'||gear==='cloak')for(let j=0;j<3;j++)part('plate',[-22-j*5,115-j*16,-5],[17,40,25],body,0,-.28-Math.sin(tick*.08)*.07);
  if(f.parry||f.guard)part('ring',[31,106,18],[45,9,40],f.parry?'#fff2b0':col,f.parry?.9:.3,.8);
  if(a&&(k==='special'||k==='super')&&wind){const size=11+phase*22;part('sphere',hand,[size,size,size],col,.9);}
  if(active&&(k==='special'||k==='super')&&!m.projectile){const reach=m.reach*(f.reach||1),n=k==='super'?5:3;for(let j=0;j<n;j++){const x=40+(reach-40)*j/n;part('sphere',[x,m.height==='low'?13:m.launch?110+j*12:109,10],[k==='super'?35:20,18+j*2,20],col,.8);}}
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
  for(let i=0;i<2;i++){const f=s.fighters[i],spec=E.get(f.id);box('sphere',[f.x,3,0],[75,3,42],'#1a2933');cmds.push(...model({...spec,...f,palette:i===0?s.palette:'default'},s.tick));}
  return cmds;
 }
 const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
 const vert='attribute vec3 aPosition;attribute vec3 aNormal;uniform vec3 uO,uX,uY,uZ;varying vec3 vN,vP;void main(){vec3 p=uO+uX*aPosition.x+uY*aPosition.y+uZ*aPosition.z;vP=p;vN=normalize(uX*aNormal.x/dot(uX,uX)+uY*aNormal.y/dot(uY,uY)+uZ*aNormal.z/dot(uZ,uZ));gl_Position=vec4((p.x+p.z*.19)/480.0-1.0,(p.y-p.z*.25+100.0)/270.0-1.0,-p.z/550.0-p.y*.00011,1.0);}';
 const frag='precision mediump float;varying vec3 vN,vP;uniform vec3 uColor;uniform float uGlow;void main(){vec3 n=normalize(vN);vec3 l=normalize(vec3(-.45,.75,.65));float diffuse=max(0.,dot(n,l));float rim=pow(1.-abs(n.z),3.);float shine=pow(max(0.,dot(n,normalize(l+vec3(0.,.15,1.)))),18.);vec3 color=uColor*(.42+.68*diffuse)+vec3(.11,.17,.19)*rim+vec3(.45)*shine+uColor*uGlow*.45;gl_FragColor=vec4(min(color,vec3(1.)),1.);}';
 function create(canvas){let gl;try{gl=canvas.getContext('webgl',{alpha:false,antialias:true,depth:true,preserveDrawingBuffer:true});if(!gl||typeof gl.createShader!=='function')return null;}catch{return null;}let lost=false,program,buffers,loc;
  function init(){const shader=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error('shader compile failed');return s;};const vs=shader(gl.VERTEX_SHADER,vert),fs=shader(gl.FRAGMENT_SHADER,frag);program=gl.createProgram();gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);gl.deleteShader(vs);gl.deleteShader(fs);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('shader link failed');loc={};for(const k of ['aPosition','aNormal'])loc[k]=gl.getAttribLocation(program,k);for(const k of ['uO','uX','uY','uZ','uColor','uGlow'])loc[k]=gl.getUniformLocation(program,k);buffers={};for(const [name,data] of Object.entries(geometry())){const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);buffers[name]={buffer,count:data.length/6};}gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.clearDepth(1);lost=false;}
  try{init();}catch{return null;}
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();lost=true;});canvas.addEventListener('webglcontextrestored',()=>{try{init();}catch{lost=true;}});
  function render(s,E){if(lost||gl.isContextLost())return false;const bg=hex(E.arenas[s.arena].sky[0]);gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(...bg,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.useProgram(program);
   let prev='';for(const cmd of scene(s,E)){if(cmd.mesh!==prev){const b=buffers[cmd.mesh];gl.bindBuffer(gl.ARRAY_BUFFER,b.buffer);gl.enableVertexAttribArray(loc.aPosition);gl.enableVertexAttribArray(loc.aNormal);gl.vertexAttribPointer(loc.aPosition,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(loc.aNormal,3,gl.FLOAT,false,24,12);prev=cmd.mesh;}for(const [k,v] of [['uO',cmd.o],['uX',cmd.x],['uY',cmd.y],['uZ',cmd.z],['uColor',hex(cmd.color)]])gl.uniform3fv(loc[k],v);gl.uniform1f(loc.uGlow,cmd.glow||0);gl.drawArrays(gl.TRIANGLES,0,buffers[cmd.mesh].count);}
   return true;
  }
  return {render,canvas};
 }
 return {geometry,model,scene,create,shapes,vert,frag};
})();
