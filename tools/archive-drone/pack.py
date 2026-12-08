"""Portable, uncompressed GLB from the exact Archive drone mesh recipe.
Not the native Blender host export. The mesh/material recipe is original AI-assisted Architect Industries art.
"""
from pathlib import Path
import json,math,struct,sys
source=Path(sys.argv[1]); output=Path(sys.argv[2])
spec=json.loads(source.read_text())["meshes"]
pivot=float(sys.argv[3]) if len(sys.argv)>3 else 1.36
data=bytearray(); views=[]; access=[]; materials=[]; meshes=[]; nodes=[]
def vectors(a, bounds=False):
 off=len(data)
 for x,y,z in a:data.extend(struct.pack('<3f',x,y,z))
 views.append(dict(buffer=0,byteOffset=off,byteLength=len(data)-off,target=34962))
 item=dict(bufferView=len(views)-1,componentType=5126,type="VEC3",count=len(a))
 if bounds:item.update(min=[min(row[i] for row in a) for i in range(3)],max=[max(row[i] for row in a) for i in range(3)])
 access.append(item); return len(access)-1
def unit_normal(a,b,c):
 x,y,z=(b[i]-a[i] for i in range(3)); u,v,w=(c[i]-a[i] for i in range(3))
 n=(y*w-z*v,z*u-x*w,x*v-y*u); scale=math.sqrt(sum(q*q for q in n))
 return tuple(q/scale for q in n) if scale>1e-10 else None
for k,part in enumerate(spec):
 ps=[(x,z-pivot,-y) for x,y,z in part["vertices"]]
 out=[]; normals=[]
 for face in part["faces"]:
  for j in range(1,len(face)-1):
   tri=[ps[face[x]] for x in (0,j,j+1)]
   n=unit_normal(*tri)
   if n is not None:out.extend(tri);normals.extend([n]*3)
 p=vectors(out,True); n=vectors(normals)
 mat=part["material"]; obj=dict(name=mat["name"],pbrMetallicRoughness=dict(baseColorFactor=mat["color"],metallicFactor=mat["metallic"],roughnessFactor=mat["roughness"]),doubleSided=True)
 if part["name"]=="Sentinel_Core_and_Glyphs":obj["emissiveFactor"]=[.32,.105,.015]
 materials.append(obj)
 meshes.append(dict(name=part["name"],primitives=[dict(attributes=dict(POSITION=p,NORMAL=n),material=k)]))
 nodes.append(dict(name=part["name"],mesh=k))
j=dict(asset=dict(version="2.0",generator="Architect Industries portable mesh export from original Blender authoring recipe"),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=materials,accessors=access,bufferViews=views,buffers=[dict(byteLength=len(data))])
blob=json.dumps(j,separators=(',',':')).encode();blob+=b' '*((-len(blob))%4);data+=b'\0'*((-len(data))%4)
result=struct.pack('<4sII',b'glTF',2,12+len(blob)+len(data)+16)+struct.pack('<I4s',len(blob),b'JSON')+blob+struct.pack('<I4s',len(data),b'BIN\0')+data
output.write_bytes(result)
print(len(result),len(meshes),sum(a["count"]//3 for a in access[::2]))
