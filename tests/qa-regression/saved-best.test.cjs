'use strict';
// A damaged save was shown to the player as "[object Object]".
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'../..'),read=p=>fs.readFileSync(path.join(root,p),'utf8');
function store(raw){
  const data=new Map(raw===null?[]:[['k',raw]]),localStorage={getItem:k=>data.has(k)?data.get(k):null,setItem:(k,v)=>data.set(k,v)};
  const document={getElementById:()=>null,querySelector:()=>null,createElement:()=>({}),body:{append(){},prepend(){}},addEventListener(){}};
  const box={localStorage,document,location:{search:''},addEventListener(){}};box.window=box;box.parent=box;
  vm.runInNewContext(read('assets/arcade-commons.js'),box);return box.WWGArcade.store;
}
test('only a real score is read back as a best score',()=>{
  for(const raw of [null,'{"a":1}','[1,2]','"x"','null','-5','not json'])assert.equal(store(raw).high('k'),0,String(raw));
  assert.equal(store('120').high('k'),120);
  assert.equal(store('{"a":1}').best('k',30),30);
  assert.equal(store('120').best('k',30),120);
});
test('the games show best scores through the safe read',()=>{
  for(const id of ['orchard-slice','mosaic-memory']){const js=read(`games/${id}/game.js`);assert.match(js,/store\.high\(/);assert.doesNotMatch(js,/store\.read\([^)]*best/i)}
});
