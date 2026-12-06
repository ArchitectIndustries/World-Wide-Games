'use strict';
window.TPC_NEXUS_MASTERY=(function mastery(){
 const caps=n=>Number.isSafeInteger(n)&&n>=0?Math.min(n,99999):0;
 function read(raw,ids){const p={fighters:{},challenges:{parry:0,throw:0,super:0,combo:0}};for(const id of ids){const a=raw?.fighters?.[id];p.fighters[id]={wins:caps(a?.wins),titles:caps(a?.titles)};}for(const k of Object.keys(p.challenges))p.challenges[k]=caps(raw?.challenges?.[k]);return p;}
 function recordRival(p,s,last){if(s.mode!=='solo'||!['match-over','complete'].includes(s.phase)||s.winner!==0||s.stage<=last||!p.fighters[s.p1])return last;const a=p.fighters[s.p1];a.wins=caps(a.wins+1);if(s.phase==='complete')a.titles=caps(a.titles+1);return s.stage;}
 function palette(p,id,k){const a=p.fighters[id];return k==='veteran'&&a?.wins>=3||k==='champion'&&a?.titles>=1?k:'default';}
 function recordEvents(p,s){if(s.mode!=='solo')return;for(const e of s.events){if(e.type==='parry'&&e.target===0)p.challenges.parry=caps(p.challenges.parry+1);if(e.fighter!==0||!['hit','counter','break','armor'].includes(e.type))continue;if(e.kind==='throw')p.challenges.throw=caps(p.challenges.throw+1);if(e.kind==='super')p.challenges.super=caps(p.challenges.super+1);if(e.combo>=3)p.challenges.combo=caps(p.challenges.combo+1);}}
 function route(ids,kind,roster){if(kind==='accord')return ids.slice().sort((a,b)=>(roster.find(f=>f.id===a)?.faction==='Crown'?1:0)-(roster.find(f=>f.id===b)?.faction==='Crown'?1:0));if(kind==='challenge')return ids.slice().sort((a,b)=>(roster.find(f=>f.id===b)?.hp||0)-(roster.find(f=>f.id===a)?.hp||0));return ids.slice();}
 return {read,recordRival,palette,recordEvents,route};
})();
