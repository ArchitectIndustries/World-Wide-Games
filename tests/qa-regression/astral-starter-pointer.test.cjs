'use strict';
// Deterministic controller/DOM harness, not a real browser playthrough.
const {test}=require('node:test');
const {readFileSync}=require('node:fs');
const path=require('node:path');
const html=readFileSync(path.join(__dirname,'../../games/astral-menagerie/index.html'),'utf8');
function setup(html){
 const source=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/gi)].at(-1)[1];
 const nodes=new Map(),events=new Map(),saved=new Map();let focus=null;
 function node(k){if(!nodes.has(k)){const classes=new Set();nodes.set(k,{dataset:{},textContent:'',innerHTML:'',hidden:false,inert:false,style:{},classList:{add(c){classes.add(c)},remove(c){classes.delete(c)},contains(c){return classes.has(c)}},getContext(){return null},focus(){focus=k},setPointerCapture(){}})}return nodes.get(k)}
 const starters=[0,1,2].map(i=>Object.assign(node('starter'+i),{dataset:{s:String(i)}}));
 const touch=Object.assign(node('right'),{dataset:{a:'right'}});
 const doc={querySelector:node,getElementById:node,querySelectorAll(s){return s==='[data-s]'?starters:s==='[data-a]'?[touch]:[]},hidden:false,addEventListener(n,f){events.set('document:'+n,f)}};
 const input={is(e,a){return ({ArrowRight:'right',Space:'primary'})[e.code]===a}};
 const math=Object.create(Math);math.random=()=>.99;
 const run=new Function('document','performance','localStorage','location','parent','requestAnimationFrame','addEventListener','WWGInput','Math',source+"\nreturn {get:()=>({x:state.x,party:state.party.length,open:isOverlayOpen(),hp:battle?.wild?.hp,keys:{...keys}}),step:()=>update(.04),battle:()=>startBattle('wild')};");
 const a=run(doc,{now:()=>50},{getItem:k=>saved.get(k)||null,setItem:(k,v)=>saved.set(k,v)},{reload(){}},{postMessage(){}},()=>{},(n,f)=>events.set(n,f),input,math);
 return {a,node,doc,events,starters,touch,saved,focus:()=>focus,key:(code,repeat=false)=>events.get('keydown')({code,repeat,preventDefault(){}})};
}
function cases(){
 const equal=(a,b)=>{if(a!==b)throw Error(`expected ${b}, got ${a}`)};
 const ok=(v)=>{if(!v)throw Error('assertion failed')};
 const pointer={pointerId:1,preventDefault(){}};
 return [
 ['mandatory starter cannot be dismissed by Continue or Escape',h=>{const x=setup(h);x.node('#next').onclick();equal(x.a.get().open,true);x.key('Escape');equal(x.a.get().open,true);equal(x.node('#next').hidden,true);x.starters[1].onclick();equal(x.a.get().party,1);equal(x.a.get().open,false);ok(x.saved.size>0);}],
 ['starterless movement is blocked even if overlay is unexpectedly removed',h=>{const x=setup(h);x.node('#ov').classList.remove('show');const p=x.a.get().x;x.key('ArrowRight');x.a.step();equal(x.a.get().x,p)}],
 ['touch cancellation and lost capture stop movement',h=>{const x=setup(h);x.starters[0].onclick();for(const event of ['onpointercancel','onlostpointercapture','onpointerleave','onpointerup']){x.touch.onpointerdown(pointer);const p=x.a.get().x;x.a.step();ok(x.a.get().x>p);x.touch[event]?.(pointer);const q=x.a.get().x;x.a.step();equal(x.a.get().x,q)}}],
 ['held keyboard repeat after blur does not restart movement',h=>{const x=setup(h);x.starters[0].onclick();x.key('ArrowRight');x.a.step();x.events.get('blur')();const p=x.a.get().x;x.key('ArrowRight',true);x.a.step();equal(x.a.get().x,p);x.key('ArrowRight');x.a.step();ok(x.a.get().x>p)}],
 ['modal blocks background panel actions and restores canvas focus',h=>{const x=setup(h);x.node('#guideBtn').onclick();equal(x.a.get().open,true);ok(x.node('#choices').innerHTML.includes('data-s'));x.starters[0].onclick();x.a.battle();x.node('#guideBtn').onclick();equal(x.node('.panel').inert,true);const hp=x.a.get().hp;x.node('#skillBtn').onclick();equal(x.a.get().hp,hp);x.node('#next').onclick();equal(x.node('.panel').inert,false);equal(x.focus(),'c');x.key('Space');ok(x.a.get().hp<hp)}],
 ['combat key repeat does not consume extra turns',h=>{const x=setup(h);x.starters[0].onclick();x.a.battle();const hp=x.a.get().hp;x.key('Space',true);equal(x.a.get().hp,hp);x.key('Space');ok(x.a.get().hp<hp)}]
 ];
}
for(const [name,run] of cases())test(name,()=>run(html));
