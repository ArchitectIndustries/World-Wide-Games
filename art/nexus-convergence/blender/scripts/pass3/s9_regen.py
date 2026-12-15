"""Pass 3: swap a separated part for a TRELLIS regeneration (FIGHTER=<key>, -- <Part> <regen.glb> <test|swap>).

1. import the TRELLIS GLB (high poly), join, decimate a copy to < 3k triangles, smart-UV it
2. bake the high-poly base colour onto a 512 px texture (Cycles DIFFUSE colour pass)
3. fit it onto the old part: PCA axes + uniform scale on the longest extent, picking the axis signs
   with the lowest chamfer distance to the old part
4. copy the old part's bone weights (nearest face, interpolated), armature modifier, parent to the rig
5. render old | new close-ups to work/<key>_regen_<Part>.png
'swap' also deletes the old part, renames the new one and saves the pass-3 blend."""
import bpy, bmesh, sys, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

argv = sys.argv[sys.argv.index("--") + 1:]
PART, GLB, MODE = argv[0], argv[1], argv[2]
OUT3 = r"D:\TRELLIS2\outputs\game\pass3"
KEY = p2.KEY
sc = p2.scene()
rig = p2.rig()
NAME = p2.CFG["body"]
old = bpy.data.objects[f"{NAME}_{PART}"]
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
if bpy.context.window:
    bpy.context.window.scene = sc
assert bpy.context.scene == sc, (bpy.context.scene.name, sc.name)

# ---- 1. import + decimate
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
new_objs = [o for o in bpy.data.objects if o not in before]
meshes = [o for o in new_objs if o.type == "MESH"]
for o in sc.objects:
    o.select_set(False)
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
hi = bpy.context.view_layer.objects.active
hi.parent = None
for o in new_objs:
    if o is not hi and o.name in bpy.data.objects:
        bpy.data.objects.remove(o)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
hi.name = f"{NAME}_{PART}_hi"
# optional trim (-- ... trim=lo,hi,r): drop geometry the concept crop added around a long prop, e.g. the hand
# holding a staff: vertices between fractions lo..hi of the main axis and further than r * length from it
TRIM = next((a[5:] for a in argv[3:] if a.startswith("trim=")), None)
if TRIM:
    t0, t1, rf = (float(x) for x in TRIM.split(","))
    V = np.array([tuple(v.co) for v in hi.data.vertices])
    c0 = V.mean(0); ax = np.linalg.svd(V - c0, full_matrices=False)[2][0]
    t = (V - c0) @ ax; L = np.ptp(t); tf = (t - t.min()) / L
    rad = np.linalg.norm((V - c0) - np.outer(t, ax), axis=1)
    # radial distance from the shaft line, located by the median of the bare shaft just outside the band
    band = (tf > t0) & (tf < t1)
    near = ((tf > t0 - .15) & (tf <= t0)) | ((tf >= t1) & (tf < t1 + .15))
    core = np.median((V - c0)[near] - np.outer(t[near], ax), axis=0)
    rad = np.linalg.norm((V - c0) - np.outer(t, ax) - core, axis=1)
    kill = band & (rad > rf * L)
    bm = bmesh.new(); bm.from_mesh(hi.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(kill)[0]], context="VERTS")
    bm.to_mesh(hi.data); bm.free()
    print(f"[s9] trim removed {int(kill.sum())} verts")
ntri_hi = sum(len(p.vertices) - 2 for p in hi.data.polygons)

lo = hi.copy(); lo.data = hi.data.copy(); sc.collection.objects.link(lo)
lo.name = f"{NAME}_{PART}_new"
bm = bmesh.new(); bm.from_mesh(lo.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(lo.data); bm.free()
TARGET = 2800


def apply_mod(m):
    bpy.context.view_layer.objects.active = lo
    for o in sc.objects:
        o.select_set(o is lo)
    bpy.ops.object.modifier_apply(modifier=m.name)


def ntris():
    return sum(len(p.vertices) - 2 for p in lo.data.polygons)


last = None
for it in range(10):
    ntri = ntris()
    if ntri <= 3000:
        break
    if last is not None and ntri > last * .95:
        # collapse is stuck on UV/material seams of the TRELLIS mesh: rebuild as one closed voxel surface first
        dims = lo.dimensions
        rm = lo.modifiers.new("remesh", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = max(dims) / 90
        apply_mod(rm)
        print("[s9] decimate stuck at", ntri, "-> voxel remesh", ntris())
        last = None
        continue
    last = ntri
    m = lo.modifiers.new("dec", "DECIMATE")
    m.ratio = max(TARGET / ntri, .05)
    apply_mod(m)
bm = bmesh.new(); bm.from_mesh(lo.data)
bmesh.ops.triangulate(bm, faces=bm.faces)
bm.to_mesh(lo.data); bm.free()
ntri_lo = len(lo.data.polygons)
print(f"[s9] {KEY} {PART}: TRELLIS {ntri_hi} tris -> {ntri_lo}")

# ---- 2. UV + bake base colour from the high poly
for uv in list(lo.data.uv_layers):
    lo.data.uv_layers.remove(uv)
lo.data.uv_layers.new(name="UVMap")
bpy.context.view_layer.objects.active = lo
for o in sc.objects:
    o.select_set(o is lo)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.01)
bpy.ops.object.mode_set(mode="OBJECT")
img = bpy.data.images.new(f"{NAME}_{PART}_col", 512, 512)
mat = bpy.data.materials.new(f"{NAME}_{PART}_mat")
mat.use_nodes = True
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = .55
lo.data.materials.clear(); lo.data.materials.append(mat)
nt.nodes.active = tex
sc.render.engine = "CYCLES"
sc.cycles.samples = 4
sc.cycles.device = "CPU"
for o in sc.objects:
    o.select_set(o in (hi, lo))
bpy.context.view_layer.objects.active = lo
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, use_selected_to_active=True,
                    cage_extrusion=.01, max_ray_distance=.05, margin=8)
img.file_format = "PNG"
img.filepath_raw = OUT3 + rf"\regen\{KEY}_{PART}_col.png"
img.save()
img.pack()

# ---- 3. fit onto the old part (rest pose, world space)
def pts(o):
    return np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])


A = pts(old); B = pts(lo)
ca, cb = A.mean(0), B.mean(0)
ua = np.linalg.svd(A - ca, full_matrices=False)[2]; ub = np.linalg.svd(B - cb, full_matrices=False)[2]
ea = np.ptp((A - ca) @ ua.T, axis=0); eb = np.ptp((B - cb) @ ub.T, axis=0)
s = ea[0] / eb[0]
kd = KDTree(len(A))
for i, p in enumerate(A):
    kd.insert(p, i)
kd.balance()
best = None
for sx in (1, -1):
    for sy in (1, -1):
        sz = sx * sy * (1 if np.linalg.det(ua) * np.linalg.det(ub) > 0 else -1)
        R = ua.T @ np.diag((sx, sy, sz)) @ ub
        Bt = (B - cb) @ R.T * s + ca
        d1 = np.mean([kd.find(p)[2] for p in Bt[::max(1, len(Bt) // 1500)]])
        kb = KDTree(len(Bt))
        for i, p in enumerate(Bt):
            kb.insert(p, i)
        kb.balance()
        d2 = np.mean([kb.find(p)[2] for p in A[::max(1, len(A) // 1500)]])
        if best is None or d1 + d2 < best[0]:
            best = (d1 + d2, R)
R = best[1]
M = Matrix.Translation(Vector(ca)) @ Matrix([list(r) + [0] for r in (R * s)] + [[0, 0, 0, 1]]) @ Matrix.Translation(Vector(-cb))
# optional grip=f for long hand-held props: put the handle centre (fraction f of the length from the bulkier end)
# on the 'weapon' bone head and point the blade/shaft along the old part, away from the grip
GRIP = next((float(a[5:]) for a in argv[3:] if a.startswith("grip=")), None)
if GRIP is not None:
    g = np.array(rig.matrix_world @ rig.data.bones["weapon"].head_local)
    a0 = ua[0]
    tA = (A - g) @ a0
    dirA = a0 if tA.max() > -tA.min() else -a0
    Ltip = ((A - g) @ dirA).max()
    b0 = ub[0]
    tB = (B - cb) @ b0
    radB = np.linalg.norm((B - cb) - np.outer(tB, b0), axis=1)
    lo_end, hi_end = tB < np.percentile(tB, 15), tB > np.percentile(tB, 85)
    dirB = b0 if radB[lo_end].mean() > radB[hi_end].mean() else -b0     # from the bulky hilt towards the tip
    LB = np.ptp(tB)
    hilt = cb + dirB * ((B - cb) @ dirB).min()
    hB = hilt + dirB * GRIP * LB
    s = Ltip / ((1 - GRIP) * LB)

    def frame(d, side):
        side = side - d * (side @ d); side /= np.linalg.norm(side)
        return np.column_stack([d, side, np.cross(d, side)])
    best = None
    for sg in (1, -1):
        Rg = frame(dirA, sg * ua[1]) @ frame(dirB, ub[1]).T
        Bt = (B - hB) @ Rg.T * s + g
        dd = np.mean([kd.find(p)[2] for p in Bt[::max(1, len(Bt) // 1500)]])
        if best is None or dd < best[0]:
            best = (dd, Rg)
    Rg = best[1]
    M = Matrix.Translation(Vector(g)) @ Matrix([list(r) + [0] for r in (Rg * s)] + [[0, 0, 0, 1]]) @ Matrix.Translation(Vector(-hB))
    print(f"[s9] grip fit: grip {np.round(g, 3)}, tip reach {Ltip:.3f} m, scale {s:.3f}, chamfer {best[0]*1000:.1f} mm")
lo.data.transform(M)
lo.matrix_world = Matrix.Identity(4)
print(f"[s9] fit: scale {s:.3f}, chamfer {best[0]*1000:.1f} mm, old extents {np.round(ea, 3)}, new {np.round(eb * s, 3)}")
bpy.data.objects.remove(hi)

# ---- 4. weights from the old part, skin to the rig
for vg in old.vertex_groups:
    lo.vertex_groups.new(name=vg.name)
dt = lo.modifiers.new("dt", "DATA_TRANSFER")
dt.object = old
dt.use_vert_data = True
dt.data_types_verts = {"VGROUP_WEIGHTS"}
dt.vert_mapping = "POLYINTERP_NEAREST"
dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
bpy.context.view_layer.objects.active = lo
for o in sc.objects:
    o.select_set(o is lo)
bpy.ops.object.modifier_apply(modifier=dt.name)
mw = lo.matrix_world.copy()
lo.parent = rig
lo.matrix_world = mw
am = lo.modifiers.new("Armature", "ARMATURE"); am.object = rig
for p in lo.data.polygons:
    p.use_smooth = True

# ---- 5. render old | new close-ups
p2.CFG["body"] = f"{NAME}_Body"
cam = p2.setup_render((600, 600))
c = Vector(ca)
ext = max(ea[0], .2)
cam.data.type = "PERSP"; cam.data.lens = 50
cam.location = c + Vector((.55, -1.0, .35)).normalized() * ext * 2.4
cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
outs = []
for show in (old, lo):
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o is not show
    f = OUT3 + rf"\work\{KEY}_regen_{PART}_{'old' if show is old else 'new'}.png"
    p2.render(f); outs.append(f)
print("[s9] renders", outs)

if MODE == "swap":
    # optional eat=d,hilt: the old prop also left faces on the Body (e.g. a glowing blade skinned to the hand);
    # delete Body faces within d of the new part, further than `hilt` from its grip end (keeps the fist)
    EAT = next((a[4:] for a in argv[3:] if a.startswith("eat=")), None)
    if EAT:
        from mathutils.bvhtree import BVHTree
        d, hilt = (float(x) for x in EAT.split(","))
        body = bpy.data.objects[f"{NAME}_Body"]
        bm_w = bmesh.new(); bm_w.from_mesh(lo.data); bm_w.transform(lo.matrix_world)
        tree = BVHTree.FromBMesh(bm_w)
        W_ = np.array([tuple(v.co) for v in bm_w.verts]); bm_w.free()
        c0 = W_.mean(0); ax = np.linalg.svd(W_ - c0, full_matrices=False)[2][0]
        t = (W_ - c0) @ ax
        grip = Vector(rig.matrix_world @ rig.data.bones["weapon"].head_local) if "weapon" in rig.data.bones else None
        sgn = 1 if grip is None or (np.array(grip) - c0) @ ax > 0 else -1   # grip end along +sgn*ax
        tg = t.max() if sgn > 0 else -t.min()
        bm_b = bmesh.new(); bm_b.from_mesh(body.data)
        mwb = body.matrix_world
        kill = []
        for f in bm_b.faces:
            c = mwb @ f.calc_center_median()
            hit = tree.find_nearest(c)
            if hit[0] is None or hit[3] > d:
                continue
            along = sgn * (np.array(c) - c0) @ ax
            if tg - along > hilt:
                kill.append(f)
        bmesh.ops.delete(bm_b, geom=kill, context="FACES")
        loose = [v for v in bm_b.verts if not v.link_faces]
        bmesh.ops.delete(bm_b, geom=loose, context="VERTS")
        bm_b.to_mesh(body.data); bm_b.free()
        print(f"[s9] eat: removed {len(kill)} body faces along the new {PART}")
    oldname = old.name
    bpy.data.objects.remove(old)
    lo.name = oldname
    bpy.ops.wm.save_as_mainfile(filepath=OUT3 + rf"\blend\{KEY}_pass3.blend")
    print("[s9] swapped and saved")
print("[s9] done")
