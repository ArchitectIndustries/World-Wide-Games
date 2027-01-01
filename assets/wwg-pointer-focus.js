// After a mouse or touch press on a run control (Start, Pause, Restart, Reset),
// the browser leaves keyboard focus on that button. The next Space then presses
// it again and wipes the run, or game keys are ignored while it has focus.
// Hand the keyboard back to the game. Keyboard activation keeps native focus,
// and a handler that moved focus elsewhere (for example a dialog) is respected.
(()=>{
  const RUN_CONTROL=/start|begin|launch|pause|resume|retry|reset/i; // "restart" included
  let pressed=null;
  const buttonOf=e=>e.target?.closest?.('button')||null;
  addEventListener('pointerdown',e=>{pressed=buttonOf(e)},true);
  addEventListener('keydown',()=>{pressed=null},true);
  addEventListener('click',e=>{
    const button=buttonOf(e),byPointer=button&&button===pressed;
    pressed=null;
    if(byPointer&&RUN_CONTROL.test(button.id)&&document.activeElement===button)button.blur();
  });
})();
