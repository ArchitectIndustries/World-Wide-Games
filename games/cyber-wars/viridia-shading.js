/* Cyber Wars: physically based surfaces, sky and the image pipeline for the
 * remastered Viridia renderer. Presentation only: no game, save or input state. */
import * as THREE from 'three';

export const shared={uTime:{value:0},uWind:{value:1},uWet:{value:0},uSunDir:{value:new THREE.Vector3(0,1,0)},uEye:{value:new THREE.Vector3()},uFade:{value:34},uMoss:{value:null}};
const NOISE=`
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vnoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vnoise(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
`;
// Direct light also passes through thin leaves, still respecting the shadow map.
const LIGHTS=THREE.ShaderChunk.lights_fragment_begin,RE='RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';
const TRANS=(()=>{const at=LIGHTS.indexOf('NUM_DIR_LIGHTS > 0'),k=LIGHTS.indexOf(RE,at);if(at<0||k<0)return LIGHTS;
 return LIGHTS.slice(0,k+RE.length)+`
  {float bk=saturate(-dot(geometryNormal,directLight.direction)),fw=pow(saturate(dot(-geometryViewDir,directLight.direction)),5.);
  reflectedLight.directDiffuse+=directLight.color*BRDF_Lambert(material.diffuseColor)*vec3(1.05,1.18,.50)*(bk*.55+.16+fw*1.5)*uTrans;}`+LIGHTS.slice(k+RE.length);})();

/** Extends a standard material: packed normal+roughness maps, moss on upward faces,
 *  rain wetness, wind sway, soft distance fade and leaf translucency. */
export function extend(mat,{packed=false,moss=0,wind=0,trans=0,fade=false,wet=1,vertex='',pars='',color='',normal=''}={}){
 mat.onBeforeCompile=s=>{
  Object.assign(s.uniforms,shared,{uTrans:{value:trans}});
  s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
   varying vec3 vWP;varying vec3 vWN;uniform float uTime,uWind,uFade;uniform vec3 uEye;`)
  .replace('#include <begin_vertex>',`#include <begin_vertex>
   mat4 cwM=modelMatrix;
   #ifdef USE_INSTANCING
    cwM=modelMatrix*instanceMatrix;
   #endif
   vec3 cwO=cwM[3].xyz;
   ${fade?'float cwD=distance(cwO.xz,uEye.xz);transformed*=smoothstep(uFade,uFade*.72,cwD);':''}
   ${wind?`{vec3 wp=(cwM*vec4(transformed,1.)).xyz;float a=uTime*1.15+cwO.x*.31+cwO.z*.27,k=float(${wind})*uWind;
     vec3 sway=vec3(sin(a)+.5*sin(a*2.3+wp.y*.6),0.,cos(a*.83)+.5*sin(a*1.9+wp.x))*.5;
     float flutter=sin(uTime*5.3+wp.x*3.1+wp.y*2.3+wp.z*2.7)*.12;
     transformed+=(sway+flutter)*k*max(0.,transformed.y);}`:''}
   ${vertex}`)
  .replace('#include <project_vertex>',`#include <project_vertex>
   vWP=(cwM*vec4(transformed,1.)).xyz;vWN=mat3(cwM)*objectNormal;`);
  let f=s.fragmentShader.replace('#include <common>',`#include <common>
   varying vec3 vWP;varying vec3 vWN;uniform float uTime,uWet,uTrans;uniform vec3 uSunDir,uEye;uniform sampler2D uMoss;float cwMoss=0.;${NOISE}${pars}`);
  f=f.replace('#include <color_fragment>',`#include <color_fragment>
   vec3 cwN=normalize(vWN);
   ${moss?`{vec3 mc=texture2D(uMoss,vWP.xz*.45+vWP.y*.07).rgb;float g=vnoise(vWP.xz*1.7+vWP.y)*.55+vnoise(vWP.xz*6.3-vWP.y*2.)*.3;
     cwMoss=smoothstep(.62,.98,cwN.y*.55+g+float(${moss})-.25);
     float ao=1.;
     #ifdef USE_COLOR
      ao=vColor.r;
     #endif
     diffuseColor.rgb=mix(diffuseColor.rgb,mc*ao*1.15,cwMoss);}`:''}
   ${color}
   ${wet?`{float w=uWet*(.35+.65*saturate(cwN.y));diffuseColor.rgb*=1.-.38*w;}`:''}`);
  if(packed)f=f.replace('#include <roughnessmap_fragment>',`float roughnessFactor=roughness*mix(.45,1.05,texture2D(normalMap,vNormalMapUv).b);roughnessFactor=mix(roughnessFactor,.95,cwMoss);`);
  if(wet)f=f.replace('#include <metalnessmap_fragment>',`roughnessFactor=mix(roughnessFactor,min(roughnessFactor,.40),uWet*(.3+.5*saturate(normalize(vWN).y)));
   #include <metalnessmap_fragment>`);
  if(packed)f=f.replace('#include <normal_fragment_maps>',THREE.ShaderChunk.normal_fragment_maps.replace(/vec3 mapN = texture2D\( normalMap, vNormalMapUv \)\.xyz \* 2\.0 - 1\.0;/,'vec3 mapN;mapN.xy=texture2D(normalMap,vNormalMapUv).xy*2.-1.;mapN.z=sqrt(max(.05,1.-dot(mapN.xy,mapN.xy)));mapN.xy*=1.-cwMoss*.6;').replace(/normalScale/g,'normalScale'));
  if(normal)f=f.replace('#include <normal_fragment_maps>',normal);
  if(trans)f=f.replace('#include <lights_fragment_begin>',TRANS).replace('#include <normal_fragment_begin>',THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0','1.0'));
  s.fragmentShader=f;
 };
 mat.customProgramCacheKey=()=>[packed,moss,wind,trans>0,fade,wet,color.length,normal.length,vertex.length].join('|');
 return mat;
}

const SKY_VERT='varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}';
export function createSky(){
 const u={uSun:{value:new THREE.Vector3(0,1,0)},uDay:{value:1},uRain:{value:0},uT:{value:0},uFogC:{value:new THREE.Color()},uGround:{value:0},uDisc:{value:1}};
 const mat=new THREE.ShaderMaterial({uniforms:u,side:THREE.BackSide,depthWrite:false,depthTest:true,fog:false,vertexShader:SKY_VERT,fragmentShader:`
  varying vec3 vD;uniform vec3 uSun,uFogC;uniform float uDay,uRain,uT,uGround,uDisc;${NOISE}
  void main(){vec3 d=normalize(vD);float y=max(d.y,0.),sd=max(dot(d,uSun),0.),low=1.-smoothstep(.05,.55,uSun.y);
   vec3 zen=mix(vec3(.006,.014,.040),vec3(.115,.30,.62),uDay),hor=mix(vec3(.018,.036,.060),vec3(.62,.76,.80),uDay);
   hor=mix(hor,vec3(1.05,.50,.20),low*uDay*.65*(.35+.65*pow(sd,2.)));
   vec3 c=mix(hor,zen,pow(y,.48));
   c+=vec3(1.,.72,.40)*(pow(sd,8.)*.22+pow(sd,64.)*.55)*uDay*(1.-uRain*.9);
   vec2 q=d.xz/(d.y+.14);float n=fbm(q*1.15+uT*.006),n2=fbm(q*2.7-uT*.01+n);
   float cov=smoothstep(mix(.50,.16,uRain),mix(.82,.55,uRain),n*.72+n2*.34);
   float lit=clamp(.5+(n2-n)*1.5,0.,1.);
   vec3 cl=mix(vec3(.05,.07,.11),mix(vec3(.62,.70,.80),vec3(1.5,1.38,1.20),lit),uDay);cl=mix(cl,mix(vec3(.05,.06,.08),vec3(.46,.52,.56),uDay)*(.7+.5*lit),uRain);
   cl+=vec3(1.,.55,.25)*pow(sd,6.)*low*uDay;
   c=mix(c,cl,cov*smoothstep(.02,.22,d.y)*.92);
   c+=vec3(1.,.9,.72)*smoothstep(.99935,.99975,dot(d,uSun))*60.*uDisc*uDay*(1.-cov)*(1.-uRain);
   vec3 mo=normalize(vec3(-uSun.x,abs(uSun.y)*.6+.45,-uSun.z));float md=dot(d,mo);
   c+=(smoothstep(.9992,.9995,md)*vec3(2.6,2.8,3.)+pow(max(md,0.),300.)*.18)*(1.-uDay)*(1.-cov);
   vec2 st=floor(d.xz/(abs(d.y)+.3)*190.);float s=h21(st);c+=step(.9965,s)*fract(s*911.)*.9*(1.-uDay)*(1.-cov)*smoothstep(.1,.4,d.y);
   c=mix(c,uFogC,1.-smoothstep(-.02,.17,d.y));
   if(uGround>0.)c=mix(c,mix(vec3(.010,.016,.012),vec3(.075,.10,.045),uDay),smoothstep(.02,-.12,d.y));
   gl_FragColor=vec4(c,1.);}`});
 const mesh=new THREE.Mesh(new THREE.SphereGeometry(1,32,20),mat);mesh.frustumCulled=false;mesh.renderOrder=-10;
 return {mesh,u};
}

const QUAD='varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
const pass=(frag,uniforms,defines)=>new THREE.ShaderMaterial({vertexShader:QUAD,fragmentShader:'varying vec2 vUv;\n'+frag,uniforms,...(defines?{defines}:{}),depthTest:false,depthWrite:false});
export class Pipeline{
 constructor(renderer){
  this.r=renderer;this.q=new THREE.Mesh(new THREE.PlaneGeometry(2,2));this.q.frustumCulled=false;this.cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);this.sc=new THREE.Scene();this.sc.add(this.q);
  const t=()=>({value:null}),v2=()=>({value:new THREE.Vector2()});
  this.common={tDepth:t(),uProj:{value:new THREE.Matrix4()},uInv:{value:new THREE.Matrix4()},uInvView:{value:new THREE.Matrix4()}};
  const POS='uniform sampler2D tDepth;uniform mat4 uProj,uInv,uInvView;vec3 vp(vec2 u){float z=texture2D(tDepth,u).x;vec4 p=uInv*vec4(vec3(u,z)*2.-1.,1.);return p.xyz/p.w;}\n';
  this.ao=pass(POS+`uniform vec2 uRes;float ig(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
   void main(){vec3 p=vp(vUv);if(-p.z>90.){gl_FragColor=vec4(1.,90.,0.,1.);return;}
    vec2 e=1./uRes;vec3 dx=vp(vUv+vec2(e.x,0.))-p,dx2=p-vp(vUv-vec2(e.x,0.)),dy=vp(vUv+vec2(0.,e.y))-p,dy2=p-vp(vUv-vec2(0.,e.y));
    dx=abs(dx.z)<abs(dx2.z)?dx:dx2;dy=abs(dy.z)<abs(dy2.z)?dy:dy2;vec3 n=normalize(cross(dx,dy));
    float rad=.95,sc=rad*uProj[1][1]*.5/-p.z,a0=ig(gl_FragCoord.xy)*6.283,o=0.;sc=min(sc,.22);
    for(int i=0;i<TAPS;i++){float f=(float(i)+.5)/float(TAPS),a=a0+f*6.283*3.;vec2 u=vUv+vec2(cos(a)*uRes.y/uRes.x,sin(a))*sc*f;
     vec3 v=vp(u)-p;float d2=dot(v,v);o+=max(0.,dot(v,n)-.02-.002*-p.z)/(d2+.06)*smoothstep(rad*rad*1.6,0.,d2);}
    float ao=pow(clamp(1.-o*1.35/float(TAPS),0.,1.),1.4);gl_FragColor=vec4(ao,-p.z,0.,1.);}`,{...this.common,uRes:v2()},{TAPS:12});
  this.aoBlur=pass(`uniform sampler2D tA;uniform vec2 uPx;void main(){vec2 c=texture2D(tA,vUv).xy;float s=c.x,w=1.;for(int i=-3;i<=3;i++){if(i==0)continue;vec2 v=texture2D(tA,vUv+uPx*float(i)).xy;float k=exp(-float(i*i)*.16)*step(abs(v.y-c.y),.06*c.y+.1);s+=v.x*k;w+=k;}gl_FragColor=vec4(s/w,c.y,0.,1.);}`,{tA:t(),uPx:v2()});
  this.bright=pass(`uniform sampler2D tA;uniform vec2 uPx;void main(){vec3 s=vec3(0.);for(int y=0;y<2;y++)for(int x=0;x<2;x++){vec3 c=min(texture2D(tA,vUv+(vec2(x,y)-.5)*uPx*2.).rgb,vec3(24.));s+=c/(1.+dot(c,vec3(.3)));}s*=.25;s=s/(1.-min(dot(s,vec3(.3)),.96));float l=max(s.r,max(s.g,s.b));gl_FragColor=vec4(s*smoothstep(.95,2.4,l),1.);}`,{tA:t(),uPx:v2()});
  this.down=pass(`uniform sampler2D tA;uniform vec2 uPx;void main(){vec3 s=texture2D(tA,vUv).rgb*4.;s+=texture2D(tA,vUv+uPx).rgb+texture2D(tA,vUv-uPx).rgb+texture2D(tA,vUv+vec2(uPx.x,-uPx.y)).rgb+texture2D(tA,vUv+vec2(-uPx.x,uPx.y)).rgb;gl_FragColor=vec4(s/8.,1.);}`,{tA:t(),uPx:v2()});
  this.up=pass(`uniform sampler2D tA,tB;uniform vec2 uPx;void main(){vec3 s=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)s+=texture2D(tA,vUv+vec2(x,y)*uPx).rgb*float((2-abs(x))*(2-abs(y)));gl_FragColor=vec4(s/16.*.85+texture2D(tB,vUv).rgb,1.);}`,{tA:t(),tB:t(),uPx:v2()});
  this.rays=pass(`uniform sampler2D tA,tDepth;uniform vec2 uSunUv;uniform float uOn;float ig(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
   void main(){vec2 d=(uSunUv-vUv)*.85/28.;vec2 u=vUv+d*ig(gl_FragCoord.xy);float s=0.,w=1.;for(int i=0;i<28;i++){float z=texture2D(tDepth,u).x;s+=step(.99995,z)*w;w*=.955;u+=d;}
   float f=1.-smoothstep(0.,1.25,length((uSunUv-vUv)*vec2(1.5,1.)));gl_FragColor=vec4(s/16.*f*uOn);}`,{tA:t(),tDepth:this.common.tDepth,uSunUv:v2(),uOn:{value:0}});
  this.final=pass(POS+NOISE+`uniform sampler2D tC,tAO,tBloom,tRays;uniform vec3 uFogC,uSunC,uSunD;uniform vec2 uRes;uniform float uAO,uDens,uExp,uT,uHurt,uCam,uRain,uRayK,uSat;
   vec3 aces(vec3 c){c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.4329510)+.238081);return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c,0.,1.);}
   void main(){vec3 c=texture2D(tC,vUv).rgb;float z=texture2D(tDepth,vUv).x;vec3 p=vp(vUv);float dist=length(p);vec3 wd=mat3(uInvView)*(p/dist);
    if(z<.99999){
     if(uAO>0.)c*=mix(1.,texture2D(tAO,vUv).x,uAO*smoothstep(80.,20.,dist));
     float h=wd.y*dist,hf=exp(-max(uCam,0.)*.07)*(abs(h)>.01?(1.-exp(-h*.07))/(h*.07):1.);
     float f=1.-exp(-uDens*max(dist-5.,0.)*clamp(hf,0.,1.6));f=min(f,.97);
     float sd=max(dot(wd,uSunD),0.);vec3 fc=uFogC+uSunC*(pow(sd,6.)*.20+pow(sd,2.)*.045);
     c=mix(c,fc,f);}
    c+=texture2D(tRays,vUv).r*uSunC*uRayK;
    c+=texture2D(tBloom,vUv).rgb*.085;
    c*=uExp;vec2 q=vUv-.5;c*=1.-dot(q,q)*.55;
    c=aces(c);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,uSat);
    c=mix(c*vec3(.96,1.0,1.045),c*vec3(1.035,1.0,.955),smoothstep(.10,.65,l));
    c=mix(c,c*vec3(1.1,.45,.4),uHurt*dot(q,q)*2.4);
    c=mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));
    c+=(h21(gl_FragCoord.xy+fract(uT)*91.)-.5)/200.;gl_FragColor=vec4(c,1.);}`,
   {...this.common,tC:t(),tAO:t(),tBloom:t(),tRays:t(),uFogC:{value:new THREE.Color()},uSunC:{value:new THREE.Color()},uSunD:{value:new THREE.Vector3()},uRes:v2(),uAO:{value:1},uDens:{value:.01},uExp:{value:1},uT:{value:0},uHurt:{value:0},uCam:{value:1.7},uRain:{value:0},uRayK:{value:.5},uSat:{value:1.06}});
  this.t={};
 }
 size(w,h,{samples=4,ao=true,rays=true,bloom=5}={}){
  for(const k in this.t)[].concat(this.t[k]).forEach(x=>x.dispose());
  const H=THREE.HalfFloatType,o={type:H,depthBuffer:false,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,generateMipmaps:false};
  const main=new THREE.WebGLRenderTarget(w,h,{type:H,samples,depthBuffer:true,generateMipmaps:false});main.depthTexture=new THREE.DepthTexture(w,h,THREE.UnsignedIntType);
  const hw=Math.max(2,w>>1),hh=Math.max(2,h>>1);this.w=w;this.h=h;this.opt={ao,rays};
  this.t={main,a:new THREE.WebGLRenderTarget(hw,hh,o),b:new THREE.WebGLRenderTarget(hw,hh,o),ray:new THREE.WebGLRenderTarget(Math.max(2,w>>2),Math.max(2,h>>2),o),d:[],u:[]};
  let x=hw,y=hh;for(let i=0;i<bloom&&x>8&&y>8;i++){this.t.d.push(new THREE.WebGLRenderTarget(x,y,o));this.t.u.push(new THREE.WebGLRenderTarget(x,y,o));x>>=1;y>>=1;}
 }
 run(m,target){this.q.material=m;this.r.setRenderTarget(target);this.r.render(this.sc,this.cam);}
 render(scene,camera,sunVisible){
  const t=this.t,r=this.r,c=this.common;r.setRenderTarget(t.main);r.clear();r.render(scene,camera);
  this.calls=r.info.render.calls;this.tris=r.info.render.triangles;
  c.tDepth.value=t.main.depthTexture;c.uProj.value.copy(camera.projectionMatrix);c.uInv.value.copy(camera.projectionMatrixInverse);c.uInvView.value.copy(camera.matrixWorld);
  const F=this.final.uniforms;
  if(this.opt.ao){this.ao.uniforms.uRes.value.set(t.a.width,t.a.height);this.run(this.ao,t.a);const B=this.aoBlur.uniforms;B.tA.value=t.a.texture;B.uPx.value.set(1/t.a.width,0);this.run(this.aoBlur,t.b);B.tA.value=t.b.texture;B.uPx.value.set(0,1/t.a.height);this.run(this.aoBlur,t.a);F.tAO.value=t.a.texture;}
  F.uAO.value=this.opt.ao?1:0;
  let src=t.main.texture,pw=this.w,ph=this.h;
  t.d.forEach((d,i)=>{const m=i?this.down:this.bright;m.uniforms.tA.value=src;m.uniforms.uPx.value.set(.5/pw,.5/ph);if(i)m.uniforms.uPx.value.multiplyScalar(2);this.run(m,d);src=d.texture;pw=d.width;ph=d.height;});
  for(let i=t.d.length-2;i>=0;i--){const U=this.up.uniforms,a=i===t.d.length-2?t.d[i+1]:t.u[i+1];U.tA.value=a.texture;U.tB.value=t.d[i].texture;U.uPx.value.set(1/a.width,1/a.height);this.run(this.up,t.u[i]);}
  F.tBloom.value=(t.d.length>1?t.u[0]:t.d[0]).texture;
  const R=this.rays.uniforms;R.uOn.value=this.opt.rays?sunVisible.on:0;R.uSunUv.value.set(sunVisible.x,sunVisible.y);this.run(this.rays,t.ray);F.tRays.value=t.ray.texture;
  F.tC.value=t.main.texture;F.uRes.value.set(this.w,this.h);this.run(this.final,null);
 }
}
