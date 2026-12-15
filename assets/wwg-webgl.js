(()=>{
'use strict';
const TAU=Math.PI*2, clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function rng(seed=0x51f15e){let s=seed>>>0;return()=>{s=(Math.imul(s^s>>>15,1|s)+0x6d2b79f5)|0;let t=Math.imul(s^s>>>7,61|s)^s;return((t^t>>>14)>>>0)/4294967296}}
function v3(x=0,y=0,z=0){return{x,y,z}}
function norm3(o){const l=Math.hypot(o.x,o.y,o.z)||1;o.x/=l;o.y/=l;o.z/=l;return o}
function mat4(){return new Float32Array(16)}
function identity(o){o.fill(0);o[0]=o[5]=o[10]=o[15]=1;return o}
function perspective(o,fovy,aspect,near,far){const f=1/Math.tan(fovy/2),nf=1/(near-far);o.fill(0);o[0]=f/aspect;o[5]=f;o[10]=(far+near)*nf;o[11]=-1;o[14]=2*far*near*nf;return o}
function lookAt(o,eye,target,up={x:0,y:1,z:0}){let zx=eye.x-target.x,zy=eye.y-target.y,zz=eye.z-target.z;let l=Math.hypot(zx,zy,zz)||1;zx/=l;zy/=l;zz/=l;let xx=up.y*zz-up.z*zy,xy=up.z*zx-up.x*zz,xz=up.x*zy-up.y*zx;l=Math.hypot(xx,xy,xz)||1;xx/=l;xy/=l;xz/=l;let yx=zy*xz-zz*xy,yy=zz*xx-zx*xz,yz=zx*xy-zy*xx;o[0]=xx;o[1]=yx;o[2]=zx;o[3]=0;o[4]=xy;o[5]=yy;o[6]=zy;o[7]=0;o[8]=xz;o[9]=yz;o[10]=zz;o[11]=0;o[12]=-(xx*eye.x+xy*eye.y+xz*eye.z);o[13]=-(yx*eye.x+yy*eye.y+yz*eye.z);o[14]=-(zx*eye.x+zy*eye.y+zz*eye.z);o[15]=1;return o}
function model(o,x,y,z,sx,sy,sz,yaw=0,pitch=0,roll=0){const cy=Math.cos(yaw),syaw=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),cr=Math.cos(roll),sr=Math.sin(roll);const r00=cy*cr+syaw*sp*sr,r01=sr*cp,r02=-syaw*cr+cy*sp*sr;const r10=-cy*sr+syaw*sp*cr,r11=cr*cp,r12=sr*syaw+cy*sp*cr;const r20=syaw*cp,r21=-sp,r22=cy*cp;o[0]=r00*sx;o[1]=r01*sx;o[2]=r02*sx;o[3]=0;o[4]=r10*sy;o[5]=r11*sy;o[6]=r12*sy;o[7]=0;o[8]=r20*sz;o[9]=r21*sz;o[10]=r22*sz;o[11]=0;o[12]=x;o[13]=y;o[14]=z;o[15]=1;return o}
function hex(c){if(Array.isArray(c))return c;let s=String(c||'#ffffff').replace('#','');if(s.length===3)s=s.split('').map(x=>x+x).join('');const n=parseInt(s,16)||0xffffff;return[(n>>16&255)/255,(n>>8&255)/255,(n&255)/255]}
function compile(gl,type,src){const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(sh));return sh}
function program(gl,vs,fs){const p=gl.createProgram();gl.attachShader(p,compile(gl,gl.VERTEX_SHADER,vs));gl.attachShader(p,compile(gl,gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));return p}
// Static cuboids can be submitted in one instanced draw; ordinary animated meshes
// continue using the original uniform-model path. WebGL2 guarantees instancing.
const VS=`#version 300 es
precision highp float;layout(location=0)in vec3 aPos;layout(location=1)in vec3 aNor;
layout(location=2)in vec4 aM0;layout(location=3)in vec4 aM1;layout(location=4)in vec4 aM2;layout(location=5)in vec4 aM3;
layout(location=6)in vec3 aColor;layout(location=7)in float aEmissive;
uniform mat4 uP,uV,uM;uniform vec3 uColor;uniform float uEmissive;uniform int uInstanced;
out vec3 vN;out vec3 vW;out vec3 vColor;out float vEmissive;
void main(){mat4 transform=uInstanced!=0?mat4(aM0,aM1,aM2,aM3):uM;
vec4 w=transform*vec4(aPos,1.);vW=w.xyz;mat3 linear=mat3(transform);vec3 invSq=vec3(1./max(dot(linear[0],linear[0]),.000001),1./max(dot(linear[1],linear[1]),.000001),1./max(dot(linear[2],linear[2]),.000001));vN=normalize(linear*(aNor*invSq));
vColor=uInstanced!=0?aColor:uColor;vEmissive=uInstanced!=0?aEmissive:uEmissive;gl_Position=uP*uV*w;}`;
const FS=`#version 300 es
precision highp float;in vec3 vN;in vec3 vW;in vec3 vColor;in float vEmissive;uniform vec3 uSun,uFog,uCam;uniform float uRough,uFogNear,uFogFar;out vec4 outColor;float h(vec3 p){return fract(sin(dot(floor(p*2.3),vec3(12.9898,78.233,37.719)))*43758.5453);}void main(){float d=max(dot(normalize(vN),normalize(-uSun)),0.);float rim=pow(1.-max(dot(normalize(vN),normalize(uCam-vW)),0.),2.);float grain=mix(.86,1.10,h(vW));vec3 col=vColor*grain*(.20+d*.78)+vColor*rim*.12+vColor*vEmissive;float dist=distance(uCam,vW);float fog=smoothstep(uFogNear,uFogFar,dist);outColor=vec4(mix(col,uFog,fog),1.);}`;
const CUBE=new Float32Array([
-1,-1,1,0,0,1, 1,-1,1,0,0,1, 1,1,1,0,0,1, -1,-1,1,0,0,1, 1,1,1,0,0,1, -1,1,1,0,0,1,
1,-1,-1,0,0,-1, -1,-1,-1,0,0,-1, -1,1,-1,0,0,-1, 1,-1,-1,0,0,-1, -1,1,-1,0,0,-1, 1,1,-1,0,0,-1,
-1,-1,-1,-1,0,0, -1,-1,1,-1,0,0, -1,1,1,-1,0,0, -1,-1,-1,-1,0,0, -1,1,1,-1,0,0, -1,1,-1,-1,0,0,
1,-1,1,1,0,0, 1,-1,-1,1,0,0, 1,1,-1,1,0,0, 1,-1,1,1,0,0, 1,1,-1,1,0,0, 1,1,1,1,0,0,
-1,1,1,0,1,0, 1,1,1,0,1,0, 1,1,-1,0,1,0, -1,1,1,0,1,0, 1,1,-1,0,1,0, -1,1,-1,0,1,0,
-1,-1,-1,0,-1,0, 1,-1,-1,0,-1,0, 1,-1,1,0,-1,0, -1,-1,-1,0,-1,0, 1,-1,1,0,-1,0, -1,-1,1,0,-1,0]);
/* Original faceted geometry: normalized solids, bounded immutable vertex data,
 * outward-facing normals and lazy GPU buffers. Existing cube draws remain intact. */
function solidGeometry(kind){
  const oct=[[-.72,-1],[.72,-1],[1,-.72],[1,.72],[.72,1],[-.72,1],[-1,.72],[-1,-.72]];
  const circle=n=>Array.from({length:n},(_,i)=>[Math.cos(i*Math.PI*2/n),Math.sin(i*Math.PI*2/n)]);
  const configs={
    bevel:{axis:'y',points:oct,profile:[[-1,.78,.78],[-.68,1,1],[.68,1,1],[1,.78,.78]]},
    airframe:{axis:'z',points:oct,profile:[[-1,.66,.66],[-.65,1,.82],[.22,.94,1],[.74,.50,.67],[1,.14,.25]]},
    skimmer:{axis:'z',points:oct,profile:[[-1,.82,.56],[-.65,1,.93],[.32,.92,1],[.83,.62,.60],[1,.37,.38]]},
    wing:{axis:'y',points:[[-1,-1],[1,-1],[.62,.17],[0,1],[-.62,.17]],profile:[[-1,.92,.92],[0,1,1],[1,.91,.91]]},
    crystal:{axis:'y',points:circle(6),profile:[[-1,.04,.04],[-.46,.85,.85],[.12,1,1],[1,.04,.04]]},
    stratum:{axis:'y',points:circle(8),profile:[[-1,.18,.24],[-.68,.52,.64],[.12,.76,.82],[.68,1,1],[1,.92,.92]]},
    pod:{axis:'z',points:circle(10),profile:[[-1,.66,.66],[-.74,1,1],[.62,1,1],[1,.71,.71]]},
    trunk:{axis:'y',points:circle(7),profile:[[-1,1,1],[-.50,.81,.81],[.55,.61,.61],[1,.45,.45]]}
  };
  const cfg=Object.prototype.hasOwnProperty.call(configs,kind)?configs[kind]:null;
  if(!cfg)throw new RangeError('Unknown remaster solid: '+kind);
  const rings=cfg.profile.map(([h,a,b])=>cfg.points.map(([x,z])=>cfg.axis==='z'?[x*a,z*b,h]:[x*a,h,z*b]));
  const out=[];
  function tri(a,b,c){
    const u=b.map((v,i)=>v-a[i]),v=c.map((n,i)=>n-a[i]);
    let n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
    const length=Math.hypot(...n);if(length<1e-8)return;
    if(n.reduce((sum,k,i)=>sum+k*(a[i]+b[i]+c[i]),0)<0){[b,c]=[c,b];n=n.map(k=>-k)}
    n=n.map(k=>k/length);for(const p of [a,b,c])out.push(...p,...n);
  }
  for(let j=0;j<rings.length-1;j++)for(let i=0;i<cfg.points.length;i++){
    const k=(i+1)%cfg.points.length,a=rings[j][i],b=rings[j][k],c=rings[j+1][k],d=rings[j+1][i];tri(a,b,c);tri(a,c,d);
  }
  for(const r of [rings[0],rings[rings.length-1]]){
    const center=r.reduce((acc,p)=>acc.map((v,i)=>v+p[i]/r.length),[0,0,0]);
    for(let i=0;i<r.length;i++)tri(center,r[i],r[(i+1)%r.length]);
  }
  return new Float32Array(out);
}
class Engine{
 constructor(canvas,opt={}){this.canvas=canvas;this.quality=opt.quality||1;this.fov=opt.fov||Math.PI/3;this.near=.08;this.far=opt.far||220;this.fog=hex(opt.fog||'#08111c');this.fogNear=opt.fogNear||28;this.fogFar=opt.fogFar||130;this.cam=v3();this.calls=0;this.batchCalls=0;this.instancesRendered=0;this.instanceCapacity=0;this.instanceData=null;this.gl=canvas.getContext('webgl2',{antialias:opt.antialias!==false,alpha:false,powerPreference:'high-performance'});this.mode=this.gl?'webgl2':'canvas2d';if(!this.gl){this.ctx=canvas.getContext('2d');if(!this.ctx)throw new Error('No supported renderer');this.resize();return}const g=this.gl;
// Some software WebGL2 implementations render instanced cubes orders of magnitude
// slower. Keep the proven individual-cube path automatically on those devices.
const debug=g.getExtension('WEBGL_debug_renderer_info');
let renderer='';try{if(debug)renderer=String(g.getParameter(debug.UNMASKED_RENDERER_WEBGL)||'')}catch{}
this.batchEnabled=!/swiftshader|llvmpipe|softpipe|software rasterizer/i.test(renderer);
this.batchFallbackReason=this.batchEnabled?'':'software-renderer';this.batchSlowFrames=0;
this.program=program(g,VS,FS);this.P=mat4();this.V=mat4();this.M=mat4();this.sun=norm3(v3(.45,-1,.32));this._color=new Float32Array(3);this._loc={};for(const k of['uP','uV','uM','uColor','uSun','uFog','uCam','uEmissive','uRough','uFogNear','uFogFar','uInstanced'])this._loc[k]=g.getUniformLocation(this.program,k);this.vao=g.createVertexArray();this.buf=g.createBuffer();g.bindVertexArray(this.vao);g.bindBuffer(g.ARRAY_BUFFER,this.buf);g.bufferData(g.ARRAY_BUFFER,CUBE,g.STATIC_DRAW);g.enableVertexAttribArray(0);g.vertexAttribPointer(0,3,g.FLOAT,false,24,0);g.enableVertexAttribArray(1);g.vertexAttribPointer(1,3,g.FLOAT,false,24,12);
// One 20-float record: 16 model-matrix values, RGB, emission.
this.instanceBuffer=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,this.instanceBuffer);
for(let i=0;i<4;i++){g.enableVertexAttribArray(2+i);g.vertexAttribPointer(2+i,4,g.FLOAT,false,80,i*16);g.vertexAttribDivisor(2+i,1)}
g.enableVertexAttribArray(6);g.vertexAttribPointer(6,3,g.FLOAT,false,80,64);g.vertexAttribDivisor(6,1);
g.enableVertexAttribArray(7);g.vertexAttribPointer(7,1,g.FLOAT,false,80,76);g.vertexAttribDivisor(7,1);
g.bindVertexArray(null);g.enable(g.DEPTH_TEST);g.enable(g.CULL_FACE);g.cullFace(g.BACK);g.clearColor(this.fog[0],this.fog[1],this.fog[2],1);this.resize()}
 resize(){const d=Math.min(devicePixelRatio||1,this.quality<.8?1:1.6),w=Math.max(1,Math.floor(this.canvas.clientWidth*d)),h=Math.max(1,Math.floor(this.canvas.clientHeight*d));if(this.canvas.width!==w||this.canvas.height!==h){this.canvas.width=w;this.canvas.height=h;if(this.gl)this.gl.viewport(0,0,w,h)}if(this.gl)perspective(this.P,this.fov,w/h,this.near,this.far)}
 begin(eye,target){this.resize();this.cam.x=eye.x;this.cam.y=eye.y;this.cam.z=eye.z;this.calls=0;this.batchCalls=0;this.instancesRendered=0;if(!this.gl){this._eye={x:eye.x,y:eye.y,z:eye.z};this._target={x:target.x,y:target.y,z:target.z};this._yaw=Math.atan2(target.x-eye.x,target.z-eye.z);this._pitch=Math.atan2(target.y-eye.y,Math.hypot(target.x-eye.x,target.z-eye.z)||1);const c=this.ctx,w=this.canvas.width,h=this.canvas.height,g=c.createLinearGradient(0,0,0,h);const f=this.fog.map(v=>Math.round(v*255));g.addColorStop(0,`rgb(${Math.min(255,f[0]+18)},${Math.min(255,f[1]+28)},${Math.min(255,f[2]+36)})`);g.addColorStop(.62,`rgb(${f[0]},${f[1]},${f[2]})`);g.addColorStop(1,'#020409');c.fillStyle=g;c.fillRect(0,0,w,h);return}lookAt(this.V,eye,target);const g=this.gl;g.clearColor(this.fog[0],this.fog[1],this.fog[2],1);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);g.useProgram(this.program);g.bindVertexArray(this.vao);g.uniformMatrix4fv(this._loc.uP,false,this.P);g.uniformMatrix4fv(this._loc.uV,false,this.V);g.uniform3f(this._loc.uSun,this.sun.x,this.sun.y,this.sun.z);g.uniform3f(this._loc.uFog,...this.fog);g.uniform3f(this._loc.uCam,eye.x,eye.y,eye.z);g.uniform1f(this._loc.uFogNear,this.fogNear);g.uniform1f(this._loc.uFogFar,this.fogFar);g.uniform1i(this._loc.uInstanced,0)}
 _project(x,y,z){const dx=x-this._eye.x,dz=z-this._eye.z,dy=y-this._eye.y,cs=Math.cos(this._yaw),sn=Math.sin(this._yaw),rx=dx*cs-dz*sn,rz0=dx*sn+dz*cs,cp=Math.cos(this._pitch||0),sp=Math.sin(this._pitch||0),ry=dy*cp-rz0*sp,rz=dy*sp+rz0*cp;if(rz<=.15)return null;const f=(this.canvas.height*.92)/Math.tan(this.fov/2),sx=this.canvas.width*.5+rx/rz*f,sy=this.canvas.height*.52-ry/rz*f;return{x:sx,y:sy,z:rz,s:f/rz}}
 cube(x,y,z,sx,sy,sz,color='#fff',yaw=0,emissive=0,pitch=0,roll=0){if(!this.gl){const p=this._project(x,y,z);if(!p||p.z>this.far)return;const c=this.ctx,w=Math.max(1,sx*p.s),h=Math.max(1,sy*p.s),d=Math.max(1,sz*p.s*.36),rgb=hex(color).map(v=>Math.round(v*255)),fog=clamp((p.z-this.fogNear)/(this.fogFar-this.fogNear),0,1),fc=this.fog.map(v=>Math.round(v*255)),mix=(a,b,t)=>Math.round(a+(b-a)*t);c.save();c.translate(p.x,p.y);c.rotate(-yaw*.18);c.fillStyle=`rgb(${mix(rgb[0],fc[0],fog)},${mix(rgb[1],fc[1],fog)},${mix(rgb[2],fc[2],fog)})`;c.globalAlpha=clamp(1-fog*.75+.08*emissive,.15,1);c.fillRect(-w/2,-h/2,w,h);c.fillStyle=`rgba(255,255,255,${.05+.08*emissive})`;c.beginPath();c.moveTo(-w/2,-h/2);c.lineTo(-w/2+d,-h/2-d);c.lineTo(w/2+d,-h/2-d);c.lineTo(w/2,-h/2);c.closePath();c.fill();c.restore();this.calls++;return}const g=this.gl,c=hex(color);model(this.M,x,y,z,sx*.5,sy*.5,sz*.5,yaw,pitch,roll);g.uniform1i(this._loc.uInstanced,0);g.uniformMatrix4fv(this._loc.uM,false,this.M);g.uniform3f(this._loc.uColor,c[0],c[1],c[2]);g.uniform1f(this._loc.uEmissive,emissive);g.uniform1f(this._loc.uRough,.7);g.drawArrays(g.TRIANGLES,0,36);this.calls++}
 // Opt-in faceted 3D solids. Legacy Canvas2D callers retain the original cube fallback.
 solid(kind,x,y,z,sx,sy,sz,color='#fff',yaw=0,emissive=0,pitch=0,roll=0){
   if(!this.gl)return this.cube(x,y,z,sx,sy,sz,color,yaw,emissive,pitch,roll);
   const g=this.gl,meshes=this._solidMeshes||(this._solidMeshes=new Map());let entry=meshes.get(kind);
   if(!entry){const data=solidGeometry(kind),vao=g.createVertexArray(),buf=g.createBuffer();
     g.bindVertexArray(vao);g.bindBuffer(g.ARRAY_BUFFER,buf);g.bufferData(g.ARRAY_BUFFER,data,g.STATIC_DRAW);
     g.enableVertexAttribArray(0);g.vertexAttribPointer(0,3,g.FLOAT,false,24,0);
     g.enableVertexAttribArray(1);g.vertexAttribPointer(1,3,g.FLOAT,false,24,12);
     entry={vao,buf,count:data.length/6};meshes.set(kind,entry);
   }
   const c=hex(color);model(this.M,x,y,z,sx*.5,sy*.5,sz*.5,yaw,pitch,roll);
   g.bindVertexArray(entry.vao);g.uniform1i(this._loc.uInstanced,0);
   g.uniformMatrix4fv(this._loc.uM,false,this.M);g.uniform3f(this._loc.uColor,c[0],c[1],c[2]);
   g.uniform1f(this._loc.uEmissive,emissive);g.uniform1f(this._loc.uRough,.7);
   g.drawArrays(g.TRIANGLES,0,entry.count);g.bindVertexArray(this.vao);this.calls++;
 }
 // Parent-local offsets for articulated vehicle and character parts. Rotations
 // are visual only; no game-state, collision or simulation clock is altered.
 solidPart(kind,pose,offset,size,color,emissive=0,localRotation=[0,0,0]){
   const [x,y,z,yaw=0,pitch=0,roll=0]=pose,[a,b,c]=offset;
   const m=this._solidPartMatrix||(this._solidPartMatrix=mat4());
   model(m,x,y,z,1,1,1,yaw,pitch,roll);
   this.solid(kind,m[0]*a+m[4]*b+m[8]*c+x,m[1]*a+m[5]*b+m[9]*c+y,m[2]*a+m[6]*b+m[10]*c+z,
     ...size,color,yaw+localRotation[0],emissive,pitch+localRotation[1],roll+localRotation[2]);
 }
 // Designed for scenery with the same original cube material and lighting;
 // Canvas2D keeps the individually projected draw path and its full fallback.
 cubeBatch(cubes){if(!cubes.length)return;
   if(!this.gl||!this.batchEnabled){for(const c of cubes)this.cube(c.x,c.y,c.z,c.sx,c.sy,c.sz,c.color,c.yaw,c.em);return}
   const g=this.gl,n=cubes.length;
   if(n>this.instanceCapacity){this.instanceCapacity=Math.pow(2,Math.ceil(Math.log2(n)));this.instanceData=new Float32Array(this.instanceCapacity*20);
     g.bindBuffer(g.ARRAY_BUFFER,this.instanceBuffer);g.bufferData(g.ARRAY_BUFFER,this.instanceData.byteLength,g.DYNAMIC_DRAW)}
   const data=this.instanceData;
   for(let i=0;i<n;i++){const c=cubes[i],idx=i*20;
     model(this.M,c.x,c.y,c.z,c.sx*.5,c.sy*.5,c.sz*.5,c.yaw||0);
     data.set(this.M,idx);const rgb=c._gpuColor||(c._gpuColor=hex(c.color));
     data[idx+16]=rgb[0];data[idx+17]=rgb[1];data[idx+18]=rgb[2];data[idx+19]=c.em||0;
   }
   g.bindBuffer(g.ARRAY_BUFFER,this.instanceBuffer);
   g.bufferSubData(g.ARRAY_BUFFER,0,data.subarray(0,n*20));
   const started=performance.now();
   g.uniform1i(this._loc.uInstanced,1);g.drawArraysInstanced(g.TRIANGLES,0,36,n);
   g.uniform1i(this._loc.uInstanced,0);this.calls++;this.batchCalls++;this.instancesRendered+=n;
   // Guard against real-world drivers with pathological instanced draw overhead.
   // Switching occurs NEXT frame, never halfway through a submitted scene.
   this.batchSlowFrames=performance.now()-started>18?this.batchSlowFrames+1:0;
   if(this.batchSlowFrames>=3){this.batchEnabled=false;this.batchFallbackReason='slow-batch-driver'}
 }
 shadow(x,y,z,sx,sz,yaw=0){this.cube(x,y,z,sx,.025,sz,'#020307',yaw,0)}
 dispose(){if(!this.gl)return;const g=this.gl;for(const entry of this._solidMeshes?.values()||[]){g.deleteBuffer(entry.buf);g.deleteVertexArray(entry.vao)}this._solidMeshes?.clear();g.deleteBuffer(this.buf);g.deleteBuffer(this.instanceBuffer);g.deleteVertexArray(this.vao);g.deleteProgram(this.program)}
}
function nearestOnSegment(px,pz,ax,az,bx,bz){const dx=bx-ax,dz=bz-az,l=dx*dx+dz*dz||1,t=clamp(((px-ax)*dx+(pz-az)*dz)/l,0,1),x=ax+dx*t,z=az+dz*t;return{x,z,t,d:Math.hypot(px-x,pz-z)}}
function synth(){let ctx=null,master=null;const prefs=()=>{try{return Object.assign({muted:false,volume:.7},JSON.parse(localStorage.getItem('wwg:prefs')||'{}'))}catch{return{muted:false,volume:.7}}};return{tone(f=220,d=.07,v=.04,type='sawtooth',slide=0){try{const p=prefs();if(p.muted)return;ctx=ctx||new(window.AudioContext||window.webkitAudioContext)();master=master||ctx.createGain();master.gain.value=clamp(Number(p.volume)||.7,0,1);master.connect(ctx.destination);const o=ctx.createOscillator(),g=ctx.createGain();o.type=type;o.frequency.setValueAtTime(f,ctx.currentTime);if(slide)o.frequency.exponentialRampToValueAtTime(Math.max(30,f+slide),ctx.currentTime+d);g.gain.setValueAtTime(v,ctx.currentTime);g.gain.exponentialRampToValueAtTime(.0001,ctx.currentTime+d);o.connect(g);g.connect(master);o.start();o.stop(ctx.currentTime+d)}catch{}}}}
window.WWG3D={Engine,rng,clamp,v3,norm3,nearestOnSegment,synth,TAU,solidGeometry};
})();
