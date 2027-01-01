"""Sample actual browser GLB skins and validate cosmetic corrections.

Run against an HTTP server at TPC_TEST_BASE after npm run build. This is an
isolated rig test with a synthetic mixer clock, separate from match play.
"""
import json
import os
from playwright.sync_api import sync_playwright

BASE = os.getenv('TPC_TEST_BASE', 'http://127.0.0.1:8765').rstrip('/')
SAMPLE = r"""async () => {
  const THREE = await import('three');
  const {GLTFLoader} = await import('/assets/vendor/three-r187/examples/jsm/loaders/GLTFLoader.js');
  const {clone} = await import('/assets/vendor/three-r187/examples/jsm/utils/SkeletonUtils.js');
  const {prepareRig} = await import('/assets/nexus-convergence/performance-rig.js');
  const {FIGHTERS} = await import('/assets/nexus-convergence/sim.js');
  const renderer = new THREE.WebGLRenderer();
  renderer.setSize(320,180);
  renderer.debug.onShaderError = () => { throw Error('Fighter shader compilation failed'); };
  const scene = new THREE.Scene(), loader = new GLTFLoader();
  const camera = new THREE.PerspectiveCamera(42,16/9,.1,100);
  camera.position.set(0,2,5);
  scene.add(new THREE.HemisphereLight(0xffffff,0x887780,2));
  const results = [];
  for (const [id,fighter] of Object.entries(FIGHTERS)) {
    const model = await loader.loadAsync('/assets/nexus-convergence/'+fighter.model);
    const root = clone(model.scene), mixer = new THREE.AnimationMixer(root);
    root.position.set(.4,1.25,.6);
    root.rotation.y=.42;
    scene.add(root);
    const rig = prepareRig(root,id), point = new THREE.Vector3(), soles=[], faces=[];
    root.traverse(mesh => {
      if (!mesh.isSkinnedMesh || !mesh.material.name.endsWith('_LP_Skin')) return;
      const {position, skinIndex, skinWeight, nxSurface} = mesh.geometry.attributes;
      if (nxSurface?.count !== position.count) throw Error(id+' missing surface masks');
      if (mesh.morphTargetInfluences) faces.push(mesh);
      const feet = mesh.skeleton.bones.map(j => /^foot[LR]$/.test(j.name));
      // Compare the sparse runtime probes against every dominant boot vertex.
      for (let i=0;i<position.count;++i) {
        if (feet[skinIndex.getX(i)] && skinWeight.getX(i)>.4) soles.push({mesh,i});
      }
    });
    if (!soles.length) throw Error(id+' has no boot samples');
    function mm() {
      root.updateMatrixWorld(true);
      let low=Infinity;
      for (const {mesh,i} of soles) {
        mesh.getVertexPosition(i,point).applyMatrix4(mesh.matrixWorld);
        low=Math.min(low,point.y-root.position.y);
      }
      return Math.round(low*1000);
    }
    const report = {id, clips:model.animations.length, expression:false, contact:{}};
    for (const clip of model.animations) {
      const action=mixer.clipAction(clip).play();
      const measure=['Heavy','Idle','Guard'].includes(clip.name);
      const samples=measure?24:5;
      const state=clip.name==='Heavy'?'attack':clip.name.toLowerCase();
      let raw=Infinity, adjusted=Infinity;
      for (let i=0;i<samples;i++) {
        rig.restore();
        action.time=i/samples*clip.duration;
        mixer.update(0);
        if (measure) raw=Math.min(raw,mm());
        if (faces.some(mesh=>mesh.morphTargetInfluences.some(v=>v>.001))) report.expression=true;
        const f=Object.freeze({state,grounded:true,st:i,vx:state==='run'?6:0,vz:0,facing:.42+i*.04});
        rig(f,1/60,false);
        if (measure) adjusted=Math.min(adjusted,mm());
        root.updateMatrixWorld(true);
        root.traverse(o => {
          if (o.isBone && !o.matrixWorld.elements.every(Number.isFinite)) throw Error(id+' '+clip.name);
        });
        if (i===0 && state==='idle') renderer.render(scene,camera);
      }
      if (measure) report.contact[clip.name]=[raw,adjusted];
      rig.restore();
      action.stop();
    }
    const spine=root.getObjectByName('spine'), q=spine.quaternion.clone();
    const run={state:'run',vx:6,vz:0,facing:.8,grounded:true};
    rig(run,1/60,false);
    if (spine.quaternion.equals(q)) throw Error(id+' no response to run');
    rig.restore();
    if (!spine.quaternion.equals(q)) throw Error(id+' cumulative drift');
    rig(run,1/60,true);
    if (!spine.quaternion.equals(q)) throw Error(id+' did not suppress bank in reduced motion');
    rig.restore();
    scene.remove(root);
    results.push(report);
  }
  renderer.dispose();
  return results;
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROME_BIN'), args=['--enable-unsafe-swiftshader'])
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    # Use the real release's asset URLs, without starting an unrelated match.
    page.route('**/rig-check.html', lambda r: r.fulfill(content_type='text/html',
               body='<script type="importmap">{"imports":{"three":"/assets/vendor/three-r187/three.module.js"}}</script>'))
    page.goto(BASE+'/rig-check.html')
    results = page.evaluate(SAMPLE)
    browser.close()
    print(json.dumps(results, indent=2))
    assert not errors, errors
    assert len(results) == 8
    for row in results:
        assert row['clips'] == 23, row
        assert row['expression'] == (row['id'] not in ('aegis-9','nexis')), row
        for state in ('Idle', 'Guard'):
            before, after = row['contact'][state]
            if row['id'] == 'nexis':
                assert after == before and before > 50, row
            else:
                assert abs(after) <= 8, row
        if row['id'] == 'raijin-kade':
            assert row['contact']['Heavy'][1] >= -35, row
    print('PASS: 8 fighters, 184 clips, contact and reduced motion.')
