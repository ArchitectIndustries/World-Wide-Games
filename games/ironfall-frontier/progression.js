/* Original local profile and expedition ledger. No network or real-money economy. */
(function(root){
'use strict';
const KEY='theplayingclub.ironfall.profile.v1',LIMIT=1000000,LEVEL=2;
const fresh=()=>({version:1,salvage:0,expeditions:0,armor:0,capacitor:0,serial:0,active:null,accord:null,kitOwned:false,kit:'standard',ashwoodExpeditions:0,ashwoodRecord:false,activeRegion:null});
const validInt=(v,max)=>Number.isSafeInteger(v)&&v>=0&&v<=max;
const validAccord=v=>v===null||v==='restore'||v==='dismantle';
const factionKit=p=>p.accord==='restore'?'relay':p.accord==='dismantle'?'guild':null;
const normalize=p=>({...p,accord:p.accord??null,kitOwned:p.kitOwned??false,kit:p.kit??'standard',ashwoodExpeditions:p.ashwoodExpeditions??0,ashwoodRecord:p.ashwoodRecord??false,activeRegion:Object.prototype.hasOwnProperty.call(p,'activeRegion')?p.activeRegion:(p.active===null?null:'foundry')});
function validKit(p){const q=normalize(p);return (!Object.prototype.hasOwnProperty.call(p,'kitOwned')||typeof p.kitOwned==='boolean')&&(!Object.prototype.hasOwnProperty.call(p,'kit')||typeof p.kit==='string')&&(!q.kitOwned||factionKit(q)!==null)&&(q.kit==='standard'||(q.kitOwned&&q.kit===factionKit(q)));}
function stats(p){const kit=p.kit??'standard',relay=kit==='relay',guild=kit==='guild';return {label:relay?'Relay resonator':guild?'Guild runner':'Standard',maxHealth:100+20*p.armor-(guild?15:0),pulseRange:relay?5.8:4.6,pulseCooldown:.8-.12*p.capacitor+(relay?.16:0),evadeCost:guild?16:24};}
const ashwoodUnlocked=p=>p.expeditions-(p.ashwoodExpeditions??0)>0;
function validRegions(p){const q=normalize(p);return (!Object.prototype.hasOwnProperty.call(p,'ashwoodExpeditions')||validInt(p.ashwoodExpeditions,LIMIT))&&(!Object.prototype.hasOwnProperty.call(p,'ashwoodRecord')||typeof p.ashwoodRecord==='boolean')&&q.ashwoodExpeditions<=p.expeditions&&(!q.ashwoodRecord||(q.accord==='restore'&&q.ashwoodExpeditions>0))&&(q.active===null?q.activeRegion===null:q.activeRegion==='foundry'||(q.activeRegion==='ashwood'&&ashwoodUnlocked(q)));}
function valid(p){return !!p&&p.version===1&&validKit(p)&&validRegions(p)&&(!Object.prototype.hasOwnProperty.call(p,'accord')||validAccord(p.accord))&&['salvage','expeditions','serial'].every(k=>validInt(p[k],LIMIT))&&['armor','capacitor'].every(k=>validInt(p[k],LEVEL))&&(p.active===null||(validInt(p.active,LIMIT)&&p.active>0&&p.active===p.serial));}
function create(storage){
let memory=fresh(),persistent=false,warning='';
try{if(!storage)throw Error('unavailable');const raw=storage.getItem(KEY);if(raw!==null){const p=JSON.parse(raw);if(!valid(p))throw Error('invalid profile');memory=normalize(p);}persistent=true;}catch{warning='Local save unavailable or invalid · session only';}
function read(){if(!persistent)return {...memory};const raw=storage.getItem(KEY),p=raw===null?fresh():JSON.parse(raw);if(!valid(p))throw Error('invalid profile');return normalize(p);}
function change(fn){try{const p=read(),result=fn(p);if(!result.ok)return result;if(!valid(p))throw Error('invalid result');if(persistent)storage.setItem(KEY,JSON.stringify(p));memory={...p};return {...result,profile:{...p}};}catch{return {ok:false,reason:'Save unavailable · no transaction applied'};}}
function snapshot(){try{return read();}catch{return {...memory};}}
function cost(kind,p=snapshot()){if(kind!=='armor'&&kind!=='capacitor')return null;return p[kind]>=LEVEL?null:(kind==='armor'?5:4)+p[kind]*3;}
function buy(kind){return change(p=>{const price=cost(kind,p);if(price===null)return {ok:false,reason:'Upgrade unavailable'};if(p.salvage<price)return {ok:false,reason:'Not enough salvage'};p.salvage-=price;p[kind]++;return {ok:true};});}
function buyKit(){return change(p=>{const kit=factionKit(p);if(!kit)return {ok:false,reason:'Resolve the Accord and extract first'};if(p.kitOwned)return {ok:false,reason:'Field kit already owned'};if(p.salvage<5)return {ok:false,reason:'Not enough salvage'};p.salvage-=5;p.kitOwned=true;return {ok:true};});}
function equipKit(kit){return change(p=>{if(kit!=='standard'&&(!p.kitOwned||kit!==factionKit(p)))return {ok:false,reason:'Field kit unavailable'};p.kit=kit;return {ok:true};});}
function begin(region='foundry'){return change(p=>{if(!['foundry','ashwood'].includes(region))return {ok:false,reason:'Unknown expedition'};if(region==='ashwood'&&!ashwoodUnlocked(p))return {ok:false,reason:'Complete the Foundry first'};if(p.serial>=LIMIT)return {ok:false,reason:'Expedition limit reached'};p.active=++p.serial;p.activeRegion=region;return {ok:true,id:p.active};});}
function finish(id,collected,accord=null,region='foundry',cache=false){if(!validInt(collected,region==='ashwood'?2:3)||!validInt(id,LIMIT)||id===0||!validAccord(accord)||!['foundry','ashwood'].includes(region)||typeof cache!=='boolean'||(region==='foundry'&&cache)||(region==='ashwood'&&accord!==null))return {ok:false,reason:'Invalid reward'};return change(p=>{if(p.active!==id||p.activeRegion!==region)return {ok:false,reason:'Expedition already settled, superseded or mismatched'};if(accord!==null&&p.accord!==null)return {ok:false,reason:'The Accord was already resolved'};const reward=(region==='ashwood'?4:3)+collected+(accord==='dismantle'||(region==='ashwood'&&cache&&p.accord==='dismantle')?2:0);if(p.expeditions>=LIMIT||p.salvage+reward>LIMIT)return {ok:false,reason:'Profile limit reached'};p.active=null;p.activeRegion=null;p.expeditions++;p.salvage+=reward;if(accord!==null)p.accord=accord;if(region==='ashwood'){p.ashwoodExpeditions++;if(cache&&p.accord==='restore')p.ashwoodRecord=true;}return {ok:true,reward};});}
function reset(){return change(p=>{const serial=p.serial;Object.assign(p,fresh(),{serial});return {ok:true};});}
return Object.freeze({snapshot,cost,buy,buyKit,equipKit,begin,finish,reset,persistent,warning});
}
root.IronfallProgression=Object.freeze({create,KEY,valid,factionKit,stats,ashwoodUnlocked});
})(typeof window==='object'?window:globalThis);
