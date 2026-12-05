(function(root) {
  'use strict';
  const arrows = ['↑','↗','→','↘','↓','↙','←','↖'];
  const directions = ['ahead','ahead right','right','behind right','behind','behind left','left','ahead left'];

  function course(player, yaw, cores, station, stationOnline, exit) {
    let target = station, label = 'Uplink station';
    let closest = Infinity;
    for (const core of cores) {
      if (core.got) continue;
      const distance = Math.hypot(core.x-player.x,core.z-player.z);
      if (distance < closest) {
        closest = distance;
        target = core;
        label = core.x < 0 ? 'West relay' : 'East relay';
      }
    }
    if (stationOnline) {
      target = {x:exit[0],z:exit[1]};
      label = 'South extraction';
    }
    const dx = target.x-player.x, dz = target.z-player.z;
    const meters = Math.round(Math.hypot(dx,dz));
    if (meters===0) return {label, meters, arrow:'◎', direction:'at destination'};
    // Camera forward at zero yaw is -Z. A positive orbit turns it toward -X.
    const octant = Math.round((Math.atan2(dx,-dz)+yaw) / (Math.PI/4));
    const sector = ((octant % 8) + 8) % 8;
    return {label, meters, arrow:arrows[sector], direction:directions[sector]};
  }

  function display(bearing, destination, next) {
    if (bearing.textContent !== next.arrow) {
      bearing.textContent = next.arrow;
      bearing.ariaLabel = next.direction;
    }
    const readout = next.label + ' · ' + next.meters + ' m';
    if (destination.textContent !== readout) destination.textContent = readout;
  }
  root.IronfallNavigation = {course, display};
})(window);
