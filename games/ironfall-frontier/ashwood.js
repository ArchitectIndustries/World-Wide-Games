/* Ashwood Basin — original authored world layout and reusable mesh assemblies.
   Collision proxies are deliberately separate from canopies and ground markings. */
(function(root){
'use strict';
const trees=[[-14,9,1.2],[-6,10,.9],[5,11,1.1],[14,7,1.3],[-5,5,1.2],[5,5,1.05],[-14,1,1.1],[14,0,1.2],[-5,-3,.95],[5,-3,1.25],[-15,-9,1.0],[14,-12,1.1],[-8,-12,1.2],[8,-13,.9],[-4,-15,1.0],[4,-15,1.3]];
const rocks=[[-12,5,1.6,2], [12,4,1.5,1.5],[-4,-7,2,1.7],[5,-11,1.8,1.6],[-14,-14,2,1.8]];
const ruins=[[-12,-7,2.4,1.4],[12,-5,2.2,1.4],[-4,-12,1.8,2.2]];
const walls=[...trees.map(([x,z,r])=>[x,z,r*.75,r*.75]),...rocks,...ruins];
const relays=[[-10,-4],[10,-8]],scrap=[[-9,3],[9,7]],enemies=[[-11,-1],[10,-5],[0,-7]],station={x:0,z:-12},cache={x:0,z:3},exit=[0,14];
const bark=[.28,.24,.17],moss=[.25,.36,.21],leaf=[.20,.34,.22],leaf2=[.31,.45,.28],stone=[.35,.39,.33],metal=[.28,.37,.36],amber=[.88,.62,.27],signal=[.26,.91,.75];
function drawWorld(draw){for(let z=-14;z<=14;z+=2){draw('box',0,.023,z,2.4,.024,1.65,[.35,.32,.23]);if(z%4===0)for(const sign of [-1,1])draw('box',sign*1.35,.03,z,.24,.025,.58,[.46,.43,.29]);}
for(let x=-14;x<=14;x+=2){draw('box',x,.019,-2,.95,.018,.66,[.21,.38,.36]);draw('box',x,.024,-2.5,1.5,.023,.12,[.33,.42,.37]);}
for(const [x,z,r] of trees){const v=3.3+r*1.2,angle=(x*z%11)*.17;draw('cylinder',x,v*.46,z,r*.65,v*.92,r*.65,bark,angle);draw('armor',x,.19,z,r*1.5,.36,r*1.4,moss,angle);for(let i=0;i<3;i++){const a=angle+i*2.094;draw('armor',x+Math.sin(a)*r*.62,v*.72+i*.34,z+Math.cos(a)*r*.62,r*2.5,2.15,r*2.3,i%2?leaf2:leaf,a);}draw('armor',x,v+.62,z,r*2.1,2.15,r*1.9,leaf2,angle);}
for(const [x,z,w,d] of rocks){draw('armor',x,.65,z,w,1.30,d,stone,.4,.12);draw('armor',x-.15,.97,z+.12,w*.86,.54,d*.88,moss,.6,-.12);}
for(const [x,z,w,d] of ruins){draw('box',x,.76,z,w,1.52,d,metal);draw('box',x,1.57,z,w+.16,.18,d+.18,[.47,.44,.32]);draw('box',x,1.17,z+d*.51,w*.72,.36,.05,[.12,.23,.22]);draw('box',x,1.20,z+d*.54,.32,.16,.06,amber,0,0,.45);draw('armor',x+.22,1.83,z,w*.75,.44,d*.78,moss);}
for(const [x,z] of relays){draw('cylinder',x,.045,z,2.3,.08,2.3,[.26,.31,.26]);for(const side of [-1,1])draw('box',x+side*.94,.46,z,.16,.84,.16,metal);}
for(const x of [-1.25,1.25]){draw('cylinder',x,1.3,station.z,.18,2.6,.18,metal);draw('armor',x,2.61,station.z,.46,.38,.46,amber,0,0,.55);}
draw('box',0,2.77,station.z,2.7,.24,.26,metal);
draw('box',0,.06,station.z,2.4,.12,1.8,[.33,.35,.25]);
// Low, nonblocking ground detail clusters away from objective pads.
for(let i=0;i<36;i++){const x=((i*19)%31)-15,z=((i*11+4)%31)-15;if(Math.abs(x)<2||[...relays,[cache.x,cache.z],[station.x,station.z],exit].some(p=>Math.hypot(x-p[0],z-p[1])<2))continue;draw('armor',x,.09,z,.46,.17,.38,i%3===0?leaf2:moss,i*.9);}
}
function drawCache(draw,claimed,accord){const c=claimed?[.22,.34,.29]:accord==='restore'?signal:accord==='dismantle'?amber:[.58,.65,.45];draw('box',cache.x,.24,cache.z,.82,.48,.62,metal);draw('armor',cache.x,.52,cache.z,.91,.18,.7,c,0,claimed?.45:0,claimed?0:.6);draw('box',cache.x,.25,cache.z+.32,.35,.1,.045,c,0,0,.4);}
root.IronfallAshwood=Object.freeze({walls,relays,scrap,enemies,station,cache,exit,drawWorld,drawCache});
})(typeof window==='object'?window:globalThis);
