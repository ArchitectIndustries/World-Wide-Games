// Cosmetic, post-mixer corrections for the original Convergence rigs. All distances
// are metres. Never write to the fighter, collision volumes or animation clips.
import { Vector3, Quaternion, BufferAttribute, MathUtils, Color } from 'three';

const geometryCache = new WeakMap();
const {clamp} = MathUtils;

// The TRELLIS bakes use green and blue in the ORM image. Red is effectively empty,
// not a usable occlusion channel. Derive shallow cavities from the local surface,
// plus textile and rigid accessory masks from the actual deformation weights.
// One normalized 3-byte attribute, shared between clones, no extra render passes.
function finish(mesh) {
  const g = mesh.geometry;
  if (geometryCache.has(g)) return geometryCache.get(g);
  const {position:p, normal:n, skinIndex:j, skinWeight:w} = g.attributes;
  const mask = new Uint8Array(p.count * 3);
  const cavity = new Float32Array(p.count), count = new Uint16Array(p.count);
  function edge(a,b) {
    const x=p.getX(b)-p.getX(a), y=p.getY(b)-p.getY(a), z=p.getZ(b)-p.getZ(a);
    const d = Math.sqrt(x*x + y*y + z*z);
    if (d < .00001 || d > .16) return;
    cavity[a] += (x*n.getX(a)+y*n.getY(a)+z*n.getZ(a)) / d;
    cavity[b] -= (x*n.getX(b)+y*n.getY(b)+z*n.getZ(b)) / d;
    count[a]++; count[b]++;
  }
  if (g.index) {
    const t = g.index.array;
    for (let i=0; i<t.length; i+=3) {
      edge(t[i],t[i+1]); edge(t[i+1],t[i+2]); edge(t[i+2],t[i]);
    }
  }
  const names = mesh.skeleton.bones.map(b => b.name);
  const fabric = names.map(name => /^(cape|hair|wing)/.test(name));
  const hard = names.map(name => /^weapon/.test(name));
  const left = names.indexOf('footL'), right = names.indexOf('footR');
  // Find heel/toe/side support vertices once, then skin just those points each
  // frame. Include slanted normals for the instant a sprinting boot rolls over.
  const probes = [new Set(), new Set()];
  const directions = [[0,0]];
  for (const slope of [.3,1,2.2]) for (let k=0;k<8;k++) {
    directions.push([slope*Math.cos(k*Math.PI/4),slope*Math.sin(k*Math.PI/4)]);
  }
  const size=directions.length;
  const best = new Float32Array(2*size).fill(Infinity), ids = new Int32Array(2*size).fill(-1);
  for (let i=0; i<p.count; ++i) {
    let cloth=0, metal=0;
    for (let k=0;k<4;k++) {
      const bone=j.getComponent(i,k), weight=w.getComponent(i,k);
      if (fabric[bone]) cloth+=weight;
      if (hard[bone]) metal+=weight;
    }
    mask[3*i] = Math.round(255*clamp(cloth,0,1));
    mask[3*i+1] = Math.round(255*clamp(metal,0,1));
    mask[3*i+2] = Math.round(255*clamp(1.25*cavity[i]/(count[i]||1),0,.32));
    const joint=j.getX(i);
    if ((joint!==left && joint!==right) || w.getX(i)<.4) continue;
    for (let h=0;h<directions.length;h++) {
      const slot=h+(joint===left?0:size);
      const y=p.getY(i)+.64*(p.getX(i)*directions[h][0]+p.getZ(i)*directions[h][1]);
      if (y < best[slot]) { best[slot]=y; ids[slot]=i; }
    }
  }
  for (let i=0;i<ids.length;i++) if(ids[i]>=0) probes[i<size?0:1].add(ids[i]);
  g.setAttribute('nxSurface', new BufferAttribute(mask,3,true));
  const vertices = probes.map((set,i)=>({indices:[...set], bone:i===0?left:right})).filter(v=>v.indices.length);
  geometryCache.set(g,vertices);
  return vertices;
}

// Preserve authored base colour, tangent normals and microtexture. The TRELLIS bakes are
// dark and nearly fully metallic, so lift the albedo, give cloth and skin back their
// diffuse response, and separate the silhouette with a two-sided rim. Each view owns its
// clone, because hit flash and Ascendant glow differ between two copies of one fighter.
const RIM = {'arcanon':[.62,.52,1.25],'raijin-kade':[1.25,.50,.50],'colt-vesper':[1.25,.74,.40],'aegis-9':[.34,.85,.95],
  'hex-volt':[.38,.92,1.2],'embermaw':[1.35,.50,.20],'nexis':[.80,.48,1.4],'xylar-voss':[.62,1.0,.60]};
// [gamma, gain, saturation] per baked texture set, matched by eye to the roster concept sheet.
const LIFT = {'embermaw':[.84,1.35,1.5],'nexis':[.80,1.25,1.3],'raijin-kade':[.86,1.25,1.3],'colt-vesper':[.84,1.2,1.3],'xylar-voss':[.86,1.15,1.35],'hex-volt':[.88,1.1,1.25],'arcanon':[.88,1.1,1.3],'aegis-9':[1.1,1.02,1.1]};
function shade(source, id, look) {
  const m = source.clone();
  m.roughness = id==='aegis-9' ? .85 : id==='colt-vesper' ? 1.09 : 1;
  m.metalness = id==='embermaw' ? .38 : id==='aegis-9' ? .55 : .48;
  m.envMapIntensity = id==='aegis-9' ? .9 : 1.1;
  const lift = (LIFT[id]??[.88,1.1,1.2]).map(v => v.toFixed(3));
  m.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, look);
    shader.vertexShader = 'attribute vec3 nxSurface; varying vec3 vSurface;\n' +
      shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvSurface=nxSurface;');
    shader.fragmentShader = 'varying vec3 vSurface; uniform vec3 uRim, uAura; uniform float uFlash;\n' + shader.fragmentShader
      .replace('#include <map_fragment>', `#include <map_fragment>
        diffuseColor.rgb = pow(max(diffuseColor.rgb,0.), vec3(${lift[0]}))*${lift[1]};
        diffuseColor.rgb = max(mix(vec3(dot(diffuseColor.rgb,vec3(.2126,.7152,.0722))), diffuseColor.rgb, ${lift[2]}), 0.);`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + .26*vSurface.r - .09*vSurface.g,.23,.98);
        metalnessFactor = clamp(metalnessFactor*(1.0-.85*vSurface.r)+.23*vSurface.g,0.,1.);`)
      .replace('#include <aomap_fragment>', `#include <aomap_fragment>
        reflectedLight.indirectDiffuse *= 1.0-vSurface.b;
        reflectedLight.indirectSpecular *= 1.0-vSurface.b*.65;`)
      .replace('#include <opaque_fragment>', `
        float nxEdge = 1.0-clamp(dot(normal,normalize(vViewPosition)),0.,1.);
        vec3 nxUp = (viewMatrix*vec4(0.,1.,0.,0.)).xyz;
        outgoingLight += uRim*smoothstep(.55,1.,nxEdge)*nxEdge*nxEdge*(.16+.44*clamp(dot(normal,nxUp)*.5+.5,0.,1.));
        outgoingLight += uAura*(pow(nxEdge,2.)*1.1+.045);
        outgoingLight = mix(outgoingLight, vec3(1.7,1.62,1.55), uFlash*(.34+.5*nxEdge));
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'nexus-surface-2-'+lift;
  return m;
}

// A large yaw change between two authored poses (notably Raijin's rising strike)
// can interpolate a boot through the floor. Bend that knee in its existing plane
// rather than pushing the torso, weapon sockets and other foot up with it.
function bendKnee(foot, depth) {
  const shin=foot.parent, thigh=shin.parent;
  const hip=thigh.getWorldPosition(new Vector3());
  const knee=shin.getWorldPosition(new Vector3());
  const ankle=foot.getWorldPosition(new Vector3());
  const rotation=foot.getWorldQuaternion(new Quaternion());
  const upper=hip.distanceTo(knee), lower=knee.distanceTo(ankle);
  const target=ankle.clone();
  target.y+=Math.min(.4, depth-.016);
  const axis=target.clone().sub(hip), length=axis.length();
  if (length < Math.abs(upper-lower)+.001 || length >= upper+lower) return;
  axis.divideScalar(length);
  const pole=knee.clone().sub(hip);
  pole.addScaledVector(axis,-axis.dot(pole));
  if (pole.lengthSq()<.000001) return;
  const along=(length*length+upper*upper-lower*lower)/(2*length);
  const height=Math.sqrt(Math.max(0,upper*upper-along*along));
  const bend=hip.clone().addScaledVector(axis,along).addScaledVector(pole.normalize(),height);
  function aim(bone,from,to) {
    const local=bone.parent.getWorldQuaternion(new Quaternion()).invert();
    const delta=new Quaternion().setFromUnitVectors(from.applyQuaternion(local).normalize(),to.applyQuaternion(local).normalize());
    bone.quaternion.premultiply(delta);
  }
  aim(thigh,knee.sub(hip),bend.clone().sub(hip));
  const rotated=foot.getWorldPosition(new Vector3());
  aim(shin,rotated.sub(bend),target.sub(bend));
  foot.quaternion.copy(shin.getWorldQuaternion(new Quaternion()).invert()).multiply(rotation);
}

export function prepareRig(root, id) {
  const soles=[], chains=[], saved=[], skins=new Map();
  const look={uRim:{value:new Color(...(RIM[id]??[1,1,1]))},uAura:{value:new Color(0,0,0)},uFlash:{value:0}};
  let spine, head;
  function remember(bone) {
    saved.push([bone,bone.quaternion.clone()]);
    return bone;
  }
  root.traverse(o => {
    if (o.isSkinnedMesh && o.material?.name.endsWith('_LP_Skin')) {
      for (const {indices,bone} of finish(o)) {
        const foot=o.skeleton.bones[bone];
        soles.push({mesh:o,indices,foot});
      }
      if (!skins.has(o.material)) skins.set(o.material,shade(o.material,id,look));
      o.material=skins.get(o.material);
    }
    if (!o.isBone) return;
    if (/^(thigh|shin|foot)[LR]$/.test(o.name)) remember(o);
    if (o.name==='spine') spine=remember(o);
    if (o.name==='head') head=remember(o);
    const chain = /^(cape|tail|hair)([1-3])$/.exec(o.name);
    if (chain) chains.push({joint:remember(o), weight:+chain[2]/3, tail:chain[1]==='tail', bend:0, sway:0});
  });
  const rig = root.children.find(o=>o.name.endsWith('_Rig'));
  const restY = rig?.position.y;
  const point = new Vector3();
  let priorYaw, bank=0, lean=0, lift=0;

  function penetration({mesh,indices},floor) {
    let depth=0;
    for (const i of indices) {
      mesh.getVertexPosition(i,point).applyMatrix4(mesh.matrixWorld);
      depth=Math.max(depth,floor-point.y);
    }
    return depth;
  }

  function update(f, dt, reduced) {
    for (const [bone,q] of saved) q.copy(bone.quaternion);
    dt=clamp(dt,0,.08);
    const turn=f.facing-(priorYaw??f.facing);
    priorYaw=f.facing;
    const rate = dt ? Math.atan2(Math.sin(turn),Math.cos(turn))/dt : 0;
    const speed=clamp(Math.hypot(f.vx,f.vz)/8,0,1);
    const running=f.state==='run'||f.state==='dash';
    const recoil=f.state==='hit' ? Math.max(0,1-f.st/11) : 0;
    const landing=f.state==='land' ? Math.max(0,1-f.st/6) : 0;
    // Turn into a curved run while the head counterbalances. Acceleration and
    // deceleration trail through hair, cape and tail at successively lower rates.
    if (!reduced) {
      const body=id==='aegis-9' ? .52 : 1;
      bank=MathUtils.damp(bank, running?clamp(-rate*.018,-.19,.19)*speed*body:0,13,dt);
      lean=MathUtils.damp(lean, ((running ? .09*speed : 0)+landing*.14-recoil*.18)*body,19,dt);
      spine?.rotateZ(bank).rotateX(lean);
      head?.rotateZ(-bank*.65).rotateX(-lean*.58);
      for (const c of chains) {
        const drag=running ? speed : 0;
        const falloff=17-10*c.weight;
        c.bend=MathUtils.damp(c.bend, (.15*drag+.10*landing-.09*recoil)*c.weight,falloff,dt);
        c.sway=MathUtils.damp(c.sway, -bank*c.weight*.95,falloff,dt);
        c.joint.rotateX(c.tail?-c.bend:c.bend).rotateZ(c.sway);
      }
    }
    if (!rig || !soles.length || id==='nexis') return; // intentional levitation
    let correction=0;
    if (f.grounded && !['knockdown','ko','getup'].includes(f.state)) {
      root.updateMatrixWorld(true);
      const floor=root.matrixWorld.elements[13];
      for (const sole of soles) {
        let depth=penetration(sole,floor);
        if (depth>.08 && f.state==='attack' && id==='raijin-kade') {
          bendKnee(sole.foot,depth);
          root.updateMatrixWorld(true);
          depth=penetration(sole,floor);
        }
        correction=Math.max(correction,depth);
      }
    }
    // Raise promptly on impact, ease out during lift-off. Do not pin a foot
    // during the flight phase of Run, or cancel authored vertical anticipation.
    correction=Math.min(.125,correction);
    lift=correction>=lift ? correction : MathUtils.damp(lift,correction,26,dt);
    rig.position.y=restY+lift;
  }
  // AnimationMixer skips writing tracks with unchanged values. Restore before
  // advancing it so additive offsets never feed back on a paused or held frame.
  update.restore = () => {
    for (const [bone,q] of saved) bone.quaternion.copy(q);
    if (rig) rig.position.y=restY;
  };
  update.look = look;
  update.dispose = () => { for (const m of skins.values()) m.dispose(); };
  return update;
}
