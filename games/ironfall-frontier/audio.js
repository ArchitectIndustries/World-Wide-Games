/* Original synthesized Ironfall event cues. No sampled assets or external services. */
(function(root){
'use strict';
const patterns=Object.freeze({
pulse:[[196,.11,.12,'triangle',0],[392,.16,.065,'sine',.025]],
guard:[[83,.10,.13,'triangle',0],[115,.14,.075,'triangle',.05]],
hit:[[110,.11,.11,'triangle',0]],
warning:[[150,.17,.12,'triangle',0],[210,.15,.075,'triangle',.18]],
exposed:[[440,.13,.09,'sine',0],[660,.18,.07,'triangle',.10]],
damage:[[74,.19,.12,'triangle',0]],
step:[[92,.07,.035,'triangle',0]],
gate:[[87,.28,.10,'triangle',0],[131,.22,.07,'sine',.16]],
salvage:[[523,.10,.075,'sine',0],[784,.18,.055,'sine',.09]],
success:[[262,.20,.07,'sine',0],[392,.22,.07,'sine',.13],[523,.29,.08,'triangle',.26]]
});
const KEY='theplayingclub.ironfall.audioMuted',MAX=16;
const limit=(v,a,b)=>Math.max(a,Math.min(b,v));
function create({makeContext,storage}={}){
let ctx=null,muted=false,loudness=1,unavailable=false,disposed=false;const voices=new Set();
// This game's own Sound button wins; until it is used, follow the site's settings.
try{const site=JSON.parse(storage?.getItem('wwg:prefs')||'{}')||{},own=storage?.getItem(KEY);muted=own==null?site.muted===true:own==='1';if(Number.isFinite(site.volume))loudness=limit(site.volume,0,1)/.7;}catch{}
function stop(){for(const v of voices){try{v.osc.stop();}catch{}try{v.osc.disconnect();v.gain.disconnect();v.pan?.disconnect();}catch{}}voices.clear();}
function unlock(){if(muted||unavailable||disposed)return false;try{if(!ctx){ctx=makeContext?makeContext():new(root.AudioContext||root.webkitAudioContext)();}if(ctx.state==='suspended')ctx.resume().catch(()=>{});return true;}catch{unavailable=true;return false;}}
function setMuted(next){muted=!!next;try{storage?.setItem(KEY,muted?'1':'0');}catch{}if(muted)stop();return muted;}
function cue(name,source=null,listener=null){
if(muted||!loudness||disposed||!ctx||ctx.state!=='running'||!patterns[name])return 0;
let pan=0,attenuation=1;
if(source&&listener&&[source.x,source.z,listener.x,listener.z,listener.yaw].every(Number.isFinite)){
const x=source.x-listener.x,z=source.z-listener.z,dist=Math.hypot(x,z);
if(dist>18)return 0;pan=limit((x*Math.cos(listener.yaw)-z*Math.sin(listener.yaw))/Math.max(2,dist),-1,1);attenuation=1/(1+dist*.16);
}
let count=0;
for(const [freq,duration,level,wave,delay] of patterns[name]){
if(voices.size>=MAX)break;let osc,gain,panner;
try{const start=ctx.currentTime+delay;osc=ctx.createOscillator();gain=ctx.createGain();osc.type=wave;osc.frequency.setValueAtTime(freq,start);gain.gain.setValueAtTime(.0001,start);gain.gain.exponentialRampToValueAtTime(Math.max(.0002,level*attenuation*loudness),start+.008);gain.gain.exponentialRampToValueAtTime(.0001,start+duration);osc.connect(gain);
if(typeof ctx.createStereoPanner==='function'){panner=ctx.createStereoPanner();panner.pan.setValueAtTime(pan,start);gain.connect(panner);panner.connect(ctx.destination);}else gain.connect(ctx.destination);
const voice={osc,gain,pan:panner};voices.add(voice);osc.onended=()=>{voices.delete(voice);try{osc.disconnect();gain.disconnect();panner?.disconnect();}catch{}};osc.start(start);osc.stop(start+duration+.015);count++;
}catch{try{osc?.disconnect();gain?.disconnect();panner?.disconnect();}catch{}for(const v of voices)if(v.osc===osc)voices.delete(v);}}
return count;}
function dispose(){if(disposed)return;disposed=true;stop();try{ctx?.close()?.catch(()=>{});}catch{}}
return Object.freeze({unlock,cue,stop,dispose,setMuted,get muted(){return muted},get unavailable(){return unavailable},get active(){return voices.size},get ready(){return !muted&&ctx?.state==='running'}});
}
root.IronfallAudio=Object.freeze({create,MAX,KEY});
})(typeof window==='object'?window:globalThis);
