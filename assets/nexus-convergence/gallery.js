// Recessed stacks surround the neutral court. Nothing in this file participates
// in collision or selection. The foreground is open along the camera rail.
import * as T from 'three';
import {courtMaterial,galleryProbe,randomSeries} from './astrolabe.js';

export function gallery(group,scene,glow) {
  const tau=2*Math.PI,rnd=randomSeries(251),dummy=new T.Object3D();
  const batch=new Map(),levels=[0,1,2].map(()=>new T.Group());
  group.add(...levels);
  const box=new T.BoxGeometry(),column=new T.CylinderGeometry(.82,1,1,12);
  const standard=(color,metalness,roughness)=>new T.MeshStandardMaterial({color,metalness,roughness});
  const stone=standard(0x355068,.14,.68),bronze=standard(0xd29851,.66,.35);
  const binding=standard(0xffffff,.08,.65);
  const lit=new T.MeshBasicMaterial({color:0xffd895,toneMapped:false});
  const blue=new T.MeshBasicMaterial({color:0x73edff,toneMapped:false});
  const far=new T.MeshBasicMaterial({color:0x152638});
  const rect=(mat,x,y,z,w,h,d,angle=0,level=0,color=null,geo=box)=>{
    const key=level+'-'+mat.id+'-'+geo.id;
    if(!batch.has(key))batch.set(key,{mat,geo,level,items:[]});
    dummy.position.set(x,y,z);dummy.rotation.set(0,angle,0);dummy.scale.set(w,h,d);
    dummy.updateMatrix();batch.get(key).items.push([dummy.matrix.clone(),color]);
  };
  // Two receding layers of flying buttresses and lantern windows.
  for(let i=-27;i<=27;i++){
    const a=i*.073,r=33+rnd()*10,h=11+rnd()*23;
    const x=r*Math.sin(a),z=-r*Math.cos(a);
    rect(far,x,h/2-9,z,2.4,h,4,-a);
    for(let j=0;j<6;j++)rect(lit,x-2.1*Math.sin(a),h-10-j*1.65,z+2.1*Math.cos(a),.19,1,.12,-a,1);
  }
  const colors=[0x803c35,0x245156,0x58403c,0x345174,0x846340,0x522f36];
  for(let i=-9;i<=9;i++){
    const a=i*.211,s=Math.sin(a),c=Math.cos(a);
    const put=(mat,u,y,r,w,h,d,t=0,color=null,geo)=>rect(mat,s*r+c*u,y,-c*r+s*u,w,h,d,-a,t,color,geo);
    put(stone,0,-1.85,19,4.15,4,4);
    put(bronze,0,.17,17.4,3.8,.19,1);
    put(blue,0,-.13,16.92,3.45,.055,.1);
    put(stone,1.98,5,18.65,.48,10,.48,0,null,column);
    for(const y of [.5,.85,5.8,9.6,10])put(bronze,1.98,y,18.65,.58,.21,.58,0,null,column);
    put(lit,1.98,3.3,18.16,.085,4.47,.08);
    put(stone,0,10.4,18.9,4.1,.65,1.8);
    put(bronze,0,10.05,18.16,3.95,.1,.4);
    if(!i)continue;
    put(far,0,4,20,4.15,8,.8);
    for(let row=0;row<9;row++){
      const y=.39+row*.66;
      put(bronze,0,y,19.31,3.64,.085,.7);
      if(row%3===0)put(lit,0,y-.055,18.98,3.4,.03,.08,1);
      for(let j=-7;j<=7;j++){
        const h=.36+rnd()*.22;
        put(binding,j*.214,y+.05+h/2,19.29,.196,h,.38,1,colors[Math.floor(rnd()*colors.length)]);
        if(rnd()>.63)put(bronze,j*.214,y+.19,19.08,.18,.037,.045,2);
      }
    }
    for(let j=-2;j<=2;j++)put(j===0?blue:lit,j*.47,7.42,19,.19,2.51-Math.abs(j)*.48,.12);
    for(let j=0;j<13;j++){
      const theta=(j-6)*Math.PI/13;
      const x=Math.sin(theta)*1.68,y=7.5+1.68*Math.cos(theta);
      put(bronze,x,y,18.75,.36,.36,.4,1);
    }
  }
  // The dial is centered behind the original Sentinel, outside the playable disc.
  const halo=new T.Group();halo.position.set(0,3.65,-19.5);group.add(halo);
  for(const [r,d,m] of [[2.66,.08,bronze],[2.84,.034,blue],[3.38,.11,bronze],[3.59,.036,lit]]){
    halo.add(new T.Mesh(new T.TorusGeometry(r,d,6,80),m));
  }
  for(let j=0;j<60;j++){
    const a=j*tau/60;
    rect(j%5?bronze:lit,3.11*Math.sin(a),3.65+3.11*Math.cos(a),-19.35,j%5?.08:.22,j%5?.08:.22,.12);
  }
  // Soft, selective emission around practical lights, never a full-screen blur.
  const sprite=new T.SpriteMaterial({map:glow,color:0xffad51,opacity:.38,depthWrite:false,blending:T.AdditiveBlending});
  for(let i=-4;i<=4;i++){
    const a=i*.422,lamp=new T.Sprite(sprite);
    lamp.position.set(16.5*Math.sin(a),i?1.08:3.5,-16.5*Math.cos(a));lamp.scale.setScalar(i?3:6);levels[1].add(lamp);
    if(i){
      rect(bronze,lamp.position.x,.36,lamp.position.z,.34,.78,.34,-a);
      rect(lit,lamp.position.x,.95,lamp.position.z,.165,.47,.165,-a);
    }
  }
  for(const {mat,geo,level,items} of batch.values()){
    const m=new T.InstancedMesh(geo,mat,items.length);
    items.forEach(([matrix,color],i)=>{m.setMatrixAt(i,matrix);if(color)m.setColorAt(i,new T.Color(color));});
    m.computeBoundingSphere();levels[level].add(m);
  }
  // Analytic shafts taper into the galleries, with soft lateral and vertical fades.
  const shaftMat=new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,
    side:T.DoubleSide,forceSinglePass:true,
    vertexShader:'varying vec2 v; void main(){v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 v; void main(){float a=sin(3.14159*v.y)*pow(max(0.,sin(v.x*3.14159)),2.); gl_FragColor=vec4(.45,.78,1.,a*.16);}'});
  const plane=new T.PlaneGeometry(1,1);
  for(const i of [-2,-1,1,2]){
    const m=new T.Mesh(plane,shaftMat);m.scale.set(i%2?4:2,18,1);m.rotation.z=-.36;
    m.position.set(i*5,5,-13+Math.abs(i)*2);levels[1].add(m);
  }
  // Debossed lower panels and radial light pools under the brass lamps.
  const poolMaterial=new T.MeshBasicMaterial({map:glow,color:0xf2a453,transparent:true,
    opacity:.47,depthWrite:false,blending:T.AdditiveBlending});
  for(let j=-4;j<=4;j++){
    const a=j*.422, pool=new T.Mesh(plane,poolMaterial);
    pool.rotation.x=-Math.PI/2;pool.scale.set(6,6,1);
    pool.position.set(Math.sin(a)*14.9,.012,-Math.cos(a)*14.9);levels[1].add(pool);
  }
  const floor=new T.Mesh(new T.CircleGeometry(15,128),stone);
  floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;group.add(floor);
  const drum=new T.Mesh(new T.CylinderGeometry(15,14,2,96,1,true),stone);
  drum.position.y=-1.01;group.add(drum);
  for(const [r,y,m] of [[14.93,.008,blue],[15,-.29,bronze],[14.74,-.63,blue]]){
    const edge=new T.Mesh(new T.TorusGeometry(r,.047,6,128),m);
    edge.rotation.x=-Math.PI/2;edge.position.y=y;group.add(edge);
  }
  let probe,tier;
  return function grade(q){
    if(q===tier)return;
    if(tier){
      const {map,normalMap,aoMap}=floor.material;
      map.dispose();normalMap?.dispose();aoMap?.dispose();floor.material.dispose();
    }
    tier=q;
    floor.material=courtMaterial(q);
    floor.material.color.set(0xc5c1b8);
    levels[1].visible=q!=='low';levels[2].visible=q==='high';
    scene.environment=q==='low'?null:(probe??=galleryProbe());
    scene.environmentIntensity=.68;
    scene.fog=new T.FogExp2(0x1d394d,q==='low' ? .022 : .026);
  };
}
