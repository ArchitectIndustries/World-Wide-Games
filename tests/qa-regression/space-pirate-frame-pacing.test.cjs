const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const file=path.join(__dirname,'../../games/space-pirate/render-pacer.js');
const modulePromise=import('data:text/javascript;base64,'+Buffer.from(fs.readFileSync(file)).toString('base64'));
test('render deadlines preserve both caps at common display rates',async()=>{
 const {renderPacer}=await modulePromise;
 for(const refresh of [60,90,120,144])for(const hz of [30,60]){
  const p=renderPacer();let count=0,seconds=0,previous=null;
  for(let i=1;i<=10*refresh;i++){
   const now=i*1000/refresh,dt=p.tick(now,hz);
   if(dt===null)continue;
   if(previous!==null){
    assert.ok(now-previous<=1000/hz+1000/refresh+1e-5,'unexpected skipped callback');
    assert.ok(Math.abs(dt-(now-previous)/1000)<1e-8);
   }else assert.equal(dt,0);
   previous=now;count++;seconds+=dt;
  }
  assert.equal(count,hz*10,`${refresh} Hz at ${hz} cap`);
  assert.ok(seconds>9.94&&seconds<10);
 }
});
test('irregular callbacks carry fractional remainder and clamp long gaps without a burst',async()=>{
 const {renderPacer}=await modulePromise;
 const p=renderPacer();assert.equal(p.tick(100,60),0);
 assert.equal(p.tick(111,60),null);
 assert.equal(p.tick(122,60),.022);
 assert.equal(p.tick(134,60),.012);
 assert.equal(p.tick(140,60),null);
 assert.equal(p.tick(20000,60),.1);
 assert.equal(p.tick(20000,60),null);
 assert.equal(p.tick(20001,60),null);
 p.reset();assert.equal(p.tick(30000,60),0);
 assert.equal(p.tick(30005,30),0);
 assert.equal(p.tick(30010,30),null);
 assert.equal(p.tick(2,30),0);
});
test('entry point retains independent simulation and reduced-motion render policy',()=>{
 const main=fs.readFileSync(path.join(path.dirname(file),'main.js'),'utf8');
 assert.match(main,/clock\.advance\(dt,t=>/);
 assert.match(main,/pacer\.tick\(now,world\.mode==='software'\|\|motion\?30:60\)/);
 assert.match(main,/world\.render\(state,paused\|\|motion\?0:visualDt,motion\)/);
 assert.match(main,/last=0;pacer\.reset\(\)/);
 assert.doesNotMatch(main,/drawTime/);
});
