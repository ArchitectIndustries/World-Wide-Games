// Platform 2.0 reference service. SERVER ONLY. Do not publish this file or
// instantiate the memory adapter in production. Client saves are never proof
// of multiplayer ownership, inventory, score, combat or currency.
import {createHash} from 'node:crypto';

export class PlatformError extends Error{
  constructor(code){super(code);this.name='PlatformError';this.code=code;}
}
const fail=code=>{throw new PlatformError(code)};
const token=(v,max=64)=>typeof v==='string'&&v.length<=max&&/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(v);
const plain=v=>v!==null&&typeof v==='object'&&!Array.isArray(v)&&(Object.getPrototypeOf(v)===Object.prototype||Object.getPrototypeOf(v)===null);
const MAX_BYTES=64*1024;
function validatePayload(value){
  let nodes=0;
  const visit=(v,depth)=>{
    if(++nodes>10000||depth>24)fail('INVALID_PAYLOAD');
    if(v===null||typeof v==='boolean'||typeof v==='string')return;
    if(typeof v==='number'&&Number.isFinite(v))return;
    if(Array.isArray(v)){
      if(v.length>10000)fail('INVALID_PAYLOAD');
      for(const x of v)visit(x,depth+1);
      return;
    }
    if(!plain(v))fail('INVALID_PAYLOAD');
    for(const k of Object.keys(v)){
      if(['__proto__','prototype','constructor'].includes(k))fail('INVALID_PAYLOAD');
      visit(v[k],depth+1);
    }
  };
  if(!plain(value))fail('INVALID_PAYLOAD');
  visit(value,0);
  const encoded=JSON.stringify(value);
  if(Buffer.byteLength(encoded)>MAX_BYTES)fail('PAYLOAD_TOO_LARGE');
  return encoded;
}
function address(principal,query,allowed){
  // principal MUST be supplied by a verified server-side authentication
  // adapter. Never deserialize a principal from a request body or header.
  if(!plain(principal)||!token(principal.playerId,128))fail('UNAUTHENTICATED');
  if(!plain(query)||!token(query.gameId)||!allowed.has(query.gameId)||!token(query.slot,40))fail('INVALID_SCOPE');
  return JSON.stringify([principal.playerId,query.gameId,query.slot]);
}
export function createSaveService({store,allowedGameIds}){
  if(!store||typeof store.read!=='function'||typeof store.commit!=='function'||!Array.isArray(allowedGameIds)||!allowedGameIds.every(x=>token(x)))throw new TypeError('Invalid save service configuration');
  const allowed=new Set(allowedGameIds);
  return Object.freeze({
    async read(principal,query){
      const key=address(principal,query,allowed);
      return await store.read(key);
    },
    async write(principal,command){
      const key=address(principal,command,allowed);
      if(Object.keys(command).some(k=>!['gameId','slot','requestId','expectedRevision','payload'].includes(k)))fail('INVALID_COMMAND');
      if(!token(command.requestId,80)||command.requestId.length<16||!Number.isSafeInteger(command.expectedRevision)||command.expectedRevision<0||command.expectedRevision>=Number.MAX_SAFE_INTEGER)fail('INVALID_COMMAND');
      const payload=validatePayload(command.payload);
      const fingerprint=createHash('sha256').update(JSON.stringify([command.expectedRevision,payload])).digest('hex');
      // A production adapter MUST atomically check the idempotency key and
      // expected revision, store the save and record the reply in one DB
      // transaction. A read followed by an unconditional write is invalid.
      return await store.commit({key,requestId:command.requestId,expectedRevision:command.expectedRevision,payload,fingerprint});
    }
  });
}
// Deterministic process-local development adapter; no durability. No network
// listeners, account creation, secrets, or fake authentication are provided.
export class MemorySaveStore{
  #records=new Map();#requests=new Map();
  read(key){
    const r=this.#records.get(key);
    return r?{revision:r.revision,payload:JSON.parse(r.payload)}:{revision:0,payload:null};
  }
  commit({key,requestId,expectedRevision,payload,fingerprint}){
    const requestKey=JSON.stringify([key,requestId]);
    const prior=this.#requests.get(requestKey);
    if(prior){
      if(prior.fingerprint!==fingerprint)fail('IDEMPOTENCY_CONFLICT');
      return {revision:prior.revision,replayed:true};
    }
    const existing=this.#records.get(key);
    if((existing?.revision??0)!==expectedRevision)fail('REVISION_CONFLICT');
    const revision=expectedRevision+1;
    this.#records.set(key,{revision,payload});
    this.#requests.set(requestKey,{fingerprint,revision});
    return {revision,replayed:false};
  }
}
