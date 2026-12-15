"""Colour histogram of head/neck faces above a height (FIGHTER=<key>, -- zmin)."""
import bpy, sys, collections, colorsys
import numpy as np
from mathutils import Vector
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2
zmin = float(sys.argv[sys.argv.index("--") + 1])
b = p2.body(); me = b.data; mw = b.matrix_world
names = [g.name for g in b.vertex_groups]
texs = [n for n in b.active_material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
img = next((n.image for n in texs if any(l.to_socket.name == "Base Color" for l in n.outputs[0].links)), texs[0].image)
W, H = img.size
px = np.empty(W * H * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
uvl = me.uv_layers.active.data
hist = collections.defaultdict(list)
for p in me.polygons:
    c = mw @ p.center
    if c.z < zmin:
        continue
    acc = collections.Counter()
    for vi in p.vertices:
        for g in me.vertices[vi].groups:
            acc[names[g.group]] += g.weight
    d = acc.most_common(1)[0][0] if acc else None
    if d not in ("head", "neck"):
        continue
    uv = sum((uvl[li].uv for li in p.loop_indices), Vector((0, 0))) / p.loop_total
    x, y = int(uv.x % 1 * (W - 1)), int(uv.y % 1 * (H - 1))
    r, g, bb = (min(1, max(0, float(t))) ** (1 / 2.2) for t in px[y, x, :3])
    h, s, v = colorsys.rgb_to_hsv(r, g, bb)
    hist[(round(h * 10) / 10, round(s * 5) / 5, round(v * 5) / 5)].append(c)
for k, cs in sorted(hist.items(), key=lambda kv: -len(kv[1]))[:30]:
    m = sum(cs, Vector()) / len(cs)
    print("[dbg] hsv", k, len(cs), "mean xyz", tuple(round(t, 2) for t in m))
