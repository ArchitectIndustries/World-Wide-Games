// Arcane Sanctum: sky, sea of cloud, drifting petals and living materials around the
// Blender stage. Visual only; collision stays in sanctum-layout.js.
import * as THREE from 'three';

const SUN = new THREE.Vector3(-.52, .17, -.84).normalize();

function noiseTexture(n = 256) {
  // Tileable fractal value noise, one seed, two independent channels.
  let seed = 90210;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const out = new Uint8Array(n * n * 4);
  for (let ch = 0; ch < 2; ch++) {
    const acc = new Float32Array(n * n);
    let amp = 1, total = 0;
    for (let cells = 4; cells <= 64; cells *= 2, amp *= .55) {
      const g = Float32Array.from({length: cells * cells}, rnd), k = cells / n;
      total += amp;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const fx = x * k, fy = y * k, ix = Math.floor(fx), iy = Math.floor(fy);
        let u = fx - ix, v = fy - iy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
        const a = g[iy * cells + ix], b = g[iy * cells + (ix + 1) % cells], c = g[((iy + 1) % cells) * cells + ix], d = g[((iy + 1) % cells) * cells + (ix + 1) % cells];
        acc[y * n + x] += amp * ((a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v);
      }
    }
    for (let i = 0; i < acc.length; i++) { out[i * 4 + ch] = 255 * acc[i] / total; out[i * 4 + 3] = 255; }
  }
  const t = new THREE.DataTexture(out, n, n);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

const SKY_GLSL = `uniform vec3 uSun; uniform sampler2D tNoise; uniform float uTime;
vec3 skyColor(vec3 d){
  float h=d.y, s=max(dot(d,uSun),0.);
  vec3 c=mix(vec3(.50,.20,.34),vec3(.20,.10,.38),smoothstep(0.,.22,h));
  c=mix(c,vec3(.035,.035,.155),smoothstep(.16,.72,h));
  c=mix(c,vec3(.34,.17,.38),smoothstep(0.,-.16,h));
  float low=1.-smoothstep(-.05,.36,abs(h));
  c+=vec3(1.0,.42,.16)*pow(s,5.)*.60*low+vec3(1.,.62,.34)*pow(s,42.)*.8+vec3(1.3,.95,.62)*pow(s,900.)*3.;
  return c; }`;

export function createSanctumSky() {
  const noise = noiseTexture(), time = {value: 0}, group = new THREE.Group();
  const uniforms = {uSun: {value: SUN}, tNoise: {value: noise}, uTime: time};
  const dome = new THREE.Mesh(new THREE.SphereGeometry(260, 48, 24), new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, fog: false, uniforms,
    vertexShader: 'varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 vP; ${SKY_GLSL}
float star(vec3 d){ vec3 p=d*150., i=floor(p), f=fract(p)-.5; float r=fract(sin(dot(i,vec3(127.1,311.7,74.7)))*43758.5453); return step(.993,r)*smoothstep(.34,.0,length(f))*(.5+.5*sin(uTime*2.+r*900.)); }
void main(){ vec3 d=normalize(vP), c=skyColor(d);
  float up=smoothstep(.02,.5,d.y); vec2 q=d.xz/(d.y+.45);
  float n=texture2D(tNoise,q*.22+uTime*.0006).r, m=texture2D(tNoise,q*.55-uTime*.001).g;
  float neb=smoothstep(.50,.74,n*.62+m*.42)*up;
  c+=neb*mix(vec3(.46,.12,.52),vec3(.08,.34,.62),smoothstep(.35,.65,m))*.62;
  vec2 k=vec2(atan(d.x,-d.z)*1.6,d.y*7.);
  float cir=smoothstep(.50,.78,texture2D(tNoise,k*vec2(.5,.30)+vec2(uTime*.0016,0.)).r)*(1.-smoothstep(.05,.42,d.y))*smoothstep(-.06,.05,d.y);
  c=mix(c,mix(vec3(.52,.26,.44),vec3(1.25,.66,.40),pow(max(dot(d,uSun),0.),3.)),cir*.72);
  c+=star(d)*up*vec3(1.,.94,1.2)*1.5;
  gl_FragColor=vec4(c,1.); 
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`}));
  dome.name = 'Sanctum_Sky';
  group.add(dome);
  // Two drifting cloud decks beneath the isles; parallax comes from their real heights.
  const deck = (y, scale, speed, cover, dim) => {
    const m = new THREE.Mesh(new THREE.CircleGeometry(250, 64).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({transparent: true, depthWrite: false, fog: false,
      uniforms: {...uniforms, uS: {value: scale}, uV: {value: speed}, uC: {value: cover}, uD: {value: dim}},
      vertexShader: 'varying vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
      fragmentShader: `varying vec3 vW; uniform float uS,uV,uC,uD; ${SKY_GLSL}
void main(){ vec2 p=vW.xz*uS; vec2 t=vec2(uTime*uV,uTime*uV*.4);
  float a=texture2D(tNoise,p+t).r, b=texture2D(tNoise,p*2.7-t*1.6).g, f=texture2D(tNoise,p*6.1+t*2.).r;
  float n=a*.58+b*.29+f*.13, k=smoothstep(uC,uC+.20,n);
  float n2=texture2D(tNoise,p+t+uSun.xz*.022).r*.58+b*.29+f*.13;
  float lit=clamp((n-n2)*5.+.46,0.,1.);
  vec3 d=normalize(vW-cameraPosition); float s=pow(max(dot(normalize(vec3(d.x,0.,d.z)),normalize(vec3(uSun.x,0.,uSun.z))),0.),3.);
  vec3 c=mix(vec3(.17,.11,.34),mix(vec3(.70,.46,.72),vec3(1.5,.82,.52),s),lit)*uD;
  float far=smoothstep(70.,235.,length(vW.xz)); c=mix(c,skyColor(normalize(vec3(d.x,.01,d.z))),far);
  gl_FragColor=vec4(c,k*(1.-smoothstep(215.,248.,length(vW.xz))*.6));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`}));
    m.position.y = y;
    m.renderOrder = -5 + (y > -20 ? 1 : 0);
    group.add(m);
  };
  deck(-30, .0042, .0016, .30, .62);
  deck(-15, .0066, .0030, .47, 1);
  return {group, time, noise, sun: SUN};
}

// One prefiltered probe of the sky plus soft studio panels gives armour and marble
// something to reflect; without it every metal on the fighters renders black.
export function skyProbe(renderer, sky) {
  const s = new THREE.Scene(), parent = sky.group.parent;
  s.add(sky.group);
  const panel = (x, y, z, w, h, color) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({color, side: THREE.DoubleSide}));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(40, 62, 60, 62, 44, new THREE.Color(3.6, 3.2, 2.9));
  panel(-70, 26, 34, 30, 60, new THREE.Color(1.5, 1.2, 2.3));
  panel(66, 20, -40, 24, 54, new THREE.Color(1.1, 1.6, 2.5));
  const pm = new THREE.PMREMGenerator(renderer), tm = renderer.toneMapping;
  renderer.toneMapping = THREE.NoToneMapping;
  const target = pm.fromScene(s, .02, 1, 600);
  renderer.toneMapping = tm;
  pm.dispose();
  s.traverse((o) => { if (o.geometry?.type === 'PlaneGeometry') { o.geometry.dispose(); o.material.dispose(); } });
  (parent ?? s).add(sky.group);
  return target.texture;
}

function patch(material, time, key, vertex, fragment, head = '') {
  material.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = time;
    sh.vertexShader = 'uniform float uTime; varying vec2 vFlow;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\nvFlow=uv;\n${vertex}`);
    sh.fragmentShader = `uniform float uTime; varying vec2 vFlow;\n${head}\n` + sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${fragment}`);
  };
  material.customProgramCacheKey = () => 'sanctum-' + key;
  material.defines = {...material.defines, USE_UV: ''};
  material.needsUpdate = true;
}

// Bring the exported Blender materials to life: energy runs along the conduits, banners
// and blossom move with the wind, and the gate opens onto a turning starfield.
export function dressSanctum(root, sky, quality) {
  const {time, noise} = sky, seen = new Set(), hooks = {pads: null, veil: null};
  root.traverse((o) => {
    if (!o.isMesh) return;
    const m = o.material, n = m.name;
    if (/Pad_Runes/.test(o.name)) hooks.pads = o;
    if (/^SAN_Portal/.test(n)) {
      o.material = new THREE.ShaderMaterial({transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {uTime: time, tNoise: {value: noise}, uOpen: {value: 1}},
        vertexShader: 'varying vec2 vUv; void main(){ vUv=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
        fragmentShader: `varying vec2 vUv; uniform float uTime,uOpen; uniform sampler2D tNoise;
void main(){ float r=length(vUv), a=atan(vUv.y,vUv.x); float tw=a+1.9/(r+.18)-uTime*.55;
  vec2 p=vec2(cos(tw),sin(tw))*r;
  float n=texture2D(tNoise,p*.34+uTime*.012).r, m=texture2D(tNoise,p*.95-uTime*.02).g;
  float arm=smoothstep(.44,.80,n*.6+m*.5);
  vec3 c=mix(vec3(.03,.03,.16),vec3(.28,.14,.92),smoothstep(.1,.95,r)); c+=arm*mix(vec3(.15,.75,1.5),vec3(1.1,.32,1.3),m)*(1.15-r*.45);
  c+=vec3(.55,.85,1.6)*pow(smoothstep(.72,1.,r),3.)*1.5+vec3(.8,.9,1.5)*exp(-r*r*16.)*1.1;
  gl_FragColor=vec4(c*uOpen,smoothstep(1.,.985,r)*.96);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`});
      hooks.veil = o;
      return;
    }
    if (/Water_Veil/.test(n)) { o.material = waterMaterial(sky); return; }
    if (seen.has(m)) return;
    seen.add(m);
    m.envMapIntensity = /Gold|Inlay/.test(n) ? 1.35 : .55;
    if (/Floor$/.test(n)) { m.color.multiplyScalar(.74); m.envMapIntensity = .3; }  // keep the ground a step darker than the cast
    for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = quality === 'low' ? 2 : 8;
    if (/Energy$/.test(n) && !/Pad/.test(n)) patch(m, time, 'energy', '', 'float fl=.55+.75*pow(.5+.5*sin(vFlow.x*3.2-uTime*2.6),6.); totalEmissiveRadiance*=fl;');
    if (/Flame/.test(n)) { m.side = THREE.DoubleSide; patch(m, time, 'flame', 'float fk=max(0.,position.y-1.3); transformed.x+=sin(uTime*9.+position.y*9.+position.x)*.13*fk; transformed.z+=cos(uTime*7.3+position.y*8.+position.z)*.13*fk; transformed.y+=fk*.28*sin(uTime*11.+position.x*3.);', 'totalEmissiveRadiance*=.85+.3*sin(uTime*13.+vFlow.x*5.);'); }
    if (/Banner/.test(n)) { m.side = THREE.DoubleSide; m.emissive.setRGB(.16, .12, .2); m.emissiveMap = m.map; patch(m, time, 'banner', 'float sw=1.-vFlow.y; transformed+=normal*(sin(uTime*1.7+vFlow.y*6.+position.x)*.17+.05*sin(uTime*4.3+vFlow.x*9.))*sw;', ''); }
    if (/Blossom/.test(n)) { m.side = THREE.DoubleSide; m.emissive.setRGB(.22, .09, .17); m.emissiveMap = m.map; m.shadowSide = THREE.DoubleSide; patch(m, time, 'blossom', 'transformed+=vec3(sin(uTime*1.3+position.y*1.1+position.x),.4*sin(uTime*2.1+position.z*2.),cos(uTime*1.1+position.x*1.3))*.05;', ''); }
    if (/Crystal/.test(n)) { m.flatShading = true; m.envMapIntensity = 1.5; }
  });
  return hooks;
}

function waterMaterial(sky) {
  return new THREE.ShaderMaterial({transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {uTime: sky.time, tNoise: {value: sky.noise}},
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 vUv; uniform float uTime; uniform sampler2D tNoise;
void main(){ float n=texture2D(tNoise,vec2(vUv.x*.5,vUv.y*.35+uTime*.11)).r; float e=smoothstep(0.,.18,vUv.x)*smoothstep(1.,.82,vUv.x);
  gl_FragColor=vec4(mix(vec3(.42,.42,.78),vec3(1.05,.95,1.15),smoothstep(.4,.7,n)),e*smoothstep(0.,.55,vUv.y)*(.35+.6*n));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`});
}

// Petals and motes: one instanced draw each, positions computed entirely in the shader.
export function createDrift(sky, count) {
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  let s = 77;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  geo.setAttribute('seed', new THREE.InstancedBufferAttribute(Float32Array.from({length: count * 4}, rnd), 4));
  geo.instanceCount = count;
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {uTime: sky.time},
    vertexShader: `attribute vec4 seed; uniform float uTime; varying vec2 vQ; varying float vMote,vA;
void main(){ vQ=position.xy*2.; vMote=step(.72,seed.w); float sp=mix(.35+.5*seed.x,-.12,vMote), life=fract(seed.y+uTime*sp*.075);
  vec3 c=vec3((seed.x-.5)*40.,mix(11.,-1.5,life),(seed.z-.5)*40.-5.); c.x+=sin(uTime*.5+seed.w*40.)*1.6+life*5.; c.z+=cos(uTime*.37+seed.x*30.)*1.3;
  float a=uTime*(1.+seed.z*2.)+seed.w*50.; vA=smoothstep(0.,.08,life)*smoothstep(1.,.86,life);
  vec4 mv;
  if(vMote>.5){ mv=viewMatrix*vec4(c,1.); mv.xy+=position.xy*.09; vA*=.5+.5*sin(a*1.7); }
  else { vec3 p=position*vec3(.16,.11,.1); p.yz=mat2(cos(a),-sin(a),sin(a),cos(a))*p.yz; p.xz=mat2(cos(a*.7),-sin(a*.7),sin(a*.7),cos(a*.7))*p.xz; mv=viewMatrix*vec4(c+p,1.); }
  gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `varying vec2 vQ; varying float vMote,vA;
void main(){ float r=length(vQ); vec3 c=mix(mix(vec3(.95,.36,.62),vec3(1.,.72,.84),vQ.x*.5+.5),vec3(.9,1.5,2.6),vMote); float a=mix(step(r,.95-.25*vQ.x*vQ.x),exp(-r*r*5.),vMote)*vA;
  if(a<.02)discard; gl_FragColor=vec4(c,a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`}));
  m.frustumCulled = false;
  m.name = 'Sanctum_Drift';
  return m;
}
