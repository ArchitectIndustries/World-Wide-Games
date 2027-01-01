const test=require('node:test');const assert=require('node:assert/strict');
const {setup,step,command,reinforce,upgrade,LEVELS,CORE,COVER}=require('../../games/iron-meridian/tactical-engine.js');
const advance=(s,seconds,input={})=>{for(let i=0;i<seconds*60;i++)step(s,input)};
test('movement, manual 360 degree aiming and active fire are independent',()=>{const s=setup();const p=s.player;advance(s,.5,{x:1,fire:true,aim:{x:0,y:p.y}});assert.ok(p.x>540);assert.ok(s.shots.some(b=>b.vx<0));assert.equal(s.allies.length,2)});
test('no player fire if idle; sentinels can fire independently',()=>{const s=setup();s.enemies.push({id:1,x:420,y:185,kind:'raider',hp:42,max:42,speed:0,damage:0,cool:10,wind:0,color:'#f00'});advance(s,.5,{});assert.equal(s.player.cool,0);assert.ok(s.shots.length>0||s.enemies.length===0||s.enemies[0].hp<42)});
test('commands and deployment require valid state and scrap, cap duplicates',()=>{const s=setup();assert.ok(command(s,'follow'));assert.ok(s.allies.every(a=>a.order==='follow'));assert.ok(command(s,'hold',400,400));assert.ok(s.allies.every(a=>a.order==='hold'));assert.ok(reinforce(s));assert.equal(s.scrap,10);assert.equal(s.allies.length,3);assert.equal(reinforce(s),false);assert.equal(command(s,'bad'),false)});
test('cover blocks player and shots',()=>{const s=setup();Object.assign(s.player,{x:230,y:165});advance(s,1,{x:1,aim:{x:900,y:165},fire:true});assert.ok(s.player.x<=231);assert.ok(s.shots.every(b=>b.x<243||b.y!==165))});
test('gunner telegraphs, shoots and can damage defender',()=>{const s=setup();s.allies=[];s.spawnIn=999;s.player.x=400;s.player.y=270;s.enemies=[{id:1,x:200,y:270,kind:'gunner',hp:52,max:52,speed:0,damage:9,cool:0,wind:0,color:'#f00'}];step(s,{});assert.ok(s.enemies[0].wind>0);advance(s,2);assert.ok(s.player.hp<100)});
test('escalation, upgrades, terminal state and no further mutation',()=>{const s=setup();s.kills=LEVELS[0].count;step(s);assert.equal(s.phase,'upgrade');assert.equal(upgrade(s,'nonsense'),false);assert.ok(upgrade(s,'allies'));assert.equal(s.level,1);assert.equal(s.allies.length,3);assert.ok(LEVELS[1].count>LEVELS[0].count);s.kills=LEVELS[1].count;step(s);assert.ok(upgrade(s,'power'));s.kills=LEVELS[2].count;step(s);assert.equal(s.phase,'won');let before=JSON.stringify(s);advance(s,10,{fire:true});assert.equal(JSON.stringify(s),before)});
test('loss, new game reset, finite long-running simulation',()=>{const s=setup();s.relay=0;step(s);assert.equal(s.phase,'lost');const a=setup();for(let i=0;i<60*150;i++){if(a.phase==='upgrade')upgrade(a,'power');step(a,{fire:true,x:Math.sin(i/240),y:Math.cos(i/240)});assert.ok(Number.isFinite(a.player.x)&&Number.isFinite(a.relay));assert.ok(a.shots.length<500);}assert.ok(a.totalKills>0)});
test('five seeded campaigns demand participation: idle loses, active control can complete all waves',()=>{
 for(const seed of [701,42,1,99,123]){
  const idle=setup(seed);for(let i=0;i<60*200&&idle.phase==='battle';i++)step(idle);assert.equal(idle.phase,'lost',String(seed));
  const s=setup(seed);for(let i=0;i<60*300;i++){
   if(s.phase==='upgrade'){assert.ok(upgrade(s,'allies'));command(s,'defend')}
   if(s.phase==='won'||s.phase==='lost')break;
   if(i%400===1)reinforce(s);
   const target=s.enemies.slice().sort((a,b)=>Math.hypot(a.x-s.player.x,a.y-s.player.y)-Math.hypot(b.x-s.player.x,b.y-s.player.y))[0];
   let x=0,y=0;if(target){const d=Math.hypot(target.x-s.player.x,target.y-s.player.y)||1;if(d>160){x=(target.x-s.player.x)/d;y=(target.y-s.player.y)/d}else if(d<65){x=(s.player.x-target.x)/d;y=(s.player.y-target.y)/d}}
   step(s,{x,y,fire:!!target,aim:target});
  }
  assert.equal(s.phase,'won',String(seed));assert.equal(s.totalKills,69);
 }
});
