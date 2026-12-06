const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=p=>fs.readFileSync(path.resolve(__dirname,'..',p),'utf8');const ctx=vm.createContext({window:{}});vm.runInContext(read('assets/classic-action-rules.js'),ctx);
const regression=function regression(B,S,assert){
 let checks=0;const ok=(v,m)=>{assert(v,m);checks++};
 for(let seed=1;seed<=12;seed++){let n=seed;const rng=()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/4294967296);
 for(let stage=1;stage<=3;stage++){const b=B.make(stage,0,3,rng);ok(b.map[1][1]===0&&b.map[1][2]===0&&b.map[2][1]===0,'safe spawn');ok(b.map[b.exit.y][b.exit.x]===0,'exit open tile');ok(b.bots.every(e=>b.map[e.y][e.x]===0),'valid hostile spawn');
 const q=[[1,1]],seen=new Set([B.key(1,1)]);for(let i=0;i<q.length;i++)for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){const x=q[i][0]+dx,y=q[i][1]+dy,k=B.key(x,y);if(b.map[y]?.[x]!==undefined&&b.map[y][x]!==2&&!seen.has(k)){seen.add(k);q.push([x,y]);}}ok(seen.has(B.key(b.exit.x,b.exit.y))&&b.bots.every(e=>seen.has(B.key(e.x,e.y))),'all regions reachable after crates removed');
 }}
 let b=B.make(1,0,3,()=>.99);ok(B.drop(b)&&!B.drop(b),'capacity');B.step(b,{dx:1,dy:0},1);ok(b.player.x===2,'can exit own charge');B.step(b,{dx:-1,dy:0},10);ok(b.player.x===2,'cannot reenter planted charge');b=B.make(1,0,3,()=>.99);b.map[1][3]=1;b.player.range=5;B.drop(b);ok(B.cells(b,b.bombs[0]).some(([x,y])=>x===3&&y===1)&&!B.cells(b,b.bombs[0]).some(([x,y])=>x===4&&y===1),'crate blocks propagation');B.detonate(b,b.bombs[0]);ok(b.map[1][3]===0&&b.score===20,'crate removed once');
 b=B.make(1,0,3,()=>.99);b.bombs=[{x:1,y:1,range:3,fuse:1},{x:3,y:1,range:2,fuse:100}];B.step(b,{},1);ok(!b.bombs.length&&b.fire.has(B.key(3,3)),'chain ignites second charge');
 b=B.make(1,0,1,()=>.99);b.player.immune=0;b.bombs=[{x:1,y:1,range:2,fuse:1}];B.step(b,{},1);ok(b.over==='lost'&&b.lives===0,'fatal flame');
 b=B.make(1,0,3,()=>.99);b.player.x=b.exit.x;b.player.y=b.exit.y;b.player.immune=1000;B.step(b);ok(!b.over,'locked exit');b.bots=[];B.step(b);ok(b.over==='next','earned stage transition');b=B.make(3,0,3,()=>.99);b.bots=[];Object.assign(b.player,b.exit);B.step(b);ok(b.over==='won','third arena completion');
 b=B.make(1,0,3,()=>.99);b.bots=[{x:3,y:1,kind:'scout',wait:999}];b.bombs=[{x:1,y:1,range:2,fuse:1}];B.step(b);ok(!b.bots.length&&b.score===180,'pulse earns drone elimination');
 b=B.make(1,0,3,()=>.99);b.drops.set(B.key(1,1),'range');B.step(b);ok(b.player.range===3&&b.score===40&&!b.drops.size,'power-up consumed once');
 for(let stage=1;stage<=3;stage++){let s=S.make(stage);ok(s.enemies.filter(e=>e.kind==='boss').length===1,'one boss');ok(s.ground.every(g=>g.w>0)&&s.enemies.every(e=>s.ground.some(g=>e.x>=g.x&&e.x+e.w<=g.x+g.w)),'enemies on ground');ok(s.ground.slice(1).every((g,i)=>g.x-(s.ground[i].x+s.ground[i].w)<145),'jumpable gaps');
 let p=s.player;S.step(s,{jump:true},1);ok(p.vy<0&&!p.on,'jump');S.step(s,{jump:true},55);ok(p.on&&p.y===S.G-p.h,'held jump does not retrigger');S.step(s,{jump:false});S.step(s,{jump:true});ok(p.vy<0,'new jump after release');
 for(let i=0;i<s.ground.length-1;i++){s=S.make(stage);p=s.player;const edge=s.ground[i].x+s.ground[i].w;p.x=edge-18;S.step(s,{right:true,jump:true},45);ok(p.on&&p.x>=s.ground[i+1].x-30,'cross each gap under real movement');}
 s=S.make(stage);p=s.player;const target=s.enemies[0];target.x=p.x+120;target.lo=target.hi=target.x;target.y=p.y;target.hp=1;target.cd=999;S.step(s,{fire:true},23);ok(target.hp===0&&s.score>=120,'projectile eliminates enemy');
 s=S.make(stage);p=s.player;p.x=S.END-65;S.step(s);ok(!s.over,'boss gate');s.enemies.forEach(e=>e.hp=0);S.step(s);ok(s.over===(stage===3?'won':'next'),'earned exit');
 s=S.make(stage,0,1);p=s.player;p.y=520;S.step(s);ok(s.over==='lost','last fall ends campaign');
 s=S.make(stage);p=s.player;p.immune=0;p.hp=10;s.hostile=[{x:p.x-2,y:p.y+20,vx:5,vy:0,life:90,damage:15},{x:p.x-1,y:p.y+20,vx:5,vy:0,life:90,damage:15}];S.step(s);ok(s.lives===2&&p.hp===100&&s.hostile.length===0,'respawn clears stale hostile projectiles');}
 ok(S.segmentBox(0,0,100,0,{x:40,y:-2,w:1,h:4})===.4,'swept projectile prevents tunneling');ok(S.segmentBox(0,0,100,0,{x:40,y:5,w:1,h:4})===null,'no false intersection');
 return checks;
};
test('classic action deterministic rules',()=>assert.equal(regression(ctx.window.TPC_BOROUGH,ctx.window.TPC_REBELLION,(v,m)=>assert.ok(v,m)),199));
test('action runtime parses and game entry points and art exist',()=>{new vm.Script(read('assets/classic-action-play.js'));for(const id of ['blast-borough','steel-rebellion']){const p=read('games/'+id+'/index.html');assert.ok(p.includes('classic-action-rules.js')&&p.includes('classic-action-play.js')&&p.includes('classic-action.css'));assert.match(read('covers/'+id+'.svg'),/<svg/);}});
