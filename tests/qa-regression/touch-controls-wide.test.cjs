'use strict';
// Touch controls must follow the input device, not only the window width:
// landscape phones and tablets are wider than the old phone breakpoints.
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const games={'atlas-below':'touch','deepwater-signal':'touch','kiteglass-drift':'touch','neon-stack':'mobile','rift-relay':'touch','tetherline-salvage':'touch','twinforge-expedition':'touch','vector-shatter':'touch','windward-cargo':'touch','parallax-accord':'touch'};
const screens={'landscape phone':[844,390],'large landscape phone':[932,430],'portrait tablet':[820,1180],'landscape tablet':[1180,820]};
function matches(query,{w,h,coarse}){
  return query.split(',').some(part=>part.split(/\band\b/).every(t=>{
    t=t.trim().replace(/^\(|\)$/g,'');const m=/^(min|max)-(width|height):\s*(\d+)px$/.exec(t);
    if(m){const v=m[2]==='width'?w:h;return m[1]==='min'?v>=+m[3]:v<=+m[3]}
    if(t==='pointer:coarse')return coarse;if(t==='pointer:fine')return !coarse;
    if(t==='orientation:landscape')return w>h;if(t==='orientation:portrait')return h>=w;
    return false;
  }));
}
function display(id,cls,device){
  const html=fs.readFileSync(path.join(__dirname,'../../games',id,'index.html'),'utf8');
  const css=[...html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map(m=>m[1]).join('\n').replace(/\/\*[\s\S]*?\*\//g,'');
  let value='block';
  const apply=block=>{for(const r of block.matchAll(/([^{}]+)\{([^{}]*)\}/g))if(r[1].split(',').some(s=>s.trim()==='.'+cls)){const d=/(?:^|;)\s*display:\s*([\w-]+)/.exec(r[2]);if(d)value=d[1]}};
  for(let i=0;i<css.length;){
    const at=css.indexOf('@media',i);if(at<0){apply(css.slice(i));break}
    apply(css.slice(i,at));const open=css.indexOf('{',at);let depth=1,j=open+1;while(depth)depth+=css[j]==='{'?1:css[j]==='}'?-1:0,j++;
    if(matches(css.slice(at+6,open).trim(),device))apply(css.slice(open+1,j-1));i=j;
  }
  return value;
}
for(const [id,cls] of Object.entries(games)){
  for(const [name,[w,h]] of Object.entries(screens))test(`${id}: ${name} shows touch controls`,()=>assert.notEqual(display(id,cls,{w,h,coarse:true}),'none'));
  test(`${id}: a desktop with a mouse keeps them hidden`,()=>assert.equal(display(id,cls,{w:1280,h:800,coarse:false}),'none'));
}
