const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const win = {};
const dir = path.join(__dirname, '../../games/ironfall-frontier');
new Function('window', fs.readFileSync(path.join(dir, 'ashwood.js'), 'utf8'))(win);
const basin = win.IronfallAshwood;

function network(flags, online = false, elapsed = 0, reduced = false) {
  const draws = [];
  const cores = flags.map((got, i) => ({x:basin.relays[i][0], z:basin.relays[i][1], got}));
  basin.drawNetwork((shape,x,y,z,w,h,d,color,yaw=0,tilt=0,emission=0) =>
    draws.push({shape,x,y,z,w,h,d,color,yaw,tilt,emission}), cores,online,elapsed,reduced);
  return draws;
}
const reflectors = draws => draws.filter(d => d.shape === 'reflector');
const cables = draws => draws.filter(d => d.shape === 'box' && d.y < .08 && d.d > 1);

test('Ashwood receiver is a closed, cupped 3D mesh with lit front and back faces', () => {
  const data = basin.meshes.reflector;
  assert(data instanceof Float32Array);
  assert.equal(data.length % 18, 0);
  let front = false, back = false, depth = new Set(), edges = new Map();
  for (let face = 0; face < data.length; face += 18) {
    const points = [];
    for (let off=face; off<face+18; off+=6) {
      const [x,y,z,nx,ny,nz] = data.subarray(off,off+6);
      assert([x,y,z,nx,ny,nz].every(Number.isFinite));
      assert(Math.abs(Math.hypot(nx,ny,nz)-1)<.0001);
      front ||= nz>.8;
      back ||= nz<-.8;
      depth.add(Math.round(z*100));
      points.push([x,y,z].map(n => Math.round(n*10000)).join(','));
    }
    for(let i=0;i<3;i++) {
      const edge=[points[i],points[(i+1)%3]].sort().join('|');
      edges.set(edge,(edges.get(edge)||0)+1);
    }
  }
  assert(front && back && depth.size>=4);
  assert([...edges.values()].every(count=>count===2),'receiver has a hole or overlapping face');
});

test('each recovered relay aims its receiver at the station and energizes its own conduit', () => {
  const pending=network([false,false]), searching=network([false,false],false,1.7);
  const west=network([true,false],false,2), east=network([false,true],false,2), both=network([true,true]);
  assert.equal(reflectors(pending).length,2);
  for(let i=0;i<2;i++) {
    const idle=reflectors(pending)[i], moving=reflectors(searching)[i], locked=reflectors(i===0?west:east)[i];
    assert.notEqual(idle.yaw,moving.yaw);
    const expected=Math.atan2(basin.station.x-locked.x,basin.station.z-locked.z);
    assert(Math.abs(locked.yaw-expected)<1e-6);
    assert.equal(locked.yaw,reflectors(both)[i].yaw);
    assert(basin.walls.some(([x,z,w,d])=>Math.abs(x-locked.x)<w/2 && Math.abs(z-locked.z)<d/2),
      'receiver mast needs a solid footprint');
    const [rx,rz]=basin.relays[i];
    assert(!basin.walls.some(([x,z,w,d])=>Math.abs(x-rx)<w/2+.5 && Math.abs(z-rz)<d/2+.5),
      'relay plate is obstructed');
  }
  assert(cables(pending).every(c=>c.emission===0));
  assert(cables(both).every(c=>c.emission>0));
  for(const [i,c] of cables(west).entries()) assert.notEqual(c.emission,cables(east)[i].emission);
  assert.deepEqual(network([false,false],false,1,true),network([false,false],false,40,true));
});

test('the evacuation beacon stays dark until the player activates the north station', () => {
  const ready=network([true,true]), online=network([true,true],true), initial=network([false,false]);
  const atDock=d=>d.shape==='orb' && d.z>basin.exit[1];
  const atStation=d=>d.shape==='orb' && d.z===basin.station.z;
  const target=d=>d.shape==='crystal';
  assert.equal(initial.filter(target).length,2);
  assert.equal(network([true,false]).filter(target).length,1);
  assert.equal(ready.filter(target).length,0);
  assert.equal(ready.filter(atDock).length,2);
  assert(ready.filter(atDock).every(d=>d.emission===0));
  assert(online.filter(atDock).every(d=>d.emission>0));
  assert.equal(initial.find(atStation).emission,0);
  assert(ready.find(atStation).emission>0);
  assert(online.find(atStation).y>ready.find(atStation).y,'uplink mast failed to deploy');
});
