// Test-only instrumentation of the private game closure, not shipped to the browser.
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../games/quiet-protocol/index.html'),'utf8');const source=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
const harness=function harness(source,initial={}){
 class El{constructor(){this.style={};this.dataset={};this.options=[];this.textContent='';this.innerHTML='';this.value='';this.hidden=false;this.classList={add(){},remove(){},toggle(){}};}addEventListener(){}appendChild(e){this.options.push(e);}getBoundingClientRect(){return {top:600,bottom:80,left:810,width:0,height:0};}getContext(){return new Proxy({createRadialGradient(){return {addColorStop(){}}},createLinearGradient(){return {addColorStop(){}}}},{get(o,k){return k in o?o[k]:(()=>{})}});}focus(){}click(){}closest(){return null;}}
 const els=new Map(),get=id=>{if(!els.has(id))els.set(id,new El());return els.get(id);},events=[],store={...initial},document={getElementById:get,querySelector:get,querySelectorAll:()=>[],createElement:()=>new El(),addEventListener(){},hidden:false};
 const window={},parent={postMessage(e){events.push(e);}},storage={getItem(k){return Object.prototype.hasOwnProperty.call(store,k)?store[k]:null;},setItem(k,v){store[k]=String(v);}};
 const inject=`window.__fixture={missions:MISSIONS,progress:PROGRESSION,record:()=>saved,mission:()=>mission,index:()=>missionIndex,load:loadMission,collide,pointInWall,segmentBlocked,guardClear,guardRoute,canReachRelay,canExtract,completeMission,player:()=>p,relays:()=>relays,guards:()=>guards,cameras:()=>cameras,disableSensors:()=>{guards=[];cameras=[]},setKeys:(v)=>{keys={up:false,down:false,left:false,right:false,sprint:false,...v}},begin:()=>beginHack('keyboard'),release:()=>releaseHack('keyboard'),step:(dt)=>step(dt,time*1000),state:()=>({won,failed,relayCount,hackProgress,alert,detected,detections,jammers,time}),draw:()=>draw(time*1000),toggleCloak,jammer,sees,wallRay,picker:()=>levelPicker};`;
 const patched=source.replace("loadMission(missionIndex);requestAnimationFrame(frame);",inject+"\nloadMission(missionIndex);requestAnimationFrame(frame);");
 new Function("window","document","parent","localStorage","navigator","performance","URLSearchParams","Element","addEventListener","requestAnimationFrame","setTimeout","devicePixelRatio","innerWidth","innerHeight","location",patched)(window,document,parent,storage,{getGamepads:()=>[]},{now:()=>0},class{get(){return null;}},El,()=>{},()=>{},()=>{},1,1000,700,{search:""});return {...window.__fixture,events,store};
};
const runChecks=function runChecks(source,assert){
 const h=harness(source),missions=h.missions;let checks=0,signals=0,patrolLegs=0,walkSteps=0;
 const ok=(x,m)=>{assert(x,m);checks++;};
 ok(missions.length===100,'100 missions');ok(new Set(missions.map(m=>JSON.stringify([m.walls,m.spawn,m.relays,m.exit]))).size===100,'100 distinct maps');
 ok(h.progress.migrate({unlocked:2,clears:1,best:4200,clean:3}).completed===3,'legacy completion resumes at mission four');ok(h.progress.migrate({unlocked:1,clears:0,best:2200,clean:1}).unlocked===1,'legacy partial progress retained');ok(!h.progress.normalize({unlocked:99,completed:0,clears:0,best:0,clean:0}),'forged inconsistent record rejected');ok(!h.progress.award(h.progress.empty(),99,5000,true),'locked mission award rejected');
 for(const [i,m] of missions.entries()){
  h.load(i);ok(h.index()===i,'earned level '+(i+1));ok(h.picker().options.length===100&&h.picker().options.filter(o=>!o.disabled).length===Math.min(100,i+1),'only earned levels selectable');
  ok(!h.collide(...m.spawn)&&!h.collide(...m.exit),'clear spawn and gate');ok(!h.pointInWall(...m.exit,29),'gate radius clear');ok(m.door>=64&&m.door<=84,'door clearance');ok(m.walls.every(([x,y,w,z])=>x>=0&&y>=0&&w>0&&z>0&&x+w<=960&&y+z<=540),'all wall bounds valid');
  let overlap=false;for(let a=0;a<m.walls.length;a++)for(let b=a+1;b<m.walls.length;b++){const A=m.walls[a],B=m.walls[b];if(Math.min(A[0]+A[2],B[0]+B[2])-Math.max(A[0],B[0])>1e-7&&Math.min(A[1]+A[3],B[1]+B[3])-Math.max(A[1],B[1])>1e-7)overlap=true;}ok(!overlap,'wall rectangles never overlap');
  ok(!h.completeMission(),'incomplete mission cannot award');ok(!h.canExtract(),'exit initially locked');
  const adj=Array.from({length:m.centers.length},()=>[]);
  for(let r=0;r<m.rows;r++)for(let c=0;c<m.cols;c++){const a=r*m.cols+c;for(const b of [c+1<m.cols?a+1:-1,r+1<m.rows?a+m.cols:-1])if(b>=0&&!h.segmentBlocked(...m.centers[a],...m.centers[b],13)){adj[a].push(b);adj[b].push(a);}}
  const route=(a,b)=>{const prev=new Map([[a,-1]]),q=[a];for(let k=0;k<q.length;k++)for(const j of adj[q[k]])if(!prev.has(j)){prev.set(j,q[k]);q.push(j);}if(!prev.has(b))return null;const out=[];for(let j=b;j!==a;j=prev.get(j))out.push(j);return out.reverse();};
  ok(m.centers.every((xy,j)=>!h.collide(...xy)&&route(m.spawnRoom,j)!==null),'all rooms reachable with 13px clearance');
  for(const [j,xy] of m.relays.entries()){ok(!h.pointInWall(...xy,29)&&route(m.spawnRoom,m.signalRooms[j])!==null,'signal '+(j+1)+' physically clear and reachable');signals++;}
  ok(m.cameras.every(c=>!h.pointInWall(c.x,c.y,15)),'camera placement clear');
  for(const g of m.guards)for(let k=0;k<g.path.length;k++){const a=g.path[k],b=g.path[(k+1)%g.path.length];ok(h.guardClear(...a,...b),'patrol leg clear');patrolLegs++;}
  if(i){const prev=missions[i-1];ok(m.relays.length>=prev.relays.length&&m.guards.length>=prev.guards.length&&m.cameras.length>=prev.cameras.length&&m.alertRate>=prev.alertRate&&m.hackSeconds>=prev.hackSeconds&&m.door<=prev.door,'nondecreasing difficulty');}
  // Disable surveillance only in this isolated fixture; exercise the actual movement/hacking/extraction functions.
  h.disableSensors();let at=m.spawnRoom;
  function walkTo(room){const path=route(at,room);if(path===null)throw Error('missing route');for(const id of path){const [tx,ty]=m.centers[id],p=h.player();let n=0;while(Math.abs(tx-p.x)>1e-6||Math.abs(ty-p.y)>1e-6){if(h.state().won&&room===m.exitRoom){h.setKeys({});return;}if(++n>200)throw Error('movement stuck level '+m.level+' target '+tx+','+ty+' player '+p.x+','+p.y+' state '+JSON.stringify(h.state()));const dx=tx-p.x,dy=ty-p.y,axis=Math.abs(dx)>1e-6;h.setKeys(axis?{right:dx>0,left:dx<0}:{down:dy>0,up:dy<0});h.step(Math.min(.1,Math.abs(axis?dx:dy)/p.speed));walkSteps++;}h.setKeys({});}at=room;}
  for(let j=0;j<m.relays.length;j++){walkTo(m.signalRooms[j]);ok(h.canReachRelay(h.relays()[j]),'real reachable hack');h.begin();h.step(.1);h.release();ok(h.state().hackProgress===0,'release cancels hack');h.begin();for(let k=0;k<Math.ceil(m.hackSeconds/.1)+1;k++)h.step(.1);h.release();ok(h.relays()[j].off,'held hack succeeds');}
  ok(!h.completeMission(),'cannot extract remotely');walkTo(m.exitRoom);h.step(.01);ok(h.state().won,'actual extraction completes '+m.level);ok(h.record().completed===i+1,'earned sequential progression');
 }
 ok(h.record().unlocked===99&&h.record().clears===1&&h.record().completed===100,'all 100 earned');ok(h.events.filter(e=>e.event==='campaign-complete').length===1,'exactly one final campaign event');ok(h.events.filter(e=>e.event==='mission-complete'&&Number.isInteger(e.score)&&e.score>=100&&e.score<=7000).length===100,'100 bounded ranked mission events');ok(h.events.filter(e=>e.event==='relay-disabled').length===signals,'all relay events emitted');const resumed=harness(source,h.store);ok(resumed.index()===99&&resumed.record().completed===100,'reload persists campaign');
 return {checks,signals,patrolLegs,walkSteps};
};
test('Ghostline 100: geometry, signals, patrols, actual movement/hacking, earned progression and persistence',()=>{const result=runChecks(source,(v,m)=>assert.ok(v,m));assert.equal(result.checks,5222);assert.equal(result.signals,702);assert.equal(result.patrolLegs,904);});

const activeChecks=function activeChecks(source,assert,harness){
 const h=harness(source,{"wwg:quiet-protocol:meta-v3":JSON.stringify({unlocked:99,completed:99,clears:0,best:5000,clean:0})});
 let frames=0,guardsChecked=0,guardMovement=0,renderChecks=0,checks=0;const ok=(v,m)=>{assert(v,m);checks++;};
 for(let i=0;i<100;i++){h.load(i);const m=h.mission(),start=h.guards().map(g=>[g.x,g.y]);h.draw();renderChecks++;
  for(let j=0;j<180;j++){h.step(1/60);frames++;ok(!h.state().failed,'spawn should not auto-lockdown: level '+(i+1));for(const g of h.guards()){guardsChecked++;ok(!h.pointInWall(g.x,g.y,10),'patrol must not clip a wall: level '+(i+1));}}
  const moved=h.guards().filter((g,j)=>Math.hypot(g.x-start[j][0],g.y-start[j][1])>2).length;guardMovement+=moved;ok(moved===h.guards().length,'all guards move: level '+(i+1));h.draw();renderChecks++;
 }
 return {frames,guardsChecked,guardMovement,renderChecks,checks};
};
test('Ghostline 100: active patrol movement, protected starting position and draw smoke checks',()=>{const r=activeChecks(source,(v,m)=>assert.ok(v,m),harness);assert.equal(r.frames,18000);assert.equal(r.renderChecks,200);assert.equal(r.guardMovement,452);});
