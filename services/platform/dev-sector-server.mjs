// Loopback-only multiplayer development adapter. NOT a public auth server.
import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {createRoomHub,TICK_HZ} from './room-hub.mjs';
import {PlatformError} from './save-service.mjs';

const MAX_BODY=2048,MAX_SESSIONS=48,SESSION_MS=30*60*1000;
const error=(code)=>{throw new PlatformError(code)};
const readBody=async req=>{
  if(!String(req.headers['content-type']||'').toLowerCase().startsWith('application/json'))error('INVALID_CONTENT_TYPE');
  if(Number(req.headers['content-length'])>MAX_BODY)error('BODY_LIMIT');
  let bytes=0,parts=[];
  for await(const chunk of req){bytes+=chunk.length;if(bytes>MAX_BODY)error('BODY_LIMIT');parts.push(chunk)}
  try{return JSON.parse(Buffer.concat(parts).toString('utf8'))}catch{error('INVALID_JSON')}
};
const statusFor=code=>code==='UNAUTHENTICATED'?401:code==='NOT_JOINED'?403:code==='BODY_LIMIT'?413:code==='ROOM_FULL'||code==='ROOM_LIMIT'||code==='SESSION_LIMIT'?429:code==='SEQUENCE_CONFLICT'?409:400;
export async function startDevSectorServer({port=8787,hub=createRoomHub()}={}){
  if(!Number.isInteger(port)||port<0||port>65535)throw new TypeError('Invalid port');
  const sessions=new Map();let timer,closing=false;
  const clean=()=>{const now=Date.now();for(const [key,s] of sessions)if(s.expires<=now)sessions.delete(key)};
  const server=createServer({requestTimeout:5000,headersTimeout:5000,maxHeaderSize:8192},async(req,res)=>{
    const send=(status,body)=>{if(res.destroyed||res.writableEnded)return;res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin'});res.end(JSON.stringify(body))};
    try{
      const expected='127.0.0.1:'+server.address().port;
      // Reject DNS rebinding and foreign browser origins; no wildcard CORS.
      if(req.headers.host!==expected||req.headers.origin&&req.headers.origin!=='http://'+expected)return send(403,{error:'ORIGIN_REJECTED'});
      if(req.method==='GET'&&req.url==='/health')return send(200,{ok:true,mode:'loopback-development',...hub.stats()});
      if(req.method!=='POST')return send(405,{error:'METHOD_NOT_ALLOWED'});
      if(!['/dev/session','/room/join','/room/snapshot','/room/input','/room/leave'].includes(req.url))return send(404,{error:'NOT_FOUND'});
      clean();
      if(req.url==='/dev/session'){
        const body=await readBody(req);
        if(!body||typeof body!=='object'||Array.isArray(body)||Object.keys(body).length!==0)error('INVALID_SESSION_REQUEST');
        if(sessions.size>=MAX_SESSIONS)error('SESSION_LIMIT');
        const token=randomBytes(32).toString('base64url'),playerId='dev-'+randomBytes(12).toString('hex');
        sessions.set(token,{principal:{playerId},expires:Date.now()+SESSION_MS});
        return send(201,{token,playerId,expiresIn:SESSION_MS/1000,mode:'development-only'});
      }
      const bearer=/^Bearer ([a-zA-Z0-9_-]{43})$/.exec(req.headers.authorization||'');
      const session=bearer&&sessions.get(bearer[1]);if(!session)error('UNAUTHENTICATED');
      const body=await readBody(req);
      if(!body||typeof body!=='object'||Array.isArray(body))error('INVALID_SCOPE');
      const {gameId,roomId}=body,query={gameId,roomId};
      const expectedKeys=req.url==='/room/input'?['gameId','roomId','command']:['gameId','roomId'];
      if(Object.keys(body).length!==expectedKeys.length||!expectedKeys.every(k=>Object.hasOwn(body,k)))error('INVALID_SCOPE');
      const fn={'/room/join':'join','/room/snapshot':'snapshot','/room/input':'submit','/room/leave':'leave'}[req.url];
      send(200,hub[fn](session.principal,query,body.command));
    }catch(e){send(e instanceof PlatformError?statusFor(e.code):500,{error:e instanceof PlatformError?e.code:'INTERNAL_ERROR'})}
  });
  server.maxConnections=64;
  await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,'127.0.0.1',resolve)});
  timer=setInterval(()=>hub.tick(),1000/TICK_HZ);
  const url='http://127.0.0.1:'+server.address().port;
  return {url,hub,async close(){if(closing)return;closing=true;clearInterval(timer);sessions.clear();await new Promise(resolve=>{server.close(resolve);server.closeAllConnections()})}};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const service=await startDevSectorServer({port:Number(process.env.TPC_DEV_PORT||8787)});
  console.log('ThePlayingClub multiplayer development sector: '+service.url+' (loopback only; not production)');
  for(const sig of ['SIGTERM','SIGINT'])process.once(sig,()=>service.close().then(()=>process.exit(0)));
}
