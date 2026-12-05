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
