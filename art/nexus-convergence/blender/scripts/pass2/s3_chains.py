"""Step 3: secondary motion for bone chains (capes, coat tails, hair, tails, wings) by Blender cloth (FIGHTER=<key>).
Each chain gets a narrow cloth ribbon laid along its bones, skinned to them and goal-pinned (root fully, tip softly),
so the authored animation is the goal and the cloth adds lag/overlap. The ribbon's centre line is sampled at the
joints every frame and the chain bones are re-aimed at it, then keyed as quaternions (only rotation curves of the
chain bones are replaced). Loops: simulated over 3 cycles, last cycle kept, seam spread out. One-shots: 24-frame
hold of the first pose before the move."""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

KIND = {  # width, rows per bone, pin at tip, gravity, mass, bending, pin stiffness, legs collide
    "cape": dict(w=.40, rows=4, floor=.12, grav=1.0, mass=.4, bend=2.0, pin=.6, legs=True),
    "hair": dict(w=.08, rows=4, floor=.22, grav=.5, mass=.15, bend=1.0, pin=.5, legs=False),
    "tail": dict(w=.10, rows=4, floor=.35, grav=.25, mass=.5, bend=6.0, pin=.7, legs=True),
    "wing": dict(w=.22, rows=4, floor=.45, grav=.3, mass=.3, bend=5.0, pin=.8, legs=False),
}
PRE = 24
sc = p2.scene(); rig = p2.rig(); cfg = p2.CFG
coll = bpy.data.collections.get("pass2_sim") or bpy.data.collections.new("pass2_sim")
if coll.name not in sc.collection.children:
    sc.collection.children.link(coll)
for o in list(coll.objects):
    bpy.data.objects.remove(o, do_unlink=True)
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
modes = {pb.rotation_mode for c, _ in cfg["chains"] for pb in (rig.pose.bones[b] for b in c)}
print("[s3] chain rotation modes", modes)

ribbons = []
for bones, kind in cfg["chains"]:
    k = KIND[kind]
    J = [rig.matrix_world @ rig.data.bones[bones[0]].head_local] + [rig.matrix_world @ rig.data.bones[b].tail_local for b in bones]
    total = sum((J[i + 1] - J[i]).length for i in range(len(bones)))
    bm = bmesh.new()
    rows, joint_rows, row_bone, row_s = [], [0], [], []
    acc = 0.0
    for i, b in enumerate(bones):
        seg = J[i + 1] - J[i]
        d = seg.normalized()
        side = Vector((1, 0, 0)) if abs(d.x) < .7 else Vector((0, 0, 1))
        side = (side - d * side.dot(d)).normalized()
        for r in range(k["rows"] + (1 if i == len(bones) - 1 else 0)):
            if i > 0 and r == 0:
                continue
            t = r / k["rows"]
            c = J[i] + seg * t
            rows.append([bm.verts.new(c + side * (k["w"] / 2) * s) for s in (-1, 0, 1)])
            row_bone.append(b)
            row_s.append((acc + seg.length * t) / total)
        acc += seg.length
        joint_rows.append(len(rows) - 1)
    for a in range(len(rows) - 1):
        for cidx in range(2):
            bm.faces.new((rows[a][cidx], rows[a][cidx + 1], rows[a + 1][cidx + 1], rows[a + 1][cidx]))
    name = "pass2_proxy_" + bones[0].replace(".", "_")
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); coll.objects.link(o)
    pin = o.vertex_groups.new(name="pin")
    for b in set(row_bone):
        o.vertex_groups.new(name=b)
    for ri, (b, s) in enumerate(zip(row_bone, row_s)):
        idx = [ri * 3 + c for c in range(3)]
        o.vertex_groups[b].add(idx, 1.0, "REPLACE")
        pw = 1.0 if ri == 0 else k["floor"] + (1 - k["floor"]) * (1 - s) ** 1.5
        pin.add(idx, pw, "REPLACE")
    am = o.modifiers.new("Armature", "ARMATURE"); am.object = rig
    cl = o.modifiers.new("Cloth", "CLOTH"); st = cl.settings
    st.quality = 10; st.mass = k["mass"]; st.air_damping = 1.5
    st.tension_stiffness = 30; st.compression_stiffness = 30; st.shear_stiffness = 10; st.bending_stiffness = k["bend"]
    st.tension_damping = 5; st.compression_damping = 5; st.bending_damping = 1.0
    st.vertex_group_mass = "pin"; st.pin_stiffness = k["pin"]
    st.effector_weights.gravity = k["grav"]
    cl.collision_settings.use_collision = k["legs"]; cl.collision_settings.distance_min = .012
    o.hide_render = True
    ribbons.append(dict(obj=o, cloth=cl, bones=bones, jrows=joint_rows))
    print(f"[s3] ribbon {name}: {len(rows)} rows, chain length {total:.2f} m, kind {kind}")

if any(KIND[k]["legs"] for _, k in cfg["chains"]):
    for bone, r in (("thigh.L", .11), ("thigh.R", .11), ("shin.L", .085), ("shin.R", .085)):
        b = rig.data.bones[bone]
        h, t = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=r * .9, depth=(t - h).length + r)
        m = bpy.data.meshes.new("pass2_col_" + bone); bm.to_mesh(m); bm.free()
        o = bpy.data.objects.new("pass2_col_" + bone, m); coll.objects.link(o)
        m.transform(Matrix.Translation((h + t) / 2) @ Vector((0, 0, 1)).rotation_difference((t - h).normalized()).to_matrix().to_4x4())
        o.vertex_groups.new(name=bone).add(list(range(len(m.vertices))), 1.0, "REPLACE")
        o.modifiers.new("Armature", "ARMATURE").object = rig
        o.modifiers.new("Collision", "COLLISION")
        o.collision.thickness_outer = .02; o.collision.cloth_friction = 5
        o.hide_render = True


def remove_rot_curves(act, bones):
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in list(bag.fcurves):
                    if any(fc.data_path in (f'pose.bones["{b}"].rotation_quaternion', f'pose.bones["{b}"].rotation_euler') for b in bones):
                        bag.fcurves.remove(fc)


def aim():
    """re-aim every chain bone (root to tip) at the simulated ribbon centre line; returns local quaternions"""
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for rb in ribbons:
        ev = rb["obj"].evaluated_get(dg)
        mw = rb["obj"].matrix_world
        pts = [mw @ ev.data.vertices[r * 3 + 1].co for r in rb["jrows"]]
        for i, b in enumerate(rb["bones"]):
            pb = rig.pose.bones[b]
            want = (rig.matrix_world.inverted().to_3x3() @ (pts[i + 1] - pts[i])).normalized()
            cur = pb.matrix.copy()
            rot = cur.to_3x3().col[1].normalized().rotation_difference(want)
            pb.matrix = Matrix.Translation(cur.translation) @ rot.to_matrix().to_4x4() @ cur.to_3x3().to_4x4()
            bpy.context.view_layer.update()
            pb.rotation_mode = "QUATERNION"
            out[b] = pb.rotation_quaternion.copy()
    return out


def calibrate(n=50):
    """hold the rest pose, let the ribbons settle, and measure each bone's static droop"""
    rig.animation_data.action = None
    for rb in ribbons:
        rb["cloth"].point_cache.frame_start, rb["cloth"].point_cache.frame_end = 0, n
    sc.frame_start, sc.frame_end = 0, n
    for f in range(0, n + 1):
        for pb in rig.pose.bones:
            pb.matrix_basis.identity()
        sc.frame_set(f)
    off = aim()
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    print("[s3] static droop at rest (deg): " + ", ".join(f"{b} {math.degrees(q.angle):.1f}" for b, q in off.items()))
    return off


def simulate(name):
    src = bpy.data.actions[name]
    loop = bool(src.get("loop", True))
    f0 = int(src.frame_range[0]); L = int(round(src.frame_range[1] - src.frame_range[0]))
    sim = src.copy(); sim.name = name + "_simsrc"
    for fc in p2.fcurves(sim):
        if loop:
            if not any(mm.type == "CYCLES" for mm in fc.modifiers):
                fc.modifiers.new("CYCLES")
        else:
            for kp in fc.keyframe_points:
                kp.co.x += PRE; kp.handle_left.x += PRE; kp.handle_right.x += PRE
    rig.animation_data.action = sim
    rig.animation_data.action_slot = next(s for s in sim.slots if s.target_id_type == "OBJECT")
    N = L * 3 if loop else PRE + L
    start = N - L
    for rb in ribbons:
        rb["cloth"].point_cache.frame_start, rb["cloth"].point_cache.frame_end = f0, f0 + N
    sc.frame_start, sc.frame_end = f0, f0 + N
    allb = [b for rb in ribbons for b in rb["bones"]]
    keys = {k: {} for k in range(L + 1)}
    authored = {k: {} for k in range(L + 1)}
    alocal = {k: {} for k in range(L + 1)}
    for f in range(f0, f0 + N + 1):
        sc.frame_set(f)
        k = f - f0 - start
        if k < 0:
            continue
        for rb in ribbons:
            for b in rb["bones"]:
                pb = rig.pose.bones[b]
                authored[k][b] = pb.matrix.to_quaternion()
                alocal[k][b] = pb.rotation_quaternion.copy()
        keys[k] = aim()
        for b in allb:  # remove the static droop measured at rest (difference-only: cloth adds motion, not sag)
            keys[k][b] = (keys[k][b] @ OFF[b].inverted()).normalized()
    if loop:  # seamless loop: spread the end-vs-start difference over the cycle
        for b in allb:
            q0, qL = keys[0][b], keys[L][b]
            if q0.dot(qL) < 0:
                qL = -qL
            err = q0 @ qL.inverted()
            for k in range(L + 1):
                keys[k][b] = (Quaternion().slerp(err, k / L) @ keys[k][b]).normalized()
    # cloth difference in each bone's local frame: sim = authored @ delta
    delta = {k: {b: (alocal[k][b].inverted() @ keys[k][b]).normalized() for b in allb} for k in range(L + 1)}
    for k in delta:
        for b in allb:
            if delta[k][b].w < 0:
                delta[k][b] = -delta[k][b]
    tune = cfg.get("tune", {})
    for rb in ribbons:
        if tune.get(("mean", rb["bones"][0])):   # oscillate around the authored pose: remove the clip's mean offset
            for b in rb["bones"]:
                acc = Quaternion((0, 0, 0, 0))
                for k in range(L + 1):
                    q = delta[k][b]
                    acc = acc + (q if q.w >= 0 else -q)
                mean = acc.normalized()
                for k in range(L + 1):
                    delta[k][b] = (mean.inverted() @ delta[k][b]).normalized()
    scale = {rb["bones"][0]: 1.0 for rb in ribbons}
    act = bpy.data.actions[name]
    remove_rot_curves(act, allb)
    for it in range(4):
        rig.animation_data.action = act
        rig.animation_data.action_slot = next(s for s in act.slots if s.target_id_type == "OBJECT")
        for rb in ribbons:
            sca = scale[rb["bones"][0]]
            for k in range(L + 1):
                for b in rb["bones"]:
                    pb = rig.pose.bones[b]
                    pb.rotation_quaternion = (alocal[k][b] @ Quaternion().slerp(delta[k][b], sca)).normalized()
                    pb.keyframe_insert("rotation_quaternion", frame=f0 + k, group=b)
        # measure: max deviation vs the authored pose (bone world orientation, degrees)
        lag = {}
        for k in range(L + 1):
            sc.frame_set(f0 + k)
            for b in allb:
                a = math.degrees(rig.pose.bones[b].matrix.to_quaternion().rotation_difference(authored[k][b]).angle)
                lag[b] = max(lag.get(b, 0), min(a, 360 - a))
        rig.animation_data.action = None
        again = False
        for rb in ribbons:
            for b in rb["bones"]:
                lim = tune.get((name, b))
                if lim and lag[b] > lim:
                    scale[rb["bones"][0]] *= .97 * lim / lag[b]
                    again = True
        if not again:
            break
    bpy.data.actions.remove(sim)
    sc_txt = ", ".join(f"{k} x{v:.2f}" for k, v in scale.items() if v < 1)
    print(f"[s3] {name} ({'loop' if loop else 'one-shot'}, {L + 1} frames): max deviation from authored pose (deg) " +
          ", ".join(f"{b} {v:.1f}" for b, v in lag.items()) + (f"  [cloth difference scaled: {sc_txt}]" if sc_txt else ""))

OFF = calibrate()
for an in p2.SIM_ACTIONS:
    simulate(an)
sc.frame_start, sc.frame_end = 1, 250
for o in coll.objects:
    o.hide_viewport = True
bpy.ops.wm.save_mainfile()
print("[s3] done")

