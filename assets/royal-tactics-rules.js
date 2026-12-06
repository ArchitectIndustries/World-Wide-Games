'use strict';
(function(root){root.TPC_ROYAL=(function engine(){
 const FILES='abcdefgh',START='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',other=c=>c==='w'?'b':'w',inBoard=(r,c)=>r>=0&&r<8&&c>=0&&c<8,rc=i=>[i>>3,i&7],sq=(r,c)=>r*8+c;
 const name=i=>FILES[i&7]+(8-(i>>3)),index=n=>typeof n==='string'&&/^[a-h][1-8]$/.test(n)?(8-Number(n[1]))*8+FILES.indexOf(n[0]):-1;
 const knight=[[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]],diag=[[-1,-1],[-1,1],[1,-1],[1,1]],orth=[[-1,0],[1,0],[0,-1],[0,1]],all=[...diag,...orth],promotion=['q','r','b','n'],values={p:100,n:320,b:335,r:500,q:900,k:0};
 function fromFEN(f=START){
  const [placement,turn,castling,ep,half,full]=f.trim().split(/\s+/),board=[];
  for(const row of placement.split('/')){const start=board.length;for(const c of row){if(/[1-8]/.test(c))for(let j=0;j<Number(c);j++)board.push(null);else if(/[prnbqk]/i.test(c))board.push((c===c.toUpperCase()?'w':'b')+c.toLowerCase());else throw Error('invalid FEN');}if(board.length-start!==8)throw Error('invalid rank');}
  if(board.length!==64||!['w','b'].includes(turn)||board.filter(p=>p==='wk').length!==1||board.filter(p=>p==='bk').length!==1)throw Error('invalid position');
  return {board,turn,castling:(castling||'').replace(/[^KQkq]/g,''),ep:index(ep),half:Number(half)||0,full:Number(full)||1};
 }
 function toFEN(p){const rows=[];for(let r=0;r<8;r++){let row='',n=0;for(let c=0;c<8;c++){const a=p.board[sq(r,c)];if(!a){n++;continue;}if(n){row+=n;n=0;}row+=a[0]==='w'?a[1].toUpperCase():a[1];}if(n)row+=n;rows.push(row);}return rows.join('/')+' '+p.turn+' '+(p.castling||'-')+' '+(p.ep<0?'-':name(p.ep))+' '+p.half+' '+p.full;}
 function attacked(p,i,by){if(i<0)return false;const b=p.board,[r,c]=rc(i),pr=r+(by==='w'?1:-1);
  for(const pc of [c-1,c+1])if(inBoard(pr,pc)&&b[sq(pr,pc)]===by+'p')return true;
  for(const [dr,dc] of knight)if(inBoard(r+dr,c+dc)&&b[sq(r+dr,c+dc)]===by+'n')return true;
  for(const [dr,dc] of all){let rr=r+dr,cc=c+dc,d=1;while(inBoard(rr,cc)){const a=b[sq(rr,cc)];if(a){if(a[0]===by&&(a[1]==='q'||a[1]===(dr&&dc?'b':'r')||(d===1&&a[1]==='k')))return true;break;}rr+=dr;cc+=dc;d++;}}return false;
 }
 const check=(p,color=p.turn)=>attacked(p,p.board.indexOf(color+'k'),other(color));
 function pseudo(p){const b=p.board,t=p.turn,opp=other(t),moves=[];
  function add(from,to,extra={}){if(b[to]?.[0]===t||b[to]?.[1]==='k')return;const m={from,to,...extra};if(b[from][1]==='p'&&(to<8||to>=56)){for(const promote of promotion)moves.push({...m,promote});}else moves.push(m);}
  for(let i=0;i<64;i++){const a=b[i];if(!a||a[0]!==t)continue;const [r,c]=rc(i),kind=a[1];
   if(kind==='p'){const d=t==='w'?-1:1,n=r+d;if(!inBoard(n,c))continue;const j=sq(n,c);if(!b[j]){add(i,j);if(r===(t==='w'?6:1)&&!b[sq(r+2*d,c)])add(i,sq(r+2*d,c),{double:true});}
    for(const cc of [c-1,c+1])if(inBoard(n,cc)){const to=sq(n,cc);if(b[to]?.[0]===opp)add(i,to);else if(to===p.ep&&!b[to]&&b[sq(r,cc)]===opp+'p')add(i,to,{ep:true});}continue;
   }
   const dirs=kind==='n'?knight:kind==='b'?diag:kind==='r'?orth:all,slide=['b','r','q'].includes(kind);
   for(const [dr,dc] of dirs){let rr=r+dr,cc=c+dc;while(inBoard(rr,cc)){const j=sq(rr,cc);if(b[j]?.[0]===t)break;add(i,j);if(b[j]||!slide)break;rr+=dr;cc+=dc;}}
   if(kind==='k'&&i===(t==='w'?60:4)&&!attacked(p,i,opp)){
    const k=t==='w'?'K':'k',q=t==='w'?'Q':'q';
    if(p.castling.includes(k)&&b[i+3]===t+'r'&&!b[i+1]&&!b[i+2]&&!attacked(p,i+1,opp)&&!attacked(p,i+2,opp))add(i,i+2,{castle:'K'});
    if(p.castling.includes(q)&&b[i-4]===t+'r'&&!b[i-1]&&!b[i-2]&&!b[i-3]&&!attacked(p,i-1,opp)&&!attacked(p,i-2,opp))add(i,i-2,{castle:'Q'});
   }
  }return moves;
 }
 function apply(p,m){const b=p.board.slice(),a=b[m.from],t=a[0],captured=b[m.to],n={board:b,turn:other(t),castling:p.castling,ep:-1,half:a[1]==='p'||captured||m.ep?0:p.half+1,full:p.full+(t==='b'?1:0)};
  b[m.from]=null;b[m.to]=m.promote?t+m.promote:a;if(m.ep)b[m.to+(t==='w'?8:-8)]=null;
  if(m.castle){const f=m.from+(m.castle==='K'?3:-4),to=m.from+(m.castle==='K'?1:-1);b[to]=b[f];b[f]=null;}
  const remove=chars=>{for(const c of chars)n.castling=n.castling.replace(c,'');};
  if(a[1]==='k')remove(t==='w'?'KQ':'kq');
  const rights={0:'q',7:'k',56:'Q',63:'K'};if(a[1]==='r'&&rights[m.from])remove(rights[m.from]);if(captured?.[1]==='r'&&rights[m.to])remove(rights[m.to]);if(m.double)n.ep=(m.from+m.to)/2;return n;
 }
 function legal(p){return pseudo(p).filter(m=>!check(apply(p,m),p.turn));}
 function key(p){const a=toFEN(p).split(' ');if(p.ep>=0&&!legal(p).some(m=>m.ep))a[3]='-';return a.slice(0,4).join(' ');}
 function dead(p){const pieces=p.board.map((a,i)=>({a,i})).filter(o=>o.a&&o.a[1]!=='k');if(!pieces.length)return true;if(pieces.length===1)return ['b','n'].includes(pieces[0].a[1]);return pieces.every(o=>o.a[1]==='b'&&((o.i>>3)+(o.i&7))%2===((pieces[0].i>>3)+(pieces[0].i&7))%2);}
 function outcome(p,counts=new Map(),moves=legal(p)){
  const checked=check(p),repeat=counts.get(key(p))||0;if(!moves.length)return checked?{kind:'checkmate',winner:other(p.turn)}:{kind:'stalemate',winner:null};
  if(dead(p))return {kind:'insufficient material',winner:null};if(repeat>=5)return {kind:'fivefold repetition',winner:null};if(p.half>=150)return {kind:'75-move rule',winner:null};return {kind:'playing',checked,claim:repeat>=3?'threefold repetition':p.half>=100?'50-move rule':null};
 }
 const same=(a,b)=>a.from===b.from&&a.to===b.to&&(a.promote||'')===(b.promote||'');
 function san(p,m,moves=legal(p)){const a=p.board[m.from],k=a[1],capture=!!p.board[m.to]||m.ep;let s='';
  if(m.castle)s=m.castle==='K'?'O-O':'O-O-O';else{if(k==='p'){if(capture)s=FILES[m.from&7];}else{ s=k.toUpperCase();const others=moves.filter(o=>o.from!==m.from&&o.to===m.to&&p.board[o.from]===a);if(others.length){const sameFile=others.some(o=>(o.from&7)===(m.from&7)),sameRank=others.some(o=>(o.from>>3)===(m.from>>3));s+=!sameFile?FILES[m.from&7]:!sameRank?String(8-(m.from>>3)):name(m.from);}}
   s+=(capture?'x':'')+name(m.to)+(m.promote?'='+m.promote.toUpperCase():'');}
  const next=apply(p,m);if(check(next))s+=legal(next).length?'+':'#';return s;
 }
 function game(fen=START){const p=fromFEN(fen),counts=new Map([[key(p),1]]);return {p,counts,history:[],result:outcome(p,counts)};}
 function play(g,request){if(g.result.kind!=='playing')return false;const moves=legal(g.p),m=moves.find(x=>same(x,request));if(!m)return false;
  const notation=san(g.p,m,moves),capture=g.p.board[m.to]||(m.ep?other(g.p.turn)+'p':null);g.history.push({move:m,san:notation,color:g.p.turn,capture});g.p=apply(g.p,m);const k=key(g.p);g.counts.set(k,(g.counts.get(k)||0)+1);g.result=outcome(g.p,g.counts);return true;
 }
 function claim(g){if(g.result.kind!=='playing'||!g.result.claim)return false;g.result={kind:g.result.claim,winner:null};return true;}
 function resign(g,color){if(g.result.kind!=='playing'||!['w','b'].includes(color))return false;g.result={kind:'resignation',winner:other(color)};return true;}
 function perft(p,d){if(!d)return 1;const moves=legal(p);if(d===1)return moves.length;let n=0;for(const m of moves)n+=perft(apply(p,m),d-1);return n;}
 function evaluate(p){let v=0;for(let i=0;i<64;i++){const a=p.board[i];if(!a)continue;const [r,c]=rc(i),kind=a[1],center=7-Math.abs(3.5-r)-Math.abs(3.5-c),advance=a[0]==='w'?6-r:r-1,bonus=kind==='p'?advance*8+center*3:kind==='n'?center*14:kind==='b'?center*8:kind==='q'?center*3:kind==='r'?advance*2:0;v+=(a[0]==='w'?1:-1)*(values[kind]+bonus);}return p.turn==='w'?v:-v;}
 function choose(p,difficulty='standard',rng=Math.random){
  const root=legal(p);if(!root.length)return null;const depth=difficulty==='rookie'?1:difficulty==='master'?3:2,budget=difficulty==='master'?18000:6000;let nodes=0,stopped=false;
  const priority=(p,m)=>(m.promote?values[m.promote]+800:0)+(m.ep?1050:p.board[m.to]?1000+values[p.board[m.to][1]]*10-values[p.board[m.from][1]]:0)+(m.castle?90:0),ordered=(p,moves)=>moves.slice().sort((a,b)=>priority(p,b)-priority(p,a));
  function search(p,d,alpha,beta,ply){if(++nodes>budget){stopped=true;return evaluate(p);}const moves=legal(p);if(!moves.length)return check(p)?-100000+ply:0;if(dead(p)||p.half>=150)return 0;if(!d)return evaluate(p);let best=-Infinity;for(const m of ordered(p,moves)){const val=-search(apply(p,m),d-1,-beta,-alpha,ply+1);if(stopped)return best===-Infinity?val:best;best=Math.max(best,val);alpha=Math.max(alpha,val);if(alpha>=beta)break;}return best;}
  let chosen=root[0];for(let d=1;d<=depth;d++){let list=[],best=-Infinity;for(const m of ordered(p,root)){const v=-search(apply(p,m),d-1,-Infinity,Infinity,1);if(stopped)break;list.push({m,v});best=Math.max(best,v);}if(stopped)break;list.sort((a,b)=>b.v-a.v);if(list.length){const pool=difficulty==='rookie'?list.filter(x=>x.v>=best-65).slice(0,5):list.filter(x=>x.v===best);chosen=pool[Math.min(pool.length-1,Math.floor(rng()*pool.length))].m;}}
  return chosen;
 }
 return {START,fromFEN,toFEN,name,index,other,attacked,check,legal,apply,key,dead,outcome,game,play,claim,resign,perft,choose,san,same};
})();})(typeof self==='undefined'?window:self);
