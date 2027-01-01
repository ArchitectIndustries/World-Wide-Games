// Nexus Fighters: Convergence combat effects. Original Architect Industries code.
// Everything is pooled and procedural: one instanced draw per particle blend mode, and a
// small set of shader meshes for blades, shockwaves, impacts, beams and barriers.
// Visual only. Callers pass simulation events in; nothing here feeds back.
import * as THREE from 'three';

const TAIL = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n';
const HASH = `float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }`;

const GLOW = 0, STREAK = 1, SMOKE = 2, CHIP = 3;

class Particles {
  constructor(count, additive) {
    this.n = count;
    this.next = 0;
    this.p = Array.from({length: count}, () => ({life: 0}));
    const g = this.geo = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    const at = (name, size) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(count * size), size); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; };
    this.pos = at('iPos', 3); this.vel = at('iVel', 3); this.col = at('iCol', 3); this.prm = at('iPrm', 4);
    g.instanceCount = 0;
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
      vertexShader: `attribute vec3 iPos,iVel,iCol; attribute vec4 iPrm; varying vec2 vQ; varying vec3 vC; varying vec3 vP;
void main(){ vQ=position.xy; vC=iCol; vP=iPrm.yzw; vec4 mv=viewMatrix*vec4(iPos,1.); float s=iPrm.x;
  if(iPrm.z>.5&&iPrm.z<1.5){ vec2 d=(viewMatrix*vec4(iVel,0.)).xy; float l=length(d); d=l>.001?d/l:vec2(0.,1.); float len=s*(1.+l*.34); mv.xy+=d*position.y*len+vec2(-d.y,d.x)*position.x*s*.26; }
  else { float c=cos(iPrm.w),n=sin(iPrm.w); mv.xy+=mat2(c,n,-n,c)*position.xy*s; }
  gl_Position=projectionMatrix*mv; }`,
      fragmentShader: `varying vec2 vQ; varying vec3 vC; varying vec3 vP; ${HASH}
void main(){ float k=vP.x, r=length(vQ), a; vec3 c=vC;
  if(vP.y<.5){ a=exp(-r*r*4.2)-.015; c+=vec3(.7)*exp(-r*r*22.); }
  else if(vP.y<1.5){ a=(1.-smoothstep(.1,1.,abs(vQ.x)))*smoothstep(-1.,.75,vQ.y)*smoothstep(1.,.8,vQ.y); c+=vec3(.9)*a*a*step(.45,vQ.y+.4*a); }
  else if(vP.y<2.5){ float n=vn(vQ*2.2+vP.z*3.)*.65+vn(vQ*5.1-vP.z)*.35; a=smoothstep(1.,.2,r+(n-.5)*.9)*n*.9; c*=.7+.5*vQ.y; }
  else { a=step(max(abs(vQ.x)+abs(vQ.y)*.35,abs(vQ.y)),.72); c*=.75+.4*vQ.y; }
  a*=k; if(a<.004)discard; gl_FragColor=vec4(c,a);${TAIL}}`}));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = additive ? 6 : 5;
  }
  add(o) { this.next = (this.next + 1) % this.n; Object.assign(this.p[this.next], {vx: 0, vy: 0, vz: 0, grav: 0, drag: 0, grow: 0, type: GLOW, rot: Math.random() * 6.28, spin: 0, floor: -99, fade: 1}, o, {max: o.life}); }
  update(dt) {
    let i = 0;
    for (const q of this.p) {
      if (q.life <= 0) continue;
      q.life -= dt;
      if (q.life <= 0) continue;
      const d = Math.exp(-q.drag * dt);
      q.vx *= d; q.vz *= d; q.vy = q.vy * d - q.grav * dt;
      q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt;
      if (q.y < q.floor) { q.y = q.floor; q.vy *= -.35; q.vx *= .6; q.vz *= .6; }
      q.rot += q.spin * dt;
      const k = q.life / q.max;
      this.pos.array.set([q.x, q.y, q.z], i * 3);
      this.vel.array.set([q.vx, q.vy, q.vz], i * 3);
      this.col.array.set([q.r, q.g, q.b], i * 3);
      this.prm.array.set([q.size * (1 + q.grow * (1 - k)), (q.type === SMOKE ? Math.sin(Math.min(1, k * 1.15) * 3.14159 * .5) * k : Math.min(1, k * 1.8)) * q.fade, q.type, q.rot], i * 4);
      i++;
    }
    this.geo.instanceCount = i;
    if (i) for (const a of [this.pos, this.vel, this.col, this.prm]) { a.clearUpdateRanges(); a.addUpdateRange(0, i * a.itemSize); a.needsUpdate = true; }
    this.mesh.visible = i > 0;
  }
  clear() { for (const q of this.p) q.life = 0; this.geo.instanceCount = 0; this.mesh.visible = false; }
}

const shader = (frag, extra = {}) => new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, forceSinglePass: true,
  uniforms: {uColor: {value: new THREE.Color()}, uK: {value: 0}, uSeed: {value: 0}, uGain: {value: 1}, uWide: {value: 0}},
  vertexShader: 'varying vec2 vUv; varying vec3 vN,vV; void main(){ vUv=uv; vec4 mv=modelViewMatrix*vec4(position,1.); vN=normalize(normalMatrix*normal); vV=normalize(-mv.xyz); gl_Position=projectionMatrix*mv; }',
  fragmentShader: `varying vec2 vUv; varying vec3 vN,vV; uniform vec3 uColor; uniform float uK,uSeed,uGain,uWide; ${HASH}\nvoid main(){ vec3 c=uColor; float a=0.;\n${frag}\na*=uGain; if(a<.003)discard; gl_FragColor=vec4(c,a);${TAIL}}`, ...extra});

// uK runs 0 to 1 over the life of each effect.
const FRAG = {
  // Blade arc: a white-hot leading edge that outruns a torn, cooling trail.
  slash: `float head=min(1.,uK*2.3), b=head-vUv.x; float tail=smoothstep(.95,0.,b)*step(0.,b); float v=vUv.y;
    float tear=vn(vec2(vUv.x*5.+uSeed,v*17.)); float edge=smoothstep(.52,1.,v);
    a=tail*smoothstep(uK*1.1-.25,1.,v*.55+tear*.6)*smoothstep(0.,.25,v)*(1.-smoothstep(.55,1.,uK));
    float core=pow(edge,3.)*tail+smoothstep(.10,0.,b)*step(0.,b)*v; c=mix(c*1.5,vec3(2.3,2.25,2.4),clamp(core,0.,1.)*.85); a=min(1.,a*(.6+core*1.4));`,
  // Ground shock: thin crest, dust-like inner falloff.
  ring: `vec2 q=vUv*2.-1.; float r=length(q), t=atan(q.y,q.x); float R=mix(.10,.93,1.-pow(1.-uK,2.6)); float n=vn(vec2(t*7.,uSeed+r*3.));
    float crest=exp(-pow((r-R)*(20.-9.*uK),2.)); float inner=smoothstep(R,R*.45,r)*0.+exp(-pow(max(0.,R-r)*5.,1.))*step(r,R)*.35*n;
    a=(crest+inner)*pow(1.-uK,1.3)*step(r,1.); c=mix(c,vec3(1.8),crest*.55*(1.-uK));`,
  // Fractured light left in the paving after a heavy landing.
  crack: `vec2 q=vUv*2.-1.; float r=length(q), t=atan(q.y,q.x); float m=0.;
    for(int i=0;i<9;i++){ float fi=float(i); float a0=fi*.698+h21(vec2(fi,uSeed))*.6; float w=a0+(vn(vec2(r*6.+fi*7.,uSeed))-.5)*.9*r; float d=abs(mod(t-w+3.14159,6.28318)-3.14159)*r; float L=.45+.5*h21(vec2(uSeed,fi)); m=max(m,smoothstep(.030*(1.-r/L)+.004,0.,d)*step(r,L)); }
    float open=min(1.,uK*9.); m*=step(r,open); a=m*pow(1.-uK,1.5)+exp(-r*r*9.)*.45*pow(1.-uK,4.); c=mix(c*1.6,vec3(2.),pow(1.-uK,6.)*.7);`,
  // Camera-facing impact: uneven spikes, white core and a fast thin ring.
  impact: `vec2 q=vUv*2.-1.; float r=length(q), t=atan(q.y,q.x); float s=pow(vn(vec2(t*3.2+uSeed*9.,uSeed)),2.)+.45*pow(abs(cos(t*2.+uSeed)),40.); float e=1.-pow(1.-uK,3.);
    float sp=smoothstep(.95*s+.12,0.,r/(.35+e*.75))*(1.-uK); float core=exp(-r*r*(18.+uK*60.))*(1.-uK); float rg=exp(-pow((r-.15-e*.75)*16.,2.))*pow(1.-uK,2.)*.8;
    a=clamp(sp*1.3+core*1.6+rg,0.,1.)*step(r,1.); c=mix(c*1.7,vec3(2.6,2.5,2.4),clamp(core*2.+sp*sp*1.2,0.,1.));`,
  // Ascension column.
  beam: `float y=vUv.y, n=vn(vec2(vUv.x*14.+y*3.+uSeed,y*5.-uK*16.))*.6+vn(vec2(vUv.x*30.-y*4.,y*12.-uK*30.))*.4; float f=pow(abs(dot(vN,vV)),1.4);
    a=f*smoothstep(.22,.8,n)*(1.-y)*smoothstep(0.,.06,uK)*pow(1.-uK,1.2); c=mix(c*1.4,vec3(2.2),smoothstep(.55,.9,n)*f*.8);`,
  // Guard barrier: hex lattice that lights toward the rim.
  barrier: `float f=1.-abs(dot(vN,vV)); vec2 g=vUv*vec2(26.,13.); g.x+=.5*mod(floor(g.y),2.); vec2 h=abs(fract(g)-.5); float hx=smoothstep(.40,.49,max(h.x,h.y*.87+h.x*.5));
    a=(pow(f,2.4)*.85+hx*(.10+.35*f)+uWide*hx*.5)*uK*smoothstep(-.05,.18,vUv.y); c=mix(c,vec3(1.6),pow(f,5.)*.6+uWide*.5);`,
  sigil: `vec2 q=vUv*2.-1.; float s=uSeed; q=mat2(cos(s),-sin(s),sin(s),cos(s))*q; float r=length(q), t=atan(q.y,q.x); float w=fwidth(r)*1.2+.006;
    #define RG(R,W) smoothstep(W+w,W,abs(r-R))
    float l=RG(.94,.012)+RG(.80,.007)+RG(.45,.008); l+=step(.82,r)*step(r,.92)*smoothstep(.3,.0,abs(fract(t*3.8197)-.5)-.12)*.7;
    float st=abs(mod(t+3.14159/4.,1.5708)-.7854); l+=smoothstep(.02,.0,abs(r*cos(st-.7854*0.)-.55+.0*r)-.004)*step(r,.80)*.8;
    a=clamp(l,0.,1.)*uK*step(r,1.)+exp(-r*r*3.)*.16*uK*step(r,1.); c*=1.5;`,
};

export function createVfx(scene, {intensity = () => 1, low = false} = {}) {
  const add = new Particles(low ? 360 : 900, true), smoke = new Particles(low ? 70 : 220, false);
  scene.add(add.mesh, smoke.mesh);
  const live = [], pools = {}, col = new THREE.Color();
  const plane = new THREE.PlaneGeometry(2, 2), ground = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
  const arcGeo = (span) => { // u = along the swing, v = radius
    const g = new THREE.BufferGeometry(), p = [], uv = [], ix = [], n = 30;
    for (let i = 0; i <= n; i++) { const a = span * (i / n - .5); for (let j = 0; j < 2; j++) { const r = j ? 1 : .42; p.push(Math.sin(a) * r, 0, Math.cos(a) * r); uv.push(i / n, j); } }
    for (let i = 0; i < n; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); g.computeVertexNormals();
    return g;
  };
  const geos = {slash: arcGeo(2.5), wide: arcGeo(4.9), ring: ground, crack: ground, impact: plane, beam: new THREE.CylinderGeometry(1, 1.15, 1, 40, 1, true).translate(0, .5, 0)};
  // One shared light answers the newest strong effect. It always exists, so the
  // number of lights never changes and no material recompiles mid-fight.
  const light = new THREE.PointLight(0xffffff, 0, 13, 1.8);
  scene.add(light);
  function spawn(kind, geo, life, color, gain = 1) {
    const pool = (pools[kind + geo] ||= []);
    let e = pool.pop();
    if (!e) {
      e = {m: new THREE.Mesh(geos[geo], shader(FRAG[kind], kind === 'crack' || kind === 'ring' ? {polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2} : {})), pool};
      e.m.renderOrder = kind === 'impact' ? 8 : 4;
      e.m.frustumCulled = false;
      scene.add(e.m);
    }
    Object.assign(e, {life, max: life, face: kind === 'impact', follow: null, tick: null});
    e.m.visible = true;
    e.m.rotation.set(0, 0, 0); e.m.scale.setScalar(1);
    const u = e.m.material.uniforms;
    u.uColor.value.set(color); u.uK.value = 0; u.uSeed.value = Math.random() * 10; u.uGain.value = gain * Math.min(1, .35 + intensity() * .9);
    live.push(e);
    return e;
  }
  const flash = (x, y, z, color, power) => { light.position.set(x, y, z); light.color.set(color); light.intensity = Math.max(light.intensity, power * intensity()); };
  const count = (n) => Math.round(n * Math.min(1.3, intensity() * 1.25) * (low ? .5 : 1));

  function burst(x, y, z, color, n = 16, speed = 6, size = .35, life = .45, gravity = true) {
    col.set(color);
    for (let i = count(n); i-- > 0;) {
      const a = Math.random() * 6.283, u = Math.random() * 2 - 1, r = Math.sqrt(1 - u * u), v = speed * (.35 + Math.random());
      const streak = gravity && Math.random() < .75, hot = .9 + Math.random() * 1.3;
      add.add({x, y, z, vx: Math.cos(a) * r * v, vy: u * v + (gravity ? 2 : 0), vz: Math.sin(a) * r * v, life: life * (.5 + Math.random() * .8), size: size * (streak ? .34 : .5) * (.6 + Math.random() * .8),
        r: col.r * hot, g: col.g * hot, b: col.b * hot, type: streak ? STREAK : GLOW, grav: gravity ? 13 : 0, drag: gravity ? 1.6 : 2.6, floor: .05});
    }
  }
  function dust(x, y, z, n = 6, speed = 2.2, size = .5, tint = '#b79fb4') {
    col.set(tint);
    for (let i = count(n); i-- > 0;) {
      const a = Math.random() * 6.283, v = speed * (.5 + Math.random() * .7), g = .75 + Math.random() * .4;
      smoke.add({x: x + Math.cos(a) * .2, y: y + .1, z: z + Math.sin(a) * .2, vx: Math.cos(a) * v, vy: .5 + Math.random() * .8, vz: Math.sin(a) * v, life: .45 + Math.random() * .5, size: size * (.5 + Math.random() * .7), grow: 1.5, drag: 3.4, r: col.r * g, g: col.g * g, b: col.b * g, type: SMOKE, spin: Math.random() - .5, fade: .5});
    }
  }
  function chips(x, y, z, color, n = 12, speed = 5) {
    col.set(color);
    for (let i = count(n); i-- > 0;) {
      const a = Math.random() * 6.283, v = speed * (.4 + Math.random()), g = .5 + Math.random() * .8;
      smoke.add({x, y, z, vx: Math.cos(a) * v, vy: 2 + Math.random() * speed, vz: Math.sin(a) * v, life: .7 + Math.random() * .6, size: .05 + Math.random() * .1, grav: 17, r: col.r * g, g: col.g * g, b: col.b * g, type: CHIP, spin: 12 * (Math.random() - .5), floor: .05});
    }
  }
  function ring(x, y, z, color, r0, r1, life = .45) {
    const inward = r1 < r0, e = spawn('ring', 'ring', life, color, .95);
    e.m.position.set(x, y + .06, z); e.m.scale.setScalar(Math.max(r0, r1) * 1.08);
    if (inward) e.tick = (q, k) => { q.m.material.uniforms.uK.value = (1 - k) * .8; };
  }
  function crack(x, y, z, color, r, life = 1.1) { const e = spawn('crack', 'crack', life, color); e.m.position.set(x, y + .035, z); e.m.scale.setScalar(r); e.m.rotation.y = Math.random() * 6.28; }
  function impact(x, y, z, color, size = 1, life = .2) { const e = spawn('impact', 'impact', life, color); e.m.position.set(x, y, z); e.m.scale.setScalar(size); flash(x, y + .4, z, color, 26 * size); }
  function beam(x, y, z, color, life = 1.2) {
    for (const [r, h, t] of [[1.25, 15, life], [.62, 17, life * .8]]) { const e = spawn('beam', 'beam', t, color, r < 1 ? 1 : .8); e.m.position.set(x, y, z); e.tick = (q, k) => q.m.scale.set(r * (1 + k * .7), h, r * (1 + k * .7)); e.m.scale.set(r, h, r); }
    flash(x, y + 2, z, color, 90);
  }
  const TILT = {L1: .30, L2: -.34, L3: 1.15, H: -1.0, A: .75, S: .12};
  function slash(f, color, reach, move, wide) {
    const e = spawn('slash', wide ? 'wide' : 'slash', wide ? .30 : .24, color);
    const t = TILT[move.replace(/^A(?=.)/, '')] ?? .2;
    e.m.position.set(f.x, f.y + 1.1, f.z);
    e.m.rotation.order = 'YZX';
    e.m.rotation.set(-.08, f.facing, t);
    const flip = move === 'L2' || move === 'H' ? -1 : 1;
    e.m.scale.set((reach + .35) * flip, 1, reach + .35);
    e.follow = f; // the arc stays with the body through a lunge
  }
  function trail(x, y, z, color, n = 1, size = .3) { burst(x, y, z, color, n, .7, size, .34, false); }
  function embers(x, y, z, color, n = 1, r = .5) {
    col.set(color);
    for (let i = count(n); i-- > 0;) { const a = Math.random() * 6.283, d = r * Math.sqrt(Math.random()), q = Math.random() < .45; add.add({x: x + Math.cos(a) * d, y: y + Math.random() * 1.6, z: z + Math.sin(a) * d, vx: Math.cos(a + 1.5) * .8, vy: 1.3 + Math.random() * 1.9, vz: Math.sin(a + 1.5) * .8, life: .4 + Math.random() * .55, size: q ? .10 : .06 + Math.random() * .09, r: col.r * 1.7, g: col.g * 1.7, b: col.b * 1.7, type: q ? STREAK : GLOW, drag: .5}); }
  }
  return {
    burst, dust, chips, ring, crack, impact, beam, slash, trail, embers, flash,
    barrier(color) { const m = new THREE.Mesh(new THREE.SphereGeometry(1.28, 40, 24), shader(FRAG.barrier, {side: THREE.FrontSide})); m.material.uniforms.uColor.value.set(color); m.position.y = 1.02; m.visible = false; m.renderOrder = 4; return m; },
    sigil(color, r) { const m = new THREE.Mesh(ground, shader(FRAG.sigil, {polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1})); m.material.uniforms.uColor.value.set(color); m.scale.setScalar(r); m.position.y = .04; m.renderOrder = 3; return m; },
    update(dt, camera) {
      add.update(dt); smoke.update(dt);
      light.intensity *= Math.exp(-dt * 9);
      for (let i = live.length - 1; i >= 0; i--) {
        const e = live[i];
        e.life -= dt;
        const k = Math.min(1, 1 - e.life / e.max);
        e.m.material.uniforms.uK.value = k;
        if (e.follow) e.m.position.set(e.follow.x, e.follow.y + 1.1, e.follow.z);
        if (e.face) e.m.quaternion.copy(camera.quaternion);
        e.tick?.(e, k);
        if (e.life <= 0) { e.m.visible = false; live.splice(i, 1); e.pool.push(e); }
      }
    },
    clear() { add.clear(); smoke.clear(); light.intensity = 0; while (live.length) { const e = live.pop(); e.m.visible = false; e.pool.push(e); } },
  };
}
