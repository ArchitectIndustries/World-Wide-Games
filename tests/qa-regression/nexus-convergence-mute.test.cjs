'use strict';
// Convergence opened from the roster page played sound with the site's Mute on.
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const js=fs.readFileSync(path.join(__dirname,'../../assets/nexus-convergence/arena.js'),'utf8');
function start(saved,search=''){
  const block=/\(function followSiteSound\(\) \{[\s\S]*?\n\}\)\(\);/.exec(js);assert.ok(block,'arena reads the site sound settings');
  const button={textContent:'Sound on',setAttribute(k,v){this[k]=v}};
  const box={localStorage:{getItem:k=>k==='wwg:prefs'?saved:null},params:new URLSearchParams(search),$:()=>button,JSON};
  vm.runInNewContext('let muted=false;\n'+block[0]+'\nglobalThis.muted=muted;',box);
  return [box.muted,button.textContent];
}
test('Convergence follows the site Mute setting',()=>{
  for(const on of [null,'{}','broken','{"muted":false,"volume":0.7}'])assert.deepEqual(start(on),[false,'Sound on'],String(on));
  for(const off of ['{"muted":true}','{"volume":0}'])assert.deepEqual(start(off),[true,'Sound off'],off);
  assert.deepEqual(start(null,'?muted=1'),[true,'Sound off']);
});
