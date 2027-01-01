// Nexus Fighters: Convergence. Cinematic frame pipeline, original Architect Industries code.
// Scene -> multisampled HDR target -> bloom pyramid -> filmic grade. "low" quality keeps
// the direct path so weak devices pay nothing. Rendering only; never touches match state.
import * as THREE from 'three';

const VERT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';

// 13-tap downsample. The first level weights by inverse brightness so single hot
// pixels (sparks, blade edges) do not flicker, and keeps only light above the knee.
const DOWN = `varying vec2 vUv; uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uFirst;
vec3 s(vec2 o){ return min(texture2D(tSrc, vUv + o * uTexel).rgb, vec3(24.)); }
float w(vec3 c){ return mix(1., 1. / (1. + max(c.r, max(c.g, c.b))), uFirst); }
void main(){
  vec3 a=s(vec2(-2.,2.)),b=s(vec2(0.,2.)),c=s(vec2(2.,2.)),d=s(vec2(-2.,0.)),e=s(vec2(0.)),f=s(vec2(2.,0.)),
       g=s(vec2(-2.,-2.)),h=s(vec2(0.,-2.)),i=s(vec2(2.,-2.)),j=s(vec2(-1.,1.)),k=s(vec2(1.,1.)),l=s(vec2(-1.,-1.)),m=s(vec2(1.,-1.));
  vec3 q0=(j+k+l+m)*.25,q1=(a+b+d+e)*.25,q2=(b+c+e+f)*.25,q3=(d+e+g+h)*.25,q4=(e+f+h+i)*.25;
  float w0=w(q0)*.5,w1=w(q1)*.125,w2=w(q2)*.125,w3=w(q3)*.125,w4=w(q4)*.125;
  vec3 o=(q0*w0+q1*w1+q2*w2+q3*w3+q4*w4)/(w0+w1+w2+w3+w4);
  if(uFirst>.5){ float y=max(o.r,max(o.g,o.b)); float k2=clamp(y-.82,0.,.7); k2=k2*k2/1.4; o*=max(k2,y-1.17)/max(y,1e-4); }
  gl_FragColor=vec4(max(o,0.),1.);
}`;
const UP = `varying vec2 vUv; uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uGain;
void main(){ vec3 c=texture2D(tSrc,vUv).rgb*4.;
  c+=(texture2D(tSrc,vUv+vec2(uTexel.x,0.)).rgb+texture2D(tSrc,vUv-vec2(uTexel.x,0.)).rgb+texture2D(tSrc,vUv+vec2(0.,uTexel.y)).rgb+texture2D(tSrc,vUv-vec2(0.,uTexel.y)).rgb)*2.;
  c+=texture2D(tSrc,vUv+uTexel).rgb+texture2D(tSrc,vUv-uTexel).rgb+texture2D(tSrc,vUv+vec2(uTexel.x,-uTexel.y)).rgb+texture2D(tSrc,vUv+vec2(-uTexel.x,uTexel.y)).rgb;
  gl_FragColor=vec4(c/16.*uGain,1.); }`;
// The tone curve compresses peaks toward white late, so magic keeps its hue.
const GRADE = `varying vec2 vUv; uniform sampler2D tScene, tBloom; uniform float uBloom, uExposure, uTime, uSplit, uVignette, uSaturation, uContrast;
uniform vec3 uShadow, uHighlight, uFlash;
vec3 tone(vec3 c){
  float p=max(c.r,max(c.g,c.b)); const float s=.74;
  if(p>s){ float d=1.-s, n=1.-d*d/(p+d-s); c*=n/p; c=mix(c,vec3(n),1.-1./(.13*(p-n)+1.)); }
  return c; }
void main(){
  vec2 q=vUv-.5; vec2 off=q*dot(q,q)*uSplit;
  vec3 c=uSplit>.0001?vec3(texture2D(tScene,vUv+off).r,texture2D(tScene,vUv).g,texture2D(tScene,vUv-off).b):texture2D(tScene,vUv).rgb;
  c+=texture2D(tBloom,vUv).rgb*uBloom+uFlash;
  c*=uExposure*mix(1.,1.-smoothstep(.12,.62,dot(q,q)*1.35),uVignette);
  float y=dot(c,vec3(.2126,.7152,.0722));
  c=max(mix(vec3(y),c,uSaturation),0.);
  c*=mix(uShadow,uHighlight,smoothstep(0.,.75,y));
  c=.18*pow(c/.18,vec3(uContrast));
  c=tone(c);
  c=mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));
  c+=(fract(sin(dot(gl_FragCoord.xy+fract(uTime)*61.,vec2(12.9898,78.233)))*43758.5453)-.5)/190.;
  gl_FragColor=vec4(c,1.);
}`;

export function createPipeline(renderer) {
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  quad.frustumCulled = false;
  const stage = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  stage.add(quad);
  const mat = (frag, uniforms, extra = {}) => new THREE.ShaderMaterial({vertexShader: VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...extra});
  const down = mat(DOWN, {tSrc: {value: null}, uTexel: {value: new THREE.Vector2()}, uFirst: {value: 0}});
  const up = mat(UP, {tSrc: {value: null}, uTexel: {value: new THREE.Vector2()}, uGain: {value: 1}}, {blending: THREE.AdditiveBlending, transparent: true});
  const grade = mat(GRADE, {tScene: {value: null}, tBloom: {value: null}, uBloom: {value: .62}, uExposure: {value: 1}, uTime: {value: 0}, uSplit: {value: 0},
    uVignette: {value: .8}, uSaturation: {value: 1.12}, uContrast: {value: 1.08}, uShadow: {value: new THREE.Color(.95, .95, 1.08)}, uHighlight: {value: new THREE.Color(1.03, 1, .96)}, uFlash: {value: new THREE.Color(0, 0, 0)}});
  let hdr = null, mips = [], active = false, tier = '';
  const supported = () => renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');

  function release() { hdr?.dispose(); for (const m of mips) m.dispose(); hdr = null; mips = []; }
  function allocate() {
    release();
    if (!active) return;
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    const w = Math.max(2, size.x), h = Math.max(2, size.y);
    hdr = new THREE.WebGLRenderTarget(w, h, {type: THREE.HalfFloatType, samples: 4});
    let mw = w >> 1, mh = h >> 1;
    for (let i = 0; i < (tier === 'high' ? 6 : 5) && mw > 3 && mh > 3; i++, mw >>= 1, mh >>= 1) {
      mips.push(new THREE.WebGLRenderTarget(mw, mh, {type: THREE.HalfFloatType, depthBuffer: false}));
    }
  }
  function pass(material, target, clear = true) {
    quad.material = material;
    renderer.setRenderTarget(target);
    renderer.autoClear = clear;
    renderer.render(stage, cam);
  }
  return {
    grade: grade.uniforms,
    get active() { return active; },
    setQuality(q) { tier = q; active = q !== 'low' && supported(); allocate(); },
    resize: allocate,
    release,
    render(scene, camera, time) {
      if (!active) { renderer.setRenderTarget(null); renderer.render(scene, camera); return renderer.info.render; }
      const auto = renderer.autoClear, tm = renderer.toneMapping;
      renderer.toneMapping = THREE.NoToneMapping;
      renderer.setRenderTarget(hdr);
      renderer.autoClear = true;
      renderer.render(scene, camera);
      const stats = {calls: renderer.info.render.calls, triangles: renderer.info.render.triangles};
      let src = hdr;
      mips.forEach((m, i) => {
        down.uniforms.tSrc.value = src.texture;
        down.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
        down.uniforms.uFirst.value = i === 0 ? 1 : 0;
        pass(down, m);
        src = m;
      });
      for (let i = mips.length - 1; i > 0; i--) {
        up.uniforms.tSrc.value = mips[i].texture;
        up.uniforms.uTexel.value.set(1 / mips[i].width, 1 / mips[i].height);
        up.uniforms.uGain.value = .78;
        pass(up, mips[i - 1], false);
      }
      grade.uniforms.tScene.value = hdr.texture;
      grade.uniforms.tBloom.value = mips[0]?.texture ?? null;
      grade.uniforms.uTime.value = time;
      pass(grade, null);
      renderer.autoClear = auto;
      renderer.toneMapping = tm;
      return stats;
    },
  };
}
