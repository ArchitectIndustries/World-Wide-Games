'use strict';
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.Kestrel=factory();})(typeof globalThis==='object'?globalThis:this,()=>{
const W=760,H=440,X=155,R=13,STEP=1/120;
function rng(s){s.seed=(Math.imul(s.seed,1664525)+1013904223)>>>0;return s.seed/4294967296;}
function newGate(s,x){const opening=Math.max(126,186-s.score*2);const prev=s.gates.at(-1)?.center??H/2;const center=Math.max(opening/2+32,Math.min(H-opening/2-32,prev+(rng(s)-.5)*124));return{x,center,opening,passed:false};}
function start(seed=12){const s={seed:seed>>>0,y:H/2,vy:0,score:0,elapsed:0,mode:'ready',gates:[]};for(let i=0;i<4;i++)s.gates.push(newGate(s,532+i*246));return s}
function lift(s){if(s.mode==='ready')s.mode='playing';if(s.mode==='playing')s.vy=-255;}
function tick(s){if(s.mode!=='playing')return;s.elapsed+=STEP;s.vy=Math.min(370,s.vy+690*STEP);s.y+=s.vy*STEP;const speed=Math.min(245,146+s.score*2.7);for(const g of s.gates)g.x-=speed*STEP;
// Collision uses the same visible gate width, gap and player radius.
if(s.y-R<=12||s.y+R>=H-12||s.gates.some(g=>g.x<X+R&&g.x+54>X-R&&(s.y-R<g.center-g.opening/2||s.y+R>g.center+g.opening/2))){s.mode='over';return;}
for(const g of s.gates)if(!g.passed&&g.x+54<X-R){g.passed=true;s.score++}
while(s.gates[0]?.x+54<0)s.gates.shift();
while(s.gates.at(-1).x<W+480){const last=s.gates.at(-1);s.gates.push(newGate(s,last.x+246));}
}
return{W,H,X,R,STEP,start,lift,tick};
});
