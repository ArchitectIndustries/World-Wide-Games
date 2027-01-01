'use strict';
const {readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const test=require('node:test');
const source=readFileSync(process.env.NEXUS_SOURCE||resolve(__dirname,'../../assets/nexus-convergence/arena.js'),'utf8');
function section(from,to){
 const start=source.indexOf(from),end=source.indexOf(to,start);
 assert.ok(start>=0&&end>start,`missing source boundaries: ${from}, ${to}`);
 return source.slice(start,end);
}
function rig(){
 const loads=[],buttons=[],nodes=new Set(),errors=[],elements={},assets={},created=[];
 const FIGHTERS=Object.fromEntries(['arcanon','raijin-kade','embermaw'].map(id=>[id,{id,name:id,title:id,model:id+'.glb'}]));
 const draft={cloneError:null,attachError:null};
 const roster=[0,1].map(slot=>({dataset:{slot},append(b){b.slot=slot;buttons.push(b)}}));
 const elem=id=>(elements[id]??={disabled:false,value:'local',focus(){this.focused=true},classList:{add(){}}});
 const document={
  querySelectorAll(q){if(q==='.roster')return roster;if(q==='.roster button:not(:disabled)')return buttons.filter(b=>!b.disabled);return buttons.filter(b=>b.slot===Number(q.match(/"(\d)"/)?.[1]));},
  querySelector(){return {dataset:{}};},
  createElement(){return {disabled:false,dataset:{},attrs:{},setAttribute(k,v){this.attrs[k]=v;}};}
 };
 class Effect {constructor(){this.position={};this.geometry={dispose(){}};this.material={dispose(){}};}}
 class Mixer {clipAction(){} stopAllAction(){} uncacheRoot(){}}
 const ctx=vm.createContext({
  BASE:'/',FIGHTERS,ROSTER:Object.keys(FIGHTERS),document,$:elem,picks:['arcanon','raijin-kade'],assets,pending:{},isArchive:false,useArchiveDrone:false,loadRevision:0,
  loadGLB(file){let ok,no;const promise=new Promise((yes,reject)=>{ok=yes;no=reject});loads.push({file,ok,no});return promise;},
  tameEmissive(){},setupArena(){ctx.arenaRoot={};},arenaRoot:null,console:{error(e){errors.push(e);}},
  scene:{add(n){if(n.char===draft.attachError)throw Error('synthetic attach failure');nodes.add(n)},remove(n){nodes.delete(n)}},
  GLOW:{},prepareRig(){return Object.assign(()=>{},{restore(){},dispose(){},look:{}});},
  vfx:{sigil:()=>new Effect(),barrier:()=>new Effect(),clear(){}},pipeline:{setQuality(){},resize(){}},
  SkeletonUtils:{clone(model){if(model.char===draft.cloneError)throw Error('synthetic construction failure');const root={char:model.char,traverse(){},add(){}};created.push(root);return root;}},
  THREE:{RingGeometry:class{rotateX(){}},CircleGeometry:class{rotateX(){return this}},PointLight:Effect,Mesh:Effect,MeshBasicMaterial:class{},Color:class{},AnimationMixer:Mixer,Vector3:class{}},
  renderer:{shadowMap:{},setPixelRatio(){}},key:{},camera:{position:{clone(){}}},devicePixelRatio:1,
  params:new URLSearchParams(),resetInputs(){},audio(){},canvas:{focus(){}},announce(){},resize(){},window:{},
  createMatch:({p1,p2})=>({fighters:[{char:p1},{char:p2}]}),createBrain(){},stage:{name:'Sanctum'},performance,
 });
 const program=section('let starting = false;','// ------------------------------------------------------------------ renderer and scene')+
  section('function loadAsset','\n\nlet archiveDrone')+
  section('class FighterView','function groundBelow')+
  section('let game = null;','function stop()')+
  section('async function beginMatch','$(\'padMapping\')');
 vm.runInContext(program,ctx);
 function model(file){return {scene:{char:file.replace('.glb','')},animations:[]}}
 function finish(entries){for(const x of entries)x.ok(model(x.file));}
 function card(slot,id){return buttons.find(x=>x.slot===slot&&x.dataset.id===id);}
 return {ctx,assets,draft,nodes,errors,created,loads,buttons,card,elem,model,finish,launch:()=>elem('start').onclick(),game:()=>ctx.window.__nexusArena};
}
test('locks roster while Start waits, uses one roster, and restores controls',async()=>{
 const q=rig();
 const start=q.launch();
 assert.equal(q.elem('start').disabled,true);
 assert.equal(q.card(1,'embermaw').disabled,true);
 q.card(1,'embermaw').onclick(); // bypass native disabled semantics to exercise the explicit guard
 assert.equal(q.card(1,'raijin-kade').attrs['aria-checked'],'true');
 q.finish(q.loads);
 await start;
 assert.deepEqual(Array.from(q.game().s.fighters,f=>f.char),['arcanon','raijin-kade']);
 assert.equal(q.nodes.size,4);
 assert.equal(q.created.length,2);
 assert.deepEqual(q.loads.map(x=>x.file).sort(),['arcanon.glb','arcane-sanctum.glb','raijin-kade.glb','sanctum-props.glb'].sort());
 assert.ok(q.buttons.every(b=>!b.disabled));
 assert.equal(q.errors.length,0);
});
test('warm or duplicate selections do not inherit pending work for a superseded fighter',async()=>{
 const q=rig();
 for(const f of ['arcane-sanctum','sanctum-props','arcanon'])q.assets[f==='arcane-sanctum'?'arena':f==='sanctum-props'?'props':f]=q.model(f+'.glb');
 q.card(1,'embermaw').onclick();
 assert.deepEqual(q.loads.map(x=>x.file),['embermaw.glb']);
 q.card(1,'arcanon').onclick();
 await q.launch();
 assert.deepEqual(Array.from(q.game().s.fighters,f=>f.char),['arcanon','arcanon']);
 assert.equal(q.nodes.size,4);
 q.finish(q.loads);await new Promise(setImmediate);
 assert.equal(q.errors.length,0);
});
for(const fail of ['cloneError','attachError']){
 test(`failed second view ${fail} leaves no nodes, then retry succeeds once`,async()=>{
  const q=rig();
  q.draft[fail]='raijin-kade';
  const first=q.launch();
  q.finish(q.loads);
  await first;
  assert.equal(q.game(),undefined);
  assert.equal(q.nodes.size,0);
  assert.equal(q.elem('start').disabled,false);
  assert.equal(q.elem('start').focused,true);
  assert.match(q.elem('loadStatus').textContent,/try again/i);
  q.draft[fail]=null;
  await q.launch();
  assert.equal(q.nodes.size,4);
  assert.equal(q.game().views.length,2);
 });
}
test('failed required asset never constructs a view and only that asset is retried',async()=>{
 const q=rig();
 const first=q.launch();
 const bad=q.loads.find(x=>x.file==='raijin-kade.glb');
 bad.no(Error('synthetic load failure'));
 await first;
 assert.equal(q.nodes.size,0);assert.equal(q.created.length,0);
 assert.equal(q.elem('start').disabled,false);
 assert.match(q.elem('loadStatus').textContent,/try again/i);
 q.finish(q.loads.filter(x=>x!==bad));await new Promise(setImmediate);
 assert.match(q.elem('loadStatus').textContent,/try again/i);
 const retry=q.launch();
 assert.equal(q.loads.length,5);assert.equal(q.loads.at(-1).file,'raijin-kade.glb');
 q.finish(q.loads.slice(-1));await retry;
 assert.equal(q.nodes.size,4);assert.equal(q.game().views.length,2);
});

test('an initial preload rejection remains visible when sibling assets finish later',async()=>{
 const q=rig();
 const first=q.ctx.loadAll();
 const bad=q.loads.find(x=>x.file==='raijin-kade.glb');
 bad.no(Error('synthetic load failure'));
 await assert.rejects(first,/synthetic load failure/);
 q.finish(q.loads.filter(x=>x!==bad));await new Promise(setImmediate);
 assert.match(q.elem('loadStatus').textContent,/could not load/i);
 assert.equal(q.nodes.size,0);
});
test('a superseded preload rejection does not overwrite a newer ready roster',async()=>{
 const q=rig();
 for(const [k,f] of [['arena','arcane-sanctum'],['props','sanctum-props'],['arcanon','arcanon']])q.assets[k]=q.model(f+'.glb');
 const stale=q.ctx.loadAll(['arcanon','embermaw']);
 await q.ctx.loadAll(['arcanon','arcanon']);
 q.loads[0].no(Error('superseded load failed'));
 await assert.rejects(stale,/superseded load failed/);
 assert.equal(q.elem('loadStatus').textContent,'Ready.');
});
