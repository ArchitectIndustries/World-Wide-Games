'use strict';
// Fixed-size canvases were stretched by CSS, so they looked blurry on large and
// high-density screens. wwg-hidpi.js must add pixels without changing what the
// game sees: same width/height, same coordinates, same picture after a resize.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),test=require('node:test'),vm=require('node:vm');
const root=path.resolve(__dirname,'..','..'),source=fs.readFileSync(path.join(root,'assets/wwg-hidpi.js'),'utf8');
const games=['ashen-covenant','astral-menagerie','blast-borough','chronofold-courier','echofall-caverns','fluxward-conclave','frostline-rescue','hushwave-operator','ironlight-breach','kiteglass-drift','neon-serpent','neon-stack','polyforge-studio','pulse-maze','rift-relay','rune-depths','steel-rebellion','stormwake-rescue','strata-cipher','vanta-frontline','vector-shatter','velocity-wilds','verdant-echoes'];

function boot({width=960,height=540,css=[1440,810],dpr=1,search='',autoSized=false}={}){
  class HTMLCanvasElement{
    constructor(w,h){this._w=w;this._h=h;this._c=new CanvasRenderingContext2D(this)}
    get width(){return this._w}set width(v){this._w=v;this._c.reset()}
    get height(){return this._h}set height(v){this._h=v;this._c.reset()}
    getContext(){return this._c}
    getBoundingClientRect(){const [w,h]=autoSized?[this._w,this._h]:view.css;return {width:w,height:h}}
  }
  class CanvasRenderingContext2D{
    constructor(c){this.canvas=c;this.copies=0;this.reset()}
    reset(){this.m=[1,0,0,1,0,0];this.fillStyle='#000';this.lineWidth=1;this._blur=0}
    setTransform(...m){this.m=m}resetTransform(){this.m=[1,0,0,1,0,0]}drawImage(){this.copies++}
    get shadowBlur(){return this._blur}set shadowBlur(v){this._blur=v}
  }
  const view={css},canvas=new HTMLCanvasElement(width,height),observers=[];
  const box={HTMLCanvasElement,CanvasRenderingContext2D,URLSearchParams,Math,Object,Number,location:{search},devicePixelRatio:dpr,addEventListener(){},
    document:{currentScript:{dataset:{canvas:'#c'}},querySelector:()=>canvas,createElement:()=>new HTMLCanvasElement(1,1)},
    ResizeObserver:class{constructor(f){observers.push(f)}observe(){}}};
  box.window=box;vm.runInNewContext(source,box);
  return {canvas,ctx:canvas.getContext('2d'),pixels:()=>[canvas._w,canvas._h],resize(next){view.css=next;observers.forEach(f=>f())}};
}

for(const id of games)test(`${id} loads the sharp canvas helper before its game code`,()=>{
  const html=fs.readFileSync(path.join(root,'games',id,'index.html'),'utf8');
  const tag=html.match(/<script src="\.\.\/\.\.\/assets\/wwg-hidpi\.js" data-canvas="#([\w-]+)"><\/script>/);
  assert.ok(tag,'helper is included');
  const canvas=html.search(new RegExp(`<canvas[^>]*id="${tag[1]}"`));
  assert.ok(canvas>=0&&canvas<tag.index,'the canvas exists before the helper runs');
  assert.ok(!html.slice(canvas,tag.index).includes('<script'),'no game script runs first');
});
test('adds pixels while the game keeps its own size and coordinates',()=>{
  const {canvas,ctx,pixels}=boot();
  assert.deepEqual([canvas.width,canvas.height],[960,540]);
  assert.deepEqual(pixels(),[1440,810]);
  assert.deepEqual(Array.from(ctx.m),[1.5,0,0,1.5,0,0]);
  ctx.setTransform(1,0,0,1,10,20);assert.deepEqual(Array.from(ctx.m),[1.5,0,0,1.5,15,30]);
  ctx.resetTransform();assert.deepEqual(Array.from(ctx.m),[1.5,0,0,1.5,0,0]);
  ctx.shadowBlur=12;assert.equal(ctx._blur,18);assert.equal(ctx.shadowBlur,12);
});
test('keeps the picture and drawing style when the window changes size',()=>{
  const {ctx,pixels,resize}=boot();ctx.fillStyle='#abc';ctx.lineWidth=4;ctx.shadowBlur=10;const before=ctx.copies;
  resize([960,540]);
  assert.deepEqual(pixels(),[960,540]);assert.equal(ctx.copies,before+1);
  assert.equal(ctx.fillStyle,'#abc');assert.equal(ctx.lineWidth,4);assert.equal(ctx._blur,10);
});
test('a game that sets canvas.width still gets a clean, scaled canvas',()=>{
  const {canvas,ctx,pixels}=boot();canvas.width=960;
  assert.equal(canvas.width,960);assert.deepEqual(pixels(),[1440,810]);assert.deepEqual(Array.from(ctx.m),[1.5,0,0,1.5,0,0]);
});
test('limits the pixel count and never drops below the original size',()=>{
  const [w,h]=boot({css:[1920,1080],dpr:3}).pixels();assert.ok(w*h<=2.41e6&&w<=1920,`${w}x${h}`);
  assert.deepEqual(boot({css:[320,180]}).pixels(),[960,540]);
});
test('leaves classic quality and self-sizing canvases alone',()=>{
  assert.deepEqual(boot({search:'?quality=classic'}).pixels(),[960,540]);
  assert.deepEqual(boot({autoSized:true,dpr:2}).pixels(),[960,540]);
});
