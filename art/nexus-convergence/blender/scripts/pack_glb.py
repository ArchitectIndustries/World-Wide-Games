"""Shrink a static Blender GLB for the web with KHR_mesh_quantization (no extra decoder).

python3 pack_glb.py in.glb out.glb
Positions become 16-bit in a per-mesh box, normals 8-bit, colours 8-bit. Meshes whose
shaders read object-space positions (flames, blossom, banners) keep float positions.
"""
import sys, io, json, struct
import numpy as np
from PIL import Image

src, dst = sys.argv[1:3]
b = open(src, 'rb').read()
n = struct.unpack_from('<I', b, 12)[0]
g = json.loads(b[20:20 + n])
raw = memoryview(b)[28 + n:]
DT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
W = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
RAW_POS = ('Flame', 'Blossom', 'Banner', 'Portal', 'Water')


def read(i):
    a = g['accessors'][i]
    v = g['bufferViews'][a['bufferView']]
    w = W[a['type']]
    assert not v.get('byteStride') or v['byteStride'] == np.dtype(DT[a['componentType']]).itemsize * w
    return np.frombuffer(raw, DT[a['componentType']], a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)


out, views, acc = bytearray(), [], []


def put(data, target=None, stride=None):
    while len(out) % 4:
        out.append(0)
    v = {'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data)}
    if target:
        v['target'] = target
    if stride:
        v['byteStride'] = stride
    out.extend(data)
    views.append(v)
    return len(views) - 1


def accessor(arr, ctype, kind, norm=False, pad=0, target=34962, bounds=False):
    d = arr if not pad else np.hstack([arr, np.zeros((len(arr), pad), arr.dtype)])
    d = np.ascontiguousarray(d)
    a = {'bufferView': put(d.tobytes(), target, d.itemsize * d.shape[1] if pad else None), 'componentType': ctype, 'count': len(arr), 'type': kind}
    if norm:
        a['normalized'] = True
    if bounds:
        a['min'], a['max'] = arr.min(0).tolist(), arr.max(0).tolist()
    acc.append(a)
    return len(acc) - 1


for im in g.get('images', []):
    v = g['bufferViews'][im['bufferView']]
    data = bytes(raw[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
    if len(data) > 150000 and not im['name'].endswith('_color'):  # detail maps survive a harder squeeze than colour
        t = io.BytesIO()
        pic = Image.open(io.BytesIO(data)).convert('RGB')
        if im['name'].endswith('_orm'):
            pic = pic.resize((512, 512), Image.LANCZOS)
        pic.save(t, 'WEBP', quality=72, method=6)
        data = t.getvalue()
    im['bufferView'] = put(data)
children = {c for nd in g['nodes'] for c in nd.get('children', [])}
quant = False
for ni, nd in enumerate(g['nodes']):
    if 'mesh' not in nd:
        continue
    m = g['meshes'][nd['mesh']]
    free = ni not in children and not nd.get('children') and not any(k in nd for k in ('translation', 'rotation', 'scale', 'matrix')) and len(m['primitives']) == 1
    for p in m['primitives']:
        at, mat = p['attributes'], g['materials'][p['material']]['name']
        pos = read(at['POSITION']).astype('f4')
        if free and not any(k in mat for k in RAW_POS):
            lo, hi = pos.min(0), pos.max(0)
            c, s = (lo + hi) / 2, float((hi - lo).max() / 2) or 1
            q = np.clip(np.round((pos - c) / s * 32767), -32767, 32767).astype('<i2')
            at['POSITION'] = accessor(q, 5122, 'VEC3', True, 1, bounds=True)
            nd['translation'], nd['scale'] = c.tolist(), [s] * 3
        else:
            at['POSITION'] = accessor(pos, 5126, 'VEC3', bounds=True)
        at['NORMAL'] = accessor(np.round(read(at['NORMAL']) * 127).astype('i1'), 5120, 'VEC3', True, 1)
        if 'TEXCOORD_0' in at:
            if 'Texture' in json.dumps(g['materials'][p['material']]) or any(k in mat for k in ('Energy', 'Flame', 'Portal', 'Water')):
                at['TEXCOORD_0'] = accessor(read(at['TEXCOORD_0']), 5126, 'VEC2')
            else:
                del at['TEXCOORD_0']
        if 'COLOR_0' in at:
            a = g['accessors'][at['COLOR_0']]
            c = read(at['COLOR_0']).astype('f8')
            k = {5126: 1, 5123: 65535, 5121: 255}[a['componentType']]
            c = np.hstack([c, np.full((len(c), 4 - c.shape[1]), k)]) if c.shape[1] < 4 else c
            at['COLOR_0'] = accessor(np.clip(np.round(c / k * 255), 0, 255).astype('u1'), 5121, 'VEC4', True)
        for k in [k for k in at if k not in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'COLOR_0')]:
            print('dropping', k, mat)
            del at[k]
        ix = read(p['indices'])
        big = ix.max() > 65534
        p['indices'] = accessor(ix.astype('<u4' if big else '<u2'), 5125 if big else 5123, 'SCALAR', target=34963)
        quant = True
g['accessors'], g['bufferViews'] = acc, views
if quant:
    for k in ('extensionsUsed', 'extensionsRequired'):
        g[k] = sorted(set(g.get(k, [])) | {'KHR_mesh_quantization'})
while len(out) % 4:
    out.append(0)
g['buffers'] = [{'byteLength': len(out)}]
j = json.dumps(g, separators=(',', ':')).encode()
j += b' ' * (-len(j) % 4)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(out)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(out), 0x004E4942) + out)
print(f'{src}: {len(b) / 1e6:.2f} MB -> {(28 + len(j) + len(out)) / 1e6:.2f} MB')
