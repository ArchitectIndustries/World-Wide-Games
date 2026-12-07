"""Turn a TRELLIS.2 image-to-3D mesh into a rigged, animated game fighter (original Architect Industries code).

Run inside Blender with the HD mesh already imported and normalised (character faces -Y, left = +X,
soles at z = 0). Joint positions are measured per character from orthographic grid renders of the
mesh and stored in FIGHTERS below. Steps:

  1. voxel-remesh and decimate the HD mesh, unwrap it and bake colour/ORM/normal maps from the HD mesh
  2. build the shared 19-bone humanoid (+ character extras) on the measured joints
  3. skin with bone heat (distance fallback), then force weapon vertices onto the weapon bone
  4. carry the Ascendant parts and floating props from the procedural build, re-seated on the new rig
  5. add the character's 23 choreographed actions and export the GLB
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import rig_generated as RG


def _np_co(me):
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def _apply_mod(obj, mod):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    old = obj.data
    obj.modifiers.remove(mod)
    obj.data = me
    bpy.data.meshes.remove(old)
    return me


def lowpoly(hd_name, name, tris, tex, voxel=.006, bake_size=2048):
    """Game mesh from the TRELLIS HD mesh: voxel remesh (one watertight surface, so bone heat works),
    collapse-decimate to the triangle budget, fresh UV atlas, then bake base colour, the packed
    occlusion/roughness/metal map and a tangent-space normal map from the HD mesh on the GPU."""
    hd = bpy.data.objects[hd_name]
    sc = bpy.context.scene
    me = hd.data.copy()
    me.materials.clear()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    m = obj.modifiers.new('Remesh', 'REMESH')
    m.mode, m.voxel_size, m.adaptivity = 'VOXEL', voxel, 0
    me = _apply_mod(obj, m)
    m = obj.modifiers.new('Decimate', 'DECIMATE')
    m.ratio = tris / (2 * len(me.polygons))
    m.use_collapse_triangulate = True
    me = _apply_mod(obj, m)
    me.name = name
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=.004, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in me.polygons:
        p.use_smooth = True
    imgs = {}
    for k, cs in (('col', 'sRGB'), ('orm', 'Non-Color'), ('nrm', 'Non-Color')):
        im = bpy.data.images.new(f'{name}_{k}', bake_size, bake_size, alpha=False)
        im.colorspace_settings.name = cs
        imgs[k] = im
    mat = bpy.data.materials.new(name + '_Skin')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tn = {k: nt.nodes.new('ShaderNodeTexImage') for k in imgs}
    for k, n in tn.items():
        n.image = imgs[k]
    sp = nt.nodes.new('ShaderNodeSeparateColor')
    nm = nt.nodes.new('ShaderNodeNormalMap')
    L = nt.links
    L.new(tn['col'].outputs[0], bs.inputs['Base Color'])
    L.new(tn['orm'].outputs[0], sp.inputs[0])
    L.new(sp.outputs['Green'], bs.inputs['Roughness'])
    L.new(sp.outputs['Blue'], bs.inputs['Metallic'])
    L.new(tn['nrm'].outputs[0], nm.inputs['Color'])
    L.new(nm.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], out.inputs[0])
    me.materials.append(mat)
    sc.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.cycles.samples = 4
    bk = sc.render.bake
    bk.use_selected_to_active, bk.cage_extrusion, bk.max_ray_distance, bk.margin = True, .02, .05, 6
    hd.hide_set(False)
    hd.hide_render = False
    hn = hd.data.materials[0].node_tree
    hout = next(n for n in hn.nodes if n.type == 'OUTPUT_MATERIAL')
    hbsdf = next(n for n in hn.nodes if n.type == 'BSDF_PRINCIPLED')
    htex = sorted((n for n in hn.nodes if n.type == 'TEX_IMAGE'), key=lambda n: n.name)
    emit = hn.nodes.new('ShaderNodeEmission')

    def bake(kind, key, src=None):
        for l in list(hn.links):
            if l.to_node == hout:
                hn.links.remove(l)
        if src is not None:
            hn.links.new(src, emit.inputs['Color'])
            hn.links.new(emit.outputs[0], hout.inputs['Surface'])
        else:
            hn.links.new(hbsdf.outputs[0], hout.inputs['Surface'])
        nt.nodes.active = tn[key]
        bpy.ops.object.select_all(action='DESELECT')
        hd.select_set(True)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if kind == 'NORMAL':
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        else:
            bpy.ops.object.bake(type='EMIT')

    # TRELLIS material: Image_0 = base colour, Image_1 = packed (G roughness, B metallic)
    bake('EMIT', 'col', htex[0].outputs['Color'])
    bake('EMIT', 'orm', htex[1].outputs['Color'])
    bake('NORMAL', 'nrm')
    hn.nodes.remove(emit)
    hd.hide_set(True)
    hd.hide_render = True
    for im in imgs.values():
        if tex != bake_size:
            im.scale(tex, tex)
        im.pack()
    return obj


def weapon_mask(obj, axis_xy=None, bands=(), axis='z', polyline=None, r=.05, box=None, spheres=None):
    """Vertices of a prop. Straight props (staff): within a per-band radius of a line along z,
    bands = [(z_lo, z_hi, radius[, x_max])]. Curved props (katana): within r of a polyline.
    Compact props (guns, drones, shards): inside box = (min_xyz, max_xyz) or any of spheres = [(c, r)]."""
    co = _np_co(obj.data)
    m = np.zeros(len(co), bool)
    if box is not None:
        lo, hi = np.array(box[0]), np.array(box[1])
        return np.all((co >= lo) & (co <= hi), axis=1)
    if spheres is not None:
        for c, rad in spheres:
            m |= np.linalg.norm(co - np.array(c), axis=1) < rad
        return m
    if polyline is not None:
        P = np.array(polyline, dtype=np.float32)
        for a, b in zip(P[:-1], P[1:]):
            ab = b - a
            t = np.clip(((co - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
            m |= np.linalg.norm(co - (a + t[:, None] * ab), axis=1) < r
        return m
    d = np.hypot(co[:, 0] - axis_xy[0], co[:, 1] - axis_xy[1])
    t = co[:, 2]
    for band in bands:
        lo, hi, rad = band[:3]
        bm = (d < rad) & (t >= lo) & (t < hi)
        if len(band) > 3:  # optional side limit, keeps the prop band off the shoulder next to it
            bm &= co[:, 0] < band[3]
        m |= bm
    return m


def smooth_weights(obj, factor=.5, repeat=4):
    """Soften the distance-fallback weights so joints bend without hard creases."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=factor, repeat=repeat, expand=0.0)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def split_at_mask(obj, mask):
    """Voxel remeshing fuses the prop to whatever touched it (coat, sleeve). Faces are assigned to the
    prop by majority vote, the edges between prop faces and body faces are split, and the returned
    mask marks the vertices that now belong only to prop faces, so the prop swings free instead of
    dragging stretched faces with it."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    prop = {f: sum(mask[v.index] for v in f.verts) * 2 > len(f.verts) for f in bm.faces}
    cut = [e for e in bm.edges if len(e.link_faces) >= 2 and len({prop[f] for f in e.link_faces}) > 1]
    bmesh.ops.split_edges(bm, edges=cut)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    out = np.zeros(len(bm.verts), bool)
    for v in bm.verts:
        fs = v.link_faces
        out[v.index] = bool(fs) and all(prop.get(f, False) for f in fs)
    bm.to_mesh(me)
    bm.free()
    return out, len(cut)


def force_bone(obj, mask, bone):
    vg = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
    idx = np.nonzero(mask)[0].tolist()
    for g in list(obj.vertex_groups):
        if g.name != bone:
            g.remove(idx)
    vg.add(idx, 1.0, 'REPLACE')
    return len(idx)


def carry_skinned(src_blend, src_obj, src_rig, rig, name):
    """Copy a skinned mesh from the procedural build and move each vertex with its dominant bone."""
    with bpy.data.libraries.load(src_blend, link=False) as (df, dt):
        dt.objects = [src_obj, src_rig]
    src, old = dt.objects
    obj = bpy.data.objects.new(name, src.data.copy())
    obj.data.name = name
    bpy.context.scene.collection.objects.link(obj)
    for vg in src.vertex_groups:
        obj.vertex_groups.new(name=vg.name)
    gname = {vg.index: vg.name for vg in src.vertex_groups}
    mats = {}
    for b in rig.data.bones:
        if b.name in old.data.bones:
            mats[b.name] = b.matrix_local @ old.data.bones[b.name].matrix_local.inverted()
    me = obj.data
    for v in me.vertices:
        if not v.groups:
            continue
        g = max(v.groups, key=lambda e: e.weight)
        M = mats.get(gname[g.group])
        if M is not None:
            v.co = M @ v.co
    for o in (src, old):
        bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes):
        if d.users == 0:
            bpy.data.meshes.remove(d)
    obj.name = obj.data.name = name
    obj.parent = rig
    m = obj.modifiers.new('Armature', 'ARMATURE')
    m.object = rig
    return obj


def make_aura(rig, name, color, strength=4.0):
    """Ascendant-form aura for fighters without a procedural build: a crown halo on the head bone and
    two counter-tilted energy rings on the hips, in the fighter's colour. Hidden until Ascendant."""
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    groups = {}

    def ring(bone, centre, radius, minor, tilt, seg=48):
        gi = groups.setdefault(bone, len(groups))
        res = bmesh.ops.create_circle(bm, cap_ends=False, segments=seg, radius=radius)
        vs = res['verts']
        geom = bmesh.ops.extrude_edge_only(bm, edges=list({e for v in vs for e in v.link_edges}))
        new = [g for g in geom['geom'] if isinstance(g, bmesh.types.BMVert)]
        for v in new:
            v.co = v.co * ((radius + minor) / radius)
        R = Matrix.Rotation(math.radians(tilt), 4, 'X')
        for v in vs + new:
            v.co = R @ v.co + Vector(centre)
            v[dl][gi] = 1.0

    head = rig.data.bones['head']
    hips = rig.data.bones['hips']
    ring('head', head.tail_local + Vector((0, .06, .02)), .2, .03, 70)
    ring('hips', hips.head_local, .5, .025, 8)
    ring('hips', hips.head_local + Vector((0, 0, -.06)), .6, .018, -10)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for bone in sorted(groups, key=groups.get):
        obj.vertex_groups.new(name=bone)
    mat = bpy.data.materials.new(name + '_Glow')
    mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Emission Color'].default_value = (*color, 1)
    bs.inputs['Emission Strength'].default_value = strength
    me.materials.append(mat)
    obj.parent = rig
    m = obj.modifiers.new('Armature', 'ARMATURE')
    m.object = rig
    return obj


def purge_actions():
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, use_active_scene=True,
        export_animations=True, export_animation_mode='ACTIONS',
        export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True,
        export_skins=True, export_all_influences=False, export_def_bones=False,
        export_yup=True, export_apply=False, export_materials='EXPORT', export_extras=True,
        export_image_format='WEBP', export_image_quality=82,
        export_lights=False, export_cameras=False)


# ---------------------------------------------------------------- per-character measurements
# Joints read from front/side orthographic grid renders of the normalised TRELLIS meshes plus vertex
# statistics (see docs/NEXUS_FIGHTERS_5_CONVERGENCE.md, "Art pass 3").
FIGHTERS = {
    'arcanon': dict(
        hd='Arcanon_HD', name='Arcanon', src='arcanon.blend', anim='anim_arcanon',
        tris=26000, tex=1024,
        J={
            'pelvis': (-.02, .06, 1.02), 'spine': (-.02, .06, 1.22), 'chest': (-.02, .06, 1.44),
            'neck': (-.01, .07, 1.64), 'head': (-.01, .05, 1.72), 'crown': (-.01, .04, 1.98),
            'shoulder.L': (.15, .06, 1.55), 'elbow.L': (.23, -.24, 1.50), 'wrist.L': (.30, -.52, 1.53), 'hand.L': (.33, -.68, 1.56),
            'shoulder.R': (-.19, .06, 1.55), 'elbow.R': (-.30, .25, 1.35), 'wrist.R': (-.43, .08, 1.29), 'hand.R': (-.47, .06, 1.24),
            'hip.L': (.08, .04, .98), 'knee.L': (.22, -.25, .53), 'ankle.L': (.30, -.45, .10), 'toe.L': (.31, -.62, .03),
            'hip.R': (-.11, .06, .98), 'knee.R': (-.15, .22, .52), 'ankle.R': (-.16, .39, .10), 'toe.R': (-.16, .27, .03),
        },
        extra={
            'cape1': ((0, .22, 1.44), (0, .30, 1.00), 'chest', False),
            'cape2': ((0, .30, 1.00), (0, .36, .55), 'cape1', True),
            'cape3': ((0, .36, .55), (0, .42, .12), 'cape2', True),
            'weapon': ((-.46, .055, 1.27), (-.46, .055, 1.67), 'hand.R', False),
            'artifact1': ((.55, .10, 1.72), (.55, .10, 1.80), 'hips', False),
            'artifact2': ((-.80, .22, 1.95), (-.80, .22, 2.03), 'hips', False),
            'artifact3': ((.34, .30, 2.14), (.34, .30, 2.22), 'hips', False),
        },
        non_deform=('artifact1', 'artifact2', 'artifact3'),
        # shaft radius per height band: thin through the robe (z .2-.95) so coat flaps stay on the body,
        # wide at the crescent head (its ring hangs to z 1.56 and reaches .29 m from the shaft axis),
        # but never inboard of x -.34 below z 1.75, where the right pauldron sits
        weapon=dict(axis_xy=(-.46, .055), bands=[(-.01, .2, .045), (.2, .95, .035), (.95, 1.54, .05), (1.54, 1.75, .30, -.34), (1.75, 2.3, .30)]),
        props=('artifact1', 'artifact2', 'artifact3'),
    ),
    'raijin-kade': dict(
        hd='Raijin_HD', name='RaijinKade', src='raijin-kade.blend', anim='anim_raijin',
        tris=26000, tex=1024,
        J={
            'pelvis': (0, .05, .98), 'spine': (0, .05, 1.15), 'chest': (0, .05, 1.35),
            'neck': (-.02, .08, 1.56), 'head': (-.03, .09, 1.64), 'crown': (-.03, .09, 1.84),
            'shoulder.L': (.18, .07, 1.48), 'elbow.L': (.33, .05, 1.20), 'wrist.L': (.42, -.08, .98), 'hand.L': (.44, -.13, .90),
            'shoulder.R': (-.20, .07, 1.48), 'elbow.R': (-.32, .15, 1.18), 'wrist.R': (-.35, .20, .90), 'hand.R': (-.37, .21, .80),
            'hip.L': (.10, .05, .93), 'knee.L': (.24, -.05, .50), 'ankle.L': (.33, -.12, .10), 'toe.L': (.40, -.32, .03),
            'hip.R': (-.10, .05, .93), 'knee.R': (-.22, .10, .50), 'ankle.R': (-.28, .14, .10), 'toe.R': (-.40, .05, .03),
        },
        extra={
            # katana in the right hand, low and trailing (waki-gamae), along the measured blade
            'weapon': ((-.38, .22, .76), (-.72, .144, .563), 'hand.R', False),
            'hair1': ((-.02, .08, 1.86), (-.02, .22, 1.80), 'head', False),
            'hair2': ((-.02, .22, 1.80), (-.02, .36, 1.63), 'hair1', True),
        },
        non_deform=(),
        # blade centre line sampled from the HD mesh, hilt to tip (the blade curves about 6 cm)
        weapon=dict(polyline=[(-.34, .22, .80), (-.55, .215, .65), (-.70, .205, .56), (-.90, .159, .44),
                              (-1.20, .072, .233), (-1.50, -.03, .081), (-1.60, -.06, .04)], r=.05),
        props=(),
    ),
}


def build(key, src_dir, out_path):
    import importlib
    C = FIGHTERS[key]
    purge_actions()
    for o in list(bpy.context.scene.objects):
        if o.name != C['hd'] and o.type in ('MESH', 'ARMATURE'):
            bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    body = lowpoly(C['hd'], C['name'] + '_LP', C['tris'], C['tex'])
    rig = RG.build_rig(C['name'], C['J'], C['extra'])
    held = C.get('held', [('weapon', C['weapon'])] if 'weapon' in C else [])
    # props are placed by mask, never by proximity: keep them out of the distance solve
    how, unweighted = RG.skin(body, rig, tuple(C['non_deform']) + tuple(b for b, _ in held))
    smooth_weights(body)
    nw = 0
    for bone, spec in held:
        rig.data.bones[bone].use_deform = True
        wmask, ncut = split_at_mask(body, weapon_mask(body, **spec))
        nw += force_bone(body, wmask, bone)
    src = src_dir + '\\' + C['src'] if C.get('src') else None
    asc = carry_skinned(src, C['name'] + '_Ascendant', C['name'] + '_Rig', rig, C['name'] + '_Ascendant') if src else None
    if not asc and C.get('aura'):
        asc = make_aura(rig, C['name'] + '_Ascendant', C['aura'])
    if asc:
        asc['nexus_role'] = 'ascendant'
    props = RG.carry_props(src, C['name'], rig, bones=C['props'], name=C['name'] + '_Artifacts') if src and C.get('props') else None
    for coll in (bpy.data.meshes, bpy.data.armatures):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    if props:
        props.data.name = props.name
    body.name = C['name']
    body.data.name = C['name']
    purge_actions()
    anim = importlib.import_module(C['anim'])
    importlib.reload(anim)
    ACT = anim.add_actions(rig, key) if C.get('anim_keyed') else anim.add_actions(rig)
    rig.animation_data_create()
    rig.animation_data.action = None
    for act in ACT:
        tr = rig.animation_data.nla_tracks.new()
        tr.name = act.name
        tr.strips.new(act.name, int(act.frame_range[0]), act)
        tr.mute = True
    rig['nexus_fighter'] = key
    rig['nexus_source'] = 'trellis2'
    rig['nexus_actions'] = ','.join(a.name for a in ACT)
    objs = [rig, body] + [o for o in (asc, props) if o]
    export(out_path, objs)
    body.data.calc_loop_triangles()
    return dict(skin=how, unweighted=unweighted, weapon_verts=nw, actions=len(ACT),
                tris=len(body.data.loop_triangles), verts=len(body.data.vertices))
