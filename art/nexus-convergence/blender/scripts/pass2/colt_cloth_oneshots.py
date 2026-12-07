"""Step 3: cloth-simulate Colt's long coat over Run and Idle and bake it onto cape1-3 bone keys.
blender -b colt_pass2.blend --factory-startup -P s3_cloth.py"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, r"D:\TRELLIS2\tools\colt")
import common as C

sc = C.scene()
rig = bpy.data.objects[C.RIG]; body = bpy.data.objects[C.BODY]
CAPE = ("cape1", "cape2", "cape3")
coll = bpy.data.collections.get("pass2_sim") or bpy.data.collections.new("pass2_sim")
if coll.name not in sc.collection.children:
    sc.collection.children.link(coll)
for o in list(coll.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------ 1. coat shape from the skinned body
me = body.data
gi = {g.name: g.index for g in body.vertex_groups}
P = np.array([tuple(v.co) for v in me.vertices])
capew = np.zeros(len(P))
for v in me.vertices:
    for g in v.groups:
        if g.group in (gi["cape1"], gi["cape2"], gi["cape3"]):
            capew[v.index] += g.weight
coat_pts = P[(capew > .25) & (P[:, 2] > .25) & (P[:, 2] < 1.02)]
cx, cy = 0.0, 0.0
ANG = np.radians(np.linspace(-115, 115, 25))       # 0 = straight back (+Y); +x = character's left
ZS = np.linspace(1.00, .30, 15)
th = np.arctan2(coat_pts[:, 0] - cx, coat_pts[:, 1] - cy)
rr = np.hypot(coat_pts[:, 0] - cx, coat_pts[:, 1] - cy)
R = np.full((len(ZS), len(ANG)), np.nan)
for i, z in enumerate(ZS):
    for j, a in enumerate(ANG):
        m = (np.abs(coat_pts[:, 2] - z) < .05) & (np.abs(np.angle(np.exp(1j * (th - a)))) < .14)
        if m.sum() >= 3:
            R[i, j] = np.percentile(rr[m], 80)
# fill gaps: per row interpolate, then per column; keep a sane minimum (hips ~ .17 m)
for i in range(len(ZS)):
    row = R[i]; ok = ~np.isnan(row)
    R[i] = np.interp(np.arange(len(ANG)), np.where(ok)[0], row[ok]) if ok.any() else .2
R = np.clip(R, .17, .75)
for j in range(len(ANG)):  # the coat only flares going down: monotone radius
    R[:, j] = np.maximum.accumulate(R[:, j])
print("[s3] coat radius back (top->hem):", np.round(R[:, len(ANG) // 2], 2).tolist())

# ------------------------------------------------------------ 2. proxy grid (rows = heights, cols = angles)
bm = bmesh.new()
vid = {}
for i, z in enumerate(ZS):
    for j, a in enumerate(ANG):
        r = R[i, j] + .015
        vid[i, j] = bm.verts.new((cx + r * math.sin(a), cy + r * math.cos(a), z))
for i in range(len(ZS) - 1):
    for j in range(len(ANG) - 1):
        bm.faces.new((vid[i, j], vid[i, j + 1], vid[i + 1, j + 1], vid[i + 1, j]))
pm = bpy.data.meshes.new("pass2_proxy_coat"); bm.to_mesh(pm); bm.free()
proxy = bpy.data.objects.new("pass2_proxy_coat", pm); coll.objects.link(proxy)
NR, NA = len(ZS), len(ANG)
pin = proxy.vertex_groups.new(name="pin")
hips = proxy.vertex_groups.new(name="hips")
for i in range(NR):
    for j in range(NA):
        k = i * NA + j
        hips.add([k], 1.0, "REPLACE")
        # waist rows pinned; below that a soft goal spring toward the sculpted flare (leather duster keeps its shape)
        w = 1.0 if i == 0 else (.7 if i == 1 else max(.12, .45 - .33 * (i - 2) / max(1, NR - 3)))
        pin.add([k], w, "REPLACE")
am = proxy.modifiers.new("Armature", "ARMATURE"); am.object = rig
cl = proxy.modifiers.new("Cloth", "CLOTH")
s = cl.settings
s.quality = 10; s.mass = .5; s.air_damping = 1.5
s.tension_stiffness = 20; s.compression_stiffness = 20; s.shear_stiffness = 8; s.bending_stiffness = 2.5
s.tension_damping = 5; s.compression_damping = 5; s.bending_damping = .8
s.vertex_group_mass = "pin"; s.pin_stiffness = .6
cs = cl.collision_settings
cs.use_collision = True; cs.distance_min = .012; cs.use_self_collision = False; cs.collision_quality = 4

# ------------------------------------------------------------ 3. leg collision capsules (skinned to the leg bones)
def capsule(bone, r):
    b = rig.data.bones[bone]
    h, t = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=r * .9, depth=(t - h).length + r)
    m = bpy.data.meshes.new("pass2_col_" + bone); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new("pass2_col_" + bone, m); coll.objects.link(o)
    rot = Vector((0, 0, 1)).rotation_difference((t - h).normalized())
    m.transform(Matrix.Translation((h + t) / 2) @ rot.to_matrix().to_4x4())
    g = o.vertex_groups.new(name=bone); g.add(list(range(len(m.vertices))), 1.0, "REPLACE")
    a = o.modifiers.new("Armature", "ARMATURE"); a.object = rig
    c = o.modifiers.new("Collision", "COLLISION")
    o.collision.thickness_outer = .02; o.collision.cloth_friction = 5
    o.hide_render = True
    return o
for b, r in (("thigh.L", .11), ("thigh.R", .11), ("shin.L", .085), ("shin.R", .085)):
    capsule(b, r)
proxy.hide_render = True

# ------------------------------------------------------------ 4. simulate one action, bake cape keys
def centre_cols():
    mid = NA // 2
    return [mid - 1, mid, mid + 1]

def chain_rows():
    # proxy rows closest to the cape joints: cape1 head 1.05 (pinned top), cape2 .78, cape3 .52, tail .30
    return [int(np.argmin(np.abs(ZS - z))) for z in (1.00, .78, .52, .30)]

ROWS = chain_rows()

def sample_chain(world_co):
    pts = []
    for r in ROWS:
        cols = centre_cols()
        pts.append(sum((world_co[r * NA + c] for c in cols), Vector()) / len(cols))
    # lateral swing: blend in the side columns' mean offset so sideways coat motion reaches the bones
    return pts

def fc_remove_cape(act):
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in list(bag.fcurves):
                    if any(f'pose.bones["{b}"]' in fc.data_path for b in CAPE):
                        bag.fcurves.remove(fc)
    if hasattr(act, "fcurves"):
        for fc in list(act.fcurves):
            if any(f'pose.bones["{b}"]' in fc.data_path for b in CAPE):
                act.fcurves.remove(fc)

PRE = 24  # one-shots: hold the first pose this many frames so the cloth settles before the move


def simulate(name, cycles=4):
    src = bpy.data.actions[name]
    loop = bool(src.get("loop", True))
    L = int(round(src.frame_range[1] - src.frame_range[0]))
    sim = src.copy(); sim.name = name + "_simsrc"
    for fc in C.fcurves(sim):
        if loop:
            if not any(m.type == "CYCLES" for m in fc.modifiers):
                fc.modifiers.new("CYCLES")
        else:
            for kp in fc.keyframe_points:  # shift right; constant extrapolation holds frame 0 during the pre-roll
                kp.co.x += PRE; kp.handle_left.x += PRE; kp.handle_right.x += PRE
    rig.animation_data.action = sim
    if rig.animation_data.action_slot is None and len(sim.slots):
        rig.animation_data.action_slot = sim.slots[0]
    N = L * cycles if loop else PRE + L
    sc.frame_start, sc.frame_end = 0, N
    cl.point_cache.frame_start, cl.point_cache.frame_end = 0, N
    bpy.ops.ptcache.free_bake_all() if False else None
    cl.point_cache.frame_start = 0
    frames = {}
    for f in range(0, N + 1):
        sc.frame_set(f)
        if f >= N - L:
            dg = bpy.context.evaluated_depsgraph_get()
            ev = proxy.evaluated_get(dg)
            mw = proxy.matrix_world
            frames[f - (N - L)] = [mw @ v.co for v in ev.data.vertices]
    # Bake only the cloth's motion: per segment, the rotation from the unsimulated proxy (rest grid carried
    # by the hips) to the simulated proxy, applied to the cape bone's rest direction carried by the hips.
    rest_co = [v.co.copy() for v in proxy.data.vertices]
    hb = rig.data.bones["hips"]
    pose_cape = {}
    for k in range(L + 1):
        sc.frame_set(N - L + k)   # rig pose of the same cycle frame (cyclic)
        for bname in CAPE:        # cape bones at rest relative to their parents
            rig.pose.bones[bname].rotation_mode = "QUATERNION"
            rig.pose.bones[bname].rotation_quaternion = Quaternion()
        bpy.context.view_layer.update()
        M_hips = rig.matrix_world @ rig.pose.bones["hips"].matrix @ hb.matrix_local.inverted()
        goal = sample_chain([M_hips @ (proxy.matrix_world @ c) for c in rest_co])
        chain = sample_chain(frames[k])
        y_rest = [(rig.matrix_world.to_3x3() @ rig.pose.bones[b].matrix.to_3x3().col[1]).normalized() for b in CAPE]
        quats = []
        for bi, bname in enumerate(CAPE):
            pb = rig.pose.bones[bname]
            d_goal, d_sim = goal[bi + 1] - goal[bi], chain[bi + 1] - chain[bi]
            if d_goal.length < 1e-6 or d_sim.length < 1e-6:
                quats.append(pb.rotation_quaternion.copy()); continue
            delta = d_goal.normalized().rotation_difference(d_sim.normalized())
            want = delta @ y_rest[bi]
            want_arm = (rig.matrix_world.inverted().to_3x3() @ want).normalized()
            cur = pb.matrix.copy()
            y = cur.to_3x3().col[1].normalized()
            rot = y.rotation_difference(want_arm)
            newm = Matrix.Translation(cur.translation) @ (rot.to_matrix().to_4x4() @ Matrix(cur.to_3x3()).to_4x4())
            pb.matrix = newm
            bpy.context.view_layer.update()
            quats.append(pb.rotation_quaternion.copy())
        pose_cape[k] = quats
    # make the loop seamless: spread the end-vs-start difference over the cycle
    for bi in (range(3) if loop else ()):
        q0, qL = pose_cape[0][bi], pose_cape[L][bi]
        if q0.dot(qL) < 0: qL = -qL
        err = q0 @ qL.inverted()
        for k in range(L + 1):
            t = k / L
            corr = Quaternion().slerp(err, t)
            pose_cape[k][bi] = (corr @ pose_cape[k][bi]).normalized()
    # write the keys into the real action
    act = bpy.data.actions[name]
    fc_remove_cape(act)
    rig.animation_data.action = act
    if rig.animation_data.action_slot is None and len(act.slots):
        rig.animation_data.action_slot = act.slots[0]
    for k in range(L + 1):
        for bi, bname in enumerate(CAPE):
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = pose_cape[k][bi]
            pb.keyframe_insert("rotation_quaternion", frame=src.frame_range[0] + k, group=bname)
    rig.animation_data.action = None
    bpy.data.actions.remove(sim)
    # report swing amplitude (degrees) of each bone over the cycle
    amp = []
    for bi in range(3):
        qs = [pose_cape[k][bi] for k in range(L + 1)]
        amp.append(round(max(math.degrees(qs[0].rotation_difference(q).angle) for q in qs), 1))
    rest_dev = [round(max(math.degrees(pose_cape[k][bi].rotation_difference(Quaternion()).angle) for k in range(L + 1)), 1) for bi in range(3)]
    print(f"[s3] {name}: max deviation from rest pose per cape bone (deg) {rest_dev}")
    print(f"[s3] {name}: baked {L + 1} frames x 3 cape bones from cloth; max swing vs frame0 (deg) {amp}")

for an in ("Dash", "Jump", "Fall", "Land"):
    print(f"[s3] {an}: loop={bool(bpy.data.actions[an].get('loop', True))} frames {tuple(bpy.data.actions[an].frame_range)}")
    simulate(an, cycles=3)
sc.frame_start, sc.frame_end = 1, 250
proxy.hide_viewport = True
for o in coll.objects: o.hide_viewport = True
bpy.ops.wm.save_mainfile()
print("[s3] done")

