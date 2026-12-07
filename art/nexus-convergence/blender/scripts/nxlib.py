"""Nexus Convergence Blender production library (original Architect Industries code).

Run inside Blender 4.2+ (bpy). Provides:
  * mesh authoring helpers (lofts, tubes, sculpted ellipsoids, plates) built with bmesh
  * a humanoid armature template with weapon, cape, hair and artifact bones
  * per-part skinning (rigid or blended vertex weights)
  * an aim-based pose solver so animation keys read as directions in character space
  * action authoring (one Blender Action per gameplay clip) and GLB export

Character space follows Blender conventions: +Z up, the fighter faces -Y,
the fighter's left side is +X. The glTF exporter converts this to Y-up, +Z forward.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Quaternion

FPS = 30
TAU = math.pi * 2


# ---------------------------------------------------------------- scene utils
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.unit_settings.system = 'METRIC'
    return scene


def material(name, color, metal=0.0, rough=0.5, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*emit, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
    if alpha < 1:
        bsdf.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
    m.diffuse_color = (*color, 1)
    return m


# ---------------------------------------------------------------- geometry
class Part:
    """A bmesh under construction plus its material and skin weights."""

    def __init__(self, name, mat, weights):
        self.name, self.mat, self.weights = name, mat, weights
        self.bm = bmesh.new()
        self.bm.loops.layers.uv.new('UVMap')
        self.uv_fn = None


def ring(center, rx, ry, n=16, rot=0.0, fn=None):
    cx, cy, cz = center
    pts = []
    for i in range(n):
        a = rot + TAU * i / n
        r = fn(a) if fn else 1.0
        pts.append(Vector((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r, cz)))
    return pts


def loft(bm, rings, cap_start=True, cap_end=True, closed=True):
    """Join point rings (equal counts) with quads; rings can be any orientation.

    UVs are written in metres (u along each ring, v along the sweep), so tiling
    textures keep a constant texel density across parts.
    """
    verts = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    span = n if closed else n - 1
    uvl = bm.loops.layers.uv.verify()
    cent = [sum((Vector(p) for p in r), Vector()) / n for r in rings]
    vco = [0.0]
    for a, b in zip(cent, cent[1:]):
        vco.append(vco[-1] + (b - a).length)
    uco = []
    for r in rings:
        u = [0.0]
        for i in range(span):
            u.append(u[-1] + (Vector(r[(i + 1) % n]) - Vector(r[i])).length)
        uco.append(u)
    for k, (a, b) in enumerate(zip(verts, verts[1:])):
        for i in range(span):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            for l, uv in zip(f.loops, ((uco[k][i], vco[k]), (uco[k][i + 1], vco[k]), (uco[k + 1][i + 1], vco[k + 1]), (uco[k + 1][i], vco[k + 1]))):
                l[uvl].uv = uv
    if closed and cap_start:
        c = bm.verts.new(sum((v.co for v in verts[0]), Vector()) / n)
        for i in range(n):
            bm.faces.new((verts[0][(i + 1) % n], verts[0][i], c))
    if closed and cap_end:
        c = bm.verts.new(sum((v.co for v in verts[-1]), Vector()) / n)
        for i in range(n):
            bm.faces.new((verts[-1][i], verts[-1][(i + 1) % n], c))
    return verts


def frame_along(path):
    """Parallel-transport frames for a polyline; returns (tangent, normal, binormal) per point."""
    out = []
    t0 = (path[1] - path[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < .9 else Vector((1, 0, 0))
    n = t0.cross(ref).normalized()
    for i, p in enumerate(path):
        if i == 0:
            t = t0
        elif i == len(path) - 1:
            t = (path[i] - path[i - 1]).normalized()
        else:
            t = (path[i + 1] - path[i - 1]).normalized()
        n = (n - t * n.dot(t)).normalized()
        out.append((t, n, t.cross(n)))
    return out


def tube(bm, path, radii, n=10, flat=1.0, twist=0.0, caps=True):
    """Sweep a (possibly flattened) circle along path points with per-point radii."""
    path = [Vector(p) for p in path]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(path)
    rings = []
    for k, (p, (t, nrm, bnm)) in enumerate(zip(path, frame_along(path))):
        r = radii[k]
        pts = []
        for i in range(n):
            a = TAU * i / n + twist * k
            pts.append(p + nrm * math.cos(a) * r + bnm * math.sin(a) * r * flat)
        rings.append(pts)
    return loft(bm, rings, caps, caps)


def ellipsoid(bm, center, radii, seg=24, rings_n=16, sculpt=None):
    """UV ellipsoid; sculpt(x,y,z unit-sphere coords) -> displacement scale or Vector offset."""
    cx, cy, cz = center
    rx, ry, rz = radii
    rings = []
    for j in range(1, rings_n):
        phi = math.pi * j / rings_n
        pts = []
        for i in range(seg):
            th = TAU * i / seg
            u = Vector((math.sin(phi) * math.cos(th), math.sin(phi) * math.sin(th), math.cos(phi)))
            p = Vector((u.x * rx, u.y * ry, u.z * rz))
            if sculpt:
                d = sculpt(u)
                p = p * d if isinstance(d, (float, int)) else p + d
            pts.append(Vector((cx, cy, cz)) + p)
        rings.append(pts)
    verts = loft(bm, rings, False, False)
    top = bm.verts.new(Vector((cx, cy, cz + rz * (sculpt(Vector((0, 0, 1))) if sculpt and not isinstance(sculpt(Vector((0, 0, 1))), Vector) else 1))))
    bot = bm.verts.new(Vector((cx, cy, cz - rz)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((verts[0][j], verts[0][i], top))
        bm.faces.new((verts[-1][i], verts[-1][j], bot))
    return verts


def box(bm, center, size, bevel=0.0, rot=None):
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ rot.to_4x4()
    m = m @ Matrix.Diagonal((*size, 1))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=res['verts'] + [e for e in bm.edges if all(v in res['verts'] for v in e.verts)],
                        offset=bevel, segments=2, affect='EDGES', profile=.5)
    return res['verts']


def plate(bm, corners, thickness=0.012, subdiv=3, bulge=0.0, normal=None):
    """Curved armor plate from 4 corners (a,b,c,d), bulged along its normal, with thickness."""
    a, b, c, d = [Vector(p) for p in corners]
    nrm = normal or (b - a).cross(d - a).normalized()
    grid = []
    for j in range(subdiv + 1):
        v = j / subdiv
        row = []
        for i in range(subdiv + 1):
            u = i / subdiv
            p = a.lerp(b, u).lerp(d.lerp(c, u), v)
            p = p + nrm * bulge * math.sin(math.pi * u) * (0.6 + 0.4 * math.sin(math.pi * v))
            row.append(p)
        grid.append(row)
    front = [[bm.verts.new(p + nrm * thickness / 2) for p in row] for row in grid]
    back = [[bm.verts.new(p - nrm * thickness / 2) for p in row] for row in grid]
    uvl = bm.loops.layers.uv.verify()
    W, H = (b - a).length, (d - a).length
    for j in range(subdiv):
        for i in range(subdiv):
            f = bm.faces.new((front[j][i], front[j][i + 1], front[j + 1][i + 1], front[j + 1][i]))
            g = bm.faces.new((back[j][i], back[j + 1][i], back[j + 1][i + 1], back[j][i + 1]))
            for face, ids in ((f, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))), (g, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)))):
                for l, (ii, jj) in zip(face.loops, ids):
                    l[uvl].uv = (W * ii / subdiv, H * jj / subdiv)
    edge = [front[0][i] for i in range(subdiv + 1)] + [front[j][subdiv] for j in range(1, subdiv + 1)] + \
           [front[subdiv][i] for i in range(subdiv - 1, -1, -1)] + [front[j][0] for j in range(subdiv - 1, 0, -1)]
    edgeb = [back[0][i] for i in range(subdiv + 1)] + [back[j][subdiv] for j in range(1, subdiv + 1)] + \
            [back[subdiv][i] for i in range(subdiv - 1, -1, -1)] + [back[j][0] for j in range(subdiv - 1, 0, -1)]
    for i in range(len(edge)):
        j = (i + 1) % len(edge)
        bm.faces.new((edge[j], edge[i], edgeb[i], edgeb[j]))


def torus(bm, center, R, r, seg=32, side=8, axis='Z', arc=1.0):
    rings = []
    count = seg if arc >= 1 else seg + 1
    for i in range(count):
        a = TAU * arc * i / seg
        c = Vector((math.cos(a) * R, math.sin(a) * R, 0))
        out = Vector((math.cos(a), math.sin(a), 0))
        pts = [c + out * math.cos(TAU * k / side) * r + Vector((0, 0, 1)) * math.sin(TAU * k / side) * r for k in range(side)]
        rings.append(pts)
    if arc >= 1:
        rings.append(rings[0])
    rot = {'Z': Matrix(), 'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
    rings = [[Vector(center) + (rot @ p) for p in rr] for rr in rings]
    if arc >= 1:
        verts = [[bm.verts.new(p) for p in rr] for rr in rings[:-1]]
        verts.append(verts[0])
        for a_, b_ in zip(verts, verts[1:]):
            for k in range(side):
                bm.faces.new((a_[k], a_[(k + 1) % side], b_[(k + 1) % side], b_[k]))
    else:
        loft(bm, rings, True, True)


def crystal(bm, base, tip, r, sides=6, mid=0.35):
    base, tip = Vector(base), Vector(tip)
    axis = tip - base
    m = base + axis * mid
    t = axis.normalized()
    ref = Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0))
    n = t.cross(ref).normalized()
    b = t.cross(n)
    ringv = [bm.verts.new(m + (n * math.cos(TAU * i / sides) + b * math.sin(TAU * i / sides)) * r) for i in range(sides)]
    vb, vt = bm.verts.new(base), bm.verts.new(tip)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((ringv[i], ringv[j], vt))
        bm.faces.new((ringv[j], ringv[i], vb))


# ---------------------------------------------------------------- armature
HUMANOID = {
    # name: (head, tail, parent, connected)
    'hips': ((0, 0, .98), (0, 0, 1.10), None, False),
    'spine': ((0, 0, 1.10), (0, 0, 1.28), 'hips', True),
    'chest': ((0, 0, 1.28), (0, 0, 1.48), 'spine', True),
    'neck': ((0, 0, 1.48), (0, -.01, 1.58), 'chest', True),
    'head': ((0, -.01, 1.58), (0, -.01, 1.82), 'neck', True),
}
for s, k in (('L', 1), ('R', -1)):
    HUMANOID.update({
        f'shoulder.{s}': ((.03 * k, 0, 1.44), (.17 * k, 0, 1.44), 'chest', False),
        f'upper_arm.{s}': ((.18 * k, 0, 1.43), (.36 * k, 0, 1.21), f'shoulder.{s}', False),
        f'forearm.{s}': ((.36 * k, 0, 1.21), (.52 * k, -.03, 1.01), f'upper_arm.{s}', True),
        f'hand.{s}': ((.52 * k, -.03, 1.01), (.58 * k, -.04, .93), f'forearm.{s}', True),
        f'thigh.{s}': ((.10 * k, 0, .98), (.11 * k, 0, .54), 'hips', False),
        f'shin.{s}': ((.11 * k, 0, .54), (.11 * k, .02, .10), f'thigh.{s}', True),
        f'foot.{s}': ((.11 * k, .02, .10), (.11 * k, -.15, .02), f'shin.{s}', True),
    })


def build_armature(name, extra=None, scale=1.0):
    bones = dict(HUMANOID)
    if extra:
        bones.update(extra)
    data = bpy.data.armatures.new(name + '_Rig')
    obj = bpy.data.objects.new(name + '_Rig', data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for bname, (h, t, parent, conn) in bones.items():
        b = data.edit_bones.new(bname)
        b.head = Vector(h) * scale
        b.tail = Vector(t) * scale
        b.roll = 0
        eb[bname] = b
    for bname, (h, t, parent, conn) in bones.items():
        if parent:
            eb[bname].parent = eb[parent]
            eb[bname].use_connect = conn
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in obj.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    obj['nexus_bones'] = len(bones)
    return obj


def finalize_mesh(name, rig, parts, smooth_angle=0.6):
    """Merge parts into one skinned mesh with material slots and vertex groups."""
    me = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    mats = []
    bm_all = bmesh.new()
    deform = bm_all.verts.layers.deform.verify()
    group_index = {}

    def gi(bone):
        if bone not in group_index:
            group_index[bone] = len(group_index)
            obj.vertex_groups.new(name=bone)
        return group_index[bone]

    for part in parts:
        if part.mat not in mats:
            mats.append(part.mat)
        mi = mats.index(part.mat)
        bm = part.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        tmp = bpy.data.meshes.new('tmp')
        bm.to_mesh(tmp)
        offset = len(bm_all.verts)
        foff = len(bm_all.faces)
        bm_all.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        bm_all.verts.ensure_lookup_table()
        if part.uv_fn:
            bm_all.faces.ensure_lookup_table()
            uvl = bm_all.loops.layers.uv.verify()
            for f in bm_all.faces[foff:]:
                uvs = [list(part.uv_fn(l.vert.co)) for l in f.loops]
                us = [u[0] for u in uvs]
                if max(us) - min(us) > .5:
                    for u in uvs:
                        if u[0] < .5:
                            u[0] += 1
                for l, u in zip(f.loops, uvs):
                    l[uvl].uv = u
        new_verts = bm_all.verts[offset:]
        for v in new_verts:
            w = part.weights(v.co) if callable(part.weights) else {part.weights: 1.0}
            tot = sum(w.values()) or 1
            for bone, val in w.items():
                if val > 1e-4:
                    v[deform][gi(bone)] = val / tot
        part.bm.free()
        part.offset = offset
    # assign material indices per vertex range
    bm_all.verts.index_update()
    bm_all.faces.ensure_lookup_table()
    ranges = []
    acc = 0
    for part in parts:
        ranges.append((part.offset, mats.index(part.mat)))
    ranges.sort()
    for f in bm_all.faces:
        vi = f.verts[0].index
        mi = 0
        for start, m in ranges:
            if vi >= start:
                mi = m
        f.material_index = mi
        f.smooth = True
    bm_all.to_mesh(me)
    bm_all.free()
    if me.uv_layers:
        me.uv_layers[0].name = 'UVMap'
    for m in mats:
        me.materials.append(m)
    me.validate()
    obj.parent = rig
    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    try:
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth_by_angle(angle=smooth_angle)
    except Exception:
        pass
    return obj


# ---------------------------------------------------------------- weights
def blend_z(bones_z):
    """Weights blended by height: bones_z = [(bone, z_center), ...] sorted low->high."""
    def f(co):
        z = co.z
        if z <= bones_z[0][1]:
            return {bones_z[0][0]: 1}
        for (b0, z0), (b1, z1) in zip(bones_z, bones_z[1:]):
            if z0 <= z <= z1:
                t = (z - z0) / (z1 - z0)
                t = t * t * (3 - 2 * t)
                return {b0: 1 - t, b1: t}
        return {bones_z[-1][0]: 1}
    return f


def skirt_weights(top_z, bottom_z, hips='hips', follow=0.75):
    """Lower robe/tasset vertices follow the thigh on their side."""
    def f(co):
        t = max(0.0, min(1.0, (top_z - co.z) / (top_z - bottom_z)))
        side = 'thigh.L' if co.x > 0 else 'thigh.R'
        lat = min(1.0, abs(co.x) / .09)
        w = follow * t * lat
        shin = 'shin.L' if co.x > 0 else 'shin.R'
        out = {hips: 1 - w, side: w}
        if co.z < .5:
            s = min(1.0, (.5 - co.z) / .3) * .35 * lat
            out[shin] = s
            out[side] *= (1 - s)
        return out
    return f


def chain_weights(chain):
    """chain = [(bone, z)] top->bottom along a hanging chain (cape, hair)."""
    rev = sorted(chain, key=lambda c: c[1])
    return blend_z(rev)


# ---------------------------------------------------------------- posing
class Poser:
    """Aim-based pose solver.

    pose = {bone: dict(dir=Vector|tuple, z=Vector|tuple optional, loc=offset for hips)}
    Directions are expressed in character space; unspecified bones keep their rest
    orientation relative to their parent.
    """

    def __init__(self, rig):
        self.rig = rig
        self.order = []
        seen = set()
        bones = rig.data.bones

        def visit(b):
            if b.name in seen:
                return
            if b.parent:
                visit(b.parent)
            seen.add(b.name)
            self.order.append(b.name)
        for b in bones:
            visit(b)

    def solve(self, pose):
        bones = self.rig.data.bones
        posed = {}
        basis = {}
        override = {}
        for name in self.order:
            b = bones[name]
            rest = b.matrix_local.copy()
            spec = pose.get(name)
            if name in override:
                spec = dict(spec or {})
                spec['dir'] = override.pop(name)
            if b.parent:
                prest = b.parent.matrix_local
                rest_rel = prest.inverted() @ rest
                default = posed[b.parent.name] @ rest_rel
            else:
                rest_rel = rest
                default = rest.copy()
            if spec is None:
                m = default
            else:
                rot = default.to_3x3()
                if 'ik' in spec:
                    child = [c for c in b.children if c.use_connect][0]
                    A = default.translation + Vector(spec.get('loc', (0, 0, 0)))
                    T = Vector(spec['ik'])
                    a, c_len = b.length, child.length
                    dvec = T - A
                    d = max(1e-4, min(dvec.length, (a + c_len) * 0.999))
                    u = dvec.normalized()
                    cosA = max(-1, min(1, (a * a + d * d - c_len * c_len) / (2 * a * d)))
                    pole = Vector(spec.get('pole', (0, -1, 0)))
                    w = pole - u * pole.dot(u)
                    if w.length < 1e-5:
                        w = Vector((0, -1, 0)) - u * (-u.y)
                    w.normalize()
                    up_dir = u * cosA + w * math.sqrt(max(0, 1 - cosA * cosA))
                    elbow = A + up_dir * a
                    spec = dict(spec)
                    spec['dir'] = up_dir
                    override[child.name] = (A + u * d - elbow).normalized()
                if 'dir' in spec:
                    d = Vector(spec['dir']).normalized()
                    y_cur = rot.col[1].normalized()
                    q = y_cur.rotation_difference(d)
                    rot = q.to_matrix() @ rot
                    if 'z' in spec:
                        zt = Vector(spec['z'])
                        zt = (zt - d * zt.dot(d))
                        if zt.length > 1e-5:
                            zt.normalize()
                            zc = rot.col[2].normalized()
                            ang = math.atan2(d.dot(zc.cross(zt)), zc.dot(zt))
                            rot = Matrix.Rotation(ang, 3, d) @ rot
                    if 'twist' in spec:
                        rot = Matrix.Rotation(spec['twist'], 3, d) @ rot
                head = default.translation.copy()
                if b.parent and b.use_connect:
                    head = posed[b.parent.name] @ Vector((0, b.parent.length, 0))
                if 'loc' in spec:
                    head = head + Vector(spec['loc'])
                if 'at' in spec:  # absolute character-space target for a free (unconnected) prop bone
                    head = head + Vector(spec['at']) - rest.translation
                m = Matrix.Translation(head) @ rot.to_4x4()
            posed[name] = m
            parent_posed = posed[b.parent.name] if b.parent else Matrix()
            basis[name] = rest_rel.inverted() @ parent_posed.inverted() @ m
        return basis

    def key(self, pose, frame):
        basis = self.solve(pose)
        for name, mb in basis.items():
            pb = self.rig.pose.bones[name]
            loc, rot, _ = mb.decompose()
            pb.rotation_quaternion = rot
            pb.keyframe_insert('rotation_quaternion', frame=frame, group=name)
            if not self.rig.data.bones[name].use_connect:
                pb.location = loc
                pb.keyframe_insert('location', frame=frame, group=name)


def make_action(rig, poser, name, keys, loop=True):
    """keys: [(frame, pose_dict)]; loops copy the first key to the end frame."""
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    for frame, pose in keys:
        poser.key(pose, frame)
    for fc in action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
    _fix_quat_continuity(act)
    act['loop'] = loop
    act.frame_range = (keys[0][0], keys[-1][0])
    return act


def action_fcurves(act):
    """F-curves of an action on Blender 4.x (act.fcurves) and 5.x (slotted layers/channelbags)."""
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def _fix_quat_continuity(act):
    # keep quaternions on the short path between keys
    by_bone = {}
    for fc in action_fcurves(act):
        if fc.data_path.endswith('rotation_quaternion'):
            by_bone.setdefault(fc.data_path, [None] * 4)[fc.array_index] = fc
    for path, curves in by_bone.items():
        if None in curves:
            continue
        n = len(curves[0].keyframe_points)
        prev = None
        for i in range(n):
            q = Quaternion([curves[c].keyframe_points[i].co[1] for c in range(4)])
            if prev is not None and prev.dot(q) < 0:
                for c in range(4):
                    kp = curves[c].keyframe_points[i]
                    kp.co[1] = -kp.co[1]
                    kp.handle_left[1] = -kp.handle_left[1]
                    kp.handle_right[1] = -kp.handle_right[1]
                q = -q
            prev = q
        for c in curves:
            c.update()


def push_actions_to_nla(rig):
    rig.animation_data_create()
    rig.animation_data.action = None
    for act in bpy.data.actions:
        tr = rig.animation_data.nla_tracks.new()
        tr.name = act.name
        st = tr.strips.new(act.name, int(act.frame_range[0]), act)
        tr.mute = True


# ---------------------------------------------------------------- vector helpers
def V(x, y, z):
    return Vector((x, y, z))


def lerp(a, b, t):
    return a + (b - a) * t


def ang_dir(yaw_deg, pitch_deg):
    """Direction from yaw (0 = forward/-Y, +90 = character's left/+X) and pitch (+ up)."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return V(math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))


def export_glb(path, objects, animations=True):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True,
        export_animations=animations, export_animation_mode='ACTIONS' if animations else 'ACTIVE_ACTIONS',
        export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True,
        export_skins=True, export_all_influences=False, export_def_bones=False,
        export_yup=True, export_apply=False, export_materials='EXPORT', export_extras=True,
        export_image_format='WEBP', export_image_quality=86,
        export_lights=False, export_cameras=False)


def stats(objs):
    tris = 0
    for o in objs:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    return tris
