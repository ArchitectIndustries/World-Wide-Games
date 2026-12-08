"""Independent browser pose audit for the built Convergence GLBs.

Uses the same pinned Three.js GLTFLoader, SkeletonUtils and AnimationMixer as
the actual arena. The fixture is intercepted only by Playwright; it is never
included in public output. Numerical checks and contact sheets are evidence,
not an automatic aesthetic or full gameplay approval.
"""
import base64
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.getenv("TPC_TEST_BASE", "http://127.0.0.1:8765").rstrip("/")
OUT = Path(os.environ["POSE_CAPTURE_DIR"])
OUT.mkdir(parents=True, exist_ok=True)
IDS = ("arcanon", "raijin-kade", "colt-vesper", "aegis-9",
       "hex-volt", "embermaw", "nexis", "xylar-voss")
HTML = """<!doctype html><meta charset="utf-8"><title>Isolated fighter pose QA</title>
<script type="importmap">{"imports":{"three":"/assets/vendor/three-r187/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
import {GLTFLoader} from '/assets/vendor/three-r187/examples/jsm/loaders/GLTFLoader.js';
import * as SkeletonUtils from '/assets/vendor/three-r187/examples/jsm/utils/SkeletonUtils.js';
const loader=new GLTFLoader(), names=['Idle','Run','Jump','Fall','Land','Dash','Light1','Light2','Light3','Heavy','Special','AirAttack','Guard','Hit','Knockdown','GetUp','Pickup','Carry','Throw','Transform','AscIdle','Victory','KO'];
const captures=['Idle','Run','Dash','Heavy','Special','AirAttack','Guard','Transform','Knockdown','KO','Victory'];
const fractions=[0,.25,.5,.75,.99];
const focusClips=['Knockdown','KO'],focusFractions=[.25,.5,.75,.99];
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(320,256,false); renderer.setPixelRatio(1);
renderer.outputColorSpace=THREE.SRGBColorSpace; renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
const scene=new THREE.Scene();scene.background=new THREE.Color(0x343743);
scene.add(new THREE.HemisphereLight(0xe4efff,0x6a6075,2.4));
for(const [x,y,z] of [[4,7,5],[-5,3,-4]]){const l=new THREE.DirectionalLight(0xffffff,2);l.position.set(x,y,z);scene.add(l);}
const camera=new THREE.PerspectiveCamera(35,320/256,.01,1000);
function demand(ok,msg){if(!ok)throw Error(msg);}
const finite=x=>Number.isFinite(x);
function bounds(root,visibleOnly=false){
 const box=new THREE.Box3(), point=new THREE.Vector3();let vertices=0;
 root.updateMatrixWorld(true);
 root.traverse(o=>{
   demand(o.matrixWorld.elements.every(finite),'Nonfinite node transform '+o.name);
   if(!o.isMesh)return;
   if(visibleOnly){for(let node=o;node;node=node.parent){if(!node.visible)return;}}
   if(o.isSkinnedMesh)o.skeleton.update();
   const n=o.geometry.attributes.position?.count||0;
   demand(n>0,'Empty mesh '+o.name);
   if(o.morphTargetInfluences)demand(o.morphTargetInfluences.every(finite),'Nonfinite morph '+o.name);
   for(let j=0;j<n;j++){o.getVertexPosition(j,point).applyMatrix4(o.matrixWorld);demand(finite(point.x)&&finite(point.y)&&finite(point.z),'Nonfinite skinned vertex '+o.name);box.expandByPoint(point);vertices++;}
 });
 demand(vertices>0&&!box.isEmpty(),'Empty pose');
 return {box,vertices};
}
window.auditFighter=async(id)=>{
 const gltf=await loader.loadAsync('/assets/nexus-convergence/'+id+'.glb');
 demand(gltf.animations.length===23&&names.every(n=>gltf.animations.some(c=>c.name===n)),'Wrong action roster '+id);
 const root=SkeletonUtils.clone(gltf.scene), asc=[];
 root.traverse(o=>{if(o.isMesh){o.frustumCulled=false;if(/Ascendant/.test(o.name)||/Ascendant/.test(o.parent?.name||''))asc.push(o);}});
 demand(asc.length>0,'No Ascendant primitive '+id);
 scene.add(root);const mixer=new THREE.AnimationMixer(root);
 const rest=bounds(root).box, center=rest.getCenter(new THREE.Vector3()), diagonal=rest.getSize(new THREE.Vector3()).length();
 demand(diagonal>0&&finite(diagonal),'Invalid rest bounds');
 // Fixed camera scale for this fighter, not a per-pose fit that hides explosions.
 const distance=diagonal*1.8;
 const sheet=document.createElement('canvas');sheet.width=640;sheet.height=captures.length*280+36;
 const ctx=sheet.getContext('2d');ctx.fillStyle='#20232b';ctx.fillRect(0,0,sheet.width,sheet.height);ctx.fillStyle='#ffffff';ctx.font='bold 17px sans-serif';ctx.fillText(id+' | fixed rest-scale front / rear',10,24);
 // Supplemental close inspection: keep the original fixed-scale sheets and bounds
 // unchanged. Fit only visible geometry for these separately labelled captures.
 const focus=document.createElement('canvas');focus.width=640;focus.height=focusClips.length*focusFractions.length*280+36;
 const fctx=focus.getContext('2d');fctx.fillStyle='#20232b';fctx.fillRect(0,0,focus.width,focus.height);fctx.fillStyle='#fff';fctx.font='bold 17px sans-serif';fctx.fillText(id+' | supplemental pose-fit front / rear',10,24);
 const focusedFrames=[];
 const direction=view=>new THREE.Vector3(view?-.65:.65,.22,view?-1:1).normalize();
 let count=0,vertexSamples=0,maxRatio=0,extremes=[];
 try{
  for(const name of names){
   mixer.stopAllAction();
   const clip=gltf.animations.find(c=>c.name===name), action=mixer.clipAction(clip);
   demand(clip.duration>0&&finite(clip.duration),'Invalid duration '+id+'/'+name);
   action.reset().setLoop(THREE.LoopOnce,1);action.clampWhenFinished=true;action.play();action.timeScale=0;
   for(const f of fractions){
    action.time=clip.duration*f;mixer.update(0);
    const q=bounds(root), ratio=q.box.getSize(new THREE.Vector3()).length()/diagonal;
    demand(finite(ratio)&&ratio>0&&ratio<5,id+'/'+name+'/'+f+': extreme pose bounds '+ratio);
    count++;vertexSamples+=q.vertices;maxRatio=Math.max(maxRatio,ratio);
    if(ratio>2)extremes.push({clip:name,f,ratio});
    // Match the runtime's Ascendant visibility rules on the captured pose.
    for(const part of asc)part.visible=name==='AscIdle'||name==='Transform'&&f>=.5;
    const row=captures.indexOf(name);
    if(row>=0&&f===.5){
     ctx.fillStyle='#fff';ctx.font='14px sans-serif';ctx.fillText(name+' @ 50%',10,36+row*280+17);
     for(let view=0;view<2;view++){
      camera.position.copy(center).add(direction(view).multiplyScalar(distance));
      camera.lookAt(center);renderer.render(scene,camera);
      demand(renderer.info.render.calls>0&&renderer.info.render.triangles>0,'Empty WebGL draw '+id+'/'+name);
      ctx.drawImage(renderer.domElement,view*320,36+row*280+24);
     }
    }
    const ci=focusClips.indexOf(name),fi=focusFractions.indexOf(f);
    if(ci>=0&&fi>=0){
     const visible=bounds(root,true).box, target=visible.getCenter(new THREE.Vector3());
     const radius=visible.getSize(new THREE.Vector3()).length()/2;
     const halfV=THREE.MathUtils.degToRad(camera.fov/2),halfH=Math.atan(Math.tan(halfV)*camera.aspect);
     const fitDistance=Math.max(radius*1.15/Math.sin(Math.min(halfV,halfH)),radius+camera.near+.05);
     demand(finite(fitDistance)&&fitDistance>0,'Invalid supplemental framing '+id+'/'+name);
     const focusRow=ci*focusFractions.length+fi;
     fctx.fillStyle='#fff';fctx.font='14px sans-serif';fctx.fillText(name+' @ '+Math.round(f*100)+'% | distance/rest '+(fitDistance/distance).toFixed(2),10,36+focusRow*280+17);
     for(let view=0;view<2;view++){
      camera.position.copy(target).add(direction(view).multiplyScalar(fitDistance));
      camera.lookAt(target);renderer.render(scene,camera);
      demand(renderer.info.render.calls>0&&renderer.info.render.triangles>0,'Empty supplemental WebGL draw '+id+'/'+name);
      fctx.drawImage(renderer.domElement,view*320,36+focusRow*280+24);
     }
     focusedFrames.push({clip:name,f,fitDistance,restDistance:distance,poseRatio:ratio,visibleDiagonal:radius*2});
    }
   }
  }
  demand(focusedFrames.length===8,'Incomplete supplemental capture '+id);
  return {id,poses:count,vertexSamples,maxRatio,extremes,ascendantPrimitives:asc.length,focusedFrames,sheet:sheet.toDataURL('image/png'),focusSheet:focus.toDataURL('image/png')};
 } finally {mixer.stopAllAction();mixer.uncacheRoot(root);scene.remove(root);}
};
</script>"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROME_BIN"),
        args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    with browser.new_context(viewport={"width":1000,"height":720}, service_workers="block") as ctx:
        page=ctx.new_page()
        errors=[]
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type=="error" else None)
        page.route(BASE+"/__fighter_pose_qa.html", lambda route: route.fulfill(status=200, content_type="text/html", body=HTML))
        page.goto(BASE+"/__fighter_pose_qa.html")
        page.wait_for_function("typeof window.auditFighter==='function'", timeout=60000)
        report=[]
        for fighter in IDS:
            result=page.evaluate("(id)=>window.auditFighter(id)", fighter)
            sheet=result.pop("sheet")
            focus=result.pop("focusSheet")
            assert result["poses"]==115 and sheet.startswith("data:image/png;base64,"), result
            assert len(result["focusedFrames"])==8 and focus.startswith("data:image/png;base64,"), result
            (OUT/(fighter+"-pose-sheet.png")).write_bytes(base64.b64decode(sheet.split(",",1)[1]))
            (OUT/(fighter+"-knockout-focus-sheet.png")).write_bytes(base64.b64decode(focus.split(",",1)[1]))
            report.append(result)
            print("POSE_AUDIT",json.dumps(result,sort_keys=True),flush=True)
        assert not errors, errors
        assert sum(x["poses"] for x in report)==920
        assert sum(len(x["focusedFrames"]) for x in report)==64
        (OUT/"pose-report.json").write_text(json.dumps(report,indent=2), encoding="utf-8")
        print("FIGHTER_POSE_AUDIT_PASS 8 23 920; SUPPLEMENTAL_VIEWS 128",flush=True)
    browser.close()
