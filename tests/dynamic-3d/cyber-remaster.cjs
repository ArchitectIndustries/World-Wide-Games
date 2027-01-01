'use strict';
// Static and modeled checks of the remastered scene. Real drawing is checked in a browser.
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {boot}=require('../recovery-specialist/runtime-harness.cjs');
const dir=path.resolve(__dirname,'../../games/cyber-wars'),stream=path.join(dir,'stream/viridia');
const html=fs.readFileSync(path.join(dir,'index.html'),'utf8'),scene=fs.readFileSync(path.join(dir,'viridia-scene.js'),'utf8');
const glb=name=>{const b=fs.readFileSync(path.join(stream,name+'.glb'));assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(8),b.length);return JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));};
const clips={player:['Idle','Walk','Run','SneakIdle','SneakWalk','Pulse','Parry'],steward:['Idle','Attend','Talk'],archivist:['Idle','Attend','Talk'],warden:['Idle','Walk','Attack'],sentinel:['Patrol','Alert','Jammed'],grazer:['Idle','Graze','Rest','Walk','Run']};
for(const [name,wanted] of Object.entries(clips))test(name+' is a skinned model with its required animations',()=>{
 const g=glb(name),have=(g.animations||[]).map(a=>a.name);for(const c of wanted)assert(have.includes(c),c);assert(g.skins?.length>0);
});
test('every model and texture the scene loads exists, and the total stays under 20 MB',()=>{
 const names=JSON.parse(scene.match(/const names=(\[[^\]]+\])/)[1].replace(/'/g,'"'));assert(names.length>10);
 for(const n of names)for(const k of ['_c','_n'])assert(fs.existsSync(path.join(stream,n+k+'.webp')),n+k);
 const models=JSON.parse(scene.match(/Promise\.all\((\[[^\]]+\])\.map\(glb\)/)[1].replace(/'/g,'"'));for(const n of models)glb(n);
 const files=fs.readdirSync(stream);assert(files.reduce((n,f)=>n+fs.statSync(path.join(stream,f)).size,0)<20e6);
 for(const f of files)assert(fs.statSync(path.join(stream,f)).size<4*1024*1024,f);
});
test('the Field Guide offers the three graphics choices with a described status',()=>{
 const guide=html.slice(html.indexOf('<dialog id="fieldGuide"'),html.indexOf('</dialog>',html.indexOf('<dialog id="fieldGuide"')));
 assert(guide.includes('<label for="graphicsChoice">'));assert(/id="graphicsStatus" role="status"/.test(guide));
 assert.deepEqual([...guide.matchAll(/<option value="(\w+)"/g)].map(m=>m[1]),['auto','remastered','classic']);
});
for(const mode of ['absent','not ready','ready','declines'])test('the game draws and keeps its state when the scene is '+mode,()=>{
 const r=boot('cyber-wars'),qa=r.context.CWQA;r.byId.get('start').click();let frames=0,seen;
 if(mode!=='absent')r.context.CWViridiaScene={ready:mode!=='not ready',stats:{},frame(f){frames++;seen=f;return mode==='ready';}};
 const before=JSON.stringify(qa.snapshot()),writes=r.writes.length;qa.drawScene();
 assert.equal(JSON.stringify(qa.snapshot()),before);assert.equal(r.writes.length,writes);
 assert.equal(frames>0,mode==='ready'||mode==='declines');if(seen)assert([seen.eye.x,seen.eye.y,seen.eye.z,seen.time].every(Number.isFinite));
});
