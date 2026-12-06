const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const base = path.resolve(__dirname, '../../games/ironfall-frontier');
const browser = {};
new Function('window', fs.readFileSync(path.join(base,'ashwood.js'),'utf8'))(browser);
new Function('window', fs.readFileSync(path.join(base,'navigation.js'),'utf8'))(browser);
const {relays, station, exit} = browser.IronfallAshwood;
const course = browser.IronfallNavigation.course;
const objectives = () => relays.map(([x,z]) => ({x,z,got:false}));

test('survey tracks the closest outstanding relay and advances after either pickup order', () => {
  for (const first of [0,1]) {
    const cores = objectives();
    const player = {x:cores[first].x,z:cores[first].z+2};
    assert.equal(course(player,0,cores,station,false,exit).label, first===0 ? 'West relay' : 'East relay');
    cores[first].got = true;
    assert.equal(course(player,0,cores,station,false,exit).label, first===0 ? 'East relay' : 'West relay');
    cores[1-first].got = true;
    assert.equal(course(player,0,cores,station,false,exit).label,'Uplink station');
    assert.equal(course(player,0,cores,station,true,exit).label,'South extraction');
  }
});

test('bearing follows the orbit camera around the operator including a full revolution', () => {
  const player = {x:station.x,z:station.z+5};
  const visibleCourse = yaw => course(player,yaw,[],station,false,exit);
  for (const [yaw,direction] of [[0,'ahead'],[Math.PI/4,'ahead right'],[Math.PI/2,'right'],
    [Math.PI,'behind'],[-Math.PI/2,'left'],[2*Math.PI,'ahead']]) {
    assert.equal(visibleCourse(yaw).direction,direction);
    assert.equal(visibleCourse(yaw).meters,5);
  }
  player.x += 3;
  player.z = station.z+4;
  assert.equal(visibleCourse(0).direction,'ahead left');
  assert.equal(visibleCourse(0).meters,5);
});

test('waiting at the target suppresses an undefined bearing', () => {
  const atStation = course(station,Math.PI,[],station,false,exit);
  assert.equal(atStation.direction,'at destination');
  assert.equal(atStation.meters,0);
});

test('Foundry bearing advances through mandatory objectives and ignores optional actors', () => {
  const {foundryCourse, foundryReady} = browser.IronfallNavigation;
  const player = {x:0,z:0}, consolePanel = {x:0,z:-5}, extraction=[0,14];
  const drones=[{kind:'sentinel',x:5,z:0,hp:1},{kind:'tracker',x:0,z:1,hp:2}];
  const cores=[{x:1,z:0,got:false},{x:0,z:-4,got:false}];
  const target=(open,lift,yaw=0) => foundryCourse(player,yaw,consolePanel,open,lift,drones,cores,extraction);
  assert.equal(target(false,0).label,'Maintenance console');
  assert.equal(target(false,0,Math.PI/2).direction,'right');
  assert.equal(target(true,.5).label,'Gate opening · wait');
  assert.equal(target(true,1).label,'Guarded Sentinel');
  assert.equal(foundryReady(1,drones,cores),false);
  drones[0].hp=0;
  assert.equal(target(true,1).label,'Reactor core');
  assert.equal(target(true,1).meters,1);
  cores[0].got=true;
  assert.equal(target(true,1).meters,4);
  cores[1].got=true;
  assert.equal(target(true,1).label,'South extraction');
  assert.equal(foundryReady(.99,drones,cores),false);
  assert.equal(foundryReady(1,drones,cores),true);
});
