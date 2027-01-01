'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'../..'),games=require('./restart-focus-games.json');
const source=fs.readFileSync(path.join(root,'assets/wwg-pointer-focus.js'),'utf8');
function boot(){
  const handlers={},document={activeElement:null};
  vm.runInNewContext(source,{document,addEventListener:(n,f)=>{(handlers[n]??=[]).push(f)}});
  const button=id=>{const b={id,blurred:0,closest:()=>b,blur(){b.blurred++;document.activeElement=null}};return b};
  return {document,button,fire:(n,target)=>handlers[n].forEach(f=>f({target}))};
}
const press=(a,b)=>{a.fire('pointerdown',b);a.document.activeElement=b;a.fire('click',b)};
test('a pointer press on a run control hands the keyboard back',()=>{for(const id of ['restart','resetBtn','diveRestart','pauseShift','retry']){const a=boot(),b=a.button(id);press(a,b);assert.equal(b.blurred,1,id)}});
test('keyboard activation keeps focus on the control',()=>{const a=boot(),b=a.button('restart');a.document.activeElement=b;a.fire('keydown',b);a.fire('click',b);assert.equal(b.blurred,0)});
test('focus moved by the game is left alone',()=>{const a=boot(),b=a.button('restart'),next=a.button('next');a.fire('pointerdown',b);a.document.activeElement=next;a.fire('click',b);assert.equal(next.blurred,0);assert.equal(a.document.activeElement,next)});
test('choices and trades keep native focus',()=>{const a=boot(),b=a.button('buy');press(a,b);assert.equal(b.blurred,0)});
test('every affected game loads the helper',()=>{for(const id of Object.keys(games))assert.match(fs.readFileSync(path.join(root,'games',id,'index.html'),'utf8'),/src="\.\.\/\.\.\/assets\/wwg-pointer-focus\.js"/,id)});
