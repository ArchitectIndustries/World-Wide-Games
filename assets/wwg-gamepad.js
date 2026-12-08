'use strict';
window.TPC_GAMEPAD=(function controller(){
 const finite=v=>Number.isFinite(v)?Math.max(-1,Math.min(1,v)):0;
 const btn=(p,i)=>!!(p.buttons?.[i]?.pressed||p.buttons?.[i]?.value>.55);
 function available(nav){try{return Array.from(nav?.getGamepads?.()||[]).filter(p=>p&&p.connected!==false&&Number.isInteger(p.index)).sort((a,b)=>a.index-b.index);}catch{return [];}}
 function connected(nav,compatible=false){return available(nav).filter(p=>p.mapping==='standard'||(compatible&&p.mapping===''&&p.axes?.length>=2&&p.buttons?.length>=16));}
 function sample(p){let x=finite(p.axes?.[0]),y=finite(p.axes?.[1]),mag=Math.hypot(x,y);if(mag<.22)x=y=0;else{const scale=Math.min(1,(mag-.22)/.78)/mag;x*=scale;y*=scale;}const dx=Number(btn(p,15))-Number(btn(p,14)),dy=Number(btn(p,13))-Number(btn(p,12));if(dx||dy){x=dx;y=dy;}const m=Math.hypot(x,y);if(m>1){x/=m;y/=m;}const buttons=Array.from({length:17},(_,i)=>btn(p,i));return {mx:x,mz:-y,buttons,neutral:!x&&!y&&!buttons.some(Boolean)};}
 const empty=()=>({mx:0,mz:0,buttons:Array(17).fill(false),pressed:Array(17).fill(false),ready:false,connected:false});
 function slots(count=2){const ids=Array(count).fill(null),blocked=new Set(),prev=new Map();function clear(){for(const id of ids)if(id!==null)blocked.add(id);prev.clear();}
  function read(pads,enabled=true){const live=new Map(pads.map(p=>[p.index,p]));for(let i=0;i<count;i++)if(ids[i]!==null&&!live.has(ids[i])){blocked.delete(ids[i]);prev.delete(ids[i]);ids[i]=null;}
   for(const p of pads)if(!ids.includes(p.index)){const slot=ids.indexOf(null);if(slot>=0){ids[slot]=p.index;blocked.add(p.index);}}
   return ids.map(id=>{if(id===null)return empty();const q=sample(live.get(id)),before=prev.get(id)||Array(17).fill(false);if(!enabled)blocked.add(id);else if(q.neutral)blocked.delete(id);const ready=enabled&&!blocked.has(id);prev.set(id,q.buttons);return ready?{...q,pressed:q.buttons.map((b,i)=>b&&!before[i]),ready:true,connected:true,index:id}:{...empty(),connected:true,index:id};});}
  return {read,clear};}
 const actions=p=>({mx:p?.mx||0,mz:p?.mz||0,jump:!!p?.buttons[0],interact:!!p?.buttons[1],light:!!p?.buttons[2],heavy:!!p?.buttons[3],special:!!p?.buttons[4],dash:!!p?.buttons[5],guard:!!p?.buttons[6],ascend:!!p?.buttons[7]});
 function combine(out,p){if(!p?.ready)return out;const v=actions(p);if(v.mx||v.mz){out.mx=v.mx;out.mz=v.mz;}for(const b of ['jump','interact','light','heavy','special','dash','guard','ascend'])out[b]=!!(out[b]||v[b]);return out;}
 function advertised(g){return g?.gamepad===true||(g?.controls||[]).some(s=>/\bgamepads?\b|\b(?:standard|connected|physical|wireless|xbox|playstation) controllers?\b|\bcontroller support\b/i.test(s));}
 // One-player native adapter: discrete direction changes and continuous axes.
 function reader(nav,focus=()=>true){const bank=slots(1);let last='';return {clear(){bank.clear();last='';},poll(){const p=bank.read(connected(nav),focus())[0];const dir=!p.ready?'':Math.abs(p.mx)>Math.abs(p.mz)&&Math.abs(p.mx)>.4?(p.mx<0?'left':'right'):Math.abs(p.mz)>.4?(p.mz>0?'up':'down'):'';const directionPressed=dir&&dir!==last?dir:'';last=dir;return {...p,dir,directionPressed};}};}
 return {available,connected,sample,slots,actions,combine,advertised,reader};
})();
