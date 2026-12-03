/* Original local profile and expedition ledger. No network or real-money economy. */
(function(root){
'use strict';
const KEY='theplayingclub.ironfall.profile.v1',LIMIT=1000000,LEVEL=2;
const fresh=()=>({version:1,salvage:0,expeditions:0,armor:0,capacitor:0,serial:0,active:null});
const validInt=(v,max)=>Number.isSafeInteger(v)&&v>=0&&v<=max;
function valid(p){return !!p&&p.version===1&&['salvage','expeditions','serial'].every(k=>validInt(p[k],LIMIT))&&['armor','capacitor'].every(k=>validInt(p[k],LEVEL))&&(p.active===null||(validInt(p.active,LIMIT)&&p.active>0&&p.active===p.serial));}
function create(storage){
let memory=fresh(),persistent=false,warning='';
try{if(!storage)throw Error('unavailable');const raw=storage.getItem(KEY);if(raw!==null){const p=JSON.parse(raw);if(!valid(p))throw Error('invalid profile');memory={...p};}persistent=true;}catch{warning='Local save unavailable or invalid · session only';}
function read(){if(!persistent)return {...memory};const raw=storage.getItem(KEY),p=raw===null?fresh():JSON.parse(raw);if(!valid(p))throw Error('invalid profile');return {...p};}
function change(fn){try{const p=read(),result=fn(p);if(!result.ok)return result;if(!valid(p))throw Error('invalid result');if(persistent)storage.setItem(KEY,JSON.stringify(p));memory={...p};return {...result,profile:{...p}};}catch{return {ok:false,reason:'Save unavailable · no transaction applied'};}}
function snapshot(){try{return read();}catch{return {...memory};}}
function cost(kind,p=snapshot()){if(kind!=='armor'&&kind!=='capacitor')return null;return p[kind]>=LEVEL?null:(kind==='armor'?5:4)+p[kind]*3;}
function buy(kind){return change(p=>{const price=cost(kind,p);if(price===null)return {ok:false,reason:'Upgrade unavailable'};if(p.salvage<price)return {ok:false,reason:'Not enough salvage'};p.salvage-=price;p[kind]++;return {ok:true};});}
function begin(){return change(p=>{if(p.serial>=LIMIT)return {ok:false,reason:'Expedition limit reached'};p.active=++p.serial;return {ok:true,id:p.active};});}
function finish(id,collected){if(!validInt(collected,3)||!validInt(id,LIMIT)||id===0)return {ok:false,reason:'Invalid reward'};return change(p=>{if(p.active!==id)return {ok:false,reason:'Expedition already settled or superseded'};if(p.expeditions>=LIMIT||p.salvage+3+collected>LIMIT)return {ok:false,reason:'Profile limit reached'};p.active=null;p.expeditions++;p.salvage+=3+collected;return {ok:true,reward:3+collected};});}
function reset(){try{const p=fresh();if(persistent)storage.setItem(KEY,JSON.stringify(p));memory=p;return {ok:true};}catch{return {ok:false,reason:'Reset unavailable'};}}
return Object.freeze({snapshot,cost,buy,begin,finish,reset,persistent,warning});
}
root.IronfallProgression=Object.freeze({create,KEY,valid});
})(typeof window==='object'?window:globalThis);
