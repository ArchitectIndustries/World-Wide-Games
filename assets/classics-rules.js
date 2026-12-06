'use strict';
window.TPC_CLASSIC_RULES=(function classicRules(){
  'use strict';
  const dirs=[[0,-1],[1,0],[0,1],[-1,0]], clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  const shapes=[[[0,0]],[[0,0],[1,0]],[[0,0],[0,1]],[[0,0],[1,0],[2,0]],[[0,0],[0,1],[0,2]],[[0,0],[1,0],[0,1],[1,1]],[[0,0],[0,1],[1,1]],[[0,0],[1,0],[1,1]],[[0,0],[1,0],[2,0],[1,1]],[[0,0],[1,0],[2,0],[3,0]],[[0,0],[0,1],[0,2],[0,3]],[[0,0],[1,0],[2,0],[0,1],[0,2]]];
  const grid=(n,m=n)=>Array.from({length:m},()=>Array(n).fill(0));
  function blockFits(b,p,x,y){return !!p&&p.every(([a,c])=>y+c>=0&&y+c<8&&x+a>=0&&x+a<8&&!b[y+c][x+a]);}
  function blockHasMove(s){return s.hand.some(p=>p&&s.board.some((row,y)=>row.some((_,x)=>blockFits(s.board,p.cells,x,y))));}
  function blockHand(rng){return Array.from({length:3},()=>({cells:shapes[Math.floor(rng()*shapes.length)],color:1+Math.floor(rng()*5)}));}
  function blocks(rng=Math.random){return {board:grid(8),hand:blockHand(rng),selected:0,cx:0,cy:0,score:0,combo:0,lines:0,over:'',rng};}
  function place(s,i,x,y){
    const p=s.hand[i];if(s.over||!p||!blockFits(s.board,p.cells,x,y))return false;
    for(const [a,b] of p.cells)s.board[y+b][x+a]=p.color;
    const rows=[],cols=[];for(let j=0;j<8;j++){if(s.board[j].every(Boolean))rows.push(j);if(s.board.every(r=>r[j]))cols.push(j);}
    let cleared=0;for(let j=0;j<8;j++)for(let k=0;k<8;k++)if((rows.includes(j)||cols.includes(k))&&s.board[j][k]){s.board[j][k]=0;cleared++;}
    const n=rows.length+cols.length;s.combo=n?s.combo+1:0;s.lines+=n;s.score+=p.cells.length*10+cleared*5+n*n*80+(n?40*(s.combo-1):0);
    s.hand[i]=null;if(s.hand.every(p=>!p))s.hand=blockHand(s.rng);s.selected=s.hand.findIndex(Boolean);
    if(!blockHasMove(s))s.over='lost';return true;
  }
  function mergeLine(line){const a=line.filter(Boolean),out=[];let score=0;for(let i=0;i<a.length;i++){if(a[i]===a[i+1]){out.push(a[i]*2);score+=a[i]*2;i++;}else out.push(a[i]);}while(out.length<4)out.push(0);return {out,score};}
  function spawn(s){const cells=[];s.board.forEach((r,y)=>r.forEach((v,x)=>{if(!v)cells.push([x,y]);}));if(cells.length){const [x,y]=cells[Math.floor(s.rng()*cells.length)];s.board[y][x]=s.rng()<.9?2:4;}}
  function merge(rng=Math.random){const s={board:grid(4),score:0,over:'',rng};spawn(s);spawn(s);return s;}
  function merged(b,d){const out=grid(4);let score=0;for(let i=0;i<4;i++){const xy=Array.from({length:4},(_,j)=>d===0?[i,j]:d===1?[3-j,i]:d===2?[i,3-j]:[j,i]);const t=mergeLine(xy.map(([x,y])=>b[y][x]));score+=t.score;xy.forEach(([x,y],j)=>out[y][x]=t.out[j]);}return {board:out,score,changed:out.some((r,y)=>r.some((v,x)=>v!==b[y][x]))};}
  function slide(s,d){if(s.over)return false;const n=merged(s.board,d);if(n.changed){s.board=n.board;s.score+=n.score;spawn(s);}if(s.board.some(r=>r.some(v=>v>=2048)))s.over='won';else if(!dirs.some((_,i)=>merged(s.board,i).changed))s.over='lost';return n.changed;}
  function pathStep(map,from,to){
    const key=(x,y)=>y*map[0].length+x,seen=new Set([key(...from)]),q=[[...from,null]];
    for(let i=0;i<q.length;i++){const [x,y,first]=q[i];if(x===to[0]&&y===to[1])return first||from;
      for(const [dx,dy] of dirs){const a=x+dx,b=y+dy,k=key(a,b);if(map[b]?.[a]===0&&!seen.has(k)){seen.add(k);q.push([a,b,first||[a,b]]);}}}
    return from;
  }
  function mazeMap(rng){const m=Array.from({length:11},()=>Array(15).fill(1));m[1][1]=0;const stack=[[1,1]];
    while(stack.length){const [x,y]=stack[stack.length-1],opts=dirs.map(([a,b])=>[x+2*a,y+2*b]).filter(([a,b])=>a>0&&a<14&&b>0&&b<10&&m[b][a]);if(!opts.length){stack.pop();continue;}const [a,b]=opts[Math.floor(rng()*opts.length)];m[(y+b)/2][(x+a)/2]=m[b][a]=0;stack.push([a,b]);}
    const holes=[];for(let y=1;y<10;y++)for(let x=1;x<14;x++)if(m[y][x]&&((m[y][x-1]===0&&m[y][x+1]===0)||(m[y-1][x]===0&&m[y+1][x]===0)))holes.push([x,y]);
    for(let i=0;i<Math.min(12,holes.length);i++){const p=holes.splice(Math.floor(rng()*holes.length),1)[0];m[p[1]][p[0]]=0;}return m;
  }
  function maze(rng=Math.random,stage=1,score=0,lives=3){const map=mazeMap(rng),pellets=new Set(),boost=new Set(["13,1","1,9","13,9"]);map.forEach((r,y)=>r.forEach((v,x)=>{if(!v&&(x!==1||y!==1)&&!boost.has(x+","+y))pellets.add(x+","+y);}));
    return {map,pellets,boost,p:[1,1],enemies:[[13,9],[13,1],...(stage>1?[[1,9]]:[])],stage,score,lives,power:0,tick:0,grace:8,over:'',rng};}
  function mazeTick(s,d){
    if(s.over)return;const v=dirs[d];s.tick++;if(s.power>0)s.power--;if(s.grace>0)s.grace--;
    if(v){const x=s.p[0]+v[0],y=s.p[1]+v[1];if(s.map[y]?.[x]===0)s.p=[x,y];}
    const k=s.p.join(",");if(s.pellets.delete(k))s.score+=10;if(s.boost.delete(k)){s.power=24;s.score+=60;}
    function contact(){let hit=false;s.enemies.forEach((e,i)=>{if(e.join(",")!==s.p.join(","))return;if(s.power){s.score+=150;s.enemies[i]=[13,9];if(s.p.join(",")==="13,9")s.enemies[i]=[13,1];}else if(!s.grace)hit=true;});if(hit){s.lives--;if(!s.lives)s.over='lost';else{s.p=[1,1];s.enemies=[[13,9],[13,1],...(s.stage>1?[[1,9]]:[])];s.grace=10;}}return hit;}
    if(contact())return;
    if(s.tick%(s.stage===3?3:4)===0){s.enemies=s.enemies.map((e,i)=>{if(s.power){const candidates=dirs.map(([dx,dy])=>[e[0]+dx,e[1]+dy]).filter(([x,y])=>s.map[y]?.[x]===0);return candidates.sort((a,b)=>Math.abs(b[0]-s.p[0])+Math.abs(b[1]-s.p[1])-Math.abs(a[0]-s.p[0])-Math.abs(a[1]-s.p[1]))[0]||e;}if(i===0||s.tick%8===0)return pathStep(s.map,e,s.p);const c=dirs.map(([dx,dy])=>[e[0]+dx,e[1]+dy]).filter(([x,y])=>s.map[y]?.[x]===0);return c[Math.floor(s.rng()*c.length)]||e;});if(contact())return;}
    if(!s.pellets.size&&!s.boost.size){s.score+=500;s.over=s.stage===3?'won':'next';}
  }
  function fps(stage=1,score=0,hp=100){const map=["##############","#............#","#..##..#.....#","#......#.....#","#.###.....#..#","#.........#..#","#...#........#","#...#...###..#","#............#","##############"].map(r=>[...r].map(c=>c==="#"?1:0));
    if(stage>1){map[2][3]=0;map[5][5]=1;map[6][5]=1;}if(stage>2){map[3][7]=0;map[3][10]=1;map[4][10]=1;}
    return {map,x:1.5,y:1.5,a:0,hp,stage,score,exit:[12.5,8.5],enemies:[[10.5,1.5],[9.5,5.5],[11.5,8.5],...(stage>1?[[5.5,8.5]]:[]),...(stage>2?[[5.5,3.5]]:[])].map(([x,y])=>({x,y,hp:stage===3?3:2,hit:0})),cool:0,flash:0,over:''};
  }
  function open(s,x,y,r=.19){return [[-r,-r],[-r,r],[r,-r],[r,r]].every(([dx,dy])=>s.map[Math.floor(y+dy)]?.[Math.floor(x+dx)]===0);}
  function ray(s,x,y,a,limit=30){let d=.025;for(;d<limit;d+=.045){if(s.map[Math.floor(y+Math.sin(a)*d)]?.[Math.floor(x+Math.cos(a)*d)]!==0)break;}return Math.min(d,limit);}
  const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
  function fpsStep(s,keys,dt){if(s.over)return;dt=clamp(dt,0,.04);s.cool=Math.max(0,s.cool-dt);s.flash=Math.max(0,s.flash-dt);
    s.a=wrap(s.a+((keys.has('right')?1:0)-(keys.has('left')?1:0))*2.2*dt);
    const f=(keys.has('up')?1:0)-(keys.has('down')?1:0),side=(keys.has('strafe-r')?1:0)-(keys.has('strafe-l')?1:0),norm=Math.max(1,Math.hypot(f,side));
    const dx=(Math.cos(s.a)*f-Math.sin(s.a)*side)*2.8*dt/norm,dy=(Math.sin(s.a)*f+Math.cos(s.a)*side)*2.8*dt/norm;
    if(open(s,s.x+dx,s.y))s.x+=dx;if(open(s,s.x,s.y+dy))s.y+=dy;
    if(keys.has('action')&&!s.cool){s.cool=.27;s.flash=.09;const hits=s.enemies.filter(e=>e.hp>0).map(e=>({e,d:Math.hypot(e.x-s.x,e.y-s.y),a:Math.atan2(e.y-s.y,e.x-s.x)})).filter(t=>Math.abs(wrap(t.a-s.a))<Math.min(.25,.32/t.d)&&ray(s,s.x,s.y,t.a,t.d+.2)>=t.d-.1).sort((a,b)=>a.d-b.d);if(hits.length){const e=hits[0].e;e.hp--;e.hit=.17;if(!e.hp)s.score+=200;}}
    for(const e of s.enemies){if(e.hp<=0)continue;e.hit=Math.max(0,e.hit-dt);const d=Math.hypot(e.x-s.x,e.y-s.y),a=Math.atan2(s.y-e.y,s.x-e.x);if(d<6&&ray(s,e.x,e.y,a,d+.1)>=d-.12){if(d>.65){const dx=Math.cos(a)*.9*dt,dy=Math.sin(a)*.9*dt;if(open(s,e.x+dx,e.y))e.x+=dx;if(open(s,e.x,e.y+dy))e.y+=dy;}else s.hp=Math.max(0,s.hp-20*dt);}}
    if(!s.hp){s.over='lost';return;}if(s.enemies.every(e=>e.hp<=0)&&Math.hypot(s.x-s.exit[0],s.y-s.exit[1])<.6){s.score+=500+Math.floor(s.hp)*2;s.over=s.stage===3?'won':'next';}
  }
  function platform(stage=1,score=0,lives=3){const gaps=stage===1?[[360,440],[900,990],[1420,1500]]:stage===2?[[300,400],[730,825],[1200,1300],[1570,1660]]:[[340,445],[650,745],[1060,1170],[1460,1570]];
    const ground=[];let last=0;for(const [a,b] of gaps){ground.push({x:last,y:420,w:a-last,h:40});last=b;}ground.push({x:last,y:420,w:1960-last,h:40});
    const ledges=[{x:170,y:330,w:120,h:18},{x:515,y:320,w:130,h:18},{x:1005,y:320,w:95,h:18},{x:1320,y:326,w:100,h:18},{x:1750,y:325,w:120,h:18}];return {stage,score,lives,x:44,y:384,vx:0,vy:0,on:true,grace:1,platforms:[...ground,...ledges],coins:ledges.map(p=>({x:p.x+p.w/2,y:p.y-24,got:false})),enemies:ground.filter(p=>p.w>190&&p.x>0).map(p=>({x:p.x+50,y:392,lo:p.x+20,hi:p.x+p.w-25,dx:1,dead:false})),over:''};
  }
  function jump(s){if(!s.over&&s.on){s.vy=-490;s.on=false;return true;}return false;}
  function platformStep(s,keys,dt){if(s.over)return;dt=clamp(dt,0,.035);s.grace=Math.max(0,s.grace-dt);s.vx=((keys.has('right')?1:0)-(keys.has('left')?1:0))*235;s.x=clamp(s.x+s.vx*dt,14,1935);
    const before=s.y+36;s.vy+=1120*dt;s.y+=s.vy*dt;s.on=false;
    if(s.vy>=0){const land=s.platforms.filter(p=>s.x+13>p.x&&s.x-13<p.x+p.w&&before<=p.y+.1&&s.y+36>=p.y).sort((a,b)=>a.y-b.y)[0];if(land){s.y=land.y-36;s.vy=0;s.on=true;}}
    function hurt(){s.lives--;if(!s.lives){s.over='lost';return;}s.x=44;s.y=384;s.vy=0;s.on=true;s.grace=1.4;}
    if(s.y>520){hurt();return;}for(const c of s.coins)if(!c.got&&Math.hypot(s.x-c.x,s.y+18-c.y)<28){c.got=true;s.score+=100;}
    for(const e of s.enemies){if(e.dead)continue;e.x+=e.dx*70*dt;if(e.x<e.lo||e.x>e.hi){e.x=clamp(e.x,e.lo,e.hi);e.dx*=-1;}if(Math.abs(e.x-s.x)<24&&s.y+36>e.y&&s.y<e.y+28){if(s.vy>0&&before<=e.y+5){e.dead=true;s.vy=-300;s.score+=150;}else if(!s.grace){hurt();return;}}}
    if(s.x>1890&&s.y>300&&s.coins.every(c=>c.got)){s.score+=500;s.over=s.stage===3?'won':'next';}
  }
  return {dirs,clamp,grid,blocks,blockFits,blockHasMove,place,merge,mergeLine,merged,slide,maze,mazeMap,mazeTick,pathStep,fps,open,ray,wrap,fpsStep,platform,jump,platformStep};
})();
