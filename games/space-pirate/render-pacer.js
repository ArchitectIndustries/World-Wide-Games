// Preserve fractional display intervals; never render a backlog of missed frames.
export function renderPacer() {
 let deadline=null,last=null,interval=null;
 return {
  reset(){deadline=last=interval=null},
  tick(now,hz){
   const period=1000/hz;
   if(deadline===null||interval!==period||now<last){
    deadline=now+period;last=now;interval=period;return 0;
   }
   // Tiny tolerance only for floating-point boundary roundoff, not a frame allowance.
   const epsilon=1e-6;
   if(now+epsilon<deadline)return null;
   deadline+=(Math.floor((now+epsilon-deadline)/period)+1)*period;
   const elapsed=Math.min(.1,Math.max(0,(now-last)/1000));
   last=now;return elapsed;
  }
 };
}
