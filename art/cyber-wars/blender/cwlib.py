"""Shared helpers for the Viridia art build (Blender 4.2 LTS, headless)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler, noise, Quaternion

SRC = os.environ.get('CW_SRC', '/tmp/w/ph')
HUMAN = os.environ.get('CW_HUMAN', '/tmp/w/src/human/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend')
OUT = os.environ.get('CW_OUT', '/tmp/w/out')
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 24
    s.cycles.use_denoising = False
    return s


def obj(name, mesh):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def active(o, only=True):
    if only:
        for x in bpy.context.selected_objects:
            x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear()
    o.data = me
    return o


def mod(o, kind, apply=True, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    if apply:
        apply_mods(o)
    return m


def join(objs, name):
    objs = [o for o in objs if o]
    for x in bpy.context.selected_objects:
        x.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def smooth(o, angle=40):
    me = o.data
    for p in me.polygons:
        p.use_smooth = True
    active(o)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
        apply_mods(o)
    except Exception:
        pass
    return o


def from_bm(name, bm, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me)
    if mat:
        me.materials.append(mat)
    return o


def lathe(name, profile, seg=24, mat=None, cap=True):
    """profile = [(radius, z)] bottom to top."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((math.cos(i / seg * math.tau) * r, math.sin(i / seg * math.tau) * r, z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(name, bm, mat)


def tube(name, pts, radii, seg=10, mat=None, cap=True, square=0.0):
    """Swept tube through pts with per-point radius (or (rx, ry))."""
    bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    rings = []
    up = Vector((0, 0, 1))
    prev = None
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        if prev is None:
            side = d.cross(up)
            if side.length < 1e-3:
                side = d.cross(Vector((0, 1, 0)))
        else:
            side = prev - d * prev.dot(d)
        side.normalize()
        prev = side
        other = d.cross(side).normalized()
        r = radii[k] if not isinstance(radii, (int, float)) else radii
        rx, ry = r if isinstance(r, (tuple, list)) else (r, r)
        ring = []
        for i in range(seg):
            a = i / seg * math.tau
            c, s = math.cos(a), math.sin(a)
            if square:
                e = 1 - square * .7
                c = math.copysign(abs(c) ** e, c)
                s = math.copysign(abs(s) ** e, s)
            ring.append(bm.verts.new(p + side * c * rx + other * s * ry))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(name, bm, mat)


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=.02, seg=2, cuts=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    if bevel:
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle() > .5]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=seg, affect='EDGES', profile=.6)
    o = from_bm(name, bm, mat)
    o.location = loc
    o.rotation_euler = rot
    bake_xf(o)
    return o


def bake_xf(o):
    bpy.context.view_layer.update()
    o.data.transform(o.matrix_basis)
    o.matrix_basis = Matrix.Identity(4)
    return o


def xf(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale,) * 3
    o.data.transform(Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(scale)))
    o.data.update()
    return o


def copy(o, name=None):
    c = o.copy()
    c.data = o.data.copy()
    c.name = name or o.name
    bpy.context.scene.collection.objects.link(c)
    return c


def weather(o, amp=.03, scale=1.5, seed=0, fine=.3):
    """Displace along normals with fractal noise: eroded, hand-cut stone."""
    me = o.data
    me.calc_loop_triangles()
    n = [v.normal.copy() for v in me.vertices]
    off = Vector((seed * 7.3, seed * 3.1, seed * 1.7))
    for v in me.vertices:
        p = v.co * scale + off
        d = noise.fractal(p, 1, 2, 4) * amp + noise.noise(p * 5) * amp * fine
        v.co += n[v.index] * d
    me.update()
    return o


def boxuv(o, scale=1.0, name='UVMap'):
    """World-scale cube projection (1 UV unit = `scale` metres)."""
    me = o.data
    uv = me.uv_layers.get(name) or me.uv_layers.new(name=name)
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                t = (c.y * math.copysign(1, n.x), c.z)
            elif ax == 1:
                t = (-c.x * math.copysign(1, n.y), c.z)
            else:
                t = (c.x, c.y)
            uv.data[li].uv = (t[0] / scale, t[1] / scale)
    return o


def principled(name, color=(.5, .5, .5), rough=.7, metal=0., emis=None, strength=1.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emis:
        b.inputs['Emission Color'].default_value = (*emis, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


def stage(cam, target, lens=60, res=(700, 900), bg=(.42, .46, .44), sun=3.2):
    s = bpy.context.scene
    w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .8
    c = bpy.data.objects.get('CAM')
    if not c:
        c = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM'))
        s.collection.objects.link(c)
        for nm, e, ang, rot in (('KEY', sun, .1, (.9, .1, .7)), ('RIM', sun * .6, .2, (-1.1, 0, 2.9))):
            l = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN'))
            l.data.energy = e
            l.data.angle = ang
            l.rotation_euler = rot
            s.collection.objects.link(l)
    c.data.lens = lens
    c.location = cam
    c.rotation_euler = (Vector(target) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler()
    s.camera = c
    s.render.resolution_x, s.render.resolution_y = res


def shot(path, samples=16):
    s = bpy.context.scene
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.filepath = path
    s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)


def export(objs, path, anim=False, draco=False, **kw):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    a = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=not anim,
             export_animations=anim, export_image_format='WEBP', export_image_quality=82, export_cameras=False,
             export_lights=False, export_extras=True, export_tangents=False, use_active_scene=True)
    if anim:
        a.update(export_animation_mode='ACTIONS', export_force_sampling=True, export_skins=True, export_def_bones=False,
                 export_optimize_animation_size=True, export_anim_slide_to_zero=True)
    a.update(kw)
    bpy.ops.export_scene.gltf(**a)
    print('EXPORT', path, os.path.getsize(path) // 1024, 'KB')


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


# ---------------------------------------------------------- material library
def _n(m):
    nt = m.node_tree
    return nt, nt.nodes['Principled BSDF'], nt.nodes.new, nt.links.new


def _ramp(N, a, b, pa=.35, pb=.68):
    r = N('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = pa
    r.color_ramp.elements[1].position = pb
    r.color_ramp.elements[0].color = (*a, 1)
    r.color_ramp.elements[1].color = (*b, 1)
    return r


def stone(name, lo=(.10, .095, .075), hi=(.36, .33, .25), moss=.6, mosscol=(.055, .095, .018), crack=.6, scale=2.2, glyph=0.):
    """Weathered carved stone with cracks, cavity grime and moss on upward faces."""
    m = principled(name, hi, .86)
    nt, b, N, L = _n(m)
    tc = N('ShaderNodeTexCoord')
    n1 = N('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = scale
    n1.inputs['Detail'].default_value = 12
    n1.inputs['Roughness'].default_value = .68
    n2 = N('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = scale * 14
    n2.inputs['Detail'].default_value = 6
    vo = N('ShaderNodeTexVoronoi')
    vo.feature = 'DISTANCE_TO_EDGE'
    vo.inputs['Scale'].default_value = scale * 1.1
    warp = N('ShaderNodeVectorMath')
    warp.operation = 'MULTIPLY_ADD'
    L(tc.outputs['Object'], n1.inputs['Vector'])
    L(tc.outputs['Object'], n2.inputs['Vector'])
    L(n1.outputs['Color'], warp.inputs[0])
    warp.inputs[1].default_value = (.45, .45, .45)
    L(tc.outputs['Object'], warp.inputs[2])
    L(warp.outputs[0], vo.inputs['Vector'])
    ck = _ramp(N, (0, 0, 0), (1, 1, 1), 0, .035)
    L(vo.outputs['Distance'], ck.inputs['Fac'])
    base = _ramp(N, lo, hi)
    L(n1.outputs['Fac'], base.inputs['Fac'])
    ao = N('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = .25
    mul = N('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = .85
    L(base.outputs[0], mul.inputs[1])
    L(ao.outputs['Color'], mul.inputs[2])
    mc = N('ShaderNodeMixRGB')
    mc.blend_type = 'MULTIPLY'
    mc.inputs['Fac'].default_value = crack * .7
    L(mul.outputs[0], mc.inputs[1])
    L(ck.outputs[0], mc.inputs[2])
    # moss mask: up-facing * noise, plus cavities
    ge = N('ShaderNodeNewGeometry')
    sp = N('ShaderNodeSeparateXYZ')
    L(ge.outputs['Normal'], sp.inputs[0])
    add = N('ShaderNodeMath')
    add.operation = 'ADD'
    L(sp.outputs['Z'], add.inputs[0])
    sub = N('ShaderNodeMath')
    sub.operation = 'MULTIPLY_ADD'
    L(n1.outputs['Fac'], sub.inputs[0])
    sub.inputs[1].default_value = 3.2
    sub.inputs[2].default_value = -2.35 + moss * .9
    L(sub.outputs[0], add.inputs[1])
    mk = _ramp(N, (0, 0, 0), (1, 1, 1), .25, .62)
    L(add.outputs[0], mk.inputs['Fac'])
    mosc = _ramp(N, tuple(c * .45 for c in mosscol), tuple(c * 1.9 for c in mosscol), .35, .7)
    L(n2.outputs['Fac'], mosc.inputs['Fac'])
    fin = N('ShaderNodeMixRGB')
    L(mk.outputs[0], fin.inputs['Fac'])
    L(mc.outputs[0], fin.inputs[1])
    L(mosc.outputs[0], fin.inputs[2])
    L(fin.outputs[0], b.inputs['Base Color'])
    h = N('ShaderNodeMath')
    h.operation = 'MULTIPLY_ADD'
    L(n2.outputs['Fac'], h.inputs[0])
    h.inputs[1].default_value = .35
    L(ck.outputs[0], h.inputs[2])
    bp = N('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .75
    bp.inputs['Distance'].default_value = .012
    L(h.outputs[0], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def metal(name, col=(.44, .25, .095), patina=(.085, .25, .18), amount=.5, rough=.34, scale=6):
    """Brushed relic bronze with verdigris in the cavities."""
    m = principled(name, col, rough, 1)
    nt, b, N, L = _n(m)
    tc = N('ShaderNodeTexCoord')
    n1 = N('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = scale
    n1.inputs['Detail'].default_value = 10
    n1.inputs['Roughness'].default_value = .7
    L(tc.outputs['Object'], n1.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = .09
    inv = N('ShaderNodeMath')
    inv.operation = 'MULTIPLY_ADD'
    L(ao.outputs['AO'], inv.inputs[0])
    inv.inputs[1].default_value = -.9
    inv.inputs[2].default_value = .45 + amount * .6
    ad = N('ShaderNodeMath')
    ad.operation = 'ADD'
    L(inv.outputs[0], ad.inputs[0])
    L(n1.outputs['Fac'], ad.inputs[1])
    k = _ramp(N, (0, 0, 0), (1, 1, 1), .50, .78)
    L(ad.outputs[0], k.inputs['Fac'])
    bc = _ramp(N, tuple(c * .55 for c in col), tuple(min(1, c * 1.35) for c in col))
    L(n1.outputs['Fac'], bc.inputs['Fac'])
    mx = N('ShaderNodeMixRGB')
    L(k.outputs[0], mx.inputs['Fac'])
    L(bc.outputs[0], mx.inputs[1])
    mx.inputs[2].default_value = (*patina, 1)
    L(mx.outputs[0], b.inputs['Base Color'])
    for key, v1 in (('Metallic', 0.05), ('Roughness', .88)):
        mm = N('ShaderNodeMix')
        L(k.outputs[0], mm.inputs['Factor'])
        mm.inputs['A'].default_value = b.inputs[key].default_value
        mm.inputs['B'].default_value = v1
        L(mm.outputs['Result'], b.inputs[key])
    bp = N('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .3
    bp.inputs['Distance'].default_value = .006
    L(n1.outputs['Fac'], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def unwrap(o, angle=1.1, margin=.004):
    active(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=angle, island_margin=margin)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake_atlas(o, name, res=1024, ao=16, glow=None):
    """Bake every material on `o` into one colour/normal/ORM set.
    Materials whose name starts with 'Glow' stay separate so the game can drive them."""
    import numpy as np
    sc = bpy.context.scene
    mats = [m for m in o.data.materials]

    def bake(kind, nm, non=True, samples=4):
        im = bpy.data.images.new(nm, res, res)
        if non:
            im.colorspace_settings.name = 'Non-Color'
        for m in mats:
            n = m.node_tree.nodes.get('BAKE') or m.node_tree.nodes.new('ShaderNodeTexImage')
            n.name = 'BAKE'
            n.image = im
            m.node_tree.nodes.active = n
        sc.cycles.samples = samples
        active(o)
        kw = dict(type=kind, margin=8)
        if kind == 'DIFFUSE':
            kw['pass_filter'] = {'COLOR'}
        bpy.ops.object.bake(**kw)
        return im
    for m in mats:
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        e = nt.nodes.new('ShaderNodeEmission')
        e.name = 'ME'
        s = b.inputs['Metallic']
        if s.links:
            nt.links.new(s.links[0].from_socket, e.inputs['Color'])
        else:
            e.inputs['Color'].default_value = (*[s.default_value] * 3, 1)
        nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    im_m = bake('EMIT', 'met', samples=1)
    for m in mats:
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        nt.nodes.remove(nt.nodes['ME'])
        nt.links.new(b.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        for l in list(b.inputs['Metallic'].links):
            nt.links.remove(l)
        b.inputs['Metallic'].default_value = 0
    im_c = bake('DIFFUSE', name + '_color', False, 8)
    im_n = bake('NORMAL', name + '_normal', samples=4)
    im_r = bake('ROUGHNESS', 'rgh', samples=1)
    im_a = bake('AO', 'ao', samples=ao)
    A = lambda im: np.array(im.pixels[:], dtype=np.float32).reshape(res, res, 4)
    q = np.ones((res, res, 4), np.float32)
    q[..., 0], q[..., 1], q[..., 2] = A(im_a)[..., 0], A(im_r)[..., 0], A(im_m)[..., 0]
    im_o = bpy.data.images.new(name + '_orm', res, res)
    im_o.colorspace_settings.name = 'Non-Color'
    im_o.pixels[:] = q.ravel()
    for im in (im_c, im_n, im_o):
        im.pack()
    fin = atlas_mat(name + '_mat', im_c, im_n, im_o)
    gl = {}
    idx = [mats[p.material_index] for p in o.data.polygons]
    o.data.materials.clear()
    o.data.materials.append(fin)
    for m in mats:
        if m.name.startswith('Glow'):
            b = m.node_tree.nodes['Principled BSDF']
            g = principled(name + '_' + m.name.lower(), b.inputs['Base Color'].default_value[:3], .3, 0, b.inputs['Emission Color'].default_value[:3], b.inputs['Emission Strength'].default_value)
            o.data.materials.append(g)
            gl[m] = len(o.data.materials) - 1
    for p, m in zip(o.data.polygons, idx):
        p.material_index = gl.get(m, 0)
    return fin


def atlas_mat(name, c, n=None, orm=None, alpha=False):
    m = principled(name, (1, 1, 1), .8)
    nt, b, N, L = _n(m)
    t = N('ShaderNodeTexImage')
    t.image = c
    L(t.outputs['Color'], b.inputs['Base Color'])
    if alpha:
        L(t.outputs['Alpha'], b.inputs['Alpha'])
    if n:
        t = N('ShaderNodeTexImage')
        t.image = n
        nm = N('ShaderNodeNormalMap')
        L(t.outputs['Color'], nm.inputs['Color'])
        L(nm.outputs['Normal'], b.inputs['Normal'])
    if orm:
        t = N('ShaderNodeTexImage')
        t.image = orm
        sp = N('ShaderNodeSeparateColor')
        L(t.outputs['Color'], sp.inputs['Color'])
        L(sp.outputs['Green'], b.inputs['Roughness'])
        L(sp.outputs['Blue'], b.inputs['Metallic'])
        gs = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        if not gs.interface.items_tree:
            gs.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        g = N('ShaderNodeGroup')
        g.node_tree = gs
        L(sp.outputs['Red'], g.inputs['Occlusion'])
    return m
