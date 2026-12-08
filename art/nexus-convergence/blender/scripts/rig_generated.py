"""Rig an image-to-3D (TRELLIS.2) character mesh with the Nexus Convergence fighter rig.

Run inside Blender (tested with 5.3 on the owner's workstation). Steps:
  1. import the generated GLB, join it into one mesh, orient it to face -Y, stand it on
     the floor and scale it to fighter height (1.86 m to the crown);
  2. optionally decimate to a runtime triangle budget;
  3. build the shared humanoid armature from joint positions read off front/side renders
     (same bone names and hierarchy as nxlib.HUMANOID, plus the character's extra bones);
  4. skin with Blender's automatic (bone heat) weights, falling back to a distance-based
     solver for meshes heat weighting cannot solve;
  5. carry the character's weapon and floating props over from the procedural .blend;
  6. author the character's 23 actions with the same anim_<id>.py choreography, which is
     expressed as aim/IK targets and therefore solves on this rest pose too;
  7. export the runtime GLB.

Original Architect Industries code.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

HEIGHT = 1.86


def import_generated(path, name, yaw_deg=0.0, height=HEIGHT, decimate_to=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    for o in new:
        if o is not obj and o.name in bpy.data.objects and o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    obj.parent = None
    obj.name = name
    obj.data.name = name
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.rotation_euler[2] += math.radians(yaw_deg)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in obj.data.vertices]
    zmin = min(v.z for v in vs)
    zmax = max(v.z for v in vs)
    s = height / (zmax - zmin)
    feet = [v for v in vs if v.z < zmin + .06 * (zmax - zmin)]
    cx = sum(v.x for v in feet) / len(feet)
    cy = sum(v.y for v in feet) / len(feet)
    obj.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -zmin)))
    obj.data.update()
    if decimate_to:
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        if tris > decimate_to:
            m = obj.modifiers.new('Decimate', 'DECIMATE')
            m.ratio = decimate_to / tris
            m.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=m.name)
    return obj


def build_rig(name, J, extra=None):
    """J: joint name -> (x, y, z) in character space (faces -Y, left = +X)."""
    V = Vector
    bones = {
        'hips': (J['pelvis'], J['spine'], None, False),
        'spine': (J['spine'], J['chest'], 'hips', True),
        'chest': (J['chest'], J['neck'], 'spine', True),
        'neck': (J['neck'], J['head'], 'chest', True),
        'head': (J['head'], J['crown'], 'neck', True),
    }
    for s in ('L', 'R'):
        bones.update({
            f'upper_arm.{s}': (J[f'shoulder.{s}'], J[f'elbow.{s}'], f'shoulder.{s}', False),
            f'forearm.{s}': (J[f'elbow.{s}'], J[f'wrist.{s}'], f'upper_arm.{s}', True),
            f'hand.{s}': (J[f'wrist.{s}'], J[f'hand.{s}'], f'forearm.{s}', True),
            f'thigh.{s}': (J[f'hip.{s}'], J[f'knee.{s}'], 'hips', False),
            f'shin.{s}': (J[f'knee.{s}'], J[f'ankle.{s}'], f'thigh.{s}', True),
            f'foot.{s}': (J[f'ankle.{s}'], J[f'toe.{s}'], f'shin.{s}', True),
        })
        # the shoulder bone starts near the sternum and ends at the arm socket
        sh = V(J[f'shoulder.{s}'])
        bones[f'shoulder.{s}'] = (V((sh.x * .15, sh.y, sh.z + .01)), sh, 'chest', False)
    if extra:
        bones.update(extra)
    data = bpy.data.armatures.new(name + '_Rig')
    rig = bpy.data.objects.new(name + '_Rig', data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for b, (h, t, parent, conn) in bones.items():
        e = data.edit_bones.new(b)
        e.head, e.tail, e.roll = V(h), V(t), 0
        eb[b] = e
    for b, (h, t, parent, conn) in bones.items():
        if parent:
            eb[b].parent = eb[parent]
            eb[b].use_connect = conn
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    rig['nexus_bones'] = len(bones)
    return rig


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length


def distance_weights(obj, rig, deform, falloff=4.0, keep=3):
    """Fallback skinning: inverse-distance weights to bone segments, side-aware for limbs."""
    segs = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in rig.data.bones if b.name in deform}
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    groups = {n: obj.vertex_groups.new(name=n) for n in segs}
    for v in obj.data.vertices:
        p = v.co
        ds = []
        for n, (a, b) in segs.items():
            side = n.endswith('.L') and p.x < -.03 or n.endswith('.R') and p.x > .03
            d = _seg_dist(p, a, b) * (3.0 if side else 1.0)
            ds.append((d, n))
        ds.sort()
        ds = ds[:keep]
        ws = [(1.0 / max(d, .005) ** falloff, n) for d, n in ds]
        tot = sum(w for w, _ in ws)
        for w, n in ws:
            groups[n].add([v.index], w / tot, 'REPLACE')


def skin(obj, rig, non_deform=()):
    for b in rig.data.bones:
        b.use_deform = b.name not in non_deform
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    ok = True
    try:
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    except Exception:
        ok = False
    # bone heat leaves vertices unweighted when it fails on fragmented meshes
    unweighted = sum(1 for v in obj.data.vertices if not v.groups)
    if not ok or unweighted > .02 * len(obj.data.vertices):
        distance_weights(obj, rig, [b.name for b in rig.data.bones if b.use_deform])
        obj.parent = rig
        if not any(m.type == 'ARMATURE' for m in obj.modifiers):
            m = obj.modifiers.new('Armature', 'ARMATURE')
            m.object = rig
        return 'distance', unweighted
    return 'heat', unweighted


def carry_props(src_blend, src_mesh, rig, bones=('weapon', 'artifact1', 'artifact2', 'artifact3'), name='Props'):
    """Copy faces skinned to prop bones from the procedural character and re-seat them on rig."""
    with bpy.data.libraries.load(src_blend, link=False) as (df, dt):
        dt.objects = [src_mesh, src_mesh + '_Rig'] if (src_mesh + '_Rig') in df.objects else [src_mesh]
    src = [o for o in dt.objects if o and o.type == 'MESH'][0]
    old_rig = [o for o in dt.objects if o and o.type == 'ARMATURE']
    old_rig = old_rig[0] if old_rig else None
    me = src.data.copy()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    keep = {src.vertex_groups[b].index for b in bones if b in src.vertex_groups}
    bm = bmesh.new()
    bm.from_mesh(me)
    dl = bm.verts.layers.deform.active
    drop = [v for v in bm.verts if not any(g in keep and w > .5 for g, w in v[dl].items())]
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    if old_rig:  # move each prop from its old bone rest to the new bone rest
        for b in bones:
            if b not in src.vertex_groups or b not in rig.data.bones or b not in old_rig.data.bones:
                continue
            gi = src.vertex_groups[b].index
            M = rig.data.bones[b].matrix_local @ old_rig.data.bones[b].matrix_local.inverted()
            for v in bm.verts:
                if v[dl].get(gi, 0) > .5:
                    v.co = M @ v.co
    bm.to_mesh(me)
    bm.free()
    for o in dt.objects:
        if o and o is not obj and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    obj.parent = rig
    m = obj.modifiers.new('Armature', 'ARMATURE')
    m.object = rig
    return obj
