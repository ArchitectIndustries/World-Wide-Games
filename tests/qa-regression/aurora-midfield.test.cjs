const {test}=require('node:test'),assert=require('node:assert/strict');
const engine=import('../../games/aurora-hockey/engine.js');
test('stationary dead strip releases once without changing points or last striker',async()=>{
 const e=await engine;
 for(const mode of ['cpu','local'])for(const difficulty of ['easy','normal','hard'])for(const x of [50,120,300,480,550])for(const y of [428.5,430,431.5])for(const lastHit of [-1,0,1]){
  const s=e.makeMatch(mode,difficulty);s.phase='playing';Object.assign(s.puck,{x,y,vx:0,vy:0,lastHit});let release=0;
  for(let i=0;i<540;i++){e.advance(s,[{x,y:430},{x,y:430}],1/360);release+=e.drainEvents(s).filter(v=>v.type==='center-release').length;if(release)break}
  assert.equal(release,1);assert.deepEqual(s.points,[0,0]);assert.equal(s.phase,'playing');assert.equal(s.puck.lastHit,lastHit);
 }
});
test('upper corner releases remain bounded for all AI difficulties',async()=>{
 const e=await engine;
 for(const difficulty of ['easy','normal','hard'])for(const x of [50,65,90,110,490,510,535,550])for(const y of [50,65,90,110])for(const v of [0,30,-30]){
  const s=e.makeMatch('cpu',difficulty);s.phase='playing';Object.assign(s.puck,{x,y,vx:v,vy:0});Object.assign(s.paddles[1],{x:x<300?67:533,y:67});let ok=false;
  for(let i=0;i<720;i++){e.advance(s,[null,null],e.STEP);if(s.phase!=='playing'||s.puck.y>145||s.puck.x>135&&s.puck.x<465){ok=true;break}}
  assert.ok(ok);
 }
});
test('normal moving puck is not released and a legitimate goal still scores',async()=>{
 const e=await engine,s=e.makeMatch('local');s.phase='playing';Object.assign(s.puck,{x:300,y:430,vx:200,vy:0});for(let i=0;i<120;i++)e.advance(s,[null,null],e.STEP);assert.equal(e.drainEvents(s).some(v=>v.type==='center-release'),false);
 Object.assign(s.puck,{x:300,y:25,vx:0,vy:-250});e.advance(s,[null,null],.05);assert.deepEqual(s.points,[1,0]);assert.equal(s.phase,'serve');assert.equal(s.ai.centerDwell,0);
});
