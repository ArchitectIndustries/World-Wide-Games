"""Pass 3: split each fighter's single skinned body into separate skinned parts that share the rig and the baked
texture: <Name>_Body, _Hair, _Weapon, _Armor, _Cloth (FIGHTER=<key>; reads pass2\\blend\\<key>_pass2.blend,
saves pass3\\blend\\<key>_pass3.blend).

Each face is classified from its dominant bone (sum of its vertices' weights), its position, and the colour of the
baked texture at its UV centre (per-fighter rules below). The labels are cleaned up with a majority filter over
neighbouring faces and small islands are absorbed, so the cuts run along coherent borders. Faces that carry
face-shape-key motion always stay on the body. After separating, every opening left on the body by a cut is closed
(boundary loops made only of cut vertices are filled and the fill is triangulated), so no hole shows when a part
moves away. Shape keys and weights are carried by the separate operator; parts that end up with no shape-key
motion have their shape keys removed."""
import bpy, bmesh, sys, os, math, colorsys, numpy as np
from mathutils import Vector
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

OUT3 = r"D:\TRELLIS2\outputs\game\pass3"
KEY = p2.KEY
sc = p2.scene(); rig = p2.rig(); body = p2.body()
NAME = body.name
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()


def head_axis_dist(p):
    b = rig.data.bones["head"]
    h, t = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
    return math.hypot(p.x - (h.x + t.x) / 2, p.y - (h.y + t.y) / 2)


# rules: part -> predicate(f) ; checked in this order, first match wins
def R(key):
    S = {
        "colt-vesper": [
            ("Weapon", lambda f: f["dom"] in ("weapon", "weapon2")),
            ("Cloth", lambda f: f["dom"] in ("cape1", "cape2", "cape3")),
            ("Hair", lambda f: f["dom"] in ("head", "neck") and ((f["z"] > 1.62 and f["s"] < .25 and f["v"] > .34) or (f["z"] > 1.58 and f["r"] > .12 and f["s"] < .40 and f["v"] > .30))),  # hat: grey felt + brim: light grey felt
        ],
        "hex-volt": [
            ("Weapon", lambda f: f["dom"] == "artifact1"),
            ("Cloth", lambda f: f["dom"] in ("cape1", "cape2", "cape3")),
            ("Hair", lambda f: f["dom"] == "head" and f["z"] > 1.69 and f["v"] < .72 and f["s"] < .45 and not (f["h"] < .15 and f["s"] > .1)),  # slate hair above the goggles, not skin
        ],
        "arcanon": [
            ("Weapon", lambda f: f["dom"] == "weapon"),
            ("Cloth", lambda f: f["dom"] in ("cape1", "cape2", "cape3")),
            ("Hair", lambda f: f["dom"] in ("head", "neck") and f["z"] > 1.70 and f["s"] < .20 and f["v"] > .55 and (f["s"] < .06 or .2 < f["h"] < .92)),  # silver-lavender hair, not warm skin
        ],
        "raijin-kade": [
            ("Weapon", lambda f: f["dom"] == "weapon"),
            ("Hair", lambda f: f["dom"] in ("hair1", "hair2") or (f["dom"] == "head" and f["z"] > 1.86)),
            ("Armor", lambda f: f["dom"].startswith(("shoulder.", "upper_arm.")) and f["z"] > 1.30 and f["s"] < .30 and f["v"] > .35),
        ],
        "xylar-voss": [
            ("Weapon", lambda f: f["dom"] == "artifact1"),
            ("Hair", lambda f: f["dom"] in ("hair1", "hair2") or (f["dom"] in ("head", "neck") and f["s"] > .30 and .66 < f["h"] < .86 and f["v"] < .62)),
            ("Armor", lambda f: f["dom"] in ("chest", "spine") and f["s"] < .15 and f["v"] > .55),
        ],
        "embermaw": [
            ("Cloth", lambda f: f["dom"].startswith(("wing1.", "wing2."))),
        ],
        "nexis": [
            ("Weapon", lambda f: f["dom"].startswith("artifact")),
            ("Cloth", lambda f: f["s"] > .45 and f["v"] > .35 and .52 < f["h"] < .72 and f["dom"] not in ("head", "neck")),
        ],
        "aegis-9": [
            ("Armor", lambda f: f["v"] > .55 and f["s"] < .25),
        ],
    }
    return S[key]


RULES = R(KEY)
PARTS = ["Body"] + [p for p, _ in RULES]

me = body.data
# ---- texture lookup (baked base colour)
texs = [n for n in body.active_material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
img = next((n.image for n in texs if any(l.to_socket.name == "Base Color" for l in n.outputs[0].links)), texs[0].image)
print("[s6] base colour image", img.name, tuple(img.size))
W_, H_ = img.size
px = np.empty(W_ * H_ * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(H_, W_, 4)
uvl = me.uv_layers.active.data
names = [g.name for g in body.vertex_groups]
VW = [dict() for _ in me.vertices]
for v in me.vertices:
    for g in v.groups:
        VW[v.index][names[g.group]] = g.weight
# vertices moved by any face shape key stay on the body
moved = np.zeros(len(me.vertices), bool)
if me.shape_keys:
    basis = me.shape_keys.key_blocks[0]
    for kb in me.shape_keys.key_blocks[1:]:
        for i, (a, b) in enumerate(zip(basis.data, kb.data)):
            if (a.co - b.co).length > 1e-5:
                moved[i] = True
mw = body.matrix_world
lab = np.zeros(len(me.polygons), dtype=np.int64)
for p in me.polygons:
    acc = {}
    for vi in p.vertices:
        for g, w in VW[vi].items():
            acc[g] = acc.get(g, 0) + w
    dom = max(acc, key=acc.get) if acc else "hips"
    c = mw @ p.center
    uv = sum((uvl[li].uv for li in p.loop_indices), Vector((0, 0))) / p.loop_total
    x, y = int(uv.x % 1 * (W_ - 1)), int(uv.y % 1 * (H_ - 1))
    r, g_, b = (float(t) for t in px[y, x, :3])
    r, g_, b = (min(1, max(0, t)) ** (1 / 2.2) for t in (r, g_, b))  # linear -> display for hue/sat/value rules
    h, s, v = colorsys.rgb_to_hsv(r, g_, b)
    f = dict(dom=dom, z=c.z, x=c.x, y=c.y, r=head_axis_dist(c) if "head" in rig.data.bones else 0, h=h, s=s, v=v)
    for k, (part, pred) in enumerate(RULES):
        if pred(f):
            lab[p.index] = k + 1
            break
locked = np.zeros(len(me.polygons), bool)
raw = np.bincount(lab, minlength=len(PARTS))

# ---- clean-up: majority filter over edge-neighbour faces, then absorb small islands
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
nbr = [[e2.index for e in f.edges for e2 in e.link_faces if e2.index != f.index] for f in bm.faces]
for it in range(3):
    new = lab.copy()
    for i, nb in enumerate(nbr):
        if locked[i] or not nb:
            continue
        cnt = np.bincount(lab[nb], minlength=len(PARTS))
        if cnt.max() > len(nb) / 2 and cnt.argmax() != lab[i]:
            new[i] = cnt.argmax()
    lab = new
MIN = 40
for it in range(3):
    seen = np.zeros(len(lab), bool)
    for s0 in range(len(lab)):
        if seen[s0]:
            continue
        comp, stack = [], [s0]; seen[s0] = True
        while stack:
            i = stack.pop(); comp.append(i)
            for j in nbr[i]:
                if not seen[j] and lab[j] == lab[s0]:
                    seen[j] = True; stack.append(j)
        if lab[s0] != 0 and len(comp) < MIN or lab[s0] == 0 and len(comp) < 12:
            border = [lab[j] for i in comp for j in nbr[i] if lab[j] != lab[s0]]
            if border:
                lab[comp] = np.bincount(border, minlength=len(PARTS)).argmax()
# a part must not carry face-shape-key motion (its key would need its own animation): clear the deltas of
# part vertices instead (e.g. Colt's hat brim, which the jaw key brushed)
zeroed = set()
for p in me.polygons:
    if lab[p.index] != 0:
        zeroed.update(vi for vi in p.vertices if moved[vi])
if zeroed and me.shape_keys:
    basis = me.shape_keys.key_blocks[0]
    for kb in me.shape_keys.key_blocks[1:]:
        for vi in zeroed:
            kb.data[vi].co = basis.data[vi].co
print(f'[s6] shape-key deltas cleared on {len(zeroed)} part vertices')
print(f"[s6] {KEY}: faces per part raw {dict(zip(PARTS, raw.tolist()))} -> cleaned {dict(zip(PARTS, np.bincount(lab, minlength=len(PARTS)).tolist()))}")

# mark cut vertices (on a border between two labels) so the body's openings can be found after separating
cut = np.zeros(len(me.vertices), bool)
for e in bm.edges:
    ls = {lab[f.index] for f in e.link_faces}
    if len(ls) > 1:
        cut[e.verts[0].index] = cut[e.verts[1].index] = True
bm.free()
att = me.attributes.get("p3_cut") or me.attributes.new("p3_cut", "BOOLEAN", "POINT")
att.data.foreach_set("value", cut.tolist())
tris0 = sum(len(p.vertices) - 2 for p in me.polygons)

# ---- separate, one part at a time
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True); bpy.context.view_layer.objects.active = body
parts = {"Body": body}
fl = me.attributes.get("p3_lab") or me.attributes.new("p3_lab", "INT", "FACE")
fl.data.foreach_set("value", lab.tolist())
for k, part in enumerate(PARTS[1:], start=1):
    if not (lab == k).any():
        continue
    bpy.ops.object.mode_set(mode="EDIT")
    bme = bmesh.from_edit_mesh(body.data)
    L = bme.faces.layers.int.get("p3_lab")
    for f in bme.faces:
        f.select_set(f[L] == k)
    bmesh.update_edit_mesh(body.data)
    before = set(bpy.data.objects)
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    new = [o for o in bpy.data.objects if o not in before][0]
    new.name = new.data.name = f"{NAME}_{part}"
    parts[part] = new
    new.select_set(False)
body.name = body.data.name = f"{NAME}_Body"

# ---- close the openings left on the body
bmb = bmesh.new(); bmb.from_mesh(body.data)
C = bmb.verts.layers.bool.get("p3_cut")
bnd = [e for e in bmb.edges if e.is_boundary and e.verts[0][C] and e.verts[1][C]]
loops, used = [], set()
adj = {}
for e in bnd:
    for v in e.verts:
        adj.setdefault(v, []).append(e)
for e in bnd:
    if e in used:
        continue
    comp, stack = [], [e]; used.add(e)
    while stack:
        x = stack.pop(); comp.append(x)
        for v in x.verts:
            for y in adj[v]:
                if y not in used:
                    used.add(y); stack.append(y)
    loops.append(comp)
filled = 0
for comp in loops:
    if len(comp) < 3:
        continue
    res = bmesh.ops.holes_fill(bmb, edges=comp, sides=0)
    if res["faces"]:
        bmesh.ops.triangulate(bmb, faces=res["faces"], quad_method="BEAUTY", ngon_method="BEAUTY")
        filled += 1
bmb.to_mesh(body.data); bmb.free(); body.data.update()
print(f"[s6] body openings: {len(loops)} cut loops, {filled} filled")

# parts without shape-key motion: drop their shape keys (keeps the GLB lean, no unused morph targets)
for part, o in parts.items():
    if part == "Body" or not o.data.shape_keys:
        continue
    kb = o.data.shape_keys.key_blocks
    if all((a.co - b.co).length < 1e-4 for k in kb[1:] for a, b in zip(kb[0].data, k.data)):
        o.shape_key_clear()
for o in parts.values():
    for nm in ("p3_cut", "p3_lab"):
        a = o.data.attributes.get(nm)
        if a:
            o.data.attributes.remove(a)
tris = {p: sum(len(f.vertices) - 2 for f in o.data.polygons) for p, o in parts.items()}
print(f"[s6] triangles before {tris0}, after {sum(tris.values())} ({100 * (sum(tris.values()) / tris0 - 1):+.1f}%): {tris}")
print(f"[s6] shape keys: " + ", ".join(f"{p} {len(o.data.shape_keys.key_blocks) - 1 if o.data.shape_keys else 0}" for p, o in parts.items()))
os.makedirs(OUT3 + r"\blend", exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT3 + rf"\blend\{KEY}_pass3.blend")
print("[s6] done")
