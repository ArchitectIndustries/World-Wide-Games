// Architect Industries. Server-only, transport-independent authoritative room.
import {PlatformError} from './save-service.mjs';
const reject=code=>{throw new PlatformError(code)};
const id=(x,max=64)=>typeof x==='string'&&x.length<=max&&/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(x);
const record=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&(Object.getPrototypeOf(x)===Object.prototype||Object.getPrototypeOf(x)===null);
const fields=(x,keys)=>record(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const range=(x,min,max)=>Number.isFinite(x)&&x>=min&&x<=max;
const near=(p,q,r)=>Math.hypot(p.x-q.x,p.z-q.z)<=r;
const limit=(x,a,b)=>Math.min(b,Math.max(a,x));
export const TICK_HZ=20;
export const SECTOR_RULES=Object.freeze({
  'space-pirate':Object.freeze({
    limit:24,speed:7.2,reach:3.3,spawn:Object.freeze({x:0,z:6}),claimCost:3,
    deposits:Object.freeze([Object.freeze({id:'ore-a',x:-8,z:8,stock:12}),Object.freeze({id:'ore-b',x:11,z:10,stock:12})]),
    beacons:Object.freeze([Object.freeze({id:'frontier-a',x:0,z:-12}),Object.freeze({id:'frontier-b',x:18,z:-10})])
  })
});
// verifiedPrincipal is constructed by the trusted transport authentication
// adapter, never accepted as JSON supplied by a browser.
export function createRoomHub({maxRooms=16,maxPlayers=12,idleTicks=600,emptyTicks=6000}={}){
  if(!Number.isInteger(maxRooms)||!range(maxRooms,1,100)||!Number.isInteger(maxPlayers)||!range(maxPlayers,1,64)||!Number.isInteger(idleTicks)||idleTicks<10||!Number.isInteger(emptyTicks)||emptyTicks<idleTicks)throw new TypeError('Room limits');
  const rooms=new Map();let clock=0;
  function scope(principal,query){
    if(!record(principal)||!id(principal.playerId,128))reject('UNAUTHENTICATED');
    if(!fields(query,['gameId','roomId'])||!Object.hasOwn(SECTOR_RULES,query.gameId)||!id(query.roomId))reject('INVALID_SCOPE');
    const key=JSON.stringify([query.gameId,query.roomId]);return {key,playerId:principal.playerId,rule:SECTOR_RULES[query.gameId],...query};
  }
  function member(principal,query){
    const address=scope(principal,query),r=rooms.get(address.key),p=r?.players.get(address.playerId);
    if(!r||!p)reject('NOT_JOINED');return {r,p};
  }
  function create(address){
    const {rule,gameId,roomId}=address;
    return {rule,gameId,roomId,players:new Map(),ore:new Map(rule.deposits.map(n=>[n.id,{...n}])),claims:new Map(rule.beacons.map(n=>[n.id,{...n,owner:null}])),emptySince:clock};
  }
  function view(r,p){
    const playerView=q=>({id:q.id,x:q.x,z:q.z,ore:q.ore,ack:q.ack});
    return {protocol:1,gameId:r.gameId,roomId:r.roomId,tick:clock,you:playerView(p),queued:p.pending?.seq??null,lastResult:p.result,
      players:[...r.players.values()].map(playerView),deposits:[...r.ore.values()].map(x=>({...x})),beacons:[...r.claims.values()].map(x=>({...x}))};
  }
  function join(principal,query){
    const address=scope(principal,query);let r=rooms.get(address.key);
    if(!r){if(rooms.size>=maxRooms)reject('ROOM_LIMIT');r=create(address);rooms.set(address.key,r)}
    let p=r.players.get(address.playerId);
    if(!p){
      if(r.players.size>=maxPlayers)reject('ROOM_FULL');
      p={id:address.playerId,...r.rule.spawn,ore:0,ack:0,pending:null,result:'joined',lastSeen:clock};r.players.set(p.id,p);
    }
    p.lastSeen=clock;return view(r,p);
  }
  function snapshot(principal,query){const {r,p}=member(principal,query);p.lastSeen=clock;return view(r,p)}
  function submit(principal,query,command){
    const {r,p}=member(principal,query);
    if(!fields(command,['seq','x','z','action','target'])||!Number.isSafeInteger(command.seq)||command.seq<1||
       !range(command.x,-1,1)||!range(command.z,-1,1)||!['none','mine','claim'].includes(command.action))reject('INVALID_INPUT');
    if(command.action==='none'?command.target!==null:!id(command.target))reject('INVALID_INPUT');
    if(command.action==='mine'&&!r.ore.has(command.target)||command.action==='claim'&&!r.claims.has(command.target))reject('INVALID_TARGET');
    const digest=JSON.stringify([command.seq,command.x,command.z,command.action,command.target]);
    if(command.seq===p.ack){
      if(p.lastDigest!==digest)reject('SEQUENCE_CONFLICT');p.lastSeen=clock;return {accepted:true,replayed:true,ack:p.ack};
    }
    if(command.seq!==p.ack+1)reject('INVALID_SEQUENCE');
    if(p.pending){
      if(p.pending.digest!==digest)reject('SEQUENCE_CONFLICT');p.lastSeen=clock;return {accepted:true,replayed:true,ack:p.ack};
    }
    p.pending={...command,digest};p.lastSeen=clock;return {accepted:true,replayed:false,ack:p.ack};
  }
  function apply(r,p,c){
    const n=Math.max(1,Math.hypot(c.x,c.z)),d=r.rule.speed/TICK_HZ;
    p.x=limit(p.x+c.x/n*d,-r.rule.limit,r.rule.limit);
    p.z=limit(p.z+c.z/n*d,-r.rule.limit,r.rule.limit);
    let result='moved';
    if(c.action==='mine'){
      const node=r.ore.get(c.target);
      if(!near(p,node,r.rule.reach))result='out-of-range';
      else if(node.stock===0)result='depleted';
      else if(p.ore>=100)result='inventory-full';
      else{node.stock--;p.ore++;result='mined'}
    }else if(c.action==='claim'){
      const node=r.claims.get(c.target);
      if(!near(p,node,r.rule.reach))result='out-of-range';
      else if(node.owner!==null)result='already-claimed';
      else if(p.ore<r.rule.claimCost)result='insufficient-ore';
      else{p.ore-=r.rule.claimCost;node.owner=p.id;result='claimed'}
    }
    p.ack=c.seq;p.lastDigest=c.digest;p.result=result;p.pending=null;
  }
  function tick(){
    clock++;
    for(const [key,r] of rooms){
      for(const [pid,p] of r.players){
        if(clock-p.lastSeen>=idleTicks){r.players.delete(pid);continue}
        if(p.pending)apply(r,p,p.pending);
      }
      if(r.players.size)r.emptySince=clock;
      else if(clock-r.emptySince>=emptyTicks)rooms.delete(key);
    }
    return clock;
  }
  function leave(principal,query){const {r,p}=member(principal,query);r.players.delete(p.id);return {left:true}}
  return Object.freeze({join,snapshot,submit,tick,leave,stats:()=>({tick:clock,rooms:rooms.size,players:[...rooms.values()].reduce((n,r)=>n+r.players.size,0)})});
}
