// Long instructions cover the playfield and the touch buttons on phones. On touch
// screens this tucks a game's help panel behind a "?" button. Desktop is unchanged.
// Usage, after the panel and the game's buttons: <script src="…/wwg-touch-help.js" data-panel=".brand"></script>
(()=>{
  const panel=document.querySelector(document.currentScript?.dataset.panel||'.brand'),touch=matchMedia('(pointer:coarse)');
  if(!panel)return;
  const style=document.createElement('style');
  style.textContent=`.wwg-help-toggle{display:none;position:fixed;z-index:7;width:44px;height:44px;padding:0;border:1px solid #6b8aa8;border-radius:50%;background:#0b1826e6;color:#f8fafc;font:800 18px/1 system-ui,sans-serif;touch-action:manipulation}
.wwg-help-toggle:focus-visible{outline:3px solid #67e8f9;outline-offset:2px}
@media(pointer:coarse){.wwg-help-toggle{display:block}[data-wwg-help="closed"]{display:none!important}
[data-wwg-help="open"]{display:block!important;position:fixed!important;z-index:15!important;inset:60px 12px auto!important;width:auto!important;height:auto!important;max-width:560px!important;max-height:calc(100dvh - 76px)!important;margin:0 auto!important;padding:12px 14px!important;overflow:auto!important;white-space:normal!important;font-size:14px!important;line-height:1.45!important;background:#07101bf7!important;pointer-events:auto!important;touch-action:pan-y!important}}`;
  document.head.append(style);
  if(!panel.id)panel.id='wwgHelpPanel';
  const button=document.createElement('button');
  button.type='button';button.className='wwg-help-toggle';button.textContent='?';
  button.setAttribute('aria-label','Help');button.setAttribute('aria-controls',panel.id);
  function set(open){panel.dataset.wwgHelp=open?'open':'closed';button.setAttribute('aria-expanded',String(open))}
  // Sit in the first spot along either edge that no button or readout uses.
  function place(){
    if(!touch.matches)return;
    const used=[...document.querySelectorAll('button,a,input,select,[role=status],[class*=hud] *,[class*=panel],[class*=objective]')].filter(e=>e!==button&&e!==panel&&!panel.contains(e)&&e.getClientRects().length)
      .map(e=>e.getBoundingClientRect()).filter(r=>r.width*r.height<innerWidth*innerHeight*.4);
    for(let top=60;top<innerHeight-52;top+=8)for(const left of [innerWidth-52,8]){
      if(used.some(r=>r.left<left+50&&r.right>left-6&&r.top<top+50&&r.bottom>top-6))continue;
      button.style.left=left+'px';button.style.top=top+'px';return;
    }
  }
  button.addEventListener('click',e=>{set(panel.dataset.wwgHelp!=='open');if(e.detail)button.blur()});
  panel.addEventListener('click',()=>{if(touch.matches)set(false)});
  // Reading help must not also fire, steer or select behind it.
  for(const type of ['pointerdown','pointerup','touchstart','touchend','click'])for(const e of [button,panel])e.addEventListener(type,x=>x.stopPropagation(),{passive:true});
  document.body.append(button);set(false);place();
  addEventListener('load',place);addEventListener('resize',place);addEventListener('pointerup',()=>setTimeout(place,80));
})();
