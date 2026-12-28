const {test}=require('node:test'),assert=require('node:assert/strict');
const engine=import('../../games/aurora-hockey/engine.js');
const levels=['easy','normal','hard'],modes=['cpu','local'];
function probe(e,mode,difficulty,x,y,vx=0,vy=0) {
 const s=e.makeMatch(mode,difficulty);s.phase='playing';
 Object.assign(s.puck,{x,y,vx,vy,lastHit:0});
 for(let i=0;i<1200;i++){
  e.advance(s,[{x,y:430},{x,y:430}],e.STEP);
  const event=e.drainEvents(s).find(v=>v.type==='strike'||v.type==='center-release');
  if(event){assert.deepEqual(s.points,[0,0]);return event;}
 }
 return null;
}
test('slow midfield pucks use a legitimate strike when reachable, neutral release otherwise',async()=>{
 const e=await engine;
 for(const d of levels)for(const x of [50,75,120,290,480,550])for(const y of [406,418,425]){
  const actual=probe(e,'cpu',d,x,y);
  const cpuReach=Math.hypot(x-Math.max(67,Math.min(533,x)),y-383)<45;
  assert.equal(actual?.type,cpuReach?'strike':'center-release',JSON.stringify({d,x,y}));
 }
 for(const d of levels)for(const x of [50,120,290,480,550])for(const y of [406,418,425,427,427.75])for(const vy of [-.3,0,.3]){
  assert.ok(probe(e,'cpu',d,x,y,3,vy),JSON.stringify({d,x,y,vy}));
 }
});
test('midfield grid resumes at rails without changing score in both match modes',async()=>{
 const e=await engine;
 for(const mode of modes)for(const d of levels)for(const x of [50,50.1,55,66.9,67,120,300,480,533,545,549.9,550])for(const y of [419,423,425,426,427,427.75,428,429,430,431,432,432.25,433,434,435,437,441]){
  assert.ok(probe(e,mode,d,x,y),JSON.stringify({mode,d,x,y}));
 }
});
test('neutral release cannot score without subsequent inward player contact',async()=>{
 const e=await engine;
 for(const y of [428.5,430,431.5])for(const lastHit of [-1,0,1]){
  const s=e.makeMatch('local');s.phase='playing';Object.assign(s.puck,{x:300,y,vx:0,vy:0,lastHit});
  Object.assign(s.paddles[0],{x:67,y:690});Object.assign(s.paddles[1],{x:67,y:170});
  let releases=0,goals=0;
  for(let i=0;i<1800;i++){e.advance(s,[null,null],e.STEP);for(const ev of e.drainEvents(s)){if(ev.type==='center-release')releases++;if(ev.type==='goal')goals++;}}
  assert.equal(releases,1);assert.equal(goals,0);assert.equal(s.puck.neutralRelease,true);
 }
});
