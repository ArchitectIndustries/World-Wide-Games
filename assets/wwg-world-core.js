/* Architect Industries: engine-independent deterministic browser world tools. */
export const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
export const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
export function seeded(seed){
  let n=seed>>>0;
  return ()=>{n=(Math.imul(1664525,n)+1013904223)>>>0;return n/4294967296};
}
export function movement(x,z){
  x=Number.isFinite(x)?clamp(x,-1,1):0;z=Number.isFinite(z)?clamp(z,-1,1):0;
  const n=Math.max(1,Math.hypot(x,z));return {x:x/n,z:z/n};
}
export function fixedClock({hz=60,maxFrame=.1,maxSteps=6}={}){
  if(!Number.isFinite(hz)||hz<=0||!Number.isFinite(maxFrame)||maxFrame<=0||!Number.isInteger(maxSteps)||maxSteps<1)throw new TypeError('Invalid clock');
  const step=1/hz;let elapsed=0;
  return Object.freeze({
    advance(dt,callback){
      elapsed+=clamp(Number.isFinite(dt)?dt:0,0,maxFrame);let count=0;
      while(elapsed+1e-9>=step&&count<maxSteps){callback(step);elapsed=Math.max(0,elapsed-step);count++}
      if(count===maxSteps)elapsed%=step;
      return count;
    },
    reset(){elapsed=0}
  });
}
export function safeSave(storage,key,value){try{if(!storage)return false;storage.setItem(key,JSON.stringify(value));return true}catch{return false}}
export function safeLoad(storage,key){try{return JSON.parse(storage?.getItem(key)||'null')}catch{return null}}
