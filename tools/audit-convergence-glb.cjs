'use strict';
// Independent static GLB check. Does not render, detect visual clipping, or replace artist review.
const fs=require('node:fs'),path=require('node:path');
function auditGlb(bytes,id){
  const errors=[],warnings=[],parts=[],clips=[],ok=(v,m)=>{if(!v)errors.push(m)};
  const expected=['Idle','Run','Jump','Fall','Land','Dash','Light1','Light2','Light3','Heavy','Special','AirAttack','Guard','Hit','Knockdown','GetUp','Pickup','Carry','Throw','Transform','AscIdle','Victory','KO'];
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),u=p=>d.getUint32(p,true);
  if(bytes.length<28||u(0)!==0x46546c67||u(4)!==2||u(8)!==bytes.length||u(16)!==0x4e4f534a)throw Error('Invalid GLB header');
  const bp=20+u(12);if(bp+8>bytes.length||u(bp+4)!==0x004e4942||bp+8+u(bp)!==bytes.length)throw Error('Invalid GLB chunks');
  const decode=a=>{let str='';for(let i=0;i<a.length;i+=16384)str+=String.fromCharCode(...a.subarray(i,i+16384));return decodeURIComponent(str.replace(/[\x80-\xff%]/g,c=>'%'+c.charCodeAt(0).toString(16).padStart(2,'0')))};
  const g=JSON.parse(decode(bytes.subarray(20,bp))),bin=bp+8,bl=u(bp);
  ok(bytes.length<4*1024*1024,'Exceeds 4 MiB limit');
  ok(g.buffers?.length===1&&!g.buffers[0].uri&&g.buffers[0].byteLength<=bl,'Nonembedded or invalid buffer');
  const a=g.accessors||[],v=g.bufferViews||[],n=g.nodes||[],m=g.meshes||[],s=g.skins||[],an=g.animations||[];
  for(const [i,b] of v.entries())ok(b.buffer===0&&Number.isInteger(b.byteLength)&&b.byteLength>=0&&(b.byteOffset||0)>=0&&(b.byteOffset||0)+b.byteLength<=bl,'Invalid bufferView '+i);
  const ct={5120:[1,'getInt8',127],5121:[1,'getUint8',255],5122:[2,'getInt16',32767],5123:[2,'getUint16',65535],5125:[4,'getUint32',4294967295],5126:[4,'getFloat32',1]},w={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT2:4,MAT3:9,MAT4:16},cache=new Map();
  function stream(vi,off,ctype,count,width,strided,normalized){const b=v[vi],t=ct[ctype];if(!b||!t||b.buffer!==0||!Number.isInteger(count)||count<0)throw Error('Invalid accessor stream');const [sz,get,denom]=t,st=strided?(b.byteStride||sz*width):sz*width,start=(b.byteOffset||0)+off,end=count?((count-1)*st+sz*width):0;if(!Number.isInteger(off)||off<0||st<sz*width||off+end>b.byteLength||start<0||start+end>bl)throw Error('Accessor outside bufferView');const out=new Float64Array(count*width);for(let k=0;k<count;k++)for(let c=0;c<width;c++){let x=d[get](bin+start+k*st+c*sz,true);if(normalized&&ctype!==5126)x=Math.max(-1,x/denom);out[k*width+c]=x}return out}
  function read(i){if(cache.has(i))return cache.get(i);const b=a[i],width=w[b?.type];if(!b||!width||!ct[b.componentType]||!Number.isInteger(b.count)||b.count<1||b.count*width>10000000)throw Error('Invalid accessor '+i);if(['MAT2','MAT3'].includes(b.type)&&ct[b.componentType][0]<4)throw Error('Unsupported padded matrix accessor');const out=b.bufferView===undefined?new Float64Array(b.count*width):stream(b.bufferView,b.byteOffset||0,b.componentType,b.count,width,true,b.normalized);if(b.sparse){const z=b.sparse;if(![5121,5123,5125].includes(z.indices.componentType)||z.count<1||z.count>b.count)throw Error('Bad sparse count');const ix=stream(z.indices.bufferView,z.indices.byteOffset||0,z.indices.componentType,z.count,1,false,false),vv=stream(z.values.bufferView,z.values.byteOffset||0,b.componentType,z.count,width,false,b.normalized);let prev=-1;for(let k=0;k<ix.length;k++){if(ix[k]<=prev||ix[k]>=b.count)throw Error('Bad sparse index');prev=ix[k];out.set(vv.subarray(k*width,(k+1)*width),ix[k]*width)}}ok(!out.some(x=>!Number.isFinite(x)),'Nonfinite accessor '+i);cache.set(i,out);return out}
  let weighted=0,badWeights=0,badJoints=0,triangles=0,vertices=0,channels=0,keyframes=0;
  for(const [i,skin] of s.entries()){ok(skin.joints?.length&&new Set(skin.joints).size===skin.joints.length&&skin.joints.every(k=>n[k]),'Invalid skin joints '+i);if(skin.inverseBindMatrices!==undefined){const b=a[skin.inverseBindMatrices];ok(b?.type==='MAT4'&&b.count===skin.joints.length,'Invalid bind matrices '+i);read(skin.inverseBindMatrices)}}
  for(const node of n){if(node.mesh===undefined)continue;const mesh=m[node.mesh],skin=s[node.skin];if(!mesh)throw Error('Missing mesh');const name=node.name||mesh.name,part={name,triangles:0,vertices:0,weightErrors:0,jointErrors:0,morphs:mesh.extras?.targetNames||[],skinned:!!skin},jointWeights=new Map();
    for(const p of mesh.primitives){if(p.extensions?.KHR_draco_mesh_compression||p.extensions?.EXT_meshopt_compression)throw Error('Compressed primitive unsupported by this audit');const pa=a[p.attributes?.POSITION];if(pa?.type!=='VEC3')throw Error('Invalid POSITION '+name);read(p.attributes.POSITION);part.vertices+=pa.count;vertices+=pa.count;
      for(const k of ['NORMAL','TEXCOORD_0'])if(p.attributes[k]!==undefined){ok(a[p.attributes[k]].count===pa.count,k+' count '+name);read(p.attributes[k])}
      const ix=p.indices===undefined?null:read(p.indices);if(ix)ok(!ix.some(k=>!Number.isInteger(k)||k<0||k>=pa.count),'Index out of range '+name);
      if((p.mode??4)===4){const c=ix?.length??pa.count;ok(c%3===0,'Invalid triangle count '+name);part.triangles+=Math.floor(c/3);triangles+=Math.floor(c/3)}
      for(const target of p.targets||[])for(const k of Object.values(target)){ok(a[k]?.count===pa.count,'Morph count '+name);read(k)}
      if(!skin)continue;const sets=Object.keys(p.attributes).filter(k=>/^JOINTS_\d+$/.test(k)).sort();if(!sets.length){errors.push('Missing skin attributes '+name);continue}
      const pairs=sets.map(k=>{const ji=p.attributes[k],wi=p.attributes['WEIGHTS_'+k.split('_')[1]];ok(a[ji]?.type==='VEC4'&&a[wi]?.type==='VEC4'&&a[ji]?.count===pa.count&&a[wi]?.count===pa.count,'Invalid skin layout '+name);return [read(ji),read(wi)]});
      for(let i=0;i<pa.count;i++){let sum=0,bw=false,bj=false;for(const [jj,ww] of pairs)for(let k=0;k<4;k++){const x=jj[i*4+k],q=ww[i*4+k];sum+=q;if(!Number.isFinite(q)||q<0||q>1.001)bw=true;if(!Number.isInteger(x)||x<0||x>=skin.joints.length)bj=true;else if(q>0){const bone=n[skin.joints[x]]?.name||String(x);jointWeights.set(bone,(jointWeights.get(bone)||0)+q)}}weighted++;if(bw||Math.abs(sum-1)>.002){badWeights++;part.weightErrors++}if(bj){badJoints++;part.jointErrors++}}
    }
    if(part.weightErrors)errors.push(name+': '+part.weightErrors+' invalid weight sums');if(part.jointErrors)errors.push(name+': '+part.jointErrors+' invalid joint indices');
    part.topBones=[...jointWeights].sort((a,b)=>b[1]-a[1]).slice(0,4).map(([bone,q])=>({bone,share:+(q/Math.max(1,part.vertices)*100).toFixed(1)}));parts.push(part);
  }
  ok(parts.some(p=>p.skinned),'Missing skinned mesh');ok(parts.some(p=>/Ascendant/.test(p.name)),'Missing Ascendant mesh');
  const names=an.map(x=>x.name);ok(names.length===23&&new Set(names).size===23&&expected.every(x=>names.includes(x)),'Exact 23 action contract');
  for(const clip of an){const before=errors.length,seen=new Set();let duration=0,morphChannels=0;for(const ch of clip.channels||[]){channels++;const t=ch.target||{},sam=clip.samplers?.[ch.sampler],node=n[t.node];if(!sam||!node||!['translation','rotation','scale','weights'].includes(t.path)){errors.push(clip.name+': invalid channel');continue}
      const key=t.node+':'+t.path;ok(!seen.has(key),clip.name+': duplicate target '+key);seen.add(key);const input=a[sam.input],output=a[sam.output],times=read(sam.input),values=read(sam.output);keyframes+=times.length;ok(input.type==='SCALAR'&&input.componentType===5126,clip.name+': time accessor');ok(!times.some((q,k)=>q<0||(k>0&&q<=times[k-1])),clip.name+': nonincreasing/negative time');duration=Math.max(duration,times.at(-1)||0);
      const it=sam.interpolation||'LINEAR',factor=it==='CUBICSPLINE'?3:1;ok(['LINEAR','STEP','CUBICSPLINE'].includes(it),clip.name+': unsupported interpolation');
      if(t.path==='weights'){morphChannels++;const count=m[node.mesh]?.primitives?.[0]?.targets?.length||0;ok(count>0&&values.length===input.count*count*factor,clip.name+': morph channel layout')}
      else {const width=t.path==='rotation'?4:3;ok(output.type===(width===4?'VEC4':'VEC3')&&output.count===input.count*factor,clip.name+': output layout');if(width===4){let bad=false;for(let k=0;k<input.count;k++){const offset=(k*factor+(factor===3?1:0))*4;if(Math.abs(Math.hypot(...values.subarray(offset,offset+4))-1)>.01){bad=true;break}}ok(!bad,clip.name+': nonunit quaternion')}}
    }ok(duration>0,clip.name+': zero duration');clips.push({name:clip.name,duration:+duration.toFixed(3),channels:clip.channels?.length||0,morphChannels,passed:before===errors.length})}
  for(const [i,img] of (g.images||[]).entries())ok(img.bufferView!==undefined&&v[img.bufferView]&&img.mimeType&&!img.uri,'Nonembedded image '+i);
  if(!parts.some(p=>/_Body$/.test(p.name)))warnings.push('No separated _Body node (pre-split art can be valid)');
  return {id,bytes:bytes.length,triangles,vertices,weighted,badWeights,badJoints,joints:s.map(s=>s.joints.length),parts,clips,channels,keyframes,images:g.images?.length||0,errors,warnings};
}
const ids=["arcanon","raijin-kade","colt-vesper","aegis-9","hex-volt","embermaw","nexis","xylar-voss"];
if(require.main===module){const root=process.argv[2]||path.resolve(__dirname,'../assets/nexus-convergence');const results=ids.map(id=>{try{return auditGlb(fs.readFileSync(path.join(root,id+'.glb')),id)}catch(e){return {id,errors:[String(e)]}}});console.log(JSON.stringify(results,null,2));process.exitCode=results.some(r=>r.errors.length)?1:0;}
module.exports={auditGlb};
