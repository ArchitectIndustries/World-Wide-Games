const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'../..'),read=p=>fs.readFileSync(path.join(root,p),'utf8');
const ctx={window:{}};vm.runInNewContext(read('assets/wwg-webgl.js'),ctx);
const {Engine,solidGeometry}=ctx.window.WWG3D;
const names=["bevel","airframe","skimmer","wing","crystal","stratum","pod","trunk"];
test('remaster solids are finite, normalized, outward-facing and bounded',()=>{
 for(const kind of names){
  const a=solidGeometry(kind);assert.ok(a.length>36&&a.length%18===0&&a.length<=3000,kind);
  for(let i=0;i<a.length;i+=18){
   const n=[a[i+3],a[i+4],a[i+5]];
   assert.ok(Math.abs(Math.hypot(...n)-1)<1e-5,kind);
   for(const j of [0,6,12])for(let k=0;k<3;k++){assert.ok(Number.isFinite(a[i+j+k])&&Math.abs(a[i+j+k])<=1.00001,kind);assert.equal(a[i+j+k+3],n[k]);}
   const ab=[0,1,2].map(k=>a[i+6+k]-a[i+k]),ac=[0,1,2].map(k=>a[i+12+k]-a[i+k]);
   const cross=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]];
   assert.ok(cross.reduce((s,v,k)=>s+v*n[k],0)>0,kind);
   assert.ok(n.reduce((s,v,k)=>s+v*(a[i+k]+a[i+6+k]+a[i+12+k]),0)>=-1e-5,kind);
  }
 }
 assert.throws(()=>solidGeometry('constructor'),/Unknown/);
});
test('solid fallback retains cube argument order and parent transform uses local axes',()=>{
 const engine=Object.create(Engine.prototype);engine.gl=null;let args;
 engine.cube=(...a)=>args=a;engine.solid('wing',1,2,3,4,5,6,'#fff',.2,.3,.4,.5);
 assert.deepEqual(args,[1,2,3,4,5,6,'#fff',.2,.3,.4,.5]);
 engine.solid=(...a)=>args=a;engine.solidPart('pod',[10,20,30,Math.PI/2,0,0],[1,2,3],[.5,.6,.7],'#fff',.2);
 assert.equal(args[0],'pod');assert.ok(Math.abs(args[1]-13)<1e-6);assert.equal(args[2],22);assert.ok(Math.abs(args[3]-29)<1e-6);
 assert.deepEqual(args.slice(4,8),[.5,.6,.7,'#fff']);
});
test('solid buffers are cached, cube VAO restored, and resources disposed',()=>{
 const engine=Object.create(Engine.prototype),bound=[],draws=[],deleted=[],uploads=[];let ids=0;
 engine.gl={ARRAY_BUFFER:1,STATIC_DRAW:2,FLOAT:3,TRIANGLES:4,createVertexArray:()=>++ids,createBuffer:()=>++ids,
  bindVertexArray:v=>bound.push(v),bindBuffer(){},bufferData:(...a)=>uploads.push(a),enableVertexAttribArray(){},vertexAttribPointer(){},uniform1i(){},uniformMatrix4fv(){},uniform3f(){},uniform1f(){},drawArrays:(...a)=>draws.push(a),deleteBuffer:a=>deleted.push(a),deleteVertexArray:a=>deleted.push(a),deleteProgram:a=>deleted.push(a)};
 engine.M=new Float32Array(16);engine.vao=100;engine.buf=101;engine.instanceBuffer=102;engine.program=103;engine._loc={};engine.calls=0;
 for(let i=0;i<2;i++)engine.solid('wing',0,0,0,2,1,3,'#abc');
 assert.equal(uploads.length,1);assert.equal(draws.length,2);assert.equal(bound.at(-1),100);assert.equal(engine.calls,2);
 assert.equal(draws[0][2],solidGeometry('wing').length/6);
 engine.dispose();assert.equal(engine._solidMeshes.size,0);assert.ok(deleted.includes(1)&&deleted.includes(2)&&deleted.includes(100));
});
test('all three opt-in launch pages compile and retain original fallback',()=>{
 for(const [id,fn] of [['skyvault-cartographer','renderSurveyCraft'],['cinderline-velocity','renderRaceCraft'],['glasswild-ascent','renderExplorer']]){
  const html=read('games/'+id+'/index.html');
  for(const [,js] of html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g))if(js.trim())new vm.Script(js,{filename:id});
  assert.ok(html.includes('function '+fn+'(')&&html.includes("engine.mode==='webgl2'")&&html.includes('engine.solidPart('),id);
 }
});
