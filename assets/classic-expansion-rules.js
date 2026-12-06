'use strict';
window.TPC_NUMBER_RULES=(function puzzleRules(){
 const shuffled=(a,r)=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
 const peers=Array.from({length:81},(_,i)=>Array.from({length:81},(_,j)=>j).filter(j=>i!==j&&(Math.floor(i/9)===Math.floor(j/9)||i%9===j%9||Math.floor(i/27)===Math.floor(j/27)&&Math.floor(i%9/3)===Math.floor(j%9/3))));
 function options(b,i){const seen=new Set(peers[i].map(j=>b[j]));return [1,2,3,4,5,6,7,8,9].filter(n=>!seen.has(n));}
 function count(b,limit=2){b=b.slice();if(b.some((n,i)=>n&&peers[i].some(j=>b[j]===n)))return 0;let found=0;function solve(){if(found>=limit)return;let best=-1,candidates=null;for(let i=0;i<81;i++)if(!b[i]){const c=options(b,i);if(!c.length)return;if(!candidates||c.length<candidates.length){best=i;candidates=c;if(c.length===1)break;}}if(best===-1){found++;return;}for(const n of candidates){b[best]=n;solve();b[best]=0;if(found>=limit)break;}}solve();return found;}
 function make(level=0,rng=Math.random){level=Math.max(0,Math.min(2,level|0));const seq=[0,1,2],order=()=>shuffled(seq,rng).flatMap(g=>shuffled(seq,rng).map(x=>g*3+x)),rows=order(),cols=order(),digits=shuffled([1,2,3,4,5,6,7,8,9],rng),answer=rows.flatMap(y=>cols.map(x=>digits[(y*3+Math.floor(y/3)+x)%9]));const given=answer.slice();let left=81;for(const i of shuffled(Array.from({length:81},(_,i)=>i),rng)){if(left<=[39,34,30][level])break;const old=given[i];given[i]=0;if(count(given)!==1)given[i]=old;else left--;}return {level,given,answer,board:given.slice(),notes:Array(81).fill(0),history:[],hints:0,over:false};}
 function conflicts(s,i){return !!s.board[i]&&peers[i].some(j=>s.board[j]===s.board[i]);}
 function done(s){return s.board.every((v,i)=>v===s.answer[i]);}
 function save(s){s.history.push({board:s.board.slice(),notes:s.notes.slice()});if(s.history.length>150)s.history.shift();}
 function entry(s,i,n,note=false){if(s.over||!Number.isInteger(i)||i<0||i>=81||s.given[i]||!Number.isInteger(n)||n<0||n>9)return false;if(note&&s.board[i])return false;if(note&&n===0)return false;if(!note&&s.board[i]===n&&!s.notes[i])return false;save(s);if(note)s.notes[i]^=1<<n;else{s.board[i]=n;s.notes[i]=0;if(n)for(const j of peers[i])s.notes[j]&=~(1<<n);}s.over=done(s);return true;}
 function undo(s){if(s.over||!s.history.length)return false;Object.assign(s,s.history.pop());return true;}
 function hint(s,i){if(s.over||s.hints>=3||!Number.isInteger(i)||i<0||i>=81||s.given[i]||s.board[i]===s.answer[i])return false;if(!entry(s,i,s.answer[i]))return false;s.hints++;return true;}
 function score(s){return s.over?Math.max(1,1000+s.level*500-s.hints*150):0;}
 return {make,count,options,conflicts,done,entry,undo,hint,score};
})();
window.TPC_CROSSING_RULES=(function crossingRules(){
 const W=9,H=9,mod=(x,n)=>((x%n)+n)%n;
 function make(stage=1,score=0,lives=3){const lanes=[
 {y:1,river:true,dir:1,pattern:[1,1,0,0,1,1,1,0,0],period:5},
 {y:2,river:true,dir:-1,pattern:[0,1,1,1,0,0,1,1,0],period:6},
 {y:3,river:true,dir:1,pattern:[1,1,0,1,1,0,0,1,1],period:7},
 {y:5,river:false,dir:-1,pattern:[1,0,0,0,1,0,0,0,0],period:5},
 {y:6,river:false,dir:1,pattern:[0,0,1,1,0,0,0,1,0],period:6},
 {y:7,river:false,dir:-1,pattern:[0,1,0,0,0,1,0,0,0],period:7}
 ].map(l=>({...l,phase:(stage-1)*(l.y%3+1),period:Math.max(3,l.period-stage+1)}));
 return {x:4,y:8,stage,score,lives,lanes,tick:0,furthest:8,shield:0,over:'',reason:''};}
 const occupied=(l,x)=>!!l.pattern[mod(x-l.phase,W)];
 function hurt(s,reason){if(s.over)return;s.lives--;s.reason=reason;if(!s.lives){s.over='lost';return;}s.x=4;s.y=8;s.shield=5;s.furthest=8;}
 function check(s){if(s.over)return false;const l=s.lanes.find(l=>l.y===s.y);if(l&&((l.river&&!occupied(l,s.x))||(!l.river&&occupied(l,s.x)))){hurt(s,l.river?'Missed the ferry':'Traffic collision');return false;}return true;}
 function move(s,dx,dy){if(s.over||!Number.isInteger(dx)||!Number.isInteger(dy)||Math.abs(dx)+Math.abs(dy)!==1)return false;const x=s.x+dx,y=s.y+dy;if(x<0||x>=W||y<0||y>=H)return false;s.x=x;s.y=y;s.reason='';if(!check(s))return true;if(y<s.furthest){s.furthest=y;s.score+=25;}if(y===0){s.score+=300+s.stage*100;s.over=s.stage===3?'won':'next';}return true;}
 function tick(s){if(s.over)return;s.tick++;if(s.shield)s.shield--;for(const l of s.lanes){if(s.tick%l.period!==0)continue;const aboard=l.river&&l.y===s.y&&occupied(l,s.x);l.phase=mod(l.phase+l.dir,W);if(aboard){s.x+=l.dir;if(s.x<0||s.x>=W){hurt(s,'Ferry drifted beyond the crossing');return;}}}check(s);}
 return {make,occupied,move,tick,W,H};
})();
