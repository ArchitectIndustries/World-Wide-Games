// Nexus Fighters: Convergence arena client: Three.js renderer, input, camera, VFX, audio, HUD.
// Original Architect Industries code. Rendering only consumes authoritative state from
// sim.js; animations never move fighters or decide damage.
import * as THREE from 'three';
import {GLTFLoader} from '../vendor/three-r187/examples/jsm/loaders/GLTFLoader.js';
import * as SkeletonUtils from '../vendor/three-r187/examples/jsm/utils/SkeletonUtils.js';
import {createMatch, step, FIGHTERS, animFor, TICK, encodeInput, hashState} from './sim.js';
import {createBrain, think} from './ai.js';
import {SANCTUM} from './sanctum-layout.js';
import {ARCHIVE,config as ARCHIVE_RULES} from './archive-stage.js';
import {gallery} from './gallery.js';
import {prepareRig} from './performance-rig.js';
import {combatBuffer} from './combat-input.js';

const BASE = new URL('./', import.meta.url).href;
const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const isArchive = params.get('stage') === 'archive';
const stage = isArchive ? ARCHIVE : SANCTUM;
const useArchiveDrone = isArchive && params.get('sentinel') !== 'statue';
const ROSTER = Object.keys(FIGHTERS);
const pick = (v, d) => (FIGHTERS[v] ? v : d);
const picks = [pick(params.get('p1'), 'arcanon'), pick(params.get('p2'), 'raijin-kade')];
const reducedPref = matchMedia('(prefers-reduced-motion: reduce)').matches;
for(const id of ['mode','quality','level','motion','padMapping','volume','effects']){
  const el=$(id),value=params.get(id);
  if(value && (el.type==='range' || [...el.options].some(o=>o.value===value)))el.value=value;
}
if(reducedPref || params.get('motion')==='reduce') $('motion').value='reduced';
$('stage').value=isArchive?'archive':'sanctum';
if(isArchive){
  document.documentElement.classList.add('archive-preview');
  if(!params.has('mode'))$('mode').value='training';
  $('objective').textContent='Collect fragments to ascend. Dodge the Sentinel ring after landing a hit.';
}
$('stage').onchange=()=>{
  if(starting||game)return;
  const dst=new URL(location.href);
  for(const id of ['stage','mode','quality','level','motion','padMapping','volume','effects'])dst.searchParams.set(id,$(id).value);
  dst.searchParams.set('p1',picks[0]);dst.searchParams.set('p2',picks[1]);
  dst.searchParams.delete('autostart');
  location.replace(dst);
};
for(const name of ['motion','volume','effects']){
  const menu=$(name),pause=$('pause'+name[0].toUpperCase()+name.slice(1));
  pause.value=menu.value;
  menu.oninput=menu.onchange=()=>pause.value=menu.value;
  pause.oninput=pause.onchange=()=>{
    menu.value=pause.value;
    if(game){game.reduced=$('motion').value==='reduced';game.shake=0;}
  };
}
const intensity=()=>Number($('effects').value)/100*(game?.reduced ? .25 : 1);

// ------------------------------------------------------------------ fighter select
let starting = false;
function renderSlot(i) {
  const c = FIGHTERS[picks[i]];
  $('portrait' + i).src = BASE + 'renders/' + c.id + '-portrait.webp';
  $('portrait' + i).alt = c.name + ' (Blender render)';
  $('name' + i).textContent = c.name.toUpperCase();
  $('title' + i).textContent = c.title;
  $('bio' + i).textContent = c.hp+' HP · '+(c.guardKind==='parry'?'Parry':'Barrier')+' · '+(c.moves?.S.label||c.ascendant);
  for (const b of document.querySelectorAll(`.roster[data-slot="${i}"] button`)) b.setAttribute('aria-checked', String(b.dataset.id === picks[i]));
}
for (const el of document.querySelectorAll('.roster')) {
  const i = +el.dataset.slot;
  for (const id of ROSTER) {
    const c = FIGHTERS[id], b = document.createElement('button');
    b.type = 'button'; b.dataset.id = id; b.setAttribute('role', 'radio');
    b.innerHTML = `<b>${c.name}</b><small>${c.title.toUpperCase()}</small>`;
    b.onclick = () => { if (starting || game) return; picks[i] = id; renderSlot(i); loadAll().catch(() => {}); };
    el.append(b);
  }
  renderSlot(i);
}

// ------------------------------------------------------------------ renderer and scene
const canvas = $('view');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({canvas, antialias: $('quality').value!=='low', powerPreference: 'high-performance'});
} catch (e) {
  $('loadStatus').textContent = 'WebGL is not available in this browser, so the 3D arena cannot run here. Legacy Classic still works.';
  $('start').disabled = true;
  throw e;
}
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x1b0f3a, 0.011);
const camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.1, 400);
camera.position.set(0, 14, 22);

// sky dome with a vertical gradient and a star field
{
  const g = new THREE.SphereGeometry(220, 32, 16);
  const m = new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, fog: false, uniforms: {},
    vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'varying vec3 vP; void main(){ float h = normalize(vP).y; vec3 top = vec3(.05,.03,.16); vec3 mid = vec3(.24,.10,.42); vec3 low = vec3(.06,.03,.12); vec3 c = h > 0. ? mix(mid, top, smoothstep(0.,.6,h)) : mix(mid, low, smoothstep(0.,-.4,h)); gl_FragColor = vec4(c,1.); }'});
  scene.add(new THREE.Mesh(g, m));
  const pts = new Float32Array(1800 * 3);
  let seed = 5;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 1800; i++) {
    const u = rnd() * 2 - 1, a = rnd() * Math.PI * 2, r = 200, s = Math.sqrt(1 - u * u);
    pts.set([Math.cos(a) * s * r, Math.abs(u) * r * 0.9 + 10, Math.sin(a) * s * r], i * 3);
  }
  const sg = new THREE.BufferGeometry();
  sg.setAttribute('position', new THREE.BufferAttribute(pts, 3));
  scene.add(new THREE.Points(sg, new THREE.PointsMaterial({color: 0xd8ccff, size: 0.7, sizeAttenuation: true, fog: false})));
}
const hemi = new THREE.HemisphereLight(0xa595ff, 0x1a1030, 0.8);
scene.add(hemi);
const key = new THREE.DirectionalLight(0xfff0dd, 2.0);
key.position.set(9, 18, 12);
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, {left: -18, right: 18, top: 18, bottom: -18, near: 1, far: 60});
key.shadow.bias = -0.0005;
key.shadow.normalBias = 0.02;
scene.add(key);
const rim = new THREE.DirectionalLight(0x9a6bff, 1.2);
rim.position.set(-12, 10, -14);
scene.add(rim);
const portalLight = new THREE.PointLight(0x7ab8ff, 30, 18, 2);
portalLight.position.set(0, 5.4, -13);
scene.add(portalLight);

// ------------------------------------------------------------------ assets
const loader = new GLTFLoader();
const assets = {};
const loadGLB = (name) => new Promise((res, rej) => loader.load(BASE + name, res, undefined, rej));
// The arena loads once; fighter models (about 3 MB each) load only when picked.
const pending = {};
let loadRevision = 0;
function loadAsset(k, file) {
  if (assets[k]) return Promise.resolve(assets[k]);
  return (pending[k] ||= loadGLB(file).then((g) => {
    if (FIGHTERS[k]) tameEmissive(g.scene, 0.4);
    assets[k] = g;
    return g;
  }).catch(err => { if (k !== 'archiveDrone' && k !== 'archiveCoffer') throw err; return null; }).finally(() => { delete pending[k]; }));
}
async function loadAll(roster = picks) {
  const revision = ++loadRevision;
  const want = [...(isArchive?[['archiveCoffer','archive-coffer.glb']]:[]), ...(isArchive?(useArchiveDrone?[['archiveDrone','archive-drone.glb']]:[]):[['arena','arcane-sanctum.glb']]), ['props','sanctum-props.glb'], ...[...new Set(roster)].map(id => [id,FIGHTERS[id].model])];
  const missing = want.filter(([k]) => !assets[k]);
  let done = 0;
  try {
    if (missing.length) {
      $('loadStatus').textContent = 'Loading arena assets…';
      await Promise.all(missing.map(([k, file]) => loadAsset(k, file).then(() => {
        done++;
        if (revision === loadRevision) $('loadStatus').textContent = `Loading arena assets… ${done}/${missing.length}`;
      })));
    }
    if (!arenaRoot) setupArena();
    if (revision === loadRevision) $('loadStatus').textContent = 'Ready.';
  } catch (err) {
    if (revision === loadRevision) {
      // A rejected batch can still have successful sibling loads in flight.
      ++loadRevision;
      $('loadStatus').textContent = 'Could not load the arena assets.';
    }
    throw err;
  }
}

let archiveDrone=null, archiveDroneBeam=null;
let arenaRoot = null, occluders = [], padRunes = null, warningRing=null, sentinelHead=null, archiveStatus=null;
// Blender emission strengths are authored for Cycles; scale them for a real-time,
// non-bloom ACES pipeline so glyphs keep their hue instead of clipping to white.
function tameEmissive(root, k = 0.3) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) if (m.emissiveIntensity > 1 && !m.userData.tamed) { m.emissiveIntensity = Math.max(1, m.emissiveIntensity * k); m.userData.tamed = true; }
  });
}
let grade;
function setupGallery() {
  const group = new THREE.Group();
  const stone = new THREE.MeshStandardMaterial({color:0x8c677e,roughness:0.82});
  const trim = new THREE.MeshStandardMaterial({color:0xce9b57,roughness:0.61});
  const shelf = new THREE.MeshStandardMaterial({color:0x5e384a,roughness:0.79});
  function put(geo,mat,x,y,z){const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.receiveShadow=true;group.add(m);return m;}
  grade=gallery(group,scene,GLOW);
  hemi.color.set(0xd4e9ff);hemi.groundColor.set(0x69594e);hemi.intensity=1.22;
  rim.color.set(0x8ccfff);rim.intensity=2.5;
  key.color.set(0xffe8c1);key.intensity=2.35;
  key.position.set(6,14,8);
  renderer.toneMappingExposure=1.12;
  portalLight.color.set(0xffbd61);
  const pedestal=put(new THREE.CylinderGeometry(1.6,1.9,2.3,12),trim,stage.sentinel.x,1.15,stage.sentinel.z);
  // Offline fallback: a hinged reading sentinel, with an asymmetric face and book.
  sentinelHead=new THREE.Group(); sentinelHead.position.set(stage.sentinel.x,3.2,stage.sentinel.z); group.add(sentinelHead);
  const head=new THREE.Mesh(new THREE.IcosahedronGeometry(1.05,1),trim);
  const face=new THREE.Mesh(new THREE.BoxGeometry(.75,.42,.16),shelf); face.position.set(0,-.08,.97);
  sentinelHead.add(head,face);
  const book=new THREE.Group(); book.position.set(stage.sentinel.x,2.55,stage.sentinel.z+1.03); group.add(book);
  for(const side of [-1,1]){const page=new THREE.Mesh(new THREE.BoxGeometry(.72,.13,.78),stone);page.position.x=side*.37;page.rotation.z=side*.18;book.add(page);}
  sentinelHead.userData.book=book; sentinelHead.rotation.x=.28; book.rotation.x=.25;
  if (useArchiveDrone && assets.archiveDrone) {
    pedestal.visible=false; sentinelHead.visible=false; book.visible=false;
    archiveDrone=assets.archiveDrone.scene.clone(true);
    archiveDrone.scale.setScalar(1.75);
    archiveDrone.position.set(stage.sentinel.x,3.45,stage.sentinel.z);
    archiveDrone.name='Archive Sentinel · authored drone';
    group.add(archiveDrone);
    archiveDroneBeam=new THREE.Mesh(new THREE.CylinderGeometry(1,1,1,10,1,true),
      new THREE.MeshBasicMaterial({color:0xffcc6f,transparent:true,opacity:0,depthWrite:false,side:THREE.DoubleSide}));
    archiveDroneBeam.visible=false; group.add(archiveDroneBeam);
    document.documentElement.dataset.archiveSentinel='drone';
  }
  const cue=new THREE.MeshBasicMaterial({color:0xffd785,side:THREE.DoubleSide});
  warningRing=put(new THREE.RingGeometry(ARCHIVE_RULES.RADIUS-.19,ARCHIVE_RULES.RADIUS,32),cue,0,.055,0);
  warningRing.rotation.x=-Math.PI/2;warningRing.visible=false;
  for(let i=0;i<8;i++){const t=i*Math.PI/4;const tooth=new THREE.Mesh(new THREE.BoxGeometry(.52,.045,.18),cue);
    tooth.position.set(Math.cos(t)*(ARCHIVE_RULES.RADIUS+.16),0,Math.sin(t)*(ARCHIVE_RULES.RADIUS+.16));tooth.rotation.y=-t;
    group.add(tooth);warningRing.userData.teeth??=[];warningRing.userData.teeth.push({m:tooth,t});tooth.visible=false;}
  scene.add(group);
  archiveStatus=document.createElement('div');archiveStatus.className='archive-status';archiveStatus.setAttribute('role','status');
  archiveStatus.style.cssText='position:fixed;inset:19% 0 auto;text-align:center;z-index:5;pointer-events:none;color:#fff7e4;text-shadow:0 2px 4px #1a0b18;font:700 16px system-ui';
  $('game').append(archiveStatus);
  return group;
}
function resetArchiveCue(){
  if(!warningRing)return;
  warningRing.visible=false;for(const {m} of warningRing.userData.teeth)m.visible=false;
  archiveStatus.textContent='';
  sentinelHead.position.y=3.2; sentinelHead.rotation.set(.28,0,0);
  sentinelHead.userData.book.rotation.x=.25;
}
function syncArchiveCue(g){
  if(!warningRing)return;const s=g.s.sentinel;
  if(g.s.phase!=='fight'||!s?.warning){resetArchiveCue();return;}
  warningRing.visible=true;warningRing.position.set(s.x,.055,s.z);
  for(const {m,t} of warningRing.userData.teeth){m.visible=true;const r=ARCHIVE_RULES.RADIUS+.16;m.position.set(s.x+Math.cos(t)*r,.06,s.z+Math.sin(t)*r);}
  if(warningRing.material)warningRing.material.color.set(s.warning<=22?0xff6742:0xffd785);
  const msg='SENTINEL MARKS P'+(s.target+1)+' · '+FIGHTERS[g.s.fighters[s.target].char].name.toUpperCase()+' · DODGE THE NOTCHED RING · '+(s.warning/60).toFixed(1)+'s';
  if(archiveStatus.textContent!==msg)archiveStatus.textContent=msg;
  const wake=g.reduced?1:Math.min(1,(ARCHIVE_RULES.WARN-s.warning+1)/18);
  sentinelHead.rotation.set(.28*(1-wake),Math.atan2(s.x-stage.sentinel.x,s.z-stage.sentinel.z),0);
  sentinelHead.position.y=3.2+.35*wake;
  sentinelHead.userData.book.rotation.x=.25+.55*wake;
}
function setupArena() {
  if(isArchive){arenaRoot=setupGallery();return;}
  arenaRoot = assets.arena.scene;
  tameEmissive(arenaRoot, 0.25);
  tameEmissive(assets.props.scene, 0.35);
  arenaRoot.traverse((o) => {
    if (!o.isMesh) return;
    o.receiveShadow = true;
    o.castShadow = !/Floor|Runes|Isle|Blossom|Trunk|Veil/.test(o.name);
    if (/Pillars|Pillar_Gold|Pillar_Crystals/.test(o.name)) {
      o.material = o.material.clone();
      o.material.transparent = true;
      occluders.push(o);
    }
    if (/Pad_Runes/.test(o.name)) padRunes = o;
    if (/Veil/.test(o.name)) { o.material.transparent = true; o.material.opacity = 0.55; o.material.depthWrite = false; }
  });
  scene.add(arenaRoot);
}

const archiveUp=new THREE.Vector3(0,1,0), archiveFrom=new THREE.Vector3(), archiveTo=new THREE.Vector3(), archiveRay=new THREE.Vector3();
function syncArchiveDrone(g,dt) {
  if (!archiveDrone || !archiveDroneBeam) return;
  const s=g.s.sentinel;
  const active=g.s.phase==='fight' && s?.warning>0;
  if (g.s.phase!=='fight') g.archiveImpact=null;
  if (g.archiveImpact) {
    if (g.archiveImpact.fresh) g.archiveImpact.fresh=false;
    else g.archiveImpact.left-=dt;
    if (g.archiveImpact.left<=0) g.archiveImpact=null;
  }
  const impact=g.archiveImpact;
  const lock=impact || (active ? s : null);
  const elapsed=(g.archiveHover=(g.archiveHover||0)+dt);
  const charge=active ? 1-s.warning/ARCHIVE_RULES.WARN : 0;
  archiveDrone.position.y=3.45+(g.reduced?0:Math.sin(elapsed*1.9)*.12+charge*.27);
  archiveDrone.rotation.y=lock?Math.atan2(lock.x-stage.sentinel.x,lock.z-stage.sentinel.z):0;
  archiveDroneBeam.visible=!!lock;
  if (!lock) {
    delete document.documentElement.dataset.archiveBeam;
    return;
  }
  archiveFrom.copy(archiveDrone.position);
  archiveFrom.y-=.85;
  archiveTo.set(lock.x,.11,lock.z);
  archiveRay.subVectors(archiveTo,archiveFrom);
  const length=archiveRay.length();
  const width=impact ? .17 : .032+charge*.027;
  archiveDroneBeam.scale.set(width,length,width);
  archiveDroneBeam.position.copy(archiveFrom).addScaledVector(archiveRay,.5);
  archiveDroneBeam.quaternion.setFromUnitVectors(archiveUp,archiveRay.normalize());
  archiveDroneBeam.material.opacity=impact?(g.reduced ? .32 : .56):(g.reduced ? .18 : .22+charge*.24);
  document.documentElement.dataset.archiveBeam=impact?'strike':'charge';
}
function propTemplate(name) {
  const node = assets.props.scene.getObjectByName(name);
  const c = node.clone(true);
  c.position.set(0, 0, 0);
  c.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  return c;
}

// ------------------------------------------------------------------ fighters (GLB + AnimationMixer)
class FighterView {
  constructor(charId, idx) {
    const gltf = assets[charId];
    this.root = SkeletonUtils.clone(gltf.scene);
    this.updateRig = prepareRig(this.root,charId);
    this.ascParts = [];
    this.root.traverse((o) => {
      // A multi-material Blender mesh exports as one glTF mesh with several primitives, which
      // three.js loads as a group of meshes: collect every Ascendant primitive, not only the last.
      if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; if (/Ascendant/.test(o.name) || /Ascendant/.test(o.parent?.name || '')) this.ascParts.push(o); }
    });
    for (const m of this.ascParts) m.visible = false;
    this.mixer = new THREE.AnimationMixer(this.root);
    this.actions = {};
    for (const clip of gltf.animations) this.actions[clip.name] = this.mixer.clipAction(clip);
    this.cur = null;
    this.idx = idx;
    this.color = new THREE.Color(FIGHTERS[charId].color);
    this.aura = new THREE.PointLight(this.color, 0, 7, 2);
    this.aura.position.y = 1.4;
    this.root.add(this.aura);
    const ringGeo = new THREE.RingGeometry(0.75, 0.95, 48);
    ringGeo.rotateX(-Math.PI / 2);
    this.ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({color: this.color, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false}));
    this.ring.position.y = 0.03;
    this.root.add(this.ring);
    this.shadowBlob = new THREE.Mesh(new THREE.CircleGeometry(1.05, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({map:GLOW, color: 0x000000, transparent: true, opacity: 0.35, depthWrite: false}));
  }
  attach() {
    scene.add(this.shadowBlob);
    scene.add(this.root);
  }
  play(name, loop, t, dt, speed = 1) {
    const a = this.actions[name] || this.actions.Idle;
    if (this.cur !== a) {
      a.reset();
      a.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity);
      a.clampWhenFinished = true;
      a.enabled = true;
      a.setEffectiveWeight(1);
      a.play();
      if (this.cur) a.crossFadeFrom(this.cur, loop ? .115 : .048, false);
      this.cur = a;
    }
    if (loop) a.timeScale = speed;
    else { a.timeScale = 0; a.time = Math.min(a.getClip().duration - 1e-3, Math.max(0, t) * a.getClip().duration); }
    this.updateRig.restore();
    this.mixer.update(dt);
  }
  sync(f, s, dt, time) {
    this.root.position.set(f.x, f.y, f.z);
    const yaw = this.root.rotation.y;
    const delta = Math.atan2(Math.sin(f.facing-yaw), Math.cos(f.facing-yaw));
    this.root.rotation.y = this.cur && f.state==='run' ? yaw+delta*(1-Math.exp(-dt*23)) : f.facing;
    if(game.reduced)time=0;
    const an = animFor(f);
    const sp = Math.hypot(f.vx, f.vz);
    this.play(an.clip, an.loop, an.t, dt, an.clip === 'Run' || an.clip === 'Carry' ? Math.max(0.6, sp / FIGHTERS[f.char].speed) * (an.still ? 0 : 1) : 1);
    this.updateRig(f,dt,game.reduced);
    const transforming = f.state === 'transform' && f.st > 24;
    for (const m of this.ascParts) m.visible = f.asc > 0 || transforming;
    const on = f.asc > 0 ? 1 : transforming ? 0.6 : 0;
    this.aura.intensity = on * intensity() * (14 + 6 * Math.sin(time * 9));
    this.ring.material.opacity = 0.25 + on * 0.5 + (f.res >= 100 && f.asc === 0 ? 0.3 * (0.5 + 0.5 * Math.sin(time * 10)) : 0);
    this.ring.scale.setScalar(1 + on * (0.5 + 0.1 * Math.sin(time * 6)));
    this.root.visible = game.reduced || !(f.state === 'dash' && f.char === 'arcanon' && f.st > 3 && f.st < 11);
    const g = groundBelow(f);
    this.shadowBlob.position.set(f.x, g + 0.02, f.z);
    this.shadowBlob.material.opacity = 0.62 / (1 + (f.y - g) * 0.6);
  }
  dispose() {
    scene.remove(this.root);
    scene.remove(this.shadowBlob);
    this.root.traverse(o=>{if(o.isSkinnedMesh)o.skeleton.dispose();});
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.root);
    // Fighter GLB geometry/materials are shared; these two effects are per-view.
    for (const mesh of [this.ring, this.shadowBlob]) { mesh.geometry.dispose(); mesh.material.dispose(); }
  }
}
function groundBelow(f) {
  let g = 0;
  for (const p of stage.platforms) if (Math.abs(f.x - p.x) <= p.w / 2 && Math.abs(f.z - p.z) <= p.d / 2 && p.h <= f.y + 0.05) g = Math.max(g, p.h);
  return g;
}

// ------------------------------------------------------------------ VFX (pooled additive sprites, rings, slashes)
function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.3, 'rgba(255,255,255,.6)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const GLOW = glowTexture();
const sparks = [];
const SPARK_POOL = 240;
for (let i = 0; i < SPARK_POOL; i++) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: GLOW, color: 0xffffff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false}));
  s.visible = false;
  scene.add(s);
  sparks.push({s, life: 0, vx: 0, vy: 0, vz: 0, max: 1, size: 1});
}
let sparkNext = 0;
function burst(x, y, z, color, n = 16, speed = 6, size = 0.35, life = 0.45, gravity = true) {
  n=Math.round(n*intensity()*($('quality').value==='low' ? .55 : 1));
  for (let i = 0; i < n; i++) {
    const p = sparks[sparkNext = (sparkNext + 1) % SPARK_POOL];
    const a = Math.random() * Math.PI * 2, u = Math.random() * 2 - 1, r = Math.sqrt(1 - u * u), v = speed * (0.4 + Math.random() * 0.8);
    Object.assign(p, {life, max: life, vx: Math.cos(a) * r * v, vy: u * v + (gravity ? 2 : 0), vz: Math.sin(a) * r * v, size: size * (0.6 + Math.random() * 0.8), grav: gravity});
    p.s.position.set(x, y, z);
    p.s.material.color.set(color);
    p.s.visible = true;
  }
}
const rings = [];
function ringFx(x, y, z, color, r0, r1, life = 0.45) {
  const geo = new THREE.RingGeometry(0.85, 1, 64).rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({color, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide}));
  m.position.set(x, y + 0.08, z);
  scene.add(m);
  rings.push({m, life, max: life, r0, r1});
}
function pillarFx(x, y, z, color, life = 1.2) {
  if(game?.reduced)return;
  const geo = new THREE.CylinderGeometry(1.1, 1.4, 14, 32, 1, true);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({color, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide}));
  m.position.set(x, y + 7, z);
  scene.add(m);
  rings.push({m, life, max: life, pillar: true});
}
const slashes = [];
function slashFx(f, color, wide) {
  const geo = new THREE.RingGeometry(1.2, 2.3, 32, 1, -Math.PI * (wide ? 0.55 : 0.33), Math.PI * (wide ? 1.1 : 0.66));
  geo.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({color, transparent: true, opacity: 0.75, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide}));
  m.position.set(f.x, f.y + 1.15, f.z);
  m.rotation.y = f.facing - Math.PI / 2;
  m.rotation.z = game.reduced?0:(Math.random() - 0.5) * 0.8;
  scene.add(m);
  slashes.push({m, life: 0.18, max: 0.18});
}
function updateFx(dt) {
  for (const p of sparks) {
    if (p.life <= 0) continue;
    p.life -= dt;
    if (p.life <= 0) { p.s.visible = false; continue; }
    if (p.grav) p.vy -= 12 * dt;
    p.s.position.x += p.vx * dt; p.s.position.y += p.vy * dt; p.s.position.z += p.vz * dt;
    const k = p.life / p.max;
    p.s.scale.setScalar(p.size * (0.4 + k));
    p.s.material.opacity = k;
  }
  for (const list of [rings, slashes]) {
    for (let i = list.length - 1; i >= 0; i--) {
      const r = list[i];
      r.life -= dt;
      const k = Math.max(0, r.life / r.max);
      if (r.pillar) { r.m.material.opacity = 0.6 * k; r.m.scale.set(1 + (1 - k) * 0.6, 1, 1 + (1 - k) * 0.6); }
      else if (r.r1) { const rr = r.r0 + (r.r1 - r.r0) * (1 - k); r.m.scale.set(rr, 1, rr); r.m.material.opacity = 0.9 * k; }
      else r.m.material.opacity = 0.75 * k;
      r.m.material.opacity *= intensity();
      if (r.life <= 0) { scene.remove(r.m); r.m.geometry.dispose(); r.m.material.dispose(); list.splice(i, 1); }
    }
  }
}

// ------------------------------------------------------------------ audio (synthesized, original)
let actx = null, muted = false, pan = 0;
function output(a,gain) {
  const volume=a.createGain();volume.gain.value=Number($('volume').value)/100;
  gain.connect(volume);
  if(a.createStereoPanner){
    const p=a.createStereoPanner();p.pan.value=pan;volume.connect(p).connect(a.destination);
  }else volume.connect(a.destination);
}
function rumble(g,e){
  if(g.reduced||g.mode==='demo'||!intensity())return;
  const slot=g.mode==='local'?padState[e.who]:e.who===0?padState.find(p=>p.ready):null;
  if(!slot?.ready)return;
  const h=GP.available(navigator).find(p=>p.index===slot.index)?.vibrationActuator;
  try { h?.playEffect?.('dual-rumble',{duration:e.heavy?68:32,strongMagnitude:(e.heavy ? .48 : .12)*intensity(),weakMagnitude:.28*intensity()})?.catch(()=>{}); } catch {}
}
function audio(create = false) {
  if (!actx && create) { try { actx = new AudioContext(); } catch { actx = null; } }
  if (actx && actx.state === 'suspended' && create) actx.resume();
  return actx && actx.state === 'running' ? actx : null;
}
function tone(freq, dur, type = 'sine', vol = 0.15, slide = 0) {
  const a = audio(); if (!a || muted || +$('volume').value===0) return;
  const o = a.createOscillator(), g = a.createGain();
  o.type = type; o.frequency.setValueAtTime(freq, a.currentTime);
  if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, freq * slide), a.currentTime + dur);
  g.gain.setValueAtTime(vol, a.currentTime); g.gain.exponentialRampToValueAtTime(0.001, a.currentTime + dur);
  o.connect(g);output(a,g); o.start(); o.stop(a.currentTime + dur);
}
function noise(dur, vol = 0.2, freq = 1200) {
  const a = audio(); if (!a || muted || +$('volume').value===0) return;
  const len = Math.floor(a.sampleRate * dur), b = a.createBuffer(1, len, a.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len);
  const src = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain();
  f.type = 'bandpass'; f.frequency.value = freq; g.gain.value = vol;
  src.buffer = b; src.connect(f).connect(g);output(a,g); src.start();
}
// Start silent when the site's own settings say so; the Sound button still works.
(function followSiteSound() {
  let site = {};
  try { site = JSON.parse(localStorage.getItem('wwg:prefs')) || {}; } catch { /* unreadable settings: keep the default */ }
  if (site.muted !== true && site.volume !== 0 && params.get('muted') !== '1') return;
  muted = true;
  $('muteBtn').textContent = 'Sound off';
  $('muteBtn').setAttribute('aria-pressed', 'true');
})();
const SFX = {
  swing: () => noise(0.12, 0.08, 2400), hit: (h) => { noise(0.14, h ? 0.35 : 0.22, 700); tone(h ? 90 : 140, 0.18, 'triangle', 0.25, 0.5); },
  cast: () => tone(880, 0.25, 'sawtooth', 0.06, 0.3), collect: () => { tone(660, 0.1, 'sine', 0.12); setTimeout(() => tone(990, 0.12, 'sine', 0.12), 70); setTimeout(() => tone(1320, 0.16, 'sine', 0.1), 140); },
  ascend: () => { tone(220, 1.2, 'sawtooth', 0.08, 2); tone(330, 1.2, 'sine', 0.1, 2); }, throw: () => noise(0.18, 0.12, 500), break: () => noise(0.3, 0.3, 300),
  explode: () => { noise(0.6, 0.45, 180); tone(60, 0.6, 'sine', 0.3, 0.5); }, guard: () => tone(1500, 0.08, 'square', 0.05), parry: () => tone(2200, 0.25, 'triangle', 0.12, 0.6),
  jump: () => tone(300, 0.1, 'sine', 0.05, 1.8), launch: () => tone(200, 0.5, 'sine', 0.12, 4), ko: () => { tone(70, 1.2, 'sawtooth', 0.2, 0.4); noise(0.8, 0.3, 200); },
};

// ------------------------------------------------------------------ input (keyboard, gamepads, touch)
const keys = new Set();
const GP=window.TPC_GAMEPAD, padSlots=GP.slots(2);
const ACTIONS=['jump','light','heavy','special','interact','dash','guard','ascend'];
const buffer=combatBuffer(ACTIONS), PAD_ACTIONS=['jump','interact','light','heavy','special','dash','guard','ascend'];
let padState=padSlots.read([]),menuIndex=0,menuDir=0;
function resetInputs(){keys.clear();buffer.clear();padSlots.clear();menuDir=0;padState=padState.map(q=>({...q,ready:false,mx:0,mz:0,buttons:Array(17).fill(false),pressed:Array(17).fill(false)}));// Clear stale readiness synchronously; a fresh neutral poll must re-arm the pad.
  if(padState.some(q=>q.connected)){for(const id of ['padStatus','padHud'])$(id).textContent='Release sticks and buttons to activate';}
  for(const k of Object.keys(touchState))touchState[k]=k==='mx'||k==='mz'?0:false;for(const b of document.querySelectorAll('.btns button.on'))b.classList.remove('on');const knob=$('stick')?.querySelector('i');if(knob)knob.style.transform='';}
function suspend(){resetInputs();if(game&&!game.paused&&game.s.phase!=='matchEnd')setPaused(true,false);}
function pollControllers(){
 const active=!document.hidden&&document.hasFocus();
 const devices=GP.connected(navigator,$('padMapping').value==='compatible');
 padState=padSlots.read(devices,active);
 const count=padState.filter(p=>p.connected).length,ready=padState.filter(p=>p.ready).length;
 const raw=GP.available(navigator);
 if(!game){
   const mode=$('mode').value;
   for(let i=0;i<2;i++){
     const el=$('assignment'+i),pad=mode==='local'?padState[i]:padState.find(p=>p.ready);
     const label=mode==='demo'||(i&&mode!=='local')?(mode==='training'?'Dummy':'CPU'):
       'P'+(i+1)+' · '+(pad?.connected?'Pad '+(pad.index+1):i?'Arrows':'WASD');
     if(el.textContent!==label)el.textContent=label;
   }
 }
 const msg=count?count+' controller'+(count===1?'':'s')+' detected · '+(!active?'focus this game to activate':ready===count?'ready':'release sticks and buttons to activate'):raw.length?'Controller detected with an unmapped layout. Select compatibility mapping if its buttons match the standard layout.':'No controller detected. Connect via USB/Bluetooth, click the game and press a button.';
 if($('padStatus').textContent!==msg)$('padStatus').textContent=msg;
 const short=count?msg:'';
 if($('padHud').textContent!==short)$('padHud').textContent=short;
 if(!active)return;
 // The surviving controller may remain in slot 2; allow it to navigate menus.
 const p=padState.find(q=>q.ready&&q.pressed.some(Boolean))||padState.find(q=>q.ready&&(q.mx||q.mz))||padState.find(q=>q.ready);if(!p){menuDir=0;return;}
 const press=i=>p.pressed[i];
 if(game){
   if(game.s.phase==='matchEnd'){if(press(0)||press(9))$('rematch').click();else if(press(1))stop();return;}
   if(press(9)){togglePause();return;}
   if(game.paused){if(press(0))togglePause();else if(press(1))stop();return;}
   if(game.mode!=='demo')for(let slot=0;slot<(game.mode==='local'?2:1);slot++){const q=game.mode==='local'?padState[slot]:p;if(q?.ready)for(let i=0;i<PAD_ACTIONS.length;i++)if(q.pressed[i])buffer.press(slot,PAD_ACTIONS[i]);}return;
 }
 const items=[...document.querySelectorAll('#select .roster button, #select select, #select #start, #select a.ghost')].filter(el=>!el.disabled);
 if(!items.length)return;
 const focused=items.indexOf(document.activeElement);if(focused>=0)menuIndex=focused;
 const dir=p.mz>.5||p.mx<-.5?-1:p.mz<-.5||p.mx>.5?1:0;
 if(dir&&dir!==menuDir){menuIndex=(menuIndex+dir+items.length)%items.length;items[menuIndex].focus({preventScroll:false});}menuDir=dir;
 if(press(0)){const item=items[menuIndex];if(item?.tagName==='SELECT'){item.selectedIndex=(item.selectedIndex+1)%item.options.length;item.dispatchEvent(new Event('change',{bubbles:true}));}else item?.click();}
 if(press(4)||press(5)){const item=document.activeElement;if(item?.tagName==='SELECT'){item.selectedIndex=(item.selectedIndex+(press(5)?1:-1)+item.options.length)%item.options.length;item.dispatchEvent(new Event('change',{bubbles:true}));}}
 if(press(9)&&!$('start').disabled)$('start').click();
 if(press(1))$('start').focus();
}
function controllerLoop(now){requestAnimationFrame(controllerLoop);pollControllers();if(game)loop(now);}
// Capture gameplay keys at window level even when a toolbar button has focus.
addEventListener('keydown', e=>{
 if(!game||e.ctrlKey||e.altKey||e.metaKey)return;
 const code=e.code||({ ' ':'Space',Escape:'Escape',Enter:'Enter',ArrowUp:'ArrowUp',ArrowDown:'ArrowDown',ArrowLeft:'ArrowLeft',ArrowRight:'ArrowRight'}[e.key]||('Key'+String(e.key||'').toUpperCase()));
 if(['Escape','KeyP'].includes(code)){e.preventDefault();if(!e.repeat)togglePause();return;}
 if(game.paused||game.s.phase==='matchEnd')return;
 let matched=false;
 const solo=game.mode!=='local';
 for(let slot=0;slot<(solo?1:2);slot++)for(const [action,codes] of Object.entries(KEYMAP[slot])){
   if(codes.includes(code)||(solo&&KEYMAP[1][action]?.includes(code))){
      matched=true;if(!keys.has(code)&&!e.repeat&&ACTIONS.includes(action))buffer.press(slot,action);
   }
 }
 if(matched){keys.add(code);e.preventDefault();e.stopPropagation();}
},true);
addEventListener('keyup',e=>{keys.delete(e.code||({ ' ':'Space',Enter:'Enter'}[e.key]||('Key'+String(e.key||'').toUpperCase())));},true);
addEventListener('blur',()=>{if(!document.hasFocus()||document.hidden)suspend();});
addEventListener('focus',resetInputs);
document.addEventListener('visibilitychange',()=>{if(document.hidden)suspend();else resetInputs();});
const KEYMAP = [
  {up: ['KeyW'], down: ['KeyS'], left: ['KeyA'], right: ['KeyD'], jump: ['Space'], light: ['KeyJ','KeyF'], heavy: ['KeyK','KeyG'], special: ['KeyL','KeyH'], interact: ['KeyI','KeyT'], dash: ['ShiftLeft','KeyE'], guard: ['KeyU','KeyR'], ascend: ['KeyQ','KeyB']},
  {up: ['ArrowUp'], down: ['ArrowDown'], left: ['ArrowLeft'], right: ['ArrowRight'], jump: ['Numpad0', 'ControlRight'], light: ['Numpad1'], heavy: ['Numpad2'], special: ['Numpad3'], interact: ['Numpad4'], dash: ['Numpad5', 'ShiftRight'], guard: ['Numpad6'], ascend: ['NumpadEnter', 'Enter']},
];
const touchState = {mx: 0, mz: 0};
function readHuman(slot, solo) {
  const map = KEYMAP[slot], k = (list) => list.some((c) => keys.has(c));
  const alt = solo ? KEYMAP[1] : null;
  const any = (name) => k(map[name]) || (alt && k(alt[name]));
  const out = {mx: (any('right') ? 1 : 0) - (any('left') ? 1 : 0), mz: (any('up') ? 1 : 0) - (any('down') ? 1 : 0)};
  for (const b of ['jump', 'light', 'heavy', 'special', 'interact', 'dash', 'guard', 'ascend']) out[b] = any(b);
  GP.combine(out, solo?padState.find(q=>q.ready):padState[slot]);
  if (slot === 0) {
    if (touchState.mx || touchState.mz) { out.mx = touchState.mx; out.mz = touchState.mz; }
    for (const b of ['jump', 'light', 'heavy', 'special', 'interact', 'dash', 'guard', 'ascend']) out[b] ||= !!touchState[b];
  }
  return buffer.consume(slot,out);
}
function setupTouch() {
  if (!('ontouchstart' in window) && !(navigator.maxTouchPoints > 0)) return;
  $('touch').hidden = false;
  const stick = $('stick'), knob = stick.querySelector('i');
  let id = null;
  const move = (t) => {
    const r = stick.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    let dx = (t.clientX - cx) / (r.width / 2), dy = (t.clientY - cy) / (r.height / 2);
    const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
    touchState.mx = dx; touchState.mz = -dy;
    knob.style.transform = `translate(${dx * 44}px,${dy * 44}px)`;
  };
  stick.addEventListener('pointerdown', (e) => { id = e.pointerId; stick.setPointerCapture(id); move(e); });
  stick.addEventListener('pointermove', (e) => { if (e.pointerId === id) move(e); });
  const end = () => { id = null; touchState.mx = touchState.mz = 0; knob.style.transform = ''; };
  stick.addEventListener('pointerup', end); stick.addEventListener('pointercancel', end); stick.addEventListener('lostpointercapture', end);
  for (const b of document.querySelectorAll('.btns button')) {
    const on = (v) => (e) => { const action=b.dataset.b;if(v&&!touchState[action]&&game&&!game.paused){buffer.press(0,action);try{b.setPointerCapture(e.pointerId);}catch{}} touchState[action] = v; b.classList.toggle('on', v); e.preventDefault(); };
    b.addEventListener('pointerdown', on(true)); b.addEventListener('pointerup', on(false)); b.addEventListener('pointerleave', on(false)); b.addEventListener('pointercancel', on(false)); b.addEventListener('lostpointercapture', on(false));
  }
}

// ------------------------------------------------------------------ game session
let game = null;
function start(roster) {
  if(game) return;
  resetInputs();
  const mode = $('mode').value, level = $('level').value;
  const quality = $('quality').value;
  renderer.shadowMap.enabled = quality === 'high';
  key.castShadow = quality === 'high';
  renderer.setPixelRatio(quality==='high'?Math.min(devicePixelRatio,1.5):quality==='low' ? .8 : Math.min(1.15,devicePixelRatio));
  if(isArchive)grade(quality);
  const seed = +(params.get('seed') || (Date.now() % 100000));
  const s = createMatch({p1: roster[0], p2: roster[1], seed, layout:stage, training: mode === 'training'});
  if (s.fighters.some(f => !assets[f.char]?.scene)) throw new Error('Selected fighter assets are not ready.');
  const views = [];
  try {
    s.fighters.forEach((f, i) => views.push(new FighterView(f.char, i)));
    const props = new Map(), frags = new Map(), shots = new Map();
    const session = {s, mode, views, props, frags, shots, brains: [createBrain(0, level, seed + 1), createBrain(1, level, seed + 2)], acc: 0, last: performance.now(), paused: false,
      reduced: $('motion').value === 'reduced', shake: 0, camTarget: new THREE.Vector3(0, 1, 0), camPos: camera.position.clone(), inputs: [], frameTimes: [], perfFrames: 0, hitbox: false, cine: 0};
    views.forEach(v => v.attach());
    game = session;
  } catch (e) {
    views.forEach(v => v.dispose());
    throw e;
  }
  window.__nexusArena = game;
  $('game').hidden = false;
  canvas.focus({preventScroll:true});
  $('select').hidden = true;
  $('hitboxBtn').hidden = mode !== 'training';
  for (let i = 0; i < 2; i++) {
    const c = FIGHTERS[s.fighters[i].char];
    document.querySelector(`#hud${i} .nm`).textContent = (mode === 'training' && i === 1 ? 'DUMMY · ' : mode === 'demo' || (mode !== 'local' && i === 1) ? 'CPU · ' : 'P' + (i + 1) + ' · ') + c.name.toUpperCase();
  }
  resize();
  canvas.focus();
  announce('ROUND 1', stage.name.toUpperCase(), 1400);
}
function stop() {
  if (!game) return;
  resetInputs();
  updateFx(20);
  for (const v of game.views) v.dispose();
  for (const m of [...game.props.values(), ...game.frags.values(), ...game.shots.values()]) releaseParticle(m);
  game = null; window.__nexusArena = null; resetArchiveCue();
  if (archiveDroneBeam) archiveDroneBeam.visible=false;
  delete document.documentElement.dataset.archiveBeam;
  $('hitboxBtn').setAttribute('aria-pressed','false');
  $('select').hidden = false; $('start').focus({preventScroll:true}); $('game').hidden = true; $('pause').hidden = true; $('results').hidden = true;
}
function setPaused(value,focus=true){
  if(!game||game.s.phase==='matchEnd'||game.paused===value)return;
  game.paused=value;resetInputs();game.acc=0;game.last=performance.now();
  if(value){$('pause').hidden=false;if(focus)$('resumeBtn').focus({preventScroll:true});}
  else {canvas.focus({preventScroll:true});$('pause').hidden=true;}
}
function togglePause(){if(game)setPaused(!game.paused);}
function announce(text, sub = '', ms = 1100) {
  const a = $('announce');
  a.innerHTML = '';
  a.append(text);
  if (sub) { const s = document.createElement('small'); s.textContent = sub; a.append(s); }
  a.classList.add('on');
  if(game)game.announcement=ms/1000;
}

function inputsFor(g) {
  const s = g.s;
  if (g.mode === 'demo') return [think(g.brains[0], s), think(g.brains[1], s)];
  if (g.mode === 'local') return [readHuman(0, false), readHuman(1, false)];
  if (g.mode === 'training') return [readHuman(0, true), {mx: 0, mz: 0}];
  return [readHuman(0, true), think(g.brains[1], s)];
}

function handleEvents(g) {
  const s = g.s;
  for (const e of s.events) {
    const who = e.who !== undefined ? s.fighters[e.who] : null, col = who ? FIGHTERS[who.char].color : '#ffffff';
    pan=Math.max(-.75,Math.min(.75,((e.x??who?.x??g.camTarget.x)-g.camTarget.x)/9));
    switch (e.type) {
      case 'archive-warning': tone(240,.17,'triangle',.1,1.55); break;
      case 'archive-strike': if(archiveDrone) g.archiveImpact={x:e.x,z:e.z,left:.22,fresh:true}; tone(133,.23,'sine',.1,.55); ringFx(e.x,.08,e.z,'#ffcf83',.4,ARCHIVE_RULES.RADIUS,.24); break;
      case 'active': if(who)slashFx(who,col,(FIGHTERS[who.char].moves[e.move].arc||90)>100);break;
      case 'swing': if (who) { SFX.swing(); if (e.label && (e.move === 'U')) announce(e.label.toUpperCase(), FIGHTERS[who.char].name, 900); } break;
      case 'hit': g.stopTicks=Math.max(g.stopTicks||0,e.heavy?3:1);rumble(g,e);burst(e.x, e.y, e.z, e.by >= 0 ? FIGHTERS[s.fighters[e.by].char].color : '#ffd27a', e.heavy ? 26 : 14, e.heavy ? 9 : 6); burst(e.x, e.y, e.z, '#ffffff', 6, 3, 0.6, 0.15, false); SFX.hit(e.heavy); if (e.heavy && !g.reduced) g.shake = Math.max(g.shake, 0.35); break;
      case 'guard': burst(e.x, e.y, e.z, '#9fd8ff', 8, 4, 0.3, 0.25); SFX.guard(); break;
      case 'parry': burst(e.x, e.y, e.z, '#ffffff', 22, 7, 0.4, 0.4); SFX.parry(); announce('PARRY', '', 600); break;
      case 'aoe': ringFx(e.x, e.y, e.z, col, 0.5, e.r, 0.5); burst(e.x, e.y + 0.4, e.z, col, 30, 8, 0.4, 0.5); if (!g.reduced) g.shake = Math.max(g.shake, 0.25); break;
      case 'cast': SFX.cast(); break;
      case 'collect': burst(e.x, e.y, e.z, '#ff7ad9', 18, 4, 0.35, 0.5, false); SFX.collect(); if (e.full) announce('RESONANCE FULL', FIGHTERS[who.char].name + ' can ascend', 1000); break;
      case 'fragment': ringFx(e.x, e.y - 0.85, e.z, '#ff7ad9', 0.3, 1.6, 0.8); break;
      case 'dislodge': announce('ENERGY KNOCKED LOOSE', '', 700); break;
      case 'transform': g.cine = 40; break;
      case 'ascend': pillarFx(who.x, who.y, who.z, col); ringFx(who.x, who.y, who.z, col, 0.5, 5, 0.9); SFX.ascend(); announce(e.name.toUpperCase(), FIGHTERS[who.char].name + ' ascends', 1500); break;
      case 'interrupt': announce('TRANSFORMATION INTERRUPTED', '', 900); break;
      case 'revert': ringFx(who.x, who.y, who.z, col, 2, 0.3, 0.5); break;
      case 'ultimate': if (!g.reduced) g.cine = 30; break;
      case 'pickup': SFX.jump(); break;
      case 'throw': SFX.throw(); break;
      case 'break': burst(e.x, e.y, e.z, '#c58a52', 24, 6, 0.3, 0.6); burst(e.x, e.y, e.z, '#a978ff', 10, 4, 0.3, 0.5); SFX.break(); break;
      case 'explode': burst(e.x, e.y, e.z, '#7fe0ff', 40, 10, 0.55, 0.7); ringFx(e.x, e.y - 0.5, e.z, '#7fe0ff', 0.4, 2.6, 0.5); SFX.explode(); if (!g.reduced) g.shake = 0.5; break;
      case 'launch': ringFx(e.x, 0, e.z, '#7fd8ff', 0.4, 1.8, 0.5); burst(e.x, 0.3, e.z, '#7fd8ff', 14, 5, 0.3, 0.5); SFX.launch(); break;
      case 'jump': SFX.jump(); break;
      case 'dash': if (who) burst(who.x, who.y + 1, who.z, col, 10, 3, 0.45, 0.3, false); break;
      case 'fizzle': burst(e.x, e.y, e.z, '#c9b6ff', 8, 3, 0.3, 0.25, false); break;
      case 'fight': announce('FIGHT!', '', 800); break;
      case 'round': announce('ROUND ' + e.round, '', 1300); break;
      case 'roundEnd': { SFX.ko(); const w = e.winner; announce(e.why === 'ko' ? 'K.O.' : 'TIME', w >= 0 ? FIGHTERS[s.fighters[w].char].name + ' takes the round' : 'Draw', 2200); break; }
      case 'match': showResults(g, e.winner); break;
    }
  }
}

function showResults(g, w) {
  const f = g.s.fighters[w], c = FIGHTERS[f.char];
  $('resultTitle').textContent = c.name.toUpperCase() + ' WINS';
  const who = g.mode === 'cpu' ? (w === 0 ? 'You win the Arena Duel.' : 'The CPU takes this one.') : g.mode === 'demo' ? 'CPU showcase complete.' : `Player ${w + 1} wins.`;
  $('resultLine').textContent = `${who} Rounds ${g.s.fighters[0].wins}–${g.s.fighters[1].wins}`;
  g.matchHash=hashState(g.s);
  $('results').hidden = false; $('rematch').focus({preventScroll:true});
}

const shotGeo=new THREE.SphereGeometry(.22,12,8);
const cageGeo=new THREE.IcosahedronGeometry(.8,0);
const orbMaterial=new THREE.MeshBasicMaterial({color:0xffffff});
function releaseParticle(m) {
  scene.remove(m);
  for(const c of m.children)if(c.isSprite||c.geometry===cageGeo)c.material.dispose();
}
function syncWorld(g, dt, time) {
  const s = g.s;
  if(g.reduced)time=0;
  s.fighters.forEach((f, i) => g.views[i].sync(f, s, dt, time));
  // props
  for (const o of s.objects) {
    let m = g.props.get(o.id);
    if (!m) { m = isArchive && o.kind === 'crate' && assets.archiveCoffer ? assets.archiveCoffer.scene.clone(true) : propTemplate(o.kind === 'crate' ? 'Prop_Crate' : 'Prop_Urn'); g.props.set(o.id, m); scene.add(m); }
    m.visible = o.state !== 'broken';
    m.position.set(o.x, o.y - (o.state === 'held' ? 0.45 : 0), o.z);
    if (o.state === 'thrown') { m.rotation.x += dt * 9; m.rotation.z += dt * 5; } else if (o.state === 'rest') m.rotation.set(0, 0, 0);
  }
  // fragments
  const live = new Set();
  for (const q of s.fragments) {
    live.add(q.id);
    let m = g.frags.get(q.id);
    if (!m) {
      m = propTemplate('Prop_Fragment');
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({map: GLOW, color: 0xff6fd8, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false}));
      glow.scale.setScalar(1.6);
      m.add(glow);
      g.frags.set(q.id, m); scene.add(m);
    }
    m.position.set(q.x, g.reduced?q.y:q.y + 0.12 * Math.sin(time * 3 + q.id), q.z);
    m.rotation.y = g.reduced?0:time * 2 + q.id;
  }
  for (const [id, m] of g.frags) if (!live.has(id)) { releaseParticle(m); g.frags.delete(id); }
  // projectiles
  const shots = new Set();
  for (const p of s.projectiles) {
    shots.add(p.id);
    let m = g.shots.get(p.id);
    if (!m) {
      const col = new THREE.Color(FIGHTERS[s.fighters[p.owner].char].color);
      m = new THREE.Group();
      if (p.kind === 'prison') {
        const cage = new THREE.Mesh(cageGeo, new THREE.MeshBasicMaterial({color: col, wireframe: true, transparent: true, opacity: 0.9}));
        m.add(cage);
      } else m.add(new THREE.Mesh(shotGeo, orbMaterial));
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({map: GLOW, color: col, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false}));
      glow.scale.setScalar(p.kind === 'prison' ? 3 : 1.4);
      m.add(glow);
      g.shots.set(p.id, m); scene.add(m);
    }
    m.position.set(p.x, p.y, p.z);
    if(!g.reduced){m.rotation.y += dt * 6; m.rotation.x += dt * 4;}
    if (dt && !g.reduced && Math.random() < 0.6) burst(p.x, p.y, p.z, FIGHTERS[s.fighters[p.owner].char].color, 1, 0.6, 0.35, 0.3, false);
  }
  for (const [id, m] of g.shots) if (!shots.has(id)) { releaseParticle(m); g.shots.delete(id); }
  if (padRunes) padRunes.material.emissiveIntensity = 1.4 + 0.8 * Math.sin(time * 4);
  portalLight.intensity = 26 + 8 * Math.sin(time * 1.7);
}

// Dynamic arena camera: frames both fighters, zooms with separation, elevated angle,
// reframes transformations, fades pillars that block the view, optional shake.
const ray = new THREE.Raycaster();
// Fit a conservative fighter envelope in the Archive's portrait combat camera.
// Distance is along the original (0,.55,.85) orbit ray, not world Z.
// Use both slots even while one transforms; all calculations are visual only.
function archivePortraitDistance(fighters, target, aspect, fov, floor) {
  const n = Math.hypot(.55,.85), tangent = Math.tan(fov * Math.PI / 360);
  let dist = floor;
  for (const f of fighters) for (const x of [f.x-1.1,f.x+1.1]) for (const y of [f.y,f.y+3]) for (const z of [f.z-.85,f.z+.85]) {
    const dy=y-target.y,dz=z-target.z;
    const along=(.55*dy+.85*dz)/n, vertical=(.85*dy-.55*dz)/n;
    const depth=Math.max(Math.abs(x-target.x)/(tangent*aspect*.90),Math.abs(vertical)/(tangent*.90),.1);
    dist=Math.max(dist,(depth+along)/n);
  }
  return dist;
}

function updateCamera(g, dt) {
  const s = g.s, [a, b] = s.fighters;
  const target = new THREE.Vector3((a.x + b.x) / 2, (a.y + b.y) / 2 + 1.1, (a.z + b.z) / 2);
  const sep = Math.hypot(a.x - b.x, a.z - b.z) + Math.abs(a.y - b.y) * 0.8;
  let dist = Math.min(22, Math.max(8.5, 6.5 + sep * 0.8));
  const aspect = camera.aspect;
  const portrait = isArchive && aspect > 0 && aspect < 1;
  if (aspect < 1) dist *= 1.35;
  const focus = s.fighters.find((f) => f.state === 'transform' || (f.state === 'attack' && f.move === 'U' && f.st < 30));
  if (focus && !g.reduced && !portrait) { target.lerp(new THREE.Vector3(focus.x,focus.y+1.3,focus.z),.26);dist*=.88; }
  const r = Math.hypot(target.x, target.z);
  if (r > 11) { target.x *= 11 / r; target.z *= 11 / r; }
  const desired = target.clone().add(new THREE.Vector3(0, dist * 0.55, dist * 0.85));
  const k = 1 - Math.exp(-dt * (focus ? 3 : 4.5));
  const priorDistance = g.camPos.distanceTo(g.camTarget) / Math.hypot(.55,.85);
  g.camTarget.lerp(target, k);
  if(isArchive && !portrait){
    // Lower the eye for lateral duels. Rise to separate fighters on the depth axis.
    const elevation=.33+.32*Math.abs(a.z-b.z)/Math.max(3,sep);
    const pitch=g.pitch=THREE.MathUtils.lerp(g.pitch??elevation,elevation,k);
    const y=Math.sin(pitch),z=Math.cos(pitch),tan=Math.tan(camera.fov*Math.PI/360);
    let safe=0;
    for(const f of [a,b])for(const dy of [f.y-g.camTarget.y,f.y+3-g.camTarget.y]){
      const dz=f.z-g.camTarget.z;
      safe=Math.max(safe,y*dy+z*dz+Math.max((Math.abs(f.x-g.camTarget.x)+1.05)/(tan*aspect*.87),(Math.abs(z*dy-y*dz)+.4)/(tan*.72)));
    }
    const d=Math.max(safe,THREE.MathUtils.lerp(priorDistance*Math.hypot(.55,.85),dist*.94,k));

    g.camPos.copy(g.camTarget).add(new THREE.Vector3(0,d*Math.sin(g.pitch),d*Math.cos(g.pitch)));
  } else if (portrait) {
    // Zoom outward immediately when needed to avoid clipping; ease back in.
    const safe = archivePortraitDistance(s.fighters,g.camTarget,aspect,camera.fov,dist);
    const actual = Math.max(safe, priorDistance + (safe-priorDistance)*k);
    g.camPos.copy(g.camTarget).add(new THREE.Vector3(0,actual*.55,actual*.85));
  } else g.camPos.lerp(desired, k);
  camera.position.copy(g.camPos);
  if (g.shake > 0) {
    if (!portrait) {
      camera.position.x += (Math.random() - 0.5) * g.shake * intensity() * .6;
      camera.position.y += (Math.random() - 0.5) * g.shake * intensity() * .6;
    }
    g.shake = Math.max(0, g.shake - dt * 1.6);
  }
  camera.lookAt(g.camTarget);
  // occlusion fade for pillars between camera and fighters
  let blocked = false;
  for (const f of s.fighters) {
    const p = new THREE.Vector3(f.x, f.y + 1, f.z), d = p.clone().sub(camera.position);
    ray.set(camera.position, d.clone().normalize());
    ray.far = d.length();
    if (ray.intersectObjects(occluders, false).length) blocked = true;
  }
  for (const o of occluders) { const want = blocked ? 0.3 : 1; o.material.opacity += (want - o.material.opacity) * Math.min(1, dt * 8); o.material.depthWrite = o.material.opacity > 0.95; }
}

function updateHud(g) {
  const s = g.s;
  s.fighters.forEach((f, i) => {
    const el = $('hud' + i), c = FIGHTERS[f.char];
    el.querySelector('.hp i').style.transform = `scaleX(${f.hp / c.hp})`;
    const res = el.querySelector('.res');
    res.querySelector('i').style.transform = `scaleX(${f.res / 100})`;
    res.classList.toggle('full', f.res >= 100 && f.asc === 0);
    res.classList.toggle('asc', f.asc > 0);
    el.querySelector('.ready').textContent = f.asc > 0 ? c.ascendant.toUpperCase() + (f.res >= 40 ? ' · ULTIMATE READY' : '') : f.res >= 100 ? 'ASCEND READY' : f.state==='guard'?'GUARD':f.held>=0?'THROW READY':f.cooldown>0?'SPECIAL '+(f.cooldown/TICK).toFixed(1)+'s':'';
    el.querySelector('.pips').textContent = '◆'.repeat(f.wins) + '◇'.repeat(Math.max(0, s.rounds - f.wins));
  });
  const player=s.fighters[0];
  const hint=s.phase!=='fight'||s.sentinel?.warning||g.mode==='demo'?'':player.held>=0?'Grab again to throw':
    s.objects.some(o=>o.state==='rest'&&Math.hypot(o.x-player.x,o.z-player.z)<1.6)?'Grab nearby cargo':
    player.res>=100&&!player.asc?'Ascend · Q / RT':'';
  if($('prompt').textContent!==hint)$('prompt').textContent=hint;
  $('timer').textContent = s.training ? '∞' : String(Math.ceil(s.timer / TICK));
  $('roundLbl').textContent = s.training ? 'TRAINING GROUNDS' : 'ROUND ' + s.round;
}

let hitboxGroup = null;
function updateHitboxes(g) {
  if (!g.hitbox) { if (hitboxGroup) hitboxGroup.visible = false; return; }
  if (!hitboxGroup) { hitboxGroup = new THREE.Group(); scene.add(hitboxGroup); }
  hitboxGroup.visible = true;
  for(const m of hitboxGroup.children){m.geometry.dispose();m.material.dispose();}
  hitboxGroup.clear();
  for (const f of g.s.fighters) {
    const hurt = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 1.9, 16, 1, true), new THREE.MeshBasicMaterial({color: 0x44ff88, wireframe: true}));
    hurt.position.set(f.x, f.y + 0.95, f.z);
    hitboxGroup.add(hurt);
    if (f.state === 'attack') {
      const mv = FIGHTERS[f.char].moves[f.move];
      const active = f.st > mv.startup && f.st <= mv.startup + mv.active;
      const r = mv.aoe || mv.reach || 0;
      if (r) {
        const arc = mv.aoe ? Math.PI * 2 : (mv.arc * Math.PI) / 180;
        const geo = new THREE.RingGeometry(0.3, r + 0.45, 32, 1, -arc / 2, arc).rotateX(-Math.PI / 2);
        const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({color: active ? 0xff3355 : 0xffcc33, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false}));
        m.position.set(f.x, f.y + 0.05, f.z);
        m.rotation.y = f.facing - Math.PI / 2;
        hitboxGroup.add(m);
      }
    }
  }
}

function loop(now) {
  const g = game;
  if (!g) return;
  const dtReal = Math.max(0,Math.min(0.25, (now - g.last) / 1000));
  g.last = now;
  g.frameTimes.push(dtReal * 1000);
  if (g.frameTimes.length > 120) g.frameTimes.shift();
  if (!g.paused) {
    g.acc += dtReal;
    let steps = 0;
    while (g.acc >= 1 / TICK && steps < 15) {
      // Suspend the simulation, never polling or buffered presses, on contact.
      if(g.stopTicks>0){g.stopTicks--;g.acc-=1/TICK;steps++;continue;}
      const ins = inputsFor(g).map(encodeInput);
      // The preview has no replay export. Avoid an unbounded input journal in training.
      step(g.s, ins);
      handleEvents(g);
      g.acc -= 1 / TICK;
      steps++;
    }
    if (steps === 15) g.acc = Math.min(g.acc,1/TICK);
  }
  const dt = g.paused ? 0 : dtReal, t = g.elapsed = (g.elapsed||0)+dt;
  if(g.announcement>0 && (g.announcement-=dt)<=0)$('announce').classList.remove('on');
  syncWorld(g, dt, t);
  syncArchiveCue(g);
  syncArchiveDrone(g,dt);
  updateFx(dt);
  updateCamera(g, dt);
  updateHud(g);
  updateHitboxes(g);
  renderer.render(scene, camera);
  // Keep refresh cadence independent of the bounded rolling sample window.
  g.perfFrames = (g.perfFrames + 1) % 30;
  if (g.perfFrames === 0) {
    const avg = g.frameTimes.reduce((a, b) => a + b, 0) / g.frameTimes.length;
    g.fps = 1000 / avg;
    $('perf').textContent = `${g.fps.toFixed(0)} fps · ${renderer.info.render.calls} draws · ${(renderer.info.render.triangles / 1000).toFixed(0)}k tris`;
  }
}

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);

async function beginMatch(withAudio) {
  if (game || starting || $('start').disabled) return;
  const roster = [...picks];
  const controls = [$('start'), $('stage'), ...document.querySelectorAll('.roster button:not(:disabled)')];
  starting = true;
  controls.forEach(control => { control.disabled = true; });
  try {
    if (withAudio) audio(true);
    await loadAll(roster);
    start(roster);
  } catch (e) {
    if (game) stop();
    console.error(e);
    $('loadStatus').textContent = 'Could not start the arena. Please try again.';
  } finally {
    starting = false;
    controls.forEach(control => { control.disabled = false; });
    if (!game) $('start').focus({preventScroll:true});
  }
}
$('start').onclick = () => beginMatch(true);
$('padMapping').onchange=resetInputs;
$('pauseBtn').onclick = togglePause;
$('resumeBtn').onclick = togglePause;
for (const id of ['quitBtn', 'quit2', 'quit3']) $(id).onclick = stop;
$('rematch').onclick = () => { stop(); return beginMatch(true); };
$('muteBtn').onclick = () => { muted = !muted; $('muteBtn').textContent = muted ? 'Sound off' : 'Sound on'; $('muteBtn').setAttribute('aria-pressed', String(muted)); };
$('hitboxBtn').onclick = () => { if (game) { game.hitbox = !game.hitbox; $('hitboxBtn').setAttribute('aria-pressed', String(game.hitbox)); if(!game.paused)canvas.focus({preventScroll:true}); } };
canvas.addEventListener('pointerdown',()=>canvas.focus({preventScroll:true}));
setupTouch();
requestAnimationFrame(controllerLoop);
if (params.get('autostart')) void beginMatch(false);
else loadAll().catch(e => console.error(e));
