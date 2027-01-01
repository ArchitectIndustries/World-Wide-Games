'use strict';
// The flight world is 900 units tall but the view shows 540: the craft and the
// first cargo ring must both be visible when the flight starts.
const {test}=require('node:test'),assert=require('node:assert/strict');
const {bootGame}=require('./helpers/inline-game.cjs');
// Map a world point through whatever transforms draw() applies, and report the screen position of the ring and craft.
const probe=`(()=>{let m=[1,0,0],stack=[],seen=[];
 X.setTransform=(a,b,c,d,e,f)=>{m=[a,e,f]};X.save=()=>stack.push([...m]);X.restore=()=>{m=stack.pop()||m};
 X.translate=(x,y)=>{m[1]+=x*m[0];m[2]+=y*m[0];if(x===p.x&&y===p.y)seen.push(['craft',m[1],m[2]])};X.scale=s=>{m[0]*=s};X.rotate=()=>{};
 const pick=routes[delivery].pick;X.arc=(x,y)=>{if(x===pick[0]&&y===pick[1])seen.push(['ring',m[0]*x+m[1],m[0]*y+m[2]])};
 draw(0);return seen})()`;
for(const [name,width,height] of [['desktop 16:9',1280,720],['catalog frame',960,540],['landscape phone',844,390],['portrait phone',390,844]])
  test(`windward-cargo ${name}: craft and first cargo ring start on screen`,()=>{
    const seen=Object.fromEntries(bootGame('windward-cargo',probe,{width,height}).read().map(([k,x,y])=>[k,[x,y]]));
    for(const key of ['craft','ring']){const [x,y]=seen[key];assert.ok(x>=0&&x<=width&&y>=0&&y<=height,`${key} drawn at ${Math.round(x)},${Math.round(y)} outside ${width}x${height}`)}
  });
