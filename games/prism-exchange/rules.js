'use strict';
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.PrismExchange=factory();})(typeof globalThis==='object'?globalThis:this,()=>{
const N=8,C=6,TARGET=1200;
function rnd(s){s.seed=(Math.imul(s.seed,1664525)+1013904223)>>>0;return s.seed>>>8;}
function adjacent(a,b){return Number.isInteger(a)&&Number.isInteger(b)&&a>=0&&b>=0&&a<N*N&&b<N*N&&Math.abs(Math.floor(a/N)-Math.floor(b/N))+Math.abs(a%N-b%N)===1}
function matches(board){const found=new Set();for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x,v=board[i];if(v<0)continue;if(x+2<N&&board[i+1]===v&&board[i+2]===v){for(let j=i;j<y*N+N&&board[j]===v;j++)found.add(j)}if(y+2<N&&board[i+N]===v&&board[i+2*N]===v){for(let j=i;j<N*N&&board[j]===v;j+=N)found.add(j)}}return [...found].sort((a,b)=>a-b)}
function pair(board){for(let a=0;a<N*N;a++)for(const b of [a+1,a+N]){if(!adjacent(a,b))continue;const copy=board.slice();[copy[a],copy[b]]=[copy[b],copy[a]];if(matches(copy).length)return[a,b]}return null;}
// Hint uses only the visible board. Keep pair() as the fast dead-board check.
function bestHint(board){let best=null,most=0;for(let a=0;a<N*N;a++)for(const b of [a+1,a+N]){if(!adjacent(a,b)||board[a]===board[b])continue;const copy=board.slice();[copy[a],copy[b]]=[copy[b],copy[a]];const count=matches(copy).length;if(count>most){most=count;best=[a,b]}}return best;}
function fresh(s){for(let attempt=0;attempt<100;attempt++){const b=[];for(let i=0;i<N*N;i++){let options=Array.from({length:C},(_,j)=>j);if(i%N>=2&&b[i-1]===b[i-2])options=options.filter(v=>v!==b[i-1]);if(i>=2*N&&b[i-N]===b[i-2*N])options=options.filter(v=>v!==b[i-N]);b.push(options[rnd(s)%options.length]);}if(pair(b))return b}
// Deterministic known move, no initial matches, no dependence on an unbounded random loop.
const b=Array.from({length:N*N},(_,i)=>(Math.floor(i/N)*2+i%N)%C);[b[0],b[1],b[2],b[9]]=[2,1,2,2];return b;
}
function start(seed=7){const s={seed:seed>>>0,board:[],moves:24,score:0,mode:'playing'};s.board=fresh(s);return s}
function settle(s,matched){for(const i of matched)s.board[i]=-1;for(let x=0;x<N;x++){let w=N-1;for(let y=N-1;y>=0;y--)if(s.board[y*N+x]>=0)s.board[w--*N+x]=s.board[y*N+x];while(w>=0)s.board[w--*N+x]=rnd(s)%C}}
function swap(s,a,b){if(s.mode!=='playing'||!adjacent(a,b))return{valid:false};[s.board[a],s.board[b]]=[s.board[b],s.board[a]];let m=matches(s.board);if(!m.length){[s.board[a],s.board[b]]=[s.board[b],s.board[a]];return{valid:false}}s.moves--;let chain=0,cleared=0,points=0;const frames=[];for(;m.length&&chain<40;m=matches(s.board)){chain++;cleared+=m.length;points+=m.length*10*chain;frames.push({board:s.board.slice(),matched:m.slice()});settle(s,m)}s.score+=points;let reshuffle=false;if(m.length||!pair(s.board)){s.board=fresh(s);reshuffle=true}if(s.score>=TARGET)s.mode='won';else if(s.moves===0)s.mode='over';return{valid:true,chain,cleared,points,reshuffle,frames};}
return{N,C,TARGET,start,matches,pair,bestHint,adjacent,swap,fresh};
});
