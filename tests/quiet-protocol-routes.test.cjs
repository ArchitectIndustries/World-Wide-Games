// Traverse each shipped level with the player collision radius and the live hack predicate.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../games/quiet-protocol/index.html'), 'utf8');
const missions = html.match(/const MISSIONS=\[[\s\S]*?\n\];/)[0];
const playerRadius = Number(html.match(/p=\{x:[\d.]+,y:[\d.]+,r:(\d+),speed:/)[1]);
const geometry = ['pointInWall','collide','segmentBlocked','canReachRelay'].map(name =>
  html.match(new RegExp('^function '+name+'\\([^\\n]+', 'm'))[0]).join('\n');

const maps = vm.runInNewContext(missions + '\nMISSIONS');
for (const mission of maps) {
  test(mission.name + ' has a two-way walking route to every relay and extraction', () => {
    const player = {x:mission.spawn[0], y:mission.spawn[1], r:playerRadius};
    const {collide, canReachRelay} = vm.runInNewContext(geometry+'\n;({collide,canReachRelay})',
      {p:player, walls:mission.walls, Math});
    assert.ok(!collide(player.x,player.y),'spawn inside wall');
    // Sample cardinal movement anchored on the real spawn. Check intermediate points
    // as well so every edge in the undirected graph represents a solid-wall-safe walk.
    const stride=5, visited=new Set(), queue=[mission.spawn];
    const key=(x,y)=>x+','+y;
    visited.add(key(...mission.spawn));
    const approached=new Set();
    let extracted=false;
    for(let i=0;i<queue.length;i++){
      const [x,y]=queue[i];
      player.x=x;player.y=y;
      for(const [id,[rx,ry]] of mission.relays.entries()){
        // Demand room to stand next to the signal, with a clear hack line.
        if(!approached.has(id) && Math.hypot(x-rx,y-ry)<=player.r+5 &&
           canReachRelay({x:rx,y:ry,off:false})) approached.add(id);
      }
      if(Math.hypot(x-mission.exit[0],y-mission.exit[1])<=player.r) extracted=true;
      for(const [dx,dy] of [[stride,0],[-stride,0],[0,stride],[0,-stride]]){
        const nx=x+dx,ny=y+dy,k=key(nx,ny);
        if(nx<0||nx>960||ny<0||ny>540||visited.has(k))continue;
        let clear=true;
        for(let n=1;n<=stride && clear;n++)clear=!collide(x+dx*n/stride,y+dy*n/stride);
        if(clear){visited.add(k);queue.push([nx,ny]);}
      }
    }
    const missing=mission.relays.filter((_,id)=>!approached.has(id));
    assert.deepEqual(Array.from(missing,xy=>Array.from(xy)),[], 'relays missing an approach from spawn');
    assert.ok(extracted,'extraction unreachable');
  });
}
