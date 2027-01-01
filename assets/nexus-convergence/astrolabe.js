// The Archive · Orrery floor. Albedo and packed material channels share the
// same planar projection. All dimensions below are in simulation metres.
import * as T from 'three';
const tau = Math.PI*2;
export function randomSeries(seed) {
  return () => (seed = Math.imul(1664525,seed)+1013904223 >>> 0)/4294967296;
}
function canvas(n) {
  const c=document.createElement('canvas');
  c.width=c.height=n;
  return c.getContext('2d',{willReadFrequently:true});
}
function texture(c,color=false) {
  const t=new T.CanvasTexture(c.canvas);
  if(color)t.colorSpace=T.SRGBColorSpace;
  t.anisotropy=4;
  return t;
}
export function courtMaterial(tier) {
  const low=tier==='low',n=low?768:tier==='high'?2048:1280;
  const ink=canvas(n),rand=randomSeries(472);
  ink.translate(n/2,n/2);
  ink.scale(n/30,n/30);
  ink.fillStyle='#182939';ink.fillRect(-15,-15,30,30);
  function path(points,stroke,width,fill) {
    ink.beginPath();
    for(const [x,y] of points)ink.lineTo(x,y);
    if(fill){ink.closePath();ink.fillStyle=fill;ink.fill();}
    if(stroke){ink.strokeStyle=stroke;ink.lineWidth=width;ink.stroke();}
  }
  const brass='#ba945c',light='#ecc988',cut='#162833',slate='#36505c';
  function band(r,w,col,a=0,b=tau){
    ink.beginPath(); ink.arc(0,0,r,a,b);ink.lineWidth=w;ink.strokeStyle=col;ink.stroke();
  }
  // Staggered radial voussoirs, dark joints and a worn chamfer.
  let inner=0;
  for(const [outer,count] of [[1.6,8],[3.25,16],[5.7,24],[8.2,32],[9,36],[11.45,36],[13.8,48],[15,48]]){
    const step=tau/count,off=rand()*step;
    for(let j=0;j<count;j++){
      const angle=off+j*step,bright=outer<9&&outer>8.2?24:outer<14?34:21;
      band((outer+inner)/2,outer-inner-.02,'hsl('+(194+rand()*13)+',19%,'+(bright+rand()*5)+'%)',angle+.002,angle+step-.002);
      ink.save();ink.rotate(angle);
      path([[inner,.028],[outer,.028]],'#819297',.012);
      ink.restore();
    }
    band(outer-.03,.018,'#869298');inner=outer;
  }
  for(const [r,w] of [[1.52,.07],[1.65,.035],[3.2,.04],[5.7,.04],[8.18,.09],[8.32,.022],[8.9,.02],[9,.075],[13.84,.055],[14.25,.12],[14.67,.03]])band(r,w,brass);
  for(let i=0;i<16;i++){
    ink.rotate(tau/16);
    const length=i%2?4.65:7.75;
    path([[.5,0],[1.56,-.51],[length,0],[1.56,.51],[.5,0]],brass,.047,slate);
    path([[1.56,0],[1.56,-.42],[length-.42,0]],null,0,'#a28255');
    path([[1.56,0],[1.56,.42],[length-.42,0]],null,0,'#564836');
    if(!(i%2)){
      path([[7.5,0],[8.6,-.59],[9.7,0],[8.6,.59],[7.5,0]],light,.045,cut);
      path([[8,0],[8.6,-.29],[9.2,0],[8.6,.29]],null,0,brass);
      path([[9.8,0],[13.8,0]],brass,.038);
      for(const s of [-1,1])path([[10,s*.15],[12.9,s*.15],[13.8,s*1.05]],brass,.026);
    }
    band(5.85,.029,brass,.06,.33);
    for(let j=0;j<15;j++){
      ink.rotate(tau/240);
      if(i%2||j>2&&j<11)path([[8.41,0],[j%3===0?8.82:8.62,0]],light,.041);
      path([[14.45,0],[14.6,0]],brass,.055);
    }
    ink.rotate(-tau/16);
  }
  band(.77,1.49,cut);band(.72,.05,light);band(.42,.18,brass);
  // Fine strata, embedded mineral flecks and a baked perimeter occlusion falloff.
  const img=ink.getImageData(0,0,n,n),d=img.data;
  const orm=low?null:new Uint8Array(n*n*4),height=low?null:new Uint8Array(n*n);
  const grain=new Float32Array(256*256).map(()=>rand()-.5);
  function noise(x,y){
    const i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j,a=(i&255),b=((i+1)&255),h=(j&255)*256,k=((j+1)&255)*256;
    return ((1-u)*grain[h+a]+u*grain[h+b])*(1-v)+((1-u)*grain[k+a]+u*grain[k+b])*v;
  }
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const p=y*n+x,i=4*p,u=x*160/n,v=y*160/n;
    const metal=d[i]>d[i+2],seam=d[i]<33;
    const warp=noise(u*.2,v*.2),smoke=noise(u*.42,v+warp*4),f=rand();
    const wear=warp*18+smoke*12+(f-.5)*13+(Math.abs(smoke)<.015?9:0);
    const occlusion=Math.min(1,1.52-((x/n-.5)**2+(y/n-.5)**2)*3.3);
    for(let k=0;k<3;k++)d[i+k]=Math.max(0,Math.min(255,(d[i+k]+wear)*(low?occlusion:1)));
    if(low)continue;
    height[p]=(seam?45:metal?150:127)+wear*.38;
    orm[i]=(seam?165:255)*occlusion;
    orm[i+1]=(metal?78:143)+wear*1.25;
    orm[i+2]=metal?192:7;orm[i+3]=255;
  }
  ink.putImageData(img,0,0);
  const map=texture(ink,true);
  if(low)return new T.MeshStandardMaterial({map,roughness:.72});
  const normals=new Uint8ClampedArray(orm.length);
  for(let p=n;p<height.length-n;p++){
    normals[4*p]=128+height[p-1]-height[p+1];
    normals[4*p+1]=128+height[p+n]-height[p-n];
    normals[4*p+2]=normals[4*p+3]=255;
  }
  const data=a=>{
    const t=new T.DataTexture(a,n,n);t.flipY=true;t.generateMipmaps=true;
    t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=4;t.needsUpdate=true;return t;
  };
  const packed=data(orm);
  return new T.MeshStandardMaterial({map,roughnessMap:packed,roughness:1,metalnessMap:packed,metalness:1,
    normalMap:data(new Uint8Array(normals.buffer)),normalScale:new T.Vector2(.48,.48),aoMap:packed});
}

// Static panoramic skylights and lanterns, prefiltered once by Three's PMREM.
export function galleryProbe() {
  const g=canvas(512);g.canvas.height=256;
  const sky=g.createLinearGradient(0,0,0,256);
  ['#a6cce6','#678297','#1f3148','#0c151b','#354353'].forEach((c,i)=>sky.addColorStop(i/4,c));
  g.fillStyle=sky;g.fillRect(0,0,512,256);
  for(let i=0;i<24;i++){
    g.fillStyle=i%3?'#ffcc87':'#f9ffff';
    g.fillRect(9+i*21,44,i%3?3:11,77);
  }
  const t=texture(g,true);t.mapping=T.EquirectangularReflectionMapping;return t;
}
