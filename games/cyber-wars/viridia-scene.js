/* Cyber Wars: the remastered Viridia renderer (Three.js r187).
 * Presentation only. It reads a per-frame snapshot of the running game and never
 * writes game, save, input, network or collision state. When it is unavailable
 * (software GPU, failed download, lost context, very low frame rate or the
 * player's Classic setting) index.html keeps drawing with the classic renderer. */
import * as THREE from 'three';
import {GLTFLoader} from '../../assets/vendor/three-r187/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from '../../assets/vendor/three-r187/examples/jsm/libs/meshopt_decoder.module.js';
import {clone as cloneRig} from '../../assets/vendor/three-r187/examples/jsm/utils/SkeletonUtils.js';
import {shared,extend,createSky,Pipeline} from './viridia-shading.js';

const BASE=new URL('./stream/viridia/',import.meta.url).href,PREF='wwg:cyber-wars:graphics',HUMAN=1.08;
const TIERS=[
 {name:'low',dpr:.8,samples:0,shadow:1024,every:3,ao:false,rays:false,bloom:4,grass:.35,fade:17,lights:1,plants:.55},
 {name:'medium',dpr:1,samples:2,shadow:2048,every:2,ao:true,rays:true,bloom:5,grass:.65,fade:25,lights:3,plants:.8},
 {name:'high',dpr:1.5,samples:4,shadow:4096,every:1,ao:true,rays:true,bloom:5,grass:1,fade:34,lights:3,plants:1}];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t,smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t);};
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};
const hash=s=>{let h=2166136261;for(const c of String(s)){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;};
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),M4=new THREE.Matrix4(),Q=new THREE.Quaternion(),UP=V(0,1,0),T1=V(),T2=V(),C1=new THREE.Color();
const HIDE=new THREE.Matrix4().makeScale(0,0,0);
function h2(x,z){let n=Math.sin(x*127.1+z*311.7)*43758.5453;return n-Math.floor(n);}
function noise(x,z){const i=Math.floor(x),j=Math.floor(z);let f=x-i,g=z-j;f=f*f*(3-2*f);g=g*g*(3-2*g);return lerp(lerp(h2(i,j),h2(i+1,j),f),lerp(h2(i,j+1),h2(i+1,j+1),f),g);}
/** Terrain is flat where people walk; it only dips into the river and rises beyond the boundary. */
export function groundHeight(x,z){
 const e=(noise(x*.35,3)-.5)*1.1+(noise(x*1.1,7)-.5)*.4,e2=(noise(x*.35,13)-.5)*1.1+(noise(x*1.1,17)-.5)*.4,river=Math.min(smooth(3.4+e,5.9+e,z),smooth(14.6+e2,12.1+e2,z)),valley=1-.94*smooth(46,8,Math.abs(z-9)),out=Math.max(Math.abs(x),Math.abs(z)),hill=smooth(64,150,out);
 const swell=noise(x*.021+9,z*.021)*26+noise(x*.06,z*.06+4)*7;
 return -1.05*river*(.85+.3*noise(x*.5,z*.5))+(noise(x*.9,z*.9)-.5)*.05*(1-river)+hill*swell*valley;
}

/* ------------------------------------------------------------- materials */
function createMaterials(load){
 const tex=(n,srgb,rep)=>{const t=load(n);const c=t.clone();c.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;c.wrapS=c.wrapT=THREE.RepeatWrapping;c.repeat.set(rep,rep);c.anisotropy=8;return c;};
 const surf=(n,m,o={},x={})=>extend(new THREE.MeshStandardMaterial({map:tex(n+'_c',true,1/m),normalMap:tex(n+'_n',false,1/m),vertexColors:true,...o}),{packed:true,...x});
 const glow=(c,i)=>{const m=new THREE.MeshStandardMaterial({color:0x111111,emissive:c,emissiveIntensity:i,roughness:.35});m.userData.glow=i;return m;};
 const mats={
  Stone:surf('stone',1.9,{},{moss:.17}),Carved:surf('carved',2.1,{},{moss:.10}),
  Bronze:surf('metal',.9,{color:0xa9743a,metalness:.92,roughness:.55}),Verdigris:surf('metal',.8,{color:0x3f8f78,metalness:.45,roughness:.85}),
  Wood:surf('bark2',1.1,{color:0xd9c3a4}),Planks:surf('planks',1.2,{color:0xa9a487}),Thatch:surf('thatch',1.7,{side:THREE.DoubleSide},{moss:.05}),
  Bark:surf('bark',2.6,{},{moss:.20}),Cloth:surf('linen',.55,{color:0xb59560,side:THREE.DoubleSide}),Red:surf('linen',.55,{color:0xa5502c,side:THREE.DoubleSide}),
  Leather:surf('leather',.5),Leaf:surf('linen',.5,{color:0x3f6a3e}),Paper:new THREE.MeshStandardMaterial({color:0xd9cba4,roughness:.9,vertexColors:true}),
  Stem:new THREE.MeshStandardMaterial({color:0xb8ab90,roughness:.8,vertexColors:true}),
  GlowSun:glow(0xffb35a,3.2),GlowTeal:glow(0x49e6c0,2.4),GlowShroom:glow(0x3fae92,.10)};
 mats.GlowShroom.color.set(0xa98f72);
 // the world tree needs broader plates than a sapling
 mats.Giant=surf('bark',5.2,{},{moss:.24});
 const leaf=load('leaves');leaf.colorSpace=THREE.SRGBColorSpace;leaf.anisotropy=4;
 const cards={map:leaf,alphaTest:.42,side:THREE.DoubleSide,vertexColors:true,roughness:.85,envMapIntensity:.45,color:new THREE.Color(1.45,1.62,1.05)};
 mats.LeafCard=extend(new THREE.MeshStandardMaterial({...cards,alphaToCoverage:true}),{wind:.010,trans:1,wet:.5});
 mats.VineStem=surf('bark2',.8,{color:0x8d8f62});
 mats.VineLeaf=extend(new THREE.MeshStandardMaterial({...cards}),{trans:1});
 mats.Grass=extend(new THREE.MeshStandardMaterial({color:0xffffff,vertexColors:true,side:THREE.DoubleSide,roughness:.72,envMapIntensity:.5}),{wind:.16,trans:.9,fade:true,color:'diffuseColor.rgb*=vec3(.235,.345,.085);'});
 mats.Broad=extend(new THREE.MeshStandardMaterial({color:0xffffff,vertexColors:true,side:THREE.DoubleSide,roughness:.42,envMapIntensity:.7,defines:{USE_UV:''}}),{wind:.035,trans:1,
  color:'{float mid=smoothstep(.055,.0,abs(vUv.x-.5)),v=smoothstep(.55,1.,sin((vUv.y*24.-abs(vUv.x-.5)*9.)*3.14159)*.5+.5);diffuseColor.rgb*=mix(vec3(.075,.17,.038),vec3(.12,.235,.055),v*.6);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.28,.34,.13)*vColor.r,mid*.8);}'});
 for(const [k,n] of [['PH_fern_02','fern'],['PH_anthurium_botany_01','anthurium'],['PH_calathea_orbifolia_01','calathea']])mats[k]=surf(n,1,{side:THREE.DoubleSide,roughness:.9,envMapIntensity:.6},{trans:.8,wind:.05});
 mats.PH_rock_moss_set_01=surf('rock',1,{},{moss:.02});
 return {mats,tex,surf};
}

/* ---------------------------------------------------------------- terrain */
function paintMask(world){
 const N=1024,c=document.createElement('canvas');c.width=c.height=N;const g=c.getContext('2d',{willReadFrequently:true}),px=v=>(v+66)/132*N,s=N/132;
 g.fillStyle='#000';g.fillRect(0,0,N,N);g.globalCompositeOperation='lighter';
 const R=rng(77);
 const blob=(x,z,r,ch,a)=>{const q=g.createRadialGradient(px(x),px(z),0,px(x),px(z),r*s);const col=ch==='r'?'255,0,0':ch==='g'?'0,255,0':'0,0,255';q.addColorStop(0,`rgba(${col},${a})`);q.addColorStop(.55,`rgba(${col},${a*.8})`);q.addColorStop(1,`rgba(${col},0)`);g.fillStyle=q;g.fillRect(px(x-r),px(z-r),r*2*s,r*2*s);};
 const trail=(pts,w,ch,a)=>{for(let i=1;i<pts.length;i++){const [ax,az]=pts[i-1],[bx,bz]=pts[i],d=Math.hypot(bx-ax,bz-az);for(let t=0;t<d;t+=.7){const k=t/d;blob(lerp(ax,bx,k)+(R()-.5)*.7,lerp(az,bz,k)+(R()-.5)*.7,w*(.85+R()*.4),ch,a);}}};
 const stone=[[[0,-30],[0,4]],[[0,14],[0,27],[0,44]],[[-34,-7.4],[-20,-6.6],[0,-6.4],[18,-6.6],[33,-6.9]]];
 const dirt=[[[0,-48],[0,-28]],[[0,42],[0,56]],[[22,-7],[24,-13],[27,-17]],[[33,-6],[33,-2],[34,2]],[[-3,18],[-14,21],[-23,20.5]],[[3,18],[14,21],[23,22.5]],[[33,-6],[41,-7]],[[6,15],[20,3.4],[23,2.5]],[[0,2],[12,3],[23,2.4]],[[0,2],[-12,2.4]],[[0,-6],[10,-26],[28,-6]]];
 for(const t of stone)trail(t,2.5,'r',.5);for(const t of dirt)trail(t,2.1,'g',.34);
 for(const o of world.solids)if(o.kind==='jungle-trunk')blob(o.x,o.z,2.2,'g',.25);
 blob(0,-39,15,'g',.6);blob(0,-39,11.5,'r',.5);blob(27,-24,9.5,'g',.5);for(const o of world.landmark.obelisks)blob(o.x,o.z,4.6,'r',.8);
 for(let x=-66;x<66;x+=1.2)for(const z of [3.6,14.4])blob(x+(R()-.5),z+(R()-.5)*.8,2.1+R(),'g',.42);
 for(let i=0;i<900;i++){const x=R()*132-66,z=R()*132-66,n=noise(x*.06+3,z*.06);if(n>.42)blob(x,z,2+R()*3.4,'b',.22*(n-.3)*2.4);}
 const data=g.getImageData(0,0,N,N).data,t=new THREE.CanvasTexture(c);t.flipY=false;t.anisotropy=4;
 const at=(x,z)=>{const i=(clamp(px(z)|0,0,N-1)*N+clamp(px(x)|0,0,N-1))*4;return [data[i]/255,data[i+1]/255,data[i+2]/255];};
 return {texture:t,at};
}
function createGround(tex,mask){
 const ax=[];for(let v=-330;v<-70;v+=v<-170?32:10)ax.push(v);for(let v=-70;v<=70;v+=1)ax.push(v);for(let v=80;v<=330;v+=v<170?10:32)ax.push(v);
 const az=[...new Set([...ax,3.5,4.5,5.5,12.5,13.5,14.5])].sort((a,b)=>a-b),n=ax.length,m=az.length,P=new Float32Array(n*m*3),I=[];
 for(let j=0;j<m;j++)for(let i=0;i<n;i++){const k=(j*n+i)*3;P[k]=ax[i];P[k+1]=groundHeight(ax[i],az[j]);P[k+2]=az[j];if(i<n-1&&j<m-1){const a=j*n+i;I.push(a,a+n,a+1,a+1,a+n,a+n+1);}}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(P,3));g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(n*m*2),2));g.setIndex(I);g.computeVertexNormals();
 const t=(k,s)=>({value:tex(k,s,1)}),U={uMask:{value:mask},gL:t('litter_c',true),gLn:t('litter_n'),gG:t('grass_c',true),gM:t('mud_c',true),gMn:t('mud_n'),gP:t('path_c',true),gPn:t('path_n'),gB:t('pebble_c',true),gBn:t('pebble_n')};
 const mat=new THREE.MeshStandardMaterial({roughness:1,metalness:0,envMapIntensity:.6});
 extend(mat,{pars:`uniform sampler2D uMask,gL,gLn,gG,gM,gMn,gP,gPn,gB,gBn;vec3 cwG;
   vec3 two(sampler2D t,vec2 u,float k){return mix(texture2D(t,u).rgb,texture2D(t,u*.37+.31).rgb,k);}`,
  color:`vec2 gu=vWP.xz;float n1=vnoise(gu*.23),n2=vnoise(gu*1.3+7.);vec3 mk=texture2D(uMask,(gu+66.)/132.+(vec2(n2,vnoise(gu*1.1+30.))-.5)*.006).rgb;
   float inb=step(max(abs(gu.x),abs(gu.y)),66.);mk*=inb;mk.b=mix(.45+.5*n1,mk.b,inb);
   vec3 L=two(gL,gu*.42,.45),G=two(gG,gu*.33,.4),Mu=two(gM,gu*.36,.35),Pa=two(gP,gu*.30,.0),Pb=two(gB,gu*.42,.3);
   vec4 nl=texture2D(gLn,gu*.42),nm=texture2D(gMn,gu*.36),np=texture2D(gPn,gu*.30),nb=texture2D(gBn,gu*.42);
   if(inb<.5)G*=vec3(.62,.86,.50);float lum=dot(Pa,vec3(.333)),kg=smoothstep(.30,.62,mk.b+(n2-.5)*.5),km=smoothstep(.25,.6,mk.g+(n2-.5)*.35),kp=smoothstep(.34,.52,mk.r+(lum-.35)*.9+(n2-.5)*.25),kb=smoothstep(-.10,-.45,vWP.y+(n2-.5)*.2);
   vec3 col=mix(L,G,kg);col=mix(col,Mu,km*.85);col=mix(col,Pa,kp);col=mix(col,Pb*.55,kb);
   col*=.72+.5*n1;col*=mix(1.,.55,smoothstep(.12,-.15,vWP.y)*inb);
   cwG=mix(mix(mix(nl.rgb,nm.rgb,max(km,kg)*.85),np.rgb,kp),nb.rgb,kb);
   cwMoss=(1.-kp)*.0;float pud=uWet*smoothstep(.55,.75,vnoise(gu*.35+50.))*(1.-kg)*(1.-kb);col*=1.-.35*pud;cwG=mix(cwG,vec3(.5,.5,.03),pud);
   diffuseColor.rgb=col;`,wetK:1,
  normal:`{vec2 q=(cwG.xy*2.-1.)*.9;vec3 wn=normalize(vWN);wn=normalize(wn+vec3(q.x,0.,-q.y));normal=normalize((viewMatrix*vec4(wn,0.)).xyz);}`});
 const base=mat.onBeforeCompile;mat.onBeforeCompile=s=>{base(s);Object.assign(s.uniforms,U);s.fragmentShader=s.fragmentShader.replace('#include <roughnessmap_fragment>','float roughnessFactor=clamp(cwG.b*1.05,.04,1.);');};
 const key=mat.customProgramCacheKey;mat.customProgramCacheKey=()=>'ground'+key();
 const mesh=new THREE.Mesh(g,mat);mesh.receiveShadow=true;return mesh;
}
function createWater(){
 const g=new THREE.PlaneGeometry(660,13.4,1,1).rotateX(-Math.PI/2);g.translate(0,0,9);
 const mat=new THREE.MeshStandardMaterial({color:0x141c12,roughness:.07,metalness:0,transparent:true,envMapIntensity:1.15});
 const U={uRain:{value:0},uSkyK:{value:1}};
 extend(mat,{wet:0,pars:`uniform float uRain,uSkyK;vec3 cwW;float chh(vec2 p){return fract(sin(p.x*127.1+p.y*311.7)*43758.5453);}float cwn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(chh(i),chh(i+vec2(1,0)),f.x),mix(chh(i+vec2(0,1)),chh(i+vec2(1,1)),f.x),f.y);}float wh(vec2 p){return fbm(p*vec2(.55,1.1)+vec2(-uTime*.42,uTime*.05))*.62+vnoise(p*vec2(1.9,3.1)+vec2(-uTime*1.1,uTime*.21))*.26+vnoise(p*6.3+vec2(-uTime*1.7,-uTime*.4))*.07;}`,
  color:`{vec2 p=vWP.xz;float e=.06,h=wh(p),hx=wh(p+vec2(e,0.)),hz=wh(p+vec2(0.,e));vec2 gr=vec2(h-hx,h-hz)/e*.16;
    if(uRain>.05){vec2 c=floor(p*2.6),f=fract(p*2.6)-.5;float r=h21(c),t=fract(uTime*1.4+r*7.),d=length(f+(vec2(r,h21(c+9.))-.5)*.5);gr+=normalize(f+1e-4)*sin((d-t*.5)*48.)*smoothstep(.09,0.,abs(d-t*.5))*(1.-t)*.35*uRain;}
    cwW=normalize(vec3(gr.x,1.,gr.y));float e1=(cwn(vec2(p.x*.35,3.))-.5)*1.1+(cwn(vec2(p.x*1.1,7.))-.5)*.4,e2=(cwn(vec2(p.x*.35,13.))-.5)*1.1+(cwn(vec2(p.x*1.1,17.))-.5)*.4;
    float bank=min(vWP.z-4.1-e1,13.9+e2-vWP.z),dep=smoothstep(0.,2.0,bank+(h-.5)*.5);
    float foam=smoothstep(.60,.78,h+.30*(1.-smoothstep(0.,.7,bank)))*(1.-dep)*.22;
    diffuseColor.rgb=mix(vec3(.060,.062,.034),vec3(.010,.024,.016),dep);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.5,.56,.5),foam);diffuseColor.a=smoothstep(-.35,.1,bank)*mix(.30,.90,dep)+foam*.4;}`,
  normal:`normal=normalize((viewMatrix*vec4(cwW,0.)).xyz);`});
 const base=mat.onBeforeCompile;mat.onBeforeCompile=s=>{base(s);Object.assign(s.uniforms,U);s.fragmentShader=s.fragmentShader.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
   {vec3 vd=normalize(uEye-vWP),rd=reflect(-vd,normalize(cwW*vec3(1.,2.2,1.)));float open=smoothstep(.20,.62,rd.y+(vnoise(vWP.xz*.5+rd.xz*9.)-.5)*.35);
    reflectedLight.indirectSpecular*=mix(vec3(.10,.17,.07),vec3(1.),open);}`);};
 const key=mat.customProgramCacheKey;mat.customProgramCacheKey=()=>'water'+key();
 const m=new THREE.Mesh(g,mat);m.position.y=-.20;m.receiveShadow=true;m.renderOrder=2;return {mesh:m,U};
}

/* ------------------------------------------------------------------- kits */
function library(gltf,mats,override={}){
 const lib={};gltf.scene.updateMatrixWorld(true);
 gltf.scene.traverse(o=>{if(!o.isMesh)return;let p=o;while(p.parent&&p.parent!==gltf.scene)p=p.parent;
  const src=o.geometry,g=new THREE.BufferGeometry();
  for(const k of Object.keys(src.attributes)){const a=src.attributes[k],b=new Float32Array(a.count*a.itemSize);for(let i=0;i<a.count;i++)for(let c=0;c<a.itemSize;c++)b[i*a.itemSize+c]=a.getComponent(i,c);
   g.setAttribute(k,k==='color'?new THREE.BufferAttribute(new Uint8Array(b.map(v=>v*255)),a.itemSize,true):new THREE.BufferAttribute(b,a.itemSize));}
  g.setIndex(src.index.clone());g.applyMatrix4(o.matrixWorld);
  const mn=o.material.name,mat=mats[override[p.name]?.[mn]||mn]||mats.Stone;(lib[p.name]||=[]).push({g,mat,mn});});
 return lib;
}
function build(lib,name,{cast=true,receive=true,glow=null}={}){
 const o=new THREE.Group();o.name=name;for(const p of lib[name]||[]){const own=glow&&p.mn.startsWith('Glow');const m=new THREE.Mesh(p.g,own?p.mat.clone():p.mat);if(own)(o.userData.glow||=[]).push(m.material);m.castShadow=cast&&!p.mn.startsWith('Glow');m.receiveShadow=receive;o.add(m);}
 return o;
}
function instances(lib,name,list,{cast=true,receive=true,color=false,sphere=null}={}){
 const o=new THREE.Group();if(!list.length)return o;
 for(const p of lib[name]||[]){const m=new THREE.InstancedMesh(p.g,p.mat,list.length);list.forEach((q,i)=>{m.setMatrixAt(i,M4.compose(T1.set(q.x,q.y||0,q.z),Q.setFromEuler(new THREE.Euler(q.rx||0,q.ry||0,q.rz||0,'YXZ')),T2.set(q.s||1,q.sy||q.s||1,q.s||1)));if(color)m.setColorAt(i,q.c);});
  m.castShadow=cast&&!p.mn.startsWith('Glow');m.receiveShadow=receive;m.computeBoundingSphere();o.add(m);}
 return o;
}
class Pool{ // instanced markers, projectiles and sparks that change every frame
 constructor(geo,mat,n,scene){this.m=new THREE.InstancedMesh(geo,mat,n);this.m.frustumCulled=false;this.m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);this.n=n;this.m.setColorAt(0,C1);scene.add(this.m);this.i=0;}
 begin(){this.i=0;}
 put(x,y,z,sx,sy,sz,color,yaw=0,k=1){if(this.i>=this.n)return;this.m.setMatrixAt(this.i,M4.compose(T1.set(x,y,z),Q.setFromAxisAngle(UP,yaw),T2.set(sx,sy,sz)));this.m.setColorAt(this.i++,C1.set(color).multiplyScalar(k));}
 end(){this.m.count=this.i;this.m.visible=this.i>0;if(this.i){this.m.instanceMatrix.needsUpdate=true;this.m.instanceColor.needsUpdate=true;}}
}

/* ------------------------------------------------------------- characters */
class Actor{
 constructor(gltf,scene,{scale=1,shade=null,start='Idle'}={}){
  this.root=cloneRig(gltf.scene);this.root.scale.setScalar(scale);this.glow={};
  this.root.traverse(o=>{if(!o.isMesh)return;o.frustumCulled=false;o.castShadow=!/glow/i.test(o.material.name);o.receiveShadow=true;
   o.material=o.material.clone();if(/glow/i.test(o.material.name)){this.glow[/jam/i.test(o.material.name)?'jam':'core']=o.material;}else{o.material.envMapIntensity=1;o.material.side=THREE.DoubleSide;shade?.(o.material);}});
  this.mix=new THREE.AnimationMixer(this.root);this.a={};for(const c of gltf.animations)this.a[c.name]=this.mix.clipAction(c);
  this.cur=null;this.play(start,0);scene.add(this.root);this.px=null;this.v=0;this.yaw=null;
 }
 play(n,f=.25,speed=1){const a=this.a[n];if(!a)return;a.timeScale=speed;if(a===this.cur)return;a.reset().play();if(this.cur&&f){a.crossFadeFrom(this.cur,f,false);}else this.cur?.stop();this.cur=a;}
 once(n){const a=this.a[n];if(!a)return;a.reset();a.setLoop(THREE.LoopOnce,1);a.clampWhenFinished=false;a.fadeIn(.05).play();this.cur?.fadeOut(.05);this.cur=a;}
 at(x,y,z,yaw,dt){
  if(this.px!==null&&dt>0){const d=Math.hypot(x-this.px,z-this.pz);this.v=lerp(this.v,d>3?0:d/dt,1-Math.exp(-dt*12));}
  this.px=x;this.pz=z;if(this.yaw===null)this.yaw=yaw;let d=(yaw-this.yaw+Math.PI)%(Math.PI*2);if(d<0)d+=Math.PI*2;this.yaw+=(d-Math.PI)*(1-Math.exp(-dt*14));
  this.root.position.set(x,y,z);this.root.rotation.y=this.yaw;
 }
 dispose(){this.root.removeFromParent();this.mix.stopAllAction();}
}
const AX=V(1,0,0);
/** First-person arms: the forearm, hand and gauntlet triangles of the player model. */
function viewArm(gltf,side,CURL){
 const g=new THREE.Group();let bone=null;
 gltf.scene.traverse(o=>{if(!o.isSkinnedMesh)return;const B=o.skeleton.bones,ix=n=>B.findIndex(b=>b.name.replace(/[._]/g,'')===n+side),fore=ix('fore'),hand=ix('hand'),fing=ix('fing'),upper=ix('arm');if(fore<0)return;
  const inv=o.skeleton.boneInverses[fore].clone().multiply(o.bindMatrix),src=o.geometry,si=src.attributes.skinIndex,sw=src.attributes.skinWeight,idx=src.index,keep=[],map=new Map(),ok=i=>{let w=0;for(let k=0;k<4;k++){const b=si.getComponent(i,k);if(b===fore||b===hand||b===fing||b===upper)w+=sw.getComponent(i,k);}return w>.5;};
  const fm=inv.clone().multiply(o.bindMatrixInverse).multiply(o.skeleton.boneInverses[fing].clone().invert()),fi=fm.clone().invert(),curl=i=>{let w=0;for(let k=0;k<4;k++)if(si.getComponent(i,k)===fing)w+=sw.getComponent(i,k);return w;};
  const P=[],N=[],U=[],nm=new THREE.Matrix3().getNormalMatrix(inv),v=V(),add=i=>{if(!map.has(i)){map.set(i,P.length/3);v.fromBufferAttribute(src.attributes.position,i).applyMatrix4(inv);const w=curl(i);if(w>0){v.applyMatrix4(fi);v.applyAxisAngle(AX,CURL*w*(.55+Math.min(1,Math.max(0,v.y*9))));v.applyMatrix4(fm);}P.push(v.x,v.y,v.z);v.fromBufferAttribute(src.attributes.normal,i).applyMatrix3(nm).normalize();N.push(v.x,v.y,v.z);U.push(src.attributes.uv?src.attributes.uv.getX(i):0,src.attributes.uv?src.attributes.uv.getY(i):0);}keep.push(map.get(i));};
  for(let i=0;i<idx.count;i+=3){const a=idx.getX(i),b=idx.getX(i+1),c=idx.getX(i+2);if(ok(a)&&ok(b)&&ok(c)){add(a);add(b);add(c);}}
  if(!keep.length)return;const q=new THREE.BufferGeometry();q.setAttribute('position',new THREE.Float32BufferAttribute(P,3));q.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));q.setAttribute('uv',new THREE.Float32BufferAttribute(U,2));q.setIndex(keep);
  const m=new THREE.Mesh(q,o.material.clone());m.frustumCulled=false;m.receiveShadow=true;if(/glow/i.test(o.material.name))g.userData.glow=m.material;g.add(m);});
 return g;
}

/* ------------------------------------------------------------------ world */
class World{
 constructor(R,w){
  const {lib,plants,mats,tex}=R,scene=this.scene=new THREE.Scene(),r=rng(hash(w.seed+':viridia-067'));this.R=R;this.w=w;this.dyn={};this.sectors=[];this.lamps=[];
  const mask=this.mask=paintMask(w);this.ground=createGround(tex,mask.texture);scene.add(this.ground);this.water=createWater();scene.add(this.water.mesh);
  this.sky=createSky();this.sky.mesh.scale.setScalar(900);scene.add(this.sky.mesh);
  const add=(n,x=0,y=0,z=0,ry=0,s=1,o={})=>{const g=build(lib,n,o);g.position.set(x,y,z);g.rotation.y=ry;g.scale.setScalar(s);scene.add(g);return g;};
  const S=k=>w.solids.filter(s=>s.kind===k),I=k=>w.interactables.filter(o=>o.kind===k);
  add('RootVault');add('Gateway',0,0,16);add('Causeway',0,0,9);add('Pavilion',0,0,8);add('Archive',-34,0,-11);add('Arena',0,0,-39);
  this.cores=[0,1,2].map(i=>add('CoreMemory',-1.7+i*1.7,3.15,8,0,1,{glow:true}));
  for(const o of I('archive-book'))add('Lectern',o.x,0,o.z,0,1);
  this.manual=add('ManualStand',-29,0,-9,0,1,{glow:true});
  scene.add(instances(lib,'RuinA',[{x:-12,z:-45},{x:12,z:-34,ry:1.57}]),instances(lib,'RuinB',[{x:12,z:-45,ry:.4},{x:-12,z:-34,ry:2}]));
  scene.add(instances(lib,'Obelisk',w.landmark.obelisks.map(o=>({x:o.x,z:o.z}))));
  this.obelisks=w.landmark.obelisks.map(o=>({g:add('ObeliskGlyphs',o.x,0,o.z,0,1,{glow:true}),c:add('ObeliskCrown',o.x,8.9,o.z,0,1,{glow:true})}));
  const kinds={stabilizer:'TrainerGyro',hover:'TrainerWheel',hazard:'TrainerMast',dock:'TrainerWheel',air:'TrainerSphere',nav:'TrainerSphere',recovery:'TrainerGyro',traffic:'TrainerMast',cert:'TrainerSphere'};
  for(const [k,n] of Object.entries(kinds))for(const o of I(k))add(n,o.x,0,o.z,0,k==='cert'?1.12:1);
  this.signals=I('signal').map(o=>{add('SignalNode',o.x,0,o.z);return {o,c:add('SignalCore',o.x,3.3,o.z,0,1,{glow:true})};});
  this.relays=I('field-relay').map(o=>{const a=Math.atan2(-o.x,-o.z);return {o,g:add('Relay',o.x,0,o.z,a,1,{glow:true}),c:add('RelayCap',o.x,2.78,o.z,0,1,{glow:true})};});
  this.caches=I('cache').map(o=>{add('CacheBase',o.x,0,o.z);return {o,lid:add('CacheLid',o.x,.80,o.z),core:add('RelicCore',o.x,1.42,o.z,0,1,{glow:true})};});
  add('Plot',27,0,-24);add('HomePlatform',27,.02,-24);this.home=add('Home',27,.04,-24,0);
  const dock=I('raft-dock')[0];if(dock)add('Dock',dock.x,0,dock.z+1.4);
  this.raft=add('Raft');this.ghost=build(lib,'Raft',{cast:false});const gm=new THREE.MeshBasicMaterial({color:0x6fe9ff,transparent:true,opacity:.22,depthWrite:false});this.ghost.traverse(m=>{if(m.isMesh)m.material=gm;});scene.add(this.ghost);
  this.skiff=add('Skiff');this.cover=add('CoverFrame');
  this.coverField=new THREE.Mesh(new THREE.PlaneGeometry(2.3,2.8,1,1),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,uniforms:{uT:shared.uTime},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`varying vec2 v;uniform float uT;void main(){vec2 p=v*vec2(7.,8.);p.x+=mod(floor(p.y),2.)*.5;vec2 f=abs(fract(p)-.5);float e=smoothstep(.40,.49,max(f.x,f.y)),b=smoothstep(.38,.5,max(abs(v.x-.5),abs(v.y-.5)));float s=.5+.5*sin(v.y*24.-uT*3.);gl_FragColor=vec4(vec3(.22,1.5,1.05)*(.35+e*1.3+b*1.6+s*.12),.16+e*.3+b*.5);}`}));scene.add(this.coverField);
  this.bait=add('EchoBait');this.survey=add('SignalCore',0,2.4,0,0,1.1,{glow:true});
  this.beam=new THREE.Mesh(new THREE.CylinderGeometry(.55,.75,9,24,1,true).translate(0,4.5,0),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{uT:shared.uTime},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 v;uniform float uT;void main(){float a=pow(1.-v.y,2.)*(.35+.25*sin(v.y*40.-uT*4.));gl_FragColor=vec4(vec3(.25,1.1,.8)*a,a);}'}));scene.add(this.beam);
  this.logs=w.debris.map(d=>add('Log',0,0,0,0,d.r*.95));
  this.gates=w.gates.map(o=>{add('RiverGate',o.x,-.15,o.z);return add('RiverGateLight',o.x,1.35,o.z,0,1,{glow:true});});
  this.pods=w.pods.map(()=>add('Cargo'));
  // warm lanterns mark the walked routes
  const lamps=[[-4.2,-4.3],[4.2,-9.5],[-4.4,-15],[4,-24],[-12.5,-4.2],[-20.5,-4.3],[9,-4.1],[22,-4.2],[-6.4,20.5],[6.4,24],[20.4,-16.6],[30,-.6],[-10.6,2.2],[16.5,2.4]].filter(([x,z])=>!w.solids.some(s=>Math.hypot(s.x-x,s.z-z)<s.r+.7));
  scene.add(instances(lib,'Lantern',lamps.map(([x,z])=>({x,z,ry:Math.atan2(-z*.2,-x)+Math.PI*(x<0?0:0)}))));
  for(const [x,z] of lamps)this.lamps.push(V(x,2.6,z));for(let i=0;i<6;i++)this.lamps.push(V(-34+i*2,3.5,-8.65));
  this.forest(r,plants);this.lights();this.fx();
 }
 forest(r,plants){
  const {scene,w}=this,{mats}=this.R,sets={TreeA:[],TreeB:[],TreeC:[]},kinds=['TreeA','TreeB','TreeC'];
  for(const s of w.solids)if(s.kind==='jungle-trunk'){const k=clamp(s.r/.47,.78,1.25);sets[kinds[r()*3|0]].push({x:s.x,z:s.z,ry:r()*6.28,s:k,sy:k*(.85+r()*.3)});}
  for(const k of kinds){scene.add(instances(plants,k+'Trunk',sets[k]),instances(plants,k+'Leaves',sets[k]));}
  // the surrounding jungle, beyond the playable boundary, in sectors so it can be culled
  const far={};let guard=0,count=0;
  while(count<460&&guard++<6000){const a=r()*6.2832,d=64+Math.pow(r(),1.3)*92,x=Math.cos(a)*d*1.08,z=Math.sin(a)*d*1.08;if(Math.max(Math.abs(x),Math.abs(z))<62.5||z>1&&z<17||Math.hypot(x,z-88)<27||Math.abs(x)<15&&z>55)continue;
   const key=(a/6.2832*10|0)+':'+kinds[r()*3|0],s=.95+r()*.75;(far[key]||=[]).push({x,y:groundHeight(x,z)-.3,z,ry:r()*6.28,s,sy:s*(.9+r()*.35)});count++;}
  for(const k in far){const n=k.split(':')[1];const g=new THREE.Group();g.add(instances(plants,n+'FarTrunk',far[k],{cast:false}),instances(plants,n+'FarLeaves',far[k],{cast:false}));scene.add(g);}
  const solids=w.solids,points=w.interactables,free=(x,z,pad)=>{if(Math.abs(x)>63||Math.abs(z)>63||z>2.6&&z<15.4)return false;if(Math.hypot(x,z+39)<10.5||Math.abs(x-27)<6.9&&Math.abs(z+24)<6.6||x>-36&&x<-22&&z>-13.5&&z<-5.5)return false;const m=this.mask.at(x,z);if(m[0]>.22||m[1]>.62)return false;return !points.some(p=>Math.hypot(p.x-x,p.z-z)<pad+1.3)&&!solids.some(s=>Math.hypot(s.x-x,s.z-z)<s.r+.12);};
  // leafy understory gathers at the feet of trees and along the margins
  const sec={},put=(n,q)=>{const k=`${Math.floor((q.x+66)/33)},${Math.floor((q.z+66)/33)}`;((sec[k]||={})[n]||=[]).push(q);};
  const trunks=solids.filter(s=>s.kind==='jungle-trunk'),small=['FernA','FernB','FernC','FernB','AnthuriumA','AnthuriumC','CalatheaA','CalatheaB'];
  for(let i=0;i<1500;i++){let x,z;if(i%3){const t=trunks[r()*trunks.length|0],a=r()*6.28,d=t.r+.5+r()*3;x=t.x+Math.cos(a)*d;z=t.z+Math.sin(a)*d;}else{x=r()*126-63;z=r()*126-63;}
   if(!free(x,z,1))continue;const n=small[r()*small.length|0],s=n.startsWith('Fern')?1.1+r()*1.1:1.0+r()*.8;put(n,{x,y:-.02,z,ry:r()*6.28,s,pick:r()});}
  for(let i=0;i<240;i++){const e=i%2,a=r()*6.28;let x,z;if(e){const t=trunks[r()*trunks.length|0];x=t.x+Math.cos(a)*(t.r+.5);z=t.z+Math.sin(a)*(t.r+.5);}else{const d=60+r()*12;x=clamp(Math.cos(a)*d*1.3,-d,d);z=clamp(Math.sin(a)*d*1.3,-d,d);if(Math.max(Math.abs(x),Math.abs(z))<59.5||z>2&&z<16||Math.abs(x)<14&&z>50)continue;}
   if(e&&!free(x,z,2.4))continue;put(r()<.5?'Broad0':'Broad1',{x,y:groundHeight(x,z)-.05,z,ry:r()*6.28,s:e?.72+r()*.35:1.1+r()*.9,pick:r()});}
  for(let i=0;i<150;i++){const side=i%2?2.9+r()*1.3:15.1-r()*1.3,x=r()*124-62;if(Math.abs(x)<10.6||Math.abs(x-23)<3)continue;put(['RockRock01','RockRock03','RockRock04'][r()*3|0],{x,y:-.30-r()*.12,z:side,ry:r()*6.28,s:.20+r()*.26,pick:0});}
  for(let i=0;i<70;i++){const a=r()*6.28,d=63+r()*30,x=clamp(Math.cos(a)*d*1.35,-d,d),z=clamp(Math.sin(a)*d*1.35,-d,d);if(z>2&&z<16||Math.abs(x)<14&&z>50)continue;put(['RockRock01','RockRock03','RockRock04'][r()*3|0],{x,y:groundHeight(x,z)-.5,z,ry:r()*6.28,s:1+r()*2.2,pick:0});}
  for(const k in sec){const g=new THREE.Group(),[i,j]=k.split(',').map(Number);g.userData.c=V(i*33-49.5,0,j*33-49.5);for(const n in sec[k]){const m=instances(plants,n,sec[k][n],{cast:n.startsWith('Broad')||n.startsWith('Rock')});m.children.forEach(q=>q.userData.full=q.count);g.add(m);}scene.add(g);this.sectors.push(g);}
  // lianas from the vault, gateway and large trees
  const v=[];for(let i=0;i<22;i++)v.push({x:(r()-.5)*25,y:11.5+r()*5,z:31+r()*26,ry:r()*6.28,s:.8+r()*.7});for(const x of [-6.5,-3.6,3.2,6.2])v.push({x,y:9.2+r()*1.5,z:16,ry:0,s:.6+r()*.3});
  for(const t of trunks)if(r()<.38)v.push({x:t.x+(r()-.5)*3,y:9+r()*3.5,z:t.z+(r()-.5)*3,ry:r()*6.28,s:.9+r()*.5});
  const lv=instances(plants,'VineLeaves',v,{cast:false});lv.children.forEach(m=>m.material=mats.VineLeaf);scene.add(instances(plants,'VineStems',v,{cast:false}),lv);
  const mush=w.objects.filter(o=>o.color==='#795f43'&&!points.some(p=>Math.hypot(p.x-o.x,p.z-o.z)<2.8)&&(o.z<3||o.z>15));scene.add(instances(this.R.lib,'Mushroom',mush.map(o=>({x:o.x,z:o.z,ry:r()*6.28,s:.9+r()*.5}))));
  // grass in small chunks, denser off the paths
  this.chunks=[];const size=11,gmat=mats.Grass,names=['Grass0','Grass1','Grass2'],c=new THREE.Color();
  for(let i=-6;i<6;i++)for(let j=-6;j<6;j++){const list=[];for(let k=0;k<620;k++){const x=(i+r())*size,z=(j+r())*size;if(Math.abs(x)>65||z>3.3&&z<14.7)continue;const m=this.mask.at(x,z),d=.16+m[2]*1.3-m[0]*3-m[1]*.85;if(r()>d)continue;if(Math.hypot(x,z+39)<10||Math.abs(x-27)<4.6&&Math.abs(z+24)<4||solids.some(s=>Math.hypot(s.x-x,s.z-z)<s.r))continue;
    c.setHSL(.27+r()*.06,.3+r()*.3,.52+r()*.25);list.push({x,y:0,z,ry:r()*6.28,s:.75+r()*.75+m[2]*.35,c:c.clone()});}
   if(!list.length)continue;const g=new THREE.Group();names.forEach((n,q)=>{const part=list.filter((_,t)=>(t%7<3?0:t%7<6?1:2)===q);const m=instances(plants,n,part,{cast:false,color:true});m.children.forEach(t=>{t.userData.full=t.count;});g.add(m);});g.userData.c=V((i+.5)*size,0,(j+.5)*size);scene.add(g);this.chunks.push(g);}
 }
 lights(){
  const s=this.scene,sun=this.sun=new THREE.DirectionalLight(0xffffff,3);sun.castShadow=true;const c=sun.shadow.camera;c.left=c.bottom=-46;c.right=c.top=46;c.near=1;c.far=210;sun.shadow.bias=-.0004;sun.shadow.normalBias=.06;s.add(sun,sun.target);
  this.hemi=new THREE.HemisphereLight(0xbfd8e8,0x5c6030,.5);s.add(this.hemi);
  this.points=[0,1,2].map(()=>{const p=new THREE.PointLight(0xffa850,0,13,1.8);s.add(p);return p;});
 }
 fx(){
  const s=this.scene,hdr=(o={})=>new THREE.MeshBasicMaterial({color:0xffffff,...o}),ball=new THREE.SphereGeometry(.5,10,8);
  this.pBolt=new Pool(ball,hdr(),64,s);this.pSpark=new Pool(new THREE.OctahedronGeometry(.5),hdr(),700,s);
  const disc=new THREE.CircleGeometry(.5,20).rotateX(-Math.PI/2);this.pMark=new Pool(disc,new THREE.MeshBasicMaterial({transparent:true,opacity:.55,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2}),220,s);this.pMark.m.renderOrder=3;
  this.pRing=new Pool(new THREE.RingGeometry(.44,.5,48).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({transparent:true,opacity:.8,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide}),24,s);this.pRing.m.renderOrder=4;
  this.bubble=new THREE.Mesh(new THREE.SphereGeometry(1,40,24),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{uK:{value:0},uT:shared.uTime},vertexShader:'varying vec3 n,v,p;void main(){p=position;n=normalize(normalMatrix*normal);vec4 q=modelViewMatrix*vec4(position,1.);v=normalize(-q.xyz);gl_Position=projectionMatrix*q;}',fragmentShader:'varying vec3 n,v,p;uniform float uK,uT;void main(){float f=pow(1.-abs(dot(normalize(n),normalize(v))),2.5),b=smoothstep(.06,0.,abs(fract(p.y*3.-uT*1.5)-.5));gl_FragColor=vec4(vec3(.25,1.5,1.9)*(f+b*.25)*uK,1.);}'}));s.add(this.bubble);
  // drifting pollen by day, fireflies by night, embers of light under the canopy
  const n=620,P=new Float32Array(n*3),K=new Float32Array(n),r=rng(5);for(let i=0;i<n;i++){P[i*3]=r()*44;P[i*3+1]=r()*9;P[i*3+2]=r()*44;K[i]=r();}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(P,3));g.setAttribute('k',new THREE.BufferAttribute(K,1));
  this.motes=new THREE.Points(g,new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{uT:shared.uTime,uEye:shared.uEye,uDay:{value:1},uH:{value:800},uSun:{value:new THREE.Color()}},vertexShader:`attribute float k;uniform float uT,uDay,uH;uniform vec3 uEye;varying float a;varying float q;void main(){vec3 p=position;p.x+=sin(uT*.31+k*40.)*1.1+uT*.10;p.z+=cos(uT*.27+k*70.)*1.1;p.y+=sin(uT*.43+k*90.)*.6;p.xz=mod(p.xz-uEye.xz,44.)-22.+uEye.xz;q=k;
    float night=1.-uDay,fl=step(k,.34)*night*smoothstep(.55,1.,sin(uT*(1.1+k*3.)+k*80.));a=mix(.30,1.,night)*(uDay*.55+fl*2.4);vec4 m=modelViewMatrix*vec4(p,1.);float d=-m.z;a*=smoothstep(.6,2.5,d)*smoothstep(22.,12.,d);gl_PointSize=clamp(uH*(.012+.026*fl)/max(d,.1),1.,26.);gl_Position=projectionMatrix*m;}`,
   fragmentShader:`uniform vec3 uSun;uniform float uDay;varying float a;varying float q;void main(){float d=length(gl_PointCoord-.5);float s=smoothstep(.5,0.,d);gl_FragColor=vec4(mix(vec3(.75,1.6,.35),uSun*.55,uDay)*s*s*a,1.);}`}));this.motes.frustumCulled=false;s.add(this.motes);
 }
}

/* --------------------------------------------------------------- renderer */
class Viridia{
 constructor(){this.ready=false;this.failed=null;this.tier=2;this.actors=new Map();this.stats={fps:0,tier:'',calls:0,triangles:0};this.slow=0;this.acc=0;this.n=0;this.phase=-9;this.frameNo=0;}
 reject(why){this.failed=why;this.ready=false;this.describe();if(this.canvas)this.canvas.style.display='none';return false;}
 describe(){
  const n=document.querySelector('#graphicsStatus');if(!n)return;const why={'classic selected':'Classic graphics are selected.','data saver':'Classic graphics, because this device asks sites to save data.','no WebGL2':'Classic graphics, because this browser has no WebGL 2.','software GPU':'Classic graphics, because this browser is not using a graphics card.','frame rate':'Classic graphics, because the remastered scene ran too slowly here.','load failed':'Classic graphics, because the remastered files could not be loaded.','context lost':'Classic graphics, because the graphics device was reset.'};
  n.textContent=this.pref==='classic'?why['classic selected']:this.ready?'Remastered graphics, '+(this.stats.tier||TIERS[this.tier].name)+' detail.':this.failed?why[this.failed]||'Classic graphics, because the remastered scene stopped.':'Loading remastered graphics. Classic graphics show until they are ready.';
 }
 async start(){
  const q=new URLSearchParams(location.search),force=q.get('gfx');let pref=null;try{pref=localStorage.getItem(PREF);}catch{}
  this.pref=pref||'auto';if(force==='classic'||!force&&pref==='classic')return this.reject('classic selected');
  const insist=force||pref==='remastered';if(!insist&&navigator.connection?.saveData)return this.reject('data saver');
  const canvas=this.canvas=document.createElement('canvas');canvas.id='viridiaScene';canvas.setAttribute('aria-hidden','true');canvas.style.cssText='position:fixed;inset:0;width:100%;height:100%;pointer-events:none;display:none';
  const ctx=canvas.getContext('webgl2',{antialias:false,alpha:false,depth:false,stencil:false,powerPreference:'high-performance'});if(!ctx)return this.reject('no WebGL2');
  const ext=ctx.getExtension('WEBGL_debug_renderer_info'),gpu=String(ctx.getParameter(ext?ext.UNMASKED_RENDERER_WEBGL:ctx.RENDERER));
  if(!insist&&/swiftshader|llvmpipe|software|basic render/i.test(gpu))return this.reject('software GPU');
  const r=this.r=new THREE.WebGLRenderer({canvas,context:ctx,antialias:false});r.outputColorSpace=THREE.LinearSRGBColorSpace;r.toneMapping=THREE.NoToneMapping;r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFShadowMap;r.shadowMap.autoUpdate=false;r.info.autoReset=false;r.setClearColor(0,1);
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();this.reject('context lost');});
  const coarse=matchMedia('(pointer: coarse)').matches;this.tier=['low','medium','high'].indexOf(force);this.locked=this.tier>=0;if(this.tier<0)this.tier=coarse||innerWidth<=900?0:/intel|mali|adreno|apple gpu|powervr/i.test(gpu)?1:2;
  this.max=coarse?1:2;document.querySelector('#c')?.after(canvas);
  const gl=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder),tl=new THREE.TextureLoader(),wait=[],cache={},load=n=>cache[n]||=(()=>{let t;wait.push(new Promise((ok,no)=>{t=tl.load(BASE+n+'.webp',ok,undefined,()=>no(new Error(n)));}));return t;})();
  const glb=n=>gl.loadAsync(BASE+n+'.glb'),models=Promise.all(['kit','plants','player','steward','archivist','sentinel','warden','grazer'].map(glb));
  // every texture shares one decoded image between materials with different repeats
  const names=['stone','carved','bark','bark2','planks','metal','litter','mud','grass','path','pebble','linen','leather','thatch','moss','fern','anthurium','calathea','rock'];for(const n of names){load(n+'_c');load(n+'_n');}load('leaves');
  const [kit,plants,player,steward,archivist,sentinel,warden,grazer]=await models;await Promise.all(wait);if(this.failed)return false;
  const {mats,tex}=createMaterials(load);const moss=load('moss_c').clone();moss.colorSpace=THREE.SRGBColorSpace;moss.wrapS=moss.wrapT=THREE.RepeatWrapping;moss.needsUpdate=true;shared.uMoss.value=moss;
  for(const t of Object.values(cache))t.needsUpdate=true;
  this.R={mats,tex,lib:library(kit,mats,{RootVault:{Bark:'Giant'}}),plants:library(plants,mats)};this.G={player,steward,archivist,sentinel,warden,grazer};
  this.pipe=new Pipeline(r);this.cam=new THREE.PerspectiveCamera(180/2.75,1,.07,1400);this.pm=new THREE.PMREMGenerator(r);this.envScene=new THREE.Scene();this.envSky=createSky();this.envSky.u.uGround.value=1;this.envSky.u.uDisc.value=0;this.envScene.add(this.envSky.mesh);this.envSky.mesh.scale.setScalar(50);
  this.arms=new THREE.Group();this.makeArms();
  this.ready=true;this.describe();return true;
 }
 makeArms(curl=-.55){this.arms.clear();this.armR=viewArm(this.G.player,'R',curl);this.armL=viewArm(this.G.player,'L',curl);this.arms.add(this.armR,this.armL);}
 resize(){
  const T=TIERS[this.tier],d=Math.min(devicePixelRatio||1,T.dpr),w=Math.max(2,Math.round(innerWidth*d)),h=Math.max(2,Math.round(innerHeight*d));if(this.w===w&&this.h===h&&this.sized===this.tier)return;
  this.w=w;this.h=h;this.r.setPixelRatio(1);this.r.setSize(w,h,false);this.pipe.size(w,h,T);this.cam.aspect=w/h;this.cam.updateProjectionMatrix();
  if(this.sized!==this.tier){this.sized=this.tier;this.stats.tier=T.name;const s=this.world.sun.shadow;s.mapSize.set(T.shadow,T.shadow);s.map?.dispose();s.map=null;this.r.shadowMap.needsUpdate=true;shared.uFade.value=T.fade;
   for(const c of this.world.chunks)c.children.forEach(g=>g.children.forEach(m=>m.count=Math.ceil(m.userData.full*T.grass)));for(const c of this.world.sectors)c.children.forEach(g=>g.children.forEach(m=>m.count=Math.ceil(m.userData.full*T.plants)));}
 }
 atmosphere(f){
  // the legacy clock runs noon at .25; keep the sun low enough to rake through the trees
  const s=Math.sin(f.phase*Math.PI*2),day=smooth(-.16,.22,s),el=Math.max(.05,s>0?.12+s*.74:.10),az=-.75+Math.cos(f.phase*Math.PI*2)*1.25,rain=f.rain,W=this.world;
  const dir=this.sunDir||=V();dir.set(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el)).normalize();
  const low=1-smooth(.1,.5,dir.y),sunC=this.sunC||=new THREE.Color();sunC.setRGB(1,lerp(.90,.55,low),lerp(.74,.24,low)).multiplyScalar((1-rain*.86)*day);
  const fog=this.fogC||=new THREE.Color();fog.setRGB(lerp(.016,lerp(.44,.56,low),day),lerp(.036,lerp(.54,.40,low),day),lerp(.058,lerp(.46,.25,low),day)).multiplyScalar(1-rain*.35);
  for(const k of [W.sky,this.envSky]){k.u.uSun.value.copy(dir);k.u.uDay.value=day;k.u.uRain.value=rain;k.u.uT.value=f.reduced?0:f.time;k.u.uFogC.value.copy(fog);}
  const sun=W.sun,night=1-day;
  if(day>.04){sun.color.copy(sunC).multiplyScalar(1/Math.max(.001,day));sun.intensity=lerp(.15,7.2,day);shared.uSunDir.value.copy(dir);}else{sun.color.setRGB(.50,.66,1);sun.intensity=1.9*(1-rain*.7);}
  const ld=day>.04?dir:V(-dir.x,Math.abs(dir.y)*.6+.55,-dir.z).normalize(),step=92/TIERS[this.tier].shadow*8,cx=Math.round(f.eye.x/step)*step,cz=Math.round(f.eye.z/step)*step;
  sun.target.position.set(cx+f.fx*16,0,cz+f.fz*16);sun.position.copy(sun.target.position).addScaledVector(ld,95);sun.target.updateMatrixWorld();
  W.hemi.intensity=lerp(1.0,1.5,day)*(1-rain*.2);W.hemi.color.setRGB(lerp(.35,.80,day),lerp(.50,.93,day),lerp(.85,.86,day));
  if(Math.abs(f.phase-this.phase)>.006||Math.abs(rain-(this.envRain??-1))>.07){this.phase=f.phase;this.envRain=rain;const t=this.pm.fromScene(this.envScene,0,.1,100);this.env?.dispose();this.env=t;W.scene.environment=t.texture;}
  W.scene.environmentIntensity=lerp(1.1,1.0,day);
  const F=this.pipe.final.uniforms;F.uFogC.value.copy(fog);F.uSunC.value.copy(sunC);F.uSunD.value.copy(dir);F.uDens.value=lerp(.0085,.0105,night)+rain*.010+low*day*.003;F.uExp.value=lerp(1.9,1.16,day)*(1+rain*.25);F.uRain.value=rain;F.uT.value=f.time;F.uCam.value=f.eye.y;F.uHurt.value=f.hurt||0;F.uRayK.value=.34*(1+low);F.uSat.value=1.07-rain*.12;
  W.motes.material.uniforms.uDay.value=day;W.motes.material.uniforms.uSun.value.copy(sunC);W.motes.material.uniforms.uH.value=this.h;W.water.U.uRain.value=rain;
  this.day=day;
 }
 actor(id,make){let a=this.actors.get(id);if(!a){a=make();this.actors.set(id,a);}a.seen=this.frameNo;a.root.visible=true;return a;}
 people(f,dt){
  const {scene}=this.world,G=this.G,far=(x,z)=>Math.hypot(x-f.eye.x,z-f.eye.z)>75;
  const walk=(a,x,z,y,yaw,sneak)=>{a.at(x,y,z,yaw,dt);const v=a.v;if(a.busy>0){a.busy-=dt;}else if(sneak)a.play(v>.25?'SneakWalk':'SneakIdle',.22,clamp(v/2.0,.6,1.6));else if(v<.3)a.play('Idle');else if(v<5.2)a.play('Walk',.2,clamp(v/2.7,.6,1.9));else a.play('Run',.2,clamp(v/6.2,.7,1.5));a.mix.update(dt);};
  for(const p of f.people){
   if(far(p.x,p.z)&&p.id!=='player')continue;
   if(p.id==='steward'||p.id==='archivist'){const a=this.actor(p.id,()=>new Actor(G[p.id],scene,{scale:HUMAN}));a.at(p.x,p.id==='steward'?.03:0,p.z,p.yaw,dt);a.play(f.talking===p.id?'Talk':p.attending?'Attend':'Idle',.5);a.mix.update(dt);}
   else{const a=this.actor(p.id,()=>new Actor(G.player,scene,{scale:HUMAN,shade:p.id==='player'?null:m=>m.color.lerp(C1.set(p.color||'#70b7ff'),.35)}));const y=-.42*(p.wet||0);
    if(p.id==='player'){if(f.shots.length>(this.lastShots||0)&&a.a.Pulse){a.busy=.42;a.once('Pulse');}if(f.aegis>0&&!this.aegisOn){a.busy=.5;a.once('Parry');}}
    walk(a,p.x,p.z,y,p.yaw,p.sneaking);}
  }
  for(const e of f.enemies){if(e.dead)continue;
   if(e.warden){const a=this.actor('warden',()=>new Actor(G.warden,scene,{scale:1.5}));a.at(e.x,0,e.z,e.yaw,dt);const near=Math.hypot(e.x-f.player.x,e.z-f.player.z)<20,cool=e.cool??1;if(a.busy>0)a.busy-=dt;else if(cool>(a.cool??cool)+.2&&near){a.busy=.9;a.once('Attack');}else a.play(a.v>.25?'Walk':'Idle',.3,clamp(a.v/1.6,.6,1.7));a.cool=cool;a.mix.update(dt);
    if(a.glow.core){a.glow.core.emissiveIntensity=3.2+Math.sin(f.time*3)*.9+(1-e.hp/e.max)*3;a.glow.core.emissive.setRGB(1,lerp(.20,.52,e.hp/e.max),.10);}}
   else{const a=this.actor('sentry:'+e.id,()=>new Actor(G.sentinel,scene,{scale:1.05,start:'Patrol'}));const off=e.disabledFor>0;a.lift=lerp(a.lift??1.3,off?1.02:1.3,1-Math.exp(-dt*5));a.at(e.x,a.lift+(f.reduced||off?0:Math.sin(f.time*1.7+e.id*2)*.07),e.z,e.yaw,dt);const alert=!off&&(e.alert>0||e.pursuit||Math.hypot(e.x-f.player.x,e.z-f.player.z)<13);a.play(off?'Jammed':alert?'Alert':'Patrol',.35);a.mix.update(dt);
    if(a.glow.core){a.glow.core.emissive.setRGB(1,alert?.16:.50,alert?.06:.14);a.glow.core.emissiveIntensity=off?.25:alert?5:3;}if(a.glow.jam)a.glow.jam.emissiveIntensity=off?4:1.1;}}
  for(const a0 of f.fauna){if(a0.dead||far(a0.x,a0.z))continue;const a=this.actor('fauna:'+a0.id,()=>{const q=new Actor(G.grazer,scene,{scale:.92+(a0.id%4)*.05});q.mix.setTime(a0.id*1.7);return q;});a.at(a0.x,-.55*(Math.abs(a0.x)>9&&a0.z>5&&a0.z<13?1:0),a0.z,a0.yaw,dt);const v=a.v;a.play(a0.sheltered?'Rest':v>2.2?'Run':v>.18?'Walk':(Math.floor(f.time/9+a0.id*.37)%3?'Graze':'Idle'),.45,v>2.2?clamp(v/3.6,.7,1.5):v>.18?clamp(v/1.05,.5,1.8):1);a.mix.update(f.reduced?dt*.5:dt);}
  for(const [id,a] of this.actors)if(a.seen!==this.frameNo){a.root.visible=false;a.px=null;if(this.frameNo-a.seen>1800){a.dispose();this.actors.delete(id);}}
  this.lastShots=f.shots.length;this.aegisOn=f.aegis>0;
 }
 props(f,dt){
  const W=this.world,t=f.reduced?0:f.time,G=(o,i,c)=>o.userData.glow?.forEach(m=>{m.emissiveIntensity=i;if(c!==undefined)m.emissive.set(c);}),pulse=.5+.5*Math.sin(t*2.2);
  W.cores.forEach((c,i)=>{const on=i<f.cores;c.rotation.y=t*.6+i;c.position.y=3.15+Math.sin(t*1.1+i)*.06;G(c,on?4:.12);});
  W.obelisks.forEach((o,i)=>{const on=f.obelisks[i];G(o.g,on?3.2+pulse*.8:.10);G(o.c,on?5:.2);o.c.rotation.y=on?t*.5:0;o.c.position.y=on?9.15+Math.sin(t)*.08:8.6;o.c.scale.setScalar(on?1.15:.8);});
  W.signals.forEach((s,i)=>{const on=f.signal?.stations[s.o.idx],all=f.signal?.complete;s.c.rotation.y=t*.7;s.c.position.y=3.35+Math.sin(t*3+i)*.07;G(s.c,all?5:on?4:.9,all?0xffc46a:0x49e6c0);});
  for(const k of W.relays){const off=k.o.offline>0;G(k.g,off?.06:k.o.steps?3:2);G(k.c,off?.08:3,k.o.steps?0xffb050:0x49e6c0);}
  for(const c of W.caches){const open=c.o.taken;c.core.visible=!open;c.core.rotation.y=t*.8;c.core.position.y=1.42+Math.sin(t*1.6+c.o.x)*.05;c.k=lerp(c.k??(open?1:0),open?1:0,1-Math.exp(-dt*4));c.lid.position.set(c.o.x+c.k*.95,.80-c.k*.42,c.o.z-.1);c.lid.rotation.z=-c.k*1.0;if(!open){c.lid.position.set(c.o.x-.62,.86,c.o.z-.15);c.lid.rotation.z=.32;}}
  G(W.manual,f.manualFound?1:3.2+pulse);W.home.visible=!!f.ownsHome;
  W.raft.position.set(f.raft.x,-.10+Math.sin(t*1.3)*.025,f.raft.z);W.raft.rotation.set(Math.sin(t*1.1)*.015+(f.raft.vz||0)*.02,0,-(f.raft.vx||0)*.02);
  W.ghost.visible=!!f.ghost;if(f.ghost)W.ghost.position.set(f.ghost.x,-.02,f.ghost.z);
  W.skiff.position.set(f.skiffX,1.55+Math.sin(t*1.4)*.06,9);W.skiff.rotation.z=Math.sin(t*.9)*.02;
  W.cover.visible=W.coverField.visible=!!f.cover;if(f.cover){W.cover.position.set(f.cover.x,0,f.cover.z);W.cover.rotation.y=f.cover.yaw;W.coverField.position.set(f.cover.x,1.68,f.cover.z);W.coverField.rotation.y=f.cover.yaw;}
  W.bait.visible=!!f.bait;if(f.bait)W.bait.position.set(f.bait.x,0,f.bait.z);
  W.survey.visible=W.beam.visible=!!f.survey;if(f.survey){W.survey.position.set(f.survey.x,2.2+Math.sin(t*2.6)*.15,f.survey.z);W.survey.rotation.y=t;G(W.survey,4);W.beam.position.set(f.survey.x,0,f.survey.z);}
  W.logs.forEach((l,i)=>{const d=f.debris[i];l.position.set(d.x,-.16+Math.sin(f.debrisClock*1.8+d.phase)*.05,d.z);l.rotation.set(0,d.phase+Math.sin(f.debrisClock*.4+d.phase)*.12,0);});
  W.gates.forEach((g,i)=>{const sel=f.river.active&&f.river.stage===i,past=i<f.river.stage;g.rotation.y=t;G(g,sel?5+pulse*2:past?.4:1,sel?0xffd070:0x49e6c0);});
  W.pods.forEach((p,i)=>{const c=f.cargo[i];p.visible=!!c;if(c){p.position.set(c.x,-.02+Math.sin(f.debrisClock*1.5+i)*.06,c.z);p.rotation.y=i+t*.2;}});
 }
 effects(f,dt){
  const W=this.world,t=f.time,{pBolt,pSpark,pMark,pRing}=W,P=[pBolt,pSpark,pMark,pRing];P.forEach(p=>p.begin());
  for(const s of f.shots){const y=Math.atan2(s.vx,s.vz),c=s.reflected?'#58c8ff':'#5dffc0';pBolt.put(s.x,1.5,s.z,.09,.09,1.1,c,y,7);pBolt.put(s.x,1.5,s.z,.20,.20,.42,c,y,3.2);for(let i=1;i<6;i++)pSpark.put(s.x-s.vx*.007*i+Math.sin(t*40+i*2)*.05,1.5+Math.cos(t*33+i*3)*.05,s.z-s.vz*.007*i,.05,.05,.05,c,i,3);}
  for(const b of f.bolts){const y=Math.atan2(b.vx,b.vz);pBolt.put(b.x,1.45,b.z,.20,.20,.55,'#ff5a1c',y,7);pBolt.put(b.x,1.45,b.z,.34,.34,.34,'#ff2c10',y,2);for(let i=1;i<5;i++)pSpark.put(b.x-b.vx*.02*i+Math.sin(t*30+i)*.07,1.45+Math.cos(t*27+i*2)*.07,b.z-b.vz*.02*i,.06,.06,.06,'#ff7a30',i,3);}
  for(const p of f.particles){const a=clamp(1-p.life,0,1.2);for(let i=0;i<20;i++){const h=h2(i*3.1,p.x),g=h2(i*7.7,p.z),an=i*2.4+h*2,sp=1.2+g*3.2,k=Math.max(0,1-a*(1+h*.6));pSpark.put(p.x+Math.sin(an)*sp*a,Math.max(.04,1.5+(h*3.4)*a-4.6*a*a),p.z+Math.cos(an)*sp*a,.085*k,.085*k,.085*k,i%3?'#ffb060':'#7dffd8',an,4.5*k);}pRing.put(p.x,.06,p.z,1+a*4,1,1+a*4,'#6fffd2',0,Math.max(0,.9-a));}
  W.bubble.visible=f.aegis>0;if(f.aegis>0){W.bubble.position.set(f.player.x,1.3,f.player.z);W.bubble.scale.setScalar(f.parryRadius*(.72+.28*(1-f.aegis)));W.bubble.material.uniforms.uK.value=f.aegis*1.5;}
  for(const m of f.trail)pMark.put(m.x,.035,m.z,.16*m.k,1,.30*m.k,'#1d1a10',m.yaw);
  for(const m of f.spoor)pMark.put(m.x,.04,m.z,.26,1,.34,m.old?'#8fa565':'#8dffa0',m.yaw,m.old?.6:1.5);
  for(const s of f.shear)for(let i=0;i<4;i++){const q=(t*.5+i/4)%1;pMark.put(s.x+(i-1.5)*.5,-.14,s.z+(s.push>0?1:-1)*(q*3-1.5),.5,1,.10,s.push>0?'#7fe6e0':'#ffbf80',0,(1-Math.abs(q*2-1))*1.5);}
  if(f.wet>.1)for(let i=0;i<4;i++){const q=(t*.9+i/4)%1;pRing.put(f.player.x,-.13,f.player.z,.7+q*2.2,1,.7+q*2.2,'#a8d8cf',0,(1-q)*f.wet*.35);}
  if(f.bait)for(let i=0;i<3;i++){const q=(t*.7+i/3)%1;pRing.put(f.bait.x,.06,f.bait.z,1+q*7,1,1+q*7,'#ffc070',0,(1-q)*.8);}
  if(f.focus){const q=.5+.5*Math.sin(t*3);pRing.put(f.focus.x,.05,f.focus.z,2.3+q*.12,1,2.3+q*.12,'#9dffd8',0,.34+q*.16);}
  P.forEach(p=>p.end());
  // a small pool of moving lights: weapon fire first, then the nearest lanterns
  const L=W.points,max=TIERS[this.tier].lights;let n=0;const last=f.shots[f.shots.length-1]||f.bolts[f.bolts.length-1];
  if(last&&n<max){const b=!f.shots.length;L[n].position.set(last.x,1.5,last.z);L[n].color.set(b?0xff6a2a:0x55ffc4);L[n].intensity=14;L[n++].distance=9;}
  const near=this.nearLamps||=[];if(this.frameNo%20===1||!near.length){near.length=0;near.push(...W.lamps.slice().sort((a,b)=>Math.hypot(a.x-f.eye.x,a.z-f.eye.z)-Math.hypot(b.x-f.eye.x,b.z-f.eye.z)).slice(0,3));}
  for(const p of near)if(n<max){L[n].position.copy(p);L[n].color.set(0xffa14a);L[n].distance=12;L[n++].intensity=lerp(26,4,this.day)*(1+Math.sin(t*9+p.x)*.05);}
  for(;n<3;n++)L[n].intensity=0;
 }
 viewmodel(f,dt){
  const A=this.arms,on=!f.third;if(A.parent!==this.world.scene)this.world.scene.add(A);A.visible=on;if(!on)return;
  const p=f.player,v=Math.min(8,Math.hypot(p.x-(this.lx??p.x),p.z-(this.lz??p.z))/Math.max(dt,.001));this.lx=p.x;this.lz=p.z;this.sp=lerp(this.sp||0,v>20?0:v,1-Math.exp(-dt*8));this.step=(this.step||0)+this.sp*dt*1.75;
  if(f.shots.length>(this.vShots||0))this.kick=1;this.vShots=f.shots.length;this.kick=Math.max(0,(this.kick||0)-dt*4.2);this.raise=this.poseRaise??lerp(this.raise||0,f.aegis>0?1:0,1-Math.exp(-dt*16));
  const k=f.reduced?0:Math.min(1,this.sp/4),bx=Math.sin(this.step)*.012*k,by=-Math.abs(Math.cos(this.step))*.016*k+Math.sin(f.time*1.3)*.003,kk=this.kick*this.kick;
  A.position.copy(this.cam.position);A.quaternion.copy(this.cam.quaternion);
  const place=(g,x,y,z,pitch,yaw,roll)=>{g.position.set(x,y,z);g.rotation.set(0,0,0);g.quaternion.setFromEuler(new THREE.Euler(-Math.PI/2+pitch,0,0)).premultiply(Q.setFromAxisAngle(UP,yaw));g.rotateY(roll);g.scale.setScalar(.92);};
  place(this.armR,.225+bx-this.raise*.08,-.205+by+this.raise*.10-kk*.02,-.27+kk*.09,.13+kk*.24+this.raise*.5,.16+this.raise*.5,this.tune?.[0]??.12);
  this.armL.visible=this.raise>.03;place(this.armL,-.25+bx+this.raise*.08,-.44+by+this.raise*.33,-.26,.20+this.raise*.5,-.22-this.raise*.5,this.tune?.[1]??-.12);
  if(this.armR.userData.glow)this.armR.userData.glow.emissiveIntensity=2.2+this.kick*8+f.aegis*6;
 }
 frame(f){
  if(!this.ready||this.pref==='classic'&&!this.locked)return false;const now=performance.now(),raw=(now-(this.last||now))/1000,dt=Math.min(.05,Math.max(0,f.paused?0:raw));this.last=now;this.frameNo++;
  try{
   if(!this.world||this.world.w.key!==f.world.key){for(const a of this.actors.values())a.dispose();this.actors.clear();this.world&&this.free();this.world=new World(this.R,f.world);this.sized=-1;this.phase=-9;this.nearLamps=null;}
   this.resize();const T=TIERS[this.tier],c=this.cam,W=this.world;this.canvas.style.display='block';
   shared.uTime.value=f.reduced?0:f.time;shared.uWind.value=f.reduced?0:.7+f.rain*1.3;shared.uWet.value=f.rain;
   c.position.set(f.eye.x,f.eye.y,f.eye.z);if(!f.third&&!f.reduced){c.position.y+=Math.sin((this.step||0)*2)*.018*Math.min(1,(this.sp||0)/4)-f.wet*.28;}
   c.lookAt(f.target.x,f.target.y-(f.third?0:f.wet*.28),f.target.z);c.updateMatrixWorld();W.sky.mesh.position.copy(c.position);shared.uEye.value.copy(c.position);
   this.atmosphere(f);this.people(f,dt);this.props(f,dt);this.effects(f,dt);this.viewmodel(f,dt);
   const vis=(g,r)=>{g.visible=Math.hypot(g.userData.c.x-c.position.x,g.userData.c.z-c.position.z)<r;};for(const g of W.chunks)vis(g,T.fade+8);for(const g of W.sectors)vis(g,T.fade*1.6+24);
   const s=this.project||=V();s.copy(this.sunDir).multiplyScalar(500).add(c.position).project(c);const ahead=this.sunDir.dot(c.getWorldDirection(T1)),sv={x:s.x*.5+.5,y:s.y*.5+.5,on:smooth(.05,.45,ahead)*this.day*(1-f.rain)};
   this.r.info.reset();if(this.frameNo%T.every===1||T.every===1)this.r.shadowMap.needsUpdate=true;
   this.pipe.render(W.scene,c,sv);this.stats.calls=this.r.info.render.calls;this.stats.triangles=this.r.info.render.triangles;
  }catch(e){console.error('Viridia scene stopped; using the classic renderer.',e);return this.reject('render error: '+e.message);}
  this.adapt(raw,f.paused);return true;
 }
 free(){this.world.scene.traverse(o=>{if(o.isInstancedMesh)o.dispose();});this.world.ground.geometry.dispose();this.world.mask.texture.dispose();this.world.sun.shadow.map?.dispose();this.world.sun.shadow.map=null;}
 adapt(raw,paused){
  if(paused||document.hidden||raw>.5||raw<=0){this.acc=this.n=0;return;}this.acc+=raw;this.n++;if(this.acc<1.5)return;
  const fps=this.n/this.acc;this.stats.fps=Math.round(fps);this.acc=this.n=0;this.windows=(this.windows||0)+1;if(this.locked||this.windows<3)return;
  if(fps<38){if(++this.slow>=2){this.slow=0;this.windows=0;if(this.tier>0)this.tier--;else if(fps<20&&this.pref!=='remastered')this.reject('frame rate');this.describe();}}else this.slow=0;
 }
 begin(){this.failed=null;this.describe();return this.started=this.start().catch(e=>{console.warn('Viridia scene unavailable; using the classic renderer.',e);return this.reject('load failed');});}
 // Applies at once, so nobody has to reload and lose unsaved progress.
 setPreference(v){
  if(!['auto','remastered','classic'].includes(v))return;try{localStorage.setItem(PREF,v);}catch{}this.pref=v;this.locked=false;
  if(v==='classic'){if(this.canvas)this.canvas.style.display='none';}
  else if(!this.ready&&this.failed&&!this.r)this.begin();
  else if(!this.ready&&this.G&&this.failed==='frame rate'){this.failed=null;this.ready=true;this.windows=this.slow=0;}
  this.describe();
 }
}
const scene=new Viridia();window.CWViridiaScene=scene;
scene.begin();
const choice=document.querySelector('#graphicsChoice');
if(choice){choice.value=['remastered','classic'].includes(scene.pref)?scene.pref:'auto';choice.addEventListener('change',()=>scene.setPreference(choice.value));}
