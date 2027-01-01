// Sharp rendering for games written against a fixed-size canvas (for example
// 960x540). The game keeps its own coordinates: canvas.width/height, pointer
// maths and drawing calls are unchanged. Only the pixels behind the canvas grow
// to match the displayed size, up to 2x and a bounded pixel count.
// Usage, after the canvas and before the game: <script src="…/wwg-hidpi.js" data-canvas="#c"></script>
(()=>{
  const MAX_SCALE=2,MAX_PIXELS=2.4e6;
  const canvas=document.querySelector(document.currentScript?.dataset.canvas||'canvas');
  if(!canvas||typeof ResizeObserver!=='function'||new URLSearchParams(location.search).get('quality')==='classic')return;
  const native={};for(const k of ['width','height'])native[k]=Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype,k);
  let W=canvas.width,H=canvas.height,scale=1,disabled=false;
  const ctx=canvas.getContext('2d');if(!ctx||!W||!H)return;
  const proto=CanvasRenderingContext2D.prototype,base=proto.setTransform;
  const blur=Object.getOwnPropertyDescriptor(proto,'shadowBlur');
  const KEPT=['fillStyle','strokeStyle','font','textAlign','textBaseline','lineWidth','lineCap','lineJoin','globalAlpha','globalCompositeOperation','imageSmoothingEnabled','shadowColor'];
  // Sizes are rounded to whole pixels, so each axis uses its exact ratio.
  const ratio=()=>[native.width.get.call(canvas)/W,native.height.get.call(canvas)/H];
  ctx.setTransform=(a=1,b=0,c=0,d=1,e=0,f=0)=>{
    if(a&&typeof a==='object')({a=1,b=0,c=0,d=1,e=0,f=0}=a);
    const [x,y]=ratio();base.call(ctx,a*x,b*y,c*x,d*y,e*x,f*y);
  };
  ctx.resetTransform=()=>ctx.setTransform();
  // Canvas shadows ignore the transform; scale them so glows keep their size.
  Object.defineProperty(ctx,'shadowBlur',{configurable:true,get:()=>blur.get.call(ctx)/scale,set:v=>blur.set.call(ctx,v*scale)});
  function store(next){
    const w=Math.round(W*next),h=Math.round(H*next);
    if(w===native.width.get.call(canvas)&&h===native.height.get.call(canvas)){scale=next;return}
    // Keep the current picture for games that only redraw after a move.
    const copy=document.createElement('canvas');copy.width=native.width.get.call(canvas);copy.height=native.height.get.call(canvas);
    copy.getContext('2d').drawImage(canvas,0,0);
    const kept=KEPT.map(k=>ctx[k]),glow=ctx.shadowBlur;
    native.width.set.call(canvas,w);native.height.set.call(canvas,h);scale=next;
    ctx.drawImage(copy,0,0,w,h);
    KEPT.forEach((k,i)=>{ctx[k]=kept[i]});ctx.shadowBlur=glow;ctx.setTransform();
  }
  function fit(){
    if(disabled)return;
    const r=canvas.getBoundingClientRect();if(!(r.width>1&&r.height>1))return;
    const want=Math.min(r.width/W,r.height/H)*(window.devicePixelRatio||1);
    const next=Math.max(1,Math.min(MAX_SCALE,Math.sqrt(MAX_PIXELS/(W*H)),Math.ceil(want*20)/20));
    if(Math.abs(next-scale)<.03)return;
    store(next);
    // A canvas without a CSS size would grow with its buffer. Leave those alone.
    const after=canvas.getBoundingClientRect();
    if(Math.abs(after.width-r.width)>1.5||Math.abs(after.height-r.height)>1.5){store(1);disabled=true}
  }
  for(const [k,assign] of [['width',v=>{W=v}],['height',v=>{H=v}]])Object.defineProperty(canvas,k,{configurable:true,
    get:()=>k==='width'?W:H,
    set(v){assign(Math.max(1,Math.floor(Number(v)||0)));native.width.set.call(canvas,W);native.height.set.call(canvas,H);scale=1;fit();ctx.setTransform()}});
  fit();new ResizeObserver(fit).observe(canvas);addEventListener('resize',fit);
})();
