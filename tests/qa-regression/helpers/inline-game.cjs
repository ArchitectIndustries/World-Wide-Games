'use strict';
// Loads a catalog page's real scripts against a small DOM double so input and
// state rules can be tested in plain Node. It makes no rendering claim.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'../../..');

function bootGame(id,probe,{width=960,height=540,storage={},globals={}}={}){
  const dir=path.join(root,'games',id),html=fs.readFileSync(path.join(dir,'index.html'),'utf8');
  const listeners=new Map(),frames=[],elements=new Map();
  let now=1000;
  const on=(store,name,fn)=>{if(!store.has(name))store.set(name,[]);store.get(name).push(fn)};
  const noop=()=>{};
  const context2d=()=>new Proxy({},{get:(o,k)=>k in o?o[k]:k==='measureText'?()=>({width:10}):()=>({addColorStop:noop}),set:(o,k,v)=>{o[k]=v;return true}});
  const gl=()=>new Proxy({},{get:(o,k)=>k in o?o[k]:typeof k==='string'&&/^[A-Z_0-9]+$/.test(k)?1:()=>1});
  function element(tag='div'){
    const own=new Map(),classes=new Set();
    const e={tagName:tag.toUpperCase(),style:{setProperty:noop},dataset:{},children:[],own,options:Array.from({length:12},()=>({})),hidden:false,disabled:false,textContent:'',innerHTML:'',value:'',
      width:960,height:540,clientWidth:960,clientHeight:540,
      classList:{add:(...c)=>c.forEach(x=>classes.add(x)),remove:(...c)=>c.forEach(x=>classes.delete(x)),contains:c=>classes.has(c),toggle(c,f){const v=f===undefined?!classes.has(c):!!f;v?classes.add(c):classes.delete(c);return v}},
      getContext:kind=>kind==='2d'?context2d():gl(),getBoundingClientRect:()=>({left:0,top:0,right:width,bottom:height,width,height}),
      addEventListener:(n,f)=>on(own,n,f),removeEventListener:noop,setAttribute:noop,removeAttribute:noop,getAttribute:()=>null,
      querySelector:()=>element(),querySelectorAll:()=>[],closest:()=>null,contains:()=>false,append:noop,appendChild:noop,replaceChildren:noop,
      focus:noop,blur:noop,click:noop,setPointerCapture:noop,releasePointerCapture:noop,getClientRects:()=>[1]};
    return e;
  }
  const byKey=k=>{if(!elements.has(k))elements.set(k,element());return elements.get(k)};
  const document={body:element('body'),head:element('head'),documentElement:element('html'),activeElement:null,hidden:false,visibilityState:'visible',
    getElementById:i=>byKey('#'+i),querySelector:byKey,querySelectorAll:()=>[],createElement:element,createDocumentFragment:element,
    addEventListener:(n,f)=>on(listeners,n,f),removeEventListener:noop};
  const saved=new Map(Object.entries(storage)),localStorage={getItem:k=>saved.has(k)?saved.get(k):null,setItem:(k,v)=>saved.set(k,String(v)),removeItem:k=>saved.delete(k)};
  const window={document,localStorage,navigator:{getGamepads:()=>[]},performance:{now:()=>now},location:{search:'',origin:'http://test',href:'http://test/',reload:noop},
    innerWidth:width,innerHeight:height,devicePixelRatio:1,console,URLSearchParams,
    addEventListener:(n,f)=>on(listeners,n,f),removeEventListener:noop,postMessage:noop,matchMedia:()=>({matches:false,addEventListener:noop}),
    requestAnimationFrame:f=>frames.push(f),cancelAnimationFrame:noop,setTimeout:()=>1,clearTimeout:noop,setInterval:()=>1,clearInterval:noop,getComputedStyle:()=>({})};
  window.window=window.self=window.globalThis=window;window.parent={postMessage:noop};Object.assign(window,globals);
  const bodyTag=/<body([^>]*)>/.exec(html);for(const [,k,v] of bodyTag?bodyTag[1].matchAll(/data-([\w-]+)="([^"]*)"/g):[])document.body.dataset[k.replace(/-(\w)/g,(_,c)=>c.toUpperCase())]=v;
  const sandbox=vm.createContext(window);
  const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)];
  scripts.forEach((m,i)=>{
    const src=/src=["']([^"'?]+)/.exec(m[1]);
    let code=src?fs.readFileSync(path.join(dir,src[1]),'utf8'):m[2];
    if(i===scripts.length-1){
      const hook='\n;globalThis.__probe=()=>('+probe+');\n',end=code.lastIndexOf('})();');
      // Keep the probe inside the page's closure when the page has one.
      code=end>=0&&/^\s*(?:'use strict';\s*)?(?:\(\(\)=>|\(function\s*\w*\(\))\s*\{/.test(code)?code.slice(0,end)+hook+code.slice(end):code+hook;
    }
    vm.runInContext(code,sandbox,{filename:id+'#'+i});
  });
  const emit=(name,event={})=>{const e={type:name,repeat:false,target:document.body,preventDefault(){this.defaultPrevented=true},stopPropagation:noop,...event};for(const f of listeners.get(name)||[])f(e);return e};
  return {
    down:(code,repeat=false)=>emit('keydown',{code,key:code,repeat}),up:code=>emit('keyup',{code,key:code}),blur:()=>emit('blur'),
    step(ms=16){now+=ms;for(const f of frames.splice(0))f(now)},
    // Copied out of the sandbox realm so strict equality compares plain values.
    read:()=>{const v=window.__probe();return v===undefined?v:JSON.parse(JSON.stringify(v))},emit,elements
  };
}
module.exports={bootGame};
