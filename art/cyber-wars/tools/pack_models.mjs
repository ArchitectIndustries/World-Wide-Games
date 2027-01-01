// Quantize and meshopt-compress Blender GLBs for the web. node pack_models.mjs <in dir> <out dir> <names...>
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup,prune,weld,quantize,resample,meshopt,textureCompress} from '@gltf-transform/functions';
import {MeshoptEncoder} from 'meshoptimizer';
import sharp from 'sharp';
import {writeFileSync} from 'node:fs';
const [src,dst,...names]=process.argv.slice(2),io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder});await MeshoptEncoder.ready;
for(const n of names){
 const d=await io.read(`${src}/${n}.glb`);
 for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives()){
  const c=p.getAttribute('COLOR_0');
  if(c){const a=new Uint8Array(c.getCount()*4),v=[];for(let i=0;i<c.getCount();i++){c.getElement(i,v);for(let k=0;k<4;k++)a[i*4+k]=k<3?Math.round(v[k]*255):255;}c.setArray(a).setType('VEC4').setNormalized(true);}
  for(const s of p.listSemantics())if(/^COLOR_[1-9]|^TEXCOORD_[1-9]|^TANGENT/.test(s))p.setAttribute(s,null);
 }
 await d.transform(resample(),dedup({propertyTypes:['Accessor','Texture']}),weld(),prune({keepLeaves:true,keepAttributes:true}),textureCompress({encoder:sharp,targetFormat:'webp',resize:[1536,1536],quality:84,effort:5}),quantize({quantizePosition:14,quantizeNormal:10,quantizeTexcoord:12,quantizationVolume:'mesh'}),meshopt({encoder:MeshoptEncoder,level:'high',quantizePosition:14,quantizeNormal:10,quantizeTexcoord:12,quantizationVolume:'mesh'}));
 const out=await io.writeBinary(d);writeFileSync(`${dst}/${n}.glb`,out);
 let t=0;for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())t+=p.getIndices().getCount()/3;
 console.log(n,t,'tris',(out.length/1e6).toFixed(2),'MB',d.getRoot().listAnimations().map(a=>a.getName()).join(','));
}
