/* Original prototype meshes. All final art remains replaceable by Blender assets. */
import {THREE,createRenderer} from '../../assets/wwg-three-scene.js';
import {seeded} from '../../assets/wwg-world-core.js';
import {AREAS,available,LIMIT,THERMAL_RADIUS} from './model.js';
import {REFINERY_PARTS,refineryTriangles} from './refinery-geometry.js';
const PALETTES={
 home:{sky:0x4d6a76,ground:0x876b50,high:0xc2a473,low:0x544f48,rock:0x585255,sun:0xffdfad},
 moon:{sky:0x080e20,ground:0x696b7e,high:0xa5a9bf,low:0x393e53,rock:0x4c5367,sun:0xd7e7ff},
 rime:{sky:0x355873,ground:0x709eb0,high:0xcedce6,low:0x3b7189,rock:0x649db7,sun:0xbdefff},
 vandal:{sky:0x44242b,ground:0x794d43,high:0xd99871,low:0x4a303a,rock:0x69433c,sun:0xffb38a}
};
const COLORS={ore:0xed994e,alloy:0x9bc1db,crystal:0xa695ff,fuel:0x78f19c,cell:0x6de8fb,relay:0x66dfef,depot:0xf4b85c,survey:0xb5e5ff,claim:0x8ef4c3,vault:0xf8ad75};
const height=(x,z)=>.16*Math.sin(x*.24)*Math.cos(z*.19);
export function createWorld(canvas,{lighting='classic',forceSoftware=false}={}){
 const renderer=createRenderer(canvas,{maxTriangles:9000,forceSoftware}),scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(48,1,.1,180);
 // Opt-in comparison: original lighting and software fallback stay unchanged.
 const enhanced=lighting==='enhanced'&&renderer.mode==='webgl2';
 renderer.shadowMap.enabled=false;
 let area='',ground,player,ship,enemy,pulseBeam,thermalBeacon=null,nodes=new Map(),timer=0,renderWidth=0,renderHeight=0;const root=new THREE.Group();scene.add(root);
 const light=new THREE.HemisphereLight(0xd5edff,0x444257,2.3),sun=new THREE.DirectionalLight(0xffffff,3.1);sun.position.set(-20,30,14);scene.add(light,sun);
 if(enhanced){
  // A single bounded sun pass, not an unbounded terrain-wide shadow.
  Object.assign(sun.shadow.camera,{left:-30,right:30,top:30,bottom:-30,near:1,far:85});
  sun.shadow.camera.updateProjectionMatrix();sun.shadow.mapSize.set(1024,1024);
  sun.shadow.bias=-.0002;sun.shadow.normalBias=.035;
 }
 const mat=(color,extra={})=>new THREE.MeshStandardMaterial({color,roughness:.78,metalness:.12,flatShading:true,...extra});
 function mesh(parent,geometry,material,x=0,y=0,z=0){const m=new THREE.Mesh(geometry,material);m.position.set(x,y,z);parent.add(m);return m}
 const box=(p,w,h,d,m,x=0,y=0,z=0)=>mesh(p,new THREE.BoxGeometry(w,h,d),m,x,y,z);
 const group=(p,x=0,y=0,z=0)=>{const g=new THREE.Group();g.position.set(x,y,z);p.add(g);return g};
 function disposeWorld(){const geo=new Set(),mats=new Set();root.traverse(o=>{if(o.geometry)geo.add(o.geometry);if(o.material)for(const m of Array.isArray(o.material)?o.material:[o.material])mats.add(m)});for(const g of geo)g.dispose();for(const m of mats)m.dispose();root.clear();nodes.clear()}
 function makeShip(p){
   const g=group(p),hull=mat(0xb6c9ce,{metalness:.55}),black=mat(0x253a48,{metalness:.4}),glow=mat(0x74f5ed,{emissive:0x1a8c8f,emissiveIntensity:1.4});
   const body=mesh(g,new THREE.CylinderGeometry(.43,.8,3.4,8),hull,0,.8,0);body.rotation.x=Math.PI/2;
   const nose=mesh(g,new THREE.ConeGeometry(.48,1.4,8),hull,0,.8,-2.25);nose.rotation.x=-Math.PI/2;
   box(g,2.7,.18,1.35,hull,0,.55,.45);box(g,.8,.5,1.12,black,0,1.3,-.75);
   for(const side of [-1,1]){const e=mesh(g,new THREE.CylinderGeometry(.34,.44,1.45,8),black,side*1.05,.65,.6);e.rotation.x=Math.PI/2;const ring=mesh(g,new THREE.CylinderGeometry(.32,.32,.09,8),glow,side*1.05,.65,1.37);ring.rotation.x=Math.PI/2;box(g,.16,.55,.85,hull,side*1.17,.9,.85)}
   for(const side of [-1,1])box(g,.18,.5,.65,black,side*.65,.16,.3);
   return g;
 }
 function makePlayer(){
  const g=group(root),suit=mat(0xe3ccaa),dark=mat(0x27343c),visor=mat(0x88d7e1,{metalness:.7,emissive:0x17424c});
  box(g,.48,.65,.32,suit,0,1.05,0);mesh(g,new THREE.SphereGeometry(.26,9,6),dark,0,1.56,0);box(g,.39,.23,.22,visor,0,1.59,-.16);
  box(g,.34,.45,.22,dark,0,1.08,.27);
  for(const side of [-1,1]){box(g,.16,.5,.18,suit,side*.33,1.04,0);box(g,.17,.52,.2,dark,side*.15,.42,0)}
  return g;
 }
 function makeDrone(){
  const g=group(root),h=mat(0x414953,{metalness:.65}),e=mat(0xff5f51,{emissive:0xd22120,emissiveIntensity:1.5});
  mesh(g,new THREE.IcosahedronGeometry(.62,0),h,0,0,0);box(g,1.85,.13,.3,h);for(const side of [-1,1])mesh(g,new THREE.CylinderGeometry(.3,.3,.13,8),e,side*.83,0,0);mesh(g,new THREE.SphereGeometry(.18,8,5),e,0,0,-.55);return g;
 }
 // Original Vandal cache, matching the isolated Blender master silhouette.
 // Until its reviewed GLB can be transferred, use this lightweight mesh fallback.
 function makeVault(g,raided){
  const shell=mat(0x39271e,{metalness:.7,roughness:.55}),rail=mat(0x79502d,{metalness:.65}),lidMat=mat(0x553d31,{metalness:.7}),amber=mat(0xf27a1f),cyan=mat(0x2baabf);
  box(g,1.8,.18,1.16,shell,0,.1,0);
  for(const z of [-.52,.52])box(g,1.8,.60,.12,shell,0,.46,z);
  for(const x of [-.84,.84])box(g,.12,.60,.92,shell,x,.46,0);
  for(const x of [-.90,.90])box(g,.24,.83,1.30,rail,x,.415,0);
  box(g,1.4,.13,.16,rail,0,.165,.56);
  const lid=group(g,0,.78,-.61);
  box(lid,1.92,.18,1.22,lidMat,0,.09,.61);
  const latch=box(g,.46,.25,.14,amber,0,.625,.59);
  const payload=box(g,.84,.10,.70,cyan,0,.44,0);
  const vault={lid,latch,payload,open:raided?1:0};
  updateVault(vault,raided,0);
  return vault;
 }
 function updateVault(vault,raided,dt,reducedMotion=false){
  // Reloading an already completed raid constructs the final pose immediately.
  // During play, only the visual lid interpolates; loot and eligibility stay in model.js.
  vault.open=raided?(reducedMotion?1:Math.min(1,vault.open+Math.max(0,Math.min(.1,Number.isFinite(dt)?dt:0))/.65)):0;
  const t=vault.open;
  vault.lid.rotation.x=-Math.PI*105/180*t*t*(3-2*t);
  vault.payload.visible=vault.latch.visible=!raided;
 }
 function makeNode(n,s){
  const g=group(root,n.x,height(n.x,n.z),n.z),color=COLORS[n.kind]||0xffffff,m=mat(color,{emissive:color,emissiveIntensity:.13}),dark=mat(0x394654);
  const ring=mesh(g,new THREE.TorusGeometry(.87,.045,4,16),m,0,.07,0);ring.rotation.x=-Math.PI/2;
  const vault=n.kind==='vault'?makeVault(g,s.raided):null;
  if(vault){/* cache geometry already built */}
  else if(['ore','crystal','alloy','fuel'].includes(n.kind)){
   for(let i=0;i<3;i++){const part=mesh(g,new THREE.ConeGeometry(.25+i*.10,.65+i*.20,5),m,(i-1)*.35,.35+i*.10,(i%2)*.25);part.rotation.z=(i-1)*.22}
  }else if(n.kind==='depot'){
   // PC2-authored portable art variant. Keep marker, node origin and model authority.
   for(const part of REFINERY_PARTS){
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(refineryTriangles(part),3));
    geometry.computeVertexNormals();
    const material=mat(new THREE.Color(...part.color),{metalness:part.metalness,roughness:part.roughness});
    const component=mesh(g,geometry,material);component.name=part.name;
   }
  }else{
   box(g,1.2,.35,1.2,dark,0,.18,0);box(g,.62,.94,.58,m,0,.75,0);box(g,.7,.12,.7,dark,0,1.27,0);
   if(n.kind==='relay'||n.kind==='claim'){box(g,.11,1.55,.11,dark,0,1.8,0);mesh(g,new THREE.OctahedronGeometry(.30),m,0,2.58,0)}
  }
  const beacon=mesh(g,new THREE.OctahedronGeometry(.18),m,0,2.9,0);nodes.set(n.id,{g,beacon,ring,n,vault});
 }
 function rebuild(s){
  disposeWorld();thermalBeacon=null;area=s.area;
  const cast=enhanced&&area==='moon';
  renderer.shadowMap.enabled=cast;sun.castShadow=cast;
  if(!cast&&sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null;}
  const p=PALETTES[area];scene.background=new THREE.Color(p.sky);scene.fog=new THREE.Fog(p.sky,35,84);sun.color.setHex(p.sun);
  const terrain=new THREE.PlaneGeometry(100,100,24,24);terrain.rotateX(-Math.PI/2);const pos=terrain.attributes.position,colors=[],base=new THREE.Color(p.ground),hi=new THREE.Color(p.high),lo=new THREE.Color(p.low);
  for(let i=0;i<pos.count;i++){const x=pos.getX(i),z=pos.getZ(i);pos.setY(i,height(x,z));const t=.5+.5*Math.sin(x*.22+Math.sin(z*.13)*2)*Math.cos(z*.26),c=base.clone().lerp(t>.5?hi:lo,Math.abs(t-.5)*.55);colors.push(c.r,c.g,c.b)}
  terrain.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));terrain.computeVertexNormals();ground=mesh(root,terrain,mat(0xffffff,{vertexColors:true}));ground.receiveShadow=cast;
  const random=seeded(5432+['home','moon','rime','vandal'].indexOf(area)*731),rock=mat(p.rock);
  for(let i=0;i<45;i++){const x=(random()-.5)*85,z=(random()-.5)*85;if(Math.abs(x)<LIMIT+1&&Math.abs(z)<LIMIT+1)continue;const a=.6+random()*2.5;const r=mesh(root,new THREE.DodecahedronGeometry(a,0),rock,x,a*.35,z);r.scale.set(1+random(),.5+random(),1);r.rotation.y=random()*6}
  const pad=AREAS[area].pad,g=group(root,pad.x,.02,pad.z),deck=mat(0x334753,{metalness:.32}),trim=mat(0x85e2d9,{emissive:0x216e6f,emissiveIntensity:.75});
  mesh(g,new THREE.CylinderGeometry(2.5,2.6,.18,12),deck,0,.09,0);const ring=mesh(g,new THREE.TorusGeometry(2.13,.055,5,24),trim,0,.22,0);ring.rotation.x=-Math.PI/2;box(g,.12,.05,3.5,trim,0,.22,0);
  ship=makeShip(g);ship.position.y=.18;
  for(const n of AREAS[area].nodes)makeNode(n,s);
  if(area==='rime'){
   const shelterMaterial=mat(0x87e9f5,{emissive:0x328ba4,emissiveIntensity:.9}),poleMaterial=mat(0x334c5c,{metalness:.4});
   function shelter(point){
    const zone=group(root,point.x,.25,point.z);
    const hoop=mesh(zone,new THREE.TorusGeometry(THERMAL_RADIUS,.045,5,48),shelterMaterial);hoop.rotation.x=-Math.PI/2;
    for(let i=0;i<4;i++){const a=i*Math.PI/2+Math.PI/4,x=Math.cos(a)*THERMAL_RADIUS,z=Math.sin(a)*THERMAL_RADIUS;box(zone,.13,.85,.13,poleMaterial,x,.25,z);mesh(zone,new THREE.OctahedronGeometry(.14),shelterMaterial,x,.75,z)}
    return zone;
   }
   shelter(pad);thermalBeacon=shelter(AREAS.rime.nodes.find(n=>n.kind==='survey'));
  }
  player=makePlayer();enemy=makeDrone();enemy.visible=false;
  if(cast){
   // Only the ship, player and authored refinery cast onto the lunar ground.
   for(const g of [ship,player])g.traverse(o=>{if(o.isMesh)o.castShadow=true});
   const depot=[...nodes.values()].find(({n})=>n.kind==='depot');
   depot?.g.traverse(o=>{if(o.isMesh&&o.name)o.castShadow=true});
  }
  const beamGeo=new THREE.BufferGeometry();
  beamGeo.setAttribute('position',new THREE.Float32BufferAttribute([0,0,0,0,0,0],3));
  pulseBeam=new THREE.Line(beamGeo,new THREE.LineBasicMaterial({color:0x8df5ff}));
  pulseBeam.frustumCulled=false;pulseBeam.visible=false;root.add(pulseBeam);
  if(area==='moon'||area==='vandal'){
   const base=group(root,-3,.2,-19),metal=mat(0x52626f),glass=mat(area==='moon'?0x91d6e3:0xe38876,{emissive:0x234353});
   for(const x of [-6,0,6]){box(base,4,2.4,3.7,metal,x,1.2,0);box(base,3.3,.15,3.1,glass,x,2.47,0);box(base,1.1,.8,.08,glass,x,1.5,1.9)}
   box(base,.24,4,.24,metal,0,2,2.4);mesh(base,new THREE.SphereGeometry(.3,8,5),glass,0,4.2,2.4);
  }
 }
 function render(s,dt,reducedMotion=false){
  if(area!==s.area)rebuild(s);timer+=Math.min(dt,.1);
  for(const {g,beacon,ring,n,vault} of nodes.values()){const active=available(s,n);g.visible=!!vault||active;beacon.visible=ring.visible=active;if(vault)updateVault(vault,s.raided,dt,reducedMotion);beacon.position.y=2.9+.13*Math.sin(timer*2+n.x);beacon.rotation.y=timer}
  if(thermalBeacon)thermalBeacon.visible=s.surveyed;
  ship.visible=s.ship;player.position.set(s.player.x,height(s.player.x,s.player.z),s.player.z);
  if(s.enemy){enemy.visible=true;enemy.position.set(s.enemy.x,1.2+.12*Math.sin(timer*4),s.enemy.z);enemy.rotation.y=Math.atan2(s.enemy.x-s.player.x,s.enemy.z-s.player.z)}else enemy.visible=false;
  // One stationary, short confirmed-hit trace; no strobe or trace for reduced motion.
  const fx=s.pulseFx;
  pulseBeam.visible=!!fx&&fx.ttl>0&&!reducedMotion;
  if(pulseBeam.visible){
   const p=pulseBeam.geometry.attributes.position;
   p.setXYZ(0,fx.from.x,height(fx.from.x,fx.from.z)+1.2,fx.from.z);
   p.setXYZ(1,fx.to.x,1.2,fx.to.z);p.needsUpdate=true;
  }
  camera.position.set(s.player.x+10,18,s.player.z+19);camera.lookAt(s.player.x,.1,s.player.z-2);
  const rect=renderer.domElement.getBoundingClientRect(),w=Math.max(1,Math.round(rect.width)),h=Math.max(1,Math.round(rect.height));
  if(renderWidth!==w||renderHeight!==h){renderWidth=w;renderHeight=h;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false)}
  renderer.render(scene,camera);
 }
 function diagnostics(){return {mode:renderer.mode,lighting:renderer.shadowMap.enabled?'enhanced':'classic',width:renderer.domElement.width,height:renderer.domElement.height,calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,shadowMap:!!sun.shadow.map,geometries:renderer.info.memory?.geometries??null};}
 function dispose(){disposeWorld();if(sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null;}renderer.dispose?.();}
 return {render,mode:renderer.mode,canvas:renderer.domElement,diagnostics,dispose};
}
