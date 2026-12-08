// Holds observed action presses until an actual fixed simulation step consumes them.
// Never synthesize keyboard events or infer physical controller layouts.
export function combatBuffer(buttons, count=2) {
  const pulses=Array.from({length:count},()=>new Set());
  const previous=Array.from({length:count},()=>new Set());
  return {
    press(slot, action){if(pulses[slot]&&buttons.includes(action))pulses[slot].add(action);},
    clear(){for(const q of [...pulses,...previous])q.clear();},
    consume(slot, input){
      const q=pulses[slot],old=previous[slot];
      if(!q)return input;
      const result={...input};
      for(const action of buttons){
        // A queued press after the last tick held the same button must receive
        // a release tick first, otherwise the simulation cannot see a new edge.
        if(q.has(action)&&old.has(action)){result[action]=false;old.delete(action);continue;}
        result[action]=!!(input[action]||q.has(action));
        q.delete(action);
        if(result[action])old.add(action);else old.delete(action);
      }
      return result;
    }
  };
}
