'use strict';
// A playfield must use one scale for both axes at every window shape.
const {test}=require('node:test'),assert=require('node:assert/strict');
const {bootGame}=require('./helpers/inline-game.cjs');
const phone={width:390,height:844},desktop={width:1280,height:800},short={width:640,height:360};
const scales="(()=>{const all=[];X.setTransform=(...a)=>all.push(a);draw(0);return all.filter(a=>a[0]!==1||a[3]!==1).map(a=>[a[0],a[3]])})()";
for(const id of ['lantern-line','driftglass-links','spanwright','riftwake-regatta'])for(const size of [phone,desktop,short])
  test(`${id} ${size.width}x${size.height}: horizontal and vertical scale match`,()=>{
    const seen=bootGame(id,scales,size).read();assert.ok(seen.length);
    for(const [x,y] of seen)assert.ok(Math.abs(x-y)<1e-9,`stretched ${(y/x).toFixed(2)}x vertically`);
  });
for(const size of [phone,desktop,short])test(`vanta-frontline ${size.width}x${size.height}: raycast buffer matches the window shape`,()=>{
  const v=bootGame('vanta-frontline','({w:C.width,h:C.height,fov:FOV})',size).read(),stretch=(size.height/v.h)/(size.width/v.w);
  assert.ok(Math.abs(stretch-1)<.01,`stretched ${stretch.toFixed(2)}x vertically`);
  assert.ok(Math.abs(v.w/v.fov-960/(Math.PI/3))<1e-6,'angular scale changed');
});
test('spanwright: a tap just beside a small joint on a phone still selects it',()=>{
  const g=bootGame('spanwright','selected',phone),s=390/900,top=(844-540*s)/2,[x,y]=bootGame('spanwright','L().nodes[0]',phone).read();
  for(const f of g.elements.get('#c').own.get('pointerdown'))f({clientX:x*s,clientY:y*s+top+18,preventDefault(){}});
  assert.equal(g.read(),0);
});
