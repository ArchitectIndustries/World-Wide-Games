const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=p=>fs.readFileSync(path.resolve(__dirname,'../..',p),'utf8');const ctx=vm.createContext({window:{}});vm.runInContext(read('assets/velocity-wilds-rules.js'),ctx);
const regression=function regression(E,assert){
 let checks=0,ticks=0,finished=0,shards=0,times=[];const ok=(v,m)=>{assert(v,m);checks++;};const advance=(s,u,n)=>{for(let k=0;k<n;k++){E.step(s,u);ticks++;}};
 let p=E.readProgress({unlocked:4,best:[],bestScore:-1});ok(p.unlocked===0&&p.bestScore===0,'bad save cannot unlock');let s=E.create();ok(!E.award(p,s),'cannot award incomplete');
 advance(s,{axis:1},10);ok(s.p.vx>2&&s.p.vx<10,'acceleration not instant');advance(s,{axis:1},10);let vx=s.p.vx;advance(s,{},2);ok(s.p.vx>0&&s.p.vx<vx,'momentum retained and decays');advance(s,{brake:true},5);ok(Math.abs(s.p.vx)<vx*.5,'brake reduces momentum');
 s=E.create();advance(s,{axis:1,jump:true},1);ok(s.p.vy<0&&!s.p.on,'jump begins');advance(s,{},75);ok(s.p.on==='g0','lands on ground');
 s=E.create();s.p.x=360;s.p.y=s.l.platforms[0].y-55;s.p.vy=4;s.p.on=null;advance(s,{},25);ok(s.p.on==='p0','one-way upper ledge landing');s=E.create();s.p.x=360;s.p.y=E.groundY(s.l.ground[0],360);s.p.on='g0';advance(s,{jump:true},1);advance(s,{},6);ok(s.p.vy<0&&s.p.on===null,'passes through underside');
 s=E.create();s.p.x=500;s.p.y=E.H+100;s.p.on=null;s.p.vy=0;advance(s,{},1);ok(s.falls===1&&s.penalty===180&&s.p.x===65,'fall respawns with penalty');
 s=E.create();advance(s,{axis:1,boost:true},24);ok(s.peak>13&&s.boostFrames===24&&s.p.charge<100,'boost increases speed and consumes charge');
 for(let i=0;i<E.COURSES;i++){
  s=E.create(i);const l=s.l;ok(l.ground.length===l.theme.islands&&l.checkpoints.length===l.ground.length-1,'checkpoint per island');ok(l.ground.every((g,j)=>!j||g.x-l.ground[j-1].end<=265),'jumpable geometry');ok(l.platforms.every(g=>g.y<E.groundY(l.ground.find(x=>g.x>=x.x&&g.x<=x.end),g.x)-60),'upper route clearance');ok(new Set(l.shards.map(q=>q.id)).size===l.shards.length,'unique shards');
  // Ordinary input only; keep all hazards, pads, slopes and gap collisions active.
  for(let n=0;n<6000&&s.phase==='run';n++){
   const q=s.p,g=l.ground.find(g=>q.x>=g.x&&q.x<=g.end),edge=g&&g!==l.ground.at(-1)&&g.end-q.x<Math.max(36,Math.abs(q.vx)*3);
   const danger=g&&l.hazards.some(h=>h.x>=q.x&&h.x-q.x<Math.max(48,Math.abs(q.vx)*5));
   E.step(s,{axis:1,jump:!!q.on&&(!!edge||!!danger)});ticks++;
   ok(Number.isFinite(q.x)&&Number.isFinite(q.y)&&Math.abs(q.vx)<=17.001&&q.charge>=0&&q.charge<=100,'bounded physics');
  }
  ok(s.phase==='done','real course traversal '+(i+1)+' at '+s.p.x+' falls '+s.falls);ok(s.falls<=2,'reasonable route recovery');ok(s.p.checkpoint===l.ground.length-1,'all checkpoints earned');ok(s.shards.size>0&&E.score(s)>0,'score and pickups');ok(s.peak>=12,'high velocity');ok(E.award(p,s),'earned course progress');ok(p.unlocked===Math.min(E.COURSES-1,i+1)&&p.best[i]>0,'saved time and unlock');finished++;shards+=s.shards.size;times.push({course:i+1,time:E.time(s),falls:s.falls,hits:s.hits,upper:s.upper,medal:E.medal(s)});
  const done=s.ticks;E.step(s,{axis:-1,jump:true});ok(s.ticks===done,'terminal freezes');
 }
 ok(E.readProgress(p).unlocked===4,'valid save round trip');
 s=E.create(4);s.p.checkpoint=2;s.p.y=E.H+100;s.p.on=null;const old=s.shards;s.shards.add(1);advance(s,{},1);ok(s.p.x===s.l.checkpoints[1].x&&s.shards===old&&s.shards.has(1),'checkpoint recovery and no shard duplication');
 return {checks,ticks,finished,shards,times};
};
test('Velocity Wilds: complete courses, physical slopes, hazards, recovery and saved progress',()=>{const r=regression(ctx.window.TPC_VELOCITY,(v,m)=>assert.ok(v,m));assert.equal(r.checks,2810);assert.equal(r.finished,5);assert.equal(r.ticks,2898);});
test('Velocity browser runtime parses and assets exist',()=>{new vm.Script(read('assets/velocity-wilds-play.js'));const h=read('games/velocity-wilds/index.html');for(const a of ['velocity-wilds-rules.js','velocity-wilds-play.js','velocity-wilds.css'])assert.ok(h.includes(a));assert.match(read('covers/velocity-wilds.svg'),/<svg/);});
