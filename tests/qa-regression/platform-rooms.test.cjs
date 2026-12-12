const {test}=require('node:test'),assert=require('node:assert/strict');
const path=require('node:path'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../..');
const load=p=>import(pathToFileURL(path.join(root,p)).href);
const room=load('services/platform/room-hub.mjs'),http=load('services/platform/dev-sector-server.mjs');
const q={gameId:'space-pirate',roomId:'sector-1'},alice={playerId:'alice'},bob={playerId:'bob'};
const input=(seq,x=0,z=0,action='none',target=null)=>({seq,x,z,action,target});
function apply(h,p,c,scope=q){h.submit(p,scope,c);h.tick();return h.snapshot(p,scope)}
function move(h,p,x,z){
 let v=h.snapshot(p,q);
 for(let i=0;i<180&&Math.hypot(v.you.x-x,v.you.z-z)>.25;i++){
  const dx=x-v.you.x,dz=z-v.you.z,d=Math.hypot(dx,dz),scale=Math.min(1,d/.36);
  v=apply(h,p,input(v.you.ack+1,dx/d*scale,dz/d*scale));
 }
 assert.ok(Math.hypot(v.you.x-x,v.you.z-z)<.3);
 return v;
}
test('authoritative movement: one bounded input per tick, replay safe, scope isolated',async()=>{
 const {createRoomHub}=await room,h=createRoomHub();h.join(alice,q);h.join(bob,q);
 assert.throws(()=>h.submit(alice,q,{...input(1),ore:999}),{code:'INVALID_INPUT'});
 assert.throws(()=>h.submit(alice,q,input(1,2,0)),{code:'INVALID_INPUT'});
 assert.throws(()=>h.submit(alice,q,input(100)),{code:'INVALID_SEQUENCE'});
 const c=input(1,1,1);assert.equal(h.submit(alice,q,c).replayed,false);assert.equal(h.submit(alice,q,c).replayed,true);
 assert.throws(()=>h.submit(alice,q,input(1,0,1)),{code:'SEQUENCE_CONFLICT'});
 h.tick();const s=h.snapshot(bob,q),a=s.players.find(p=>p.id==='alice');
 assert.ok(Math.abs(Math.hypot(a.x,a.z-6)-.36)<1e-8);assert.equal(a.ack,1);
 assert.equal(h.submit(alice,q,c).replayed,true);
 h.tick();assert.equal(h.snapshot(alice,q).you.x,a.x);
 assert.throws(()=>h.snapshot(bob,{...q,roomId:'secret'}),{code:'NOT_JOINED'});
 assert.throws(()=>h.join(null,q),{code:'UNAUTHENTICATED'});
 const copy=h.snapshot(alice,q);copy.you.ore=999;assert.equal(h.snapshot(alice,q).you.ore,0);
});
test('finite shared resources and exclusive claims under simultaneous requests',async()=>{
 const {createRoomHub}=await room,h=createRoomHub();h.join(alice,q);h.join(bob,q);
 assert.equal(apply(h,alice,input(1,0,0,'claim','frontier-a')).lastResult,'out-of-range');
 for(const p of [alice,bob]){
  let s=move(h,p,-8,8);
  for(let i=0;i<3;i++)s=apply(h,p,input(s.you.ack+1,0,0,'mine','ore-a'));
  assert.equal(s.you.ore,3);
 }
 assert.equal(h.snapshot(bob,q).deposits.find(n=>n.id==='ore-a').stock,6);
 move(h,alice,0,-12);move(h,bob,0,-12);
 for(const p of [alice,bob]){const s=h.snapshot(p,q);h.submit(p,q,input(s.you.ack+1,0,0,'claim','frontier-a'))}
 h.tick();const a=h.snapshot(alice,q),b=h.snapshot(bob,q);
 assert.equal(a.beacons[0].owner,'alice');assert.equal(b.beacons[0].owner,'alice');
 assert.equal(a.you.ore,0);assert.equal(b.you.ore,3);assert.equal(b.lastResult,'already-claimed');
 assert.equal(h.join(alice,{...q,roomId:'sector-2'}).beacons[0].owner,null);
});
test('room capacity, idle eviction, reconnect and room cleanup',async()=>{
 const {createRoomHub}=await room,h=createRoomHub({maxRooms:1,maxPlayers:1,idleTicks:10,emptyTicks:12});h.join(alice,q);
 assert.throws(()=>h.join(bob,q),{code:'ROOM_FULL'});
 assert.throws(()=>h.join(bob,{...q,roomId:'sector-2'}),{code:'ROOM_LIMIT'});
 const s=apply(h,alice,input(1,1,0));assert.deepEqual(h.join(alice,q).you,s.you);
 for(let i=0;i<11;i++)h.tick();assert.throws(()=>h.snapshot(alice,q),{code:'NOT_JOINED'});
 for(let i=0;i<12;i++)h.tick();assert.equal(h.stats().rooms,0);assert.equal(h.join(bob,q).you.ack,0);
});
test('two actual HTTP clients see the same server-ticked world; no identity spoofing',async t=>{
 const {startDevSectorServer}=await http;const service=await startDevSectorServer({port:0});t.after(()=>service.close());
 async function call(route,body,token,extra={}){
  const res=await fetch(service.url+route,{method:'POST',headers:{'content-type':'application/json',...(token?{authorization:'Bearer '+token}:{}),...extra},body:JSON.stringify(body)});
  return {status:res.status,body:await res.json()};
 }
 assert.equal((await call('/dev/session',{},null,{origin:'https://untrusted.example'})).status,403);
 const a=(await call('/dev/session',{})).body,b=(await call('/dev/session',{})).body;
 assert.notEqual(a.playerId,b.playerId);
 assert.equal((await call('/room/join',q)).status,401);
 assert.equal((await call('/room/join',{...q,playerId:a.playerId},b.token)).status,400);
 assert.equal((await call('/room/join',q,a.token)).body.you.id,a.playerId);
 assert.equal((await call('/room/join',q,b.token)).body.players.length,2);
 assert.equal((await call('/room/input',{...q,command:input(1,1,0)},a.token)).status,200);
 let observed;
 for(let i=0;i<30;i++){observed=(await call('/room/snapshot',q,b.token)).body; if(observed.players.find(p=>p.id===a.playerId)?.ack===1)break;await new Promise(r=>setTimeout(r,20))}
 assert.equal(observed.players.find(p=>p.id===a.playerId).ack,1);
 assert.ok(observed.players.find(p=>p.id===a.playerId).x>.3);
 assert.equal((await call('/room/snapshot',{...q,roomId:'other'},b.token)).status,403);
 assert.equal((await call('/room/leave',q,a.token)).status,200);
 assert.equal((await call('/room/snapshot',q,b.token)).body.players.length,1);
});
