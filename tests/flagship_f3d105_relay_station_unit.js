'use strict';
const assert=require('node:assert/strict');
const R=require('../games/aegis-verge/relay-stabilization');
let n=0;function check(test){assert(test);n++;}
const qs=[[[-22,-13],[20,-8],[0,17]],[[18,-18],[-20,-2],[12,17]],[[-20,17],[18,15],[0,-17]]];
for(const relays of qs)for(let relay=0;relay<=3;relay++)for(let i=0;i<3;i++)for(const low of [false,true])for(const calm of [false,true]){
 const q=relays[i],p=R.stationGeometry(q,i,relay,'#67e8f9',low,calm),ring=p.filter(x=>x.y===.075);
 check(p.length>0);check(p.every(x=>[x.x,x.y,x.z,x.sx,x.sy,x.sz,x.yaw,x.em].every(Number.isFinite)&&Math.min(x.sx,x.sy,x.sz)>0));
 check(ring.length===(i<=relay?(low||calm?12:24):0));
 check(ring.every(x=>Math.abs(Math.hypot(x.x-q[0],x.z-q[1])-R.RADIUS)<1e-9));
 check(ring.every(x=>x.color===(i<relay?'#34d399':'#67e8f9')));
 check(JSON.stringify(p)===JSON.stringify(R.stationGeometry(q,i,relay,'#67e8f9',low,calm)));
 let fac=0,flat=0;check(R.renderStation({faceted(){fac++},cubeBatch(p){flat+=p.length}},q,i,relay,'#67e8f9',low,calm)===p.length);check(fac+flat===p.length);
 let fallback=0;R.renderStation({cubeBatch(p){fallback+=p.length}},q,i,relay,'#67e8f9',low,calm);check(fallback===p.length);
}
check(R.stationGeometry(null,0,0,'#fff').length===0);
console.log(JSON.stringify({passed:n,total:n}));
