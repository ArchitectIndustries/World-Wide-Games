const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=p=>fs.readFileSync(path.resolve(__dirname,'../..',p),'utf8');const ctx=vm.createContext({window:{}});vm.runInContext(read('assets/royal-tactics-rules.js'),ctx);
const regression=function regression(E,assert){
 let checks=0,positions=0,plies=0;const ok=(v,m)=>{assert(v,m);checks++;},eq=(a,b,m)=>ok(a===b,m+' (got '+a+', expected '+b+')');
 const fen=E.fromFEN;const request=(a,b,promote)=>({from:E.index(a),to:E.index(b),promote});const move=(g,a,b,p)=>ok(E.play(g,request(a,b,p)),a+b+' legal');const has=(p,a,b,promote)=>E.legal(p).some(m=>E.same(m,request(a,b,promote)));
 const cases=[[E.START,[20,400,8902,197281]],['r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1',[48,2039,97862]],['8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1',[14,191,2812]],['r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1',[6,264,9467]]];
 for(const [f,expected] of cases){const p=fen(f);for(let i=0;i<expected.length;i++){const n=E.perft(p,i+1);eq(n,expected[i],'perft depth '+(i+1));positions+=n;}}
 let g=E.game();eq(E.toFEN(g.p),E.START,'start FEN');ok(!E.play(g,request('e2','e5')),'illegal pawn rejected');move(g,'e2','e4');eq(g.history[0].san,'e4','SAN');ok(!E.play(g,request('d2','d4')),'wrong turn');
 g=E.game();for(const [a,b] of [['f2','f3'],['e7','e5'],['g2','g4'],['d8','h4']])move(g,a,b);eq(g.result.kind,'checkmate','fools mate');eq(g.result.winner,'b','black wins');eq(g.history.at(-1).san,'Qh4#','mate notation');ok(!E.play(g,request('a2','a3')),'terminal immutable');
 let p=fen('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1');ok(has(p,'e1','g1')&&has(p,'e1','c1'),'both castles');g=E.game(E.toFEN(p));move(g,'e1','g1');eq(g.p.board[E.index('f1')],'wr','rook moves');eq(g.history[0].san,'O-O','castle notation');ok(!g.p.castling.includes('K')&&!g.p.castling.includes('Q'),'king loses rights');
 p=fen('r3k2r/8/8/8/2b5/8/8/R3K2R w KQkq - 0 1');ok(!has(p,'e1','g1')&&has(p,'e1','c1'),'cannot castle through attack');
 g=E.game('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1');move(g,'a1','a8');ok(!g.p.castling.includes('Q')&&!g.p.castling.includes('q'),'captured rook rights lost');
 g=E.game();for(const [a,b] of [['e2','e4'],['a7','a6'],['e4','e5'],['d7','d5'],['e5','d6']])move(g,a,b);eq(g.p.board[E.index('d5')],null,'en passant removes pawn');eq(g.history.at(-1).san,'exd6','ep SAN');
 p=fen('k3r3/8/8/3pP3/8/8/8/4K3 w - d6 0 1');ok(!has(p,'e5','d6'),'pinned en passant rejected');eq(E.key(p),E.key({...p,ep:-1}),'illegal ep ignored for repetition');
 p=fen('k7/8/8/3pP3/8/8/8/4K3 w - d6 0 1');ok(has(p,'e5','d6')&&E.key(p)!==E.key({...p,ep:-1}),'legal ep distinct key');
 for(const k of ['q','r','b','n']){g=E.game('7k/P7/8/8/8/8/8/7K w - - 0 1');ok(!E.play(g,request('a7','a8')),'promotion required');move(g,'a7','a8',k);eq(g.p.board[0],'w'+k,'underpromotion '+k);}
 g=E.game('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1');eq(g.result.kind,'stalemate','stalemate');
 for(const f of ['7k/8/8/8/8/8/8/7K w - - 0 1','7k/8/8/8/8/8/8/6NK w - - 0 1','7k/8/8/8/8/8/2B5/7K w - - 0 1','7k/8/8/4b3/8/8/7B/7K w - - 0 1'])ok(E.dead(fen(f)),'dead material '+f);
 ok(!E.dead(fen('7k/8/8/8/8/8/8/5NNK w - - 0 1')),'two knights not automatically dead');
 g=E.game();const cycle=[['g1','f3'],['g8','f6'],['f3','g1'],['f6','g8']];for(let j=0;j<2;j++)for(const [a,b] of cycle)move(g,a,b);eq(g.result.claim,'threefold repetition','threefold claim');ok(E.claim(g)&&g.result.kind==='threefold repetition','claim ends draw');
 g=E.game();for(let j=0;j<4;j++)for(const [a,b] of cycle)move(g,a,b);eq(g.result.kind,'fivefold repetition','fivefold auto draw');
 g=E.game('7k/8/8/8/8/8/R7/7K w - - 99 50');move(g,'a2','a3');eq(g.result.claim,'50-move rule','50 move claim');g=E.game('7k/8/8/8/8/8/R7/7K w - - 149 75');move(g,'a2','a3');eq(g.result.kind,'75-move rule','75 move auto draw');
 g=E.game('7k/8/8/8/8/8/8/1N2KN2 w - - 0 1');move(g,'b1','d2');eq(g.history[0].san,'Nbd2','SAN disambiguation');
 for(const d of ['rookie','standard','master']){p=fen('7k/5Q2/6K1/8/8/8/8/8 w - - 0 1');const m=E.choose(p,d,()=>0);ok(m&&E.legal(p).some(x=>E.same(x,m)),'AI legal');eq(E.outcome(E.apply(p,m)).kind,'checkmate','AI finds mate '+d);}
 let seed=51;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 for(let j=0;j<4;j++){g=E.game();for(let n=0;n<100&&g.result.kind==='playing';n++){const moves=E.legal(g.p),m=moves[Math.floor(rng()*moves.length)],previous=g.p.turn;ok(E.play(g,m),'random legal plies');ok(!E.check(g.p,previous),'never leave own king in check');eq(g.p.board.filter(x=>x==='wk'||x==='bk').length,2,'kings preserved');plies++;}}
 return {checks,positions,plies};
};
test('Royal Tactics: reference perft, legal moves, notation, draws and AI',()=>{const r=regression(ctx.window.TPC_ROYAL,(v,m)=>assert.ok(v,m));assert.equal(r.checks,1301);assert.equal(r.positions,319306);assert.equal(r.plies,400);});

test('Royal browser and worker parse and worker returns legal move',()=>{new vm.Script(read('assets/royal-tactics-play.js'));const messages=[],self={postMessage:m=>messages.push(m)};const workerCtx=vm.createContext({self,importScripts:()=>{}});vm.runInContext(read('assets/royal-tactics-rules.js'),workerCtx);vm.runInContext(read('assets/royal-tactics-ai.js'),workerCtx);self.onmessage({data:{id:1,fen:self.TPC_ROYAL.START,difficulty:'rookie'}});assert.equal(messages[0].id,1);assert.ok(self.TPC_ROYAL.legal(self.TPC_ROYAL.fromFEN()).some(m=>self.TPC_ROYAL.same(m,messages[0].move)));self.onmessage({data:{id:2,fen:'bad',difficulty:'master'}});assert.ok(messages[1].error);assert.match(read('covers/royal-tactics.svg'),/<svg/);assert.ok(read('games/royal-tactics/index.html').includes('royal-tactics-play.js'));});
