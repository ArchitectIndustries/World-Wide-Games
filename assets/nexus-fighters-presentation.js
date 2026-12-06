'use strict';
window.TPC_NEXUS_PRESENTATION=(function presentation(){
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),ease=t=>{t=clamp(t,0,1);return t*t*(3-2*t);},freq=n=>440*Math.pow(2,(n-69)/12);
 // Eight original loop scores, with stage-specific rhythm, harmony and register.
 const tracks=[
 {name:'Aurora Current',bpm:118,root:45,scale:[0,3,5,7,10],bass:[0,0,2,0,3,3,1,2],lead:[0,2,4,2,1,3,4,2],wave:'triangle',beat:[0,4,8,12]},
 {name:'Ember Transmission',bpm:132,root:43,scale:[0,2,3,7,8,10],bass:[0,0,4,0,1,1,5,4],lead:[3,1,4,0,5,2,4,1],wave:'sawtooth',beat:[0,3,8,11]},
 {name:'Orbital Drift',bpm:100,root:48,scale:[0,2,5,7,9],bass:[0,0,3,3,1,1,4,4],lead:[0,3,1,4,2,0,4,3],wave:'sine',beat:[0,8]},
 {name:'Verdant Pulse',bpm:112,root:46,scale:[0,2,3,5,7,9],bass:[0,2,0,4,3,1,4,2],lead:[2,4,5,3,0,3,4,1],wave:'triangle',beat:[0,6,8,14]},
 {name:'Obsidian Procession',bpm:90,root:41,scale:[0,1,3,5,7,8,10],bass:[0,0,3,0,4,4,1,0],lead:[0,1,4,5,2,6,4,1],wave:'triangle',beat:[0,8,12]},
 {name:'Glass Harbor',bpm:124,root:50,scale:[0,2,4,7,9],bass:[0,0,2,3,1,1,4,3],lead:[4,1,0,2,4,3,1,2],wave:'sine',beat:[0,4,8,14]},
 {name:'Iron Refrain',bpm:108,root:40,scale:[0,3,5,6,7,10],bass:[0,0,3,4,0,5,2,3],lead:[0,2,3,1,4,2,5,3],wave:'sawtooth',beat:[0,4,7,12]},
 {name:'Eclipse Ascendant',bpm:138,root:44,scale:[0,2,3,6,7,10],bass:[0,0,4,3,2,2,5,1],lead:[5,2,4,0,3,1,4,2],wave:'triangle',beat:[0,3,6,8,11,14]}
 ];
 const motifs=[[0,5,12],[0,7,14],[0,0,-5],[0,4,11],[0,-3,9],[0,7,12],[0,8,15],[0,-5,-12],[0,3,15],[0,1,13],[0,5,7],[0,6,12],[0,6,13],[0,-7,0],[0,9,16],[0,-2,5]];
 function notes(stage,step,intensity=0){const t=tracks[stage]||tracks[0],i=((step%64)+64)%64,k=i%16,bar=Math.floor(i/16),a=[],degree=t.bass[(Math.floor(i/4)+bar)%8],root=t.root+t.scale[degree%t.scale.length];if(k%2===0)a.push({midi:root-12,duration:.72,gain:.12,type:'triangle',offset:0});if(k%4===0||k%4===3&&intensity>.55){const n=t.root+24+t.scale[t.lead[(Math.floor(i/2)+bar)%8]%t.scale.length];a.push({midi:n,duration:.52,gain:.052,type:t.wave,offset:0});}if(k===0||k===8){for(const semitone of [0,7,12])a.push({midi:root+semitone,duration:2.8,gain:.026,type:'sine',offset:0});}if(t.beat.includes(k))a.push({midi:36,duration:.26,gain:.15,type:'sine',offset:0,kick:true});if(k%4===2)a.push({midi:91+(k%3),duration:.16,gain:.018,type:'triangle',offset:0});return {seconds:60/t.bpm/4,notes:a};}
 function cue(i,type){const base=58+i%8,seq=motifs[i%motifs.length];return seq.map((v,j)=>({midi:base+v,duration:.14+j*.025,offset:j*.055,gain:type==='super'?.12:.07,type:j===2?'triangle':'sine'}));}
 function camera(s,shot,enabled=true){
  if(!enabled||!shot||shot.ttl<=0)return {zoom:1,cx:480,cy:270,weight:0};
  const x=s.fighters.map(f=>f.x),left=Math.min(...x),right=Math.max(...x),width=right-left+210,age=shot.total-shot.ttl,fade=ease(Math.min(age/8,shot.ttl/12)),safe=Math.min(1.16,960/width),zoom=1+Math.max(0,safe-1)*fade;
  // Never crop either fighter or the full width of the active arena.
  const cx=clamp((left+right)/2,480/zoom,960-480/zoom);
  return {zoom,cx,cy:clamp(300-(Math.max(...s.fighters.map(f=>f.y||0))*.30),180,300),weight:fade};
 }
 function createAudio(ctx,volume=.7){
  if(!ctx||!ctx.createOscillator||!ctx.createGain)return null;
  const bus=ctx.createGain();bus.gain.value=clamp(volume,0,1)*.31;bus.connect(ctx.destination);
  let active=false,stage=-1,next=0,step=0;const voices=new Set(),MAX=48;
  function voice(spec,when,seconds=1){if(voices.size>=MAX)return false;const o=ctx.createOscillator(),v=ctx.createGain(),t=when+(spec.offset||0),end=t+Math.max(.035,spec.duration*seconds),hz=freq(spec.midi);o.type=spec.type;o.frequency.setValueAtTime(hz,t);if(spec.kick)o.frequency.exponentialRampToValueAtTime(Math.max(22,hz*.43),end);v.gain.setValueAtTime(.0001,t);v.gain.exponentialRampToValueAtTime(Math.max(.0002,spec.gain),t+.006);v.gain.exponentialRampToValueAtTime(.0001,end);o.connect(v);v.connect(bus);const node={o,v};voices.add(node);o.onended=()=>{voices.delete(node);try{o.disconnect();v.disconnect();}catch{}};o.start(t);o.stop(end+.006);return true;}
  function stop(){active=false;stage=-1;for(const node of voices){try{node.o.stop();node.o.disconnect();node.v.disconnect();}catch{}}voices.clear();}
  function update(which,intensity){if(ctx.state!=='running')return;if(!active||stage!==which){stop();active=true;stage=which;next=ctx.currentTime+.035;step=0;}if(next<ctx.currentTime-.10)next=ctx.currentTime+.035;
   let loops=0;while(next<ctx.currentTime+.12&&loops++<4){const beat=notes(which,step++,intensity);for(const n of beat.notes)voice(n,next,beat.seconds);next+=beat.seconds;}}
  function event(index,type){if(ctx.state!=='running')return;for(const n of cue(index,type))voice(n,ctx.currentTime+.014,1);}
  return {update,stop,event,activeVoices:()=>voices.size};
 }
 return {tracks,notes,cue,camera,createAudio};
})();
