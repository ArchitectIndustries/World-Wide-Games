"""Viridia people: player field initiate, Steward, Archivist.
Base anatomy: Blender Studio Human Base Meshes (CC0). Clothing, hair, rigs,
textures and animation are original and generated here.
Usage: blender -b --python humans.py -- player|steward|archivist [preview]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cwlib import *
from humans_anim import animate

WHO = sys.argv[sys.argv.index('--') + 1]
PREVIEW = 'preview' in sys.argv
RES = 1024 if PREVIEW else 2048

J = {  # joints: x, y, z (character's left = +x)
    'male': dict(hips=(0, .0, .90), spine=(0, .005, 1.02), chest=(0, .02, 1.17), neck=(0, .035, 1.40), head=(0, .015, 1.475), top=(0, .0, 1.685),
                 clav=(.03, .02, 1.345), sh=(.182, .035, 1.335), el=(.292, .045, 1.075), wr=(.392, -.005, .872), fi=(.425, -.035, .79), ft=(.445, -.06, .70),
                 hip=(.095, .01, .87), kn=(.135, .0, .475), an=(.172, .045, .085), ba=(.20, -.075, .025), to=(.222, -.14, .02)),
    'female': dict(hips=(0, .0, .875), spine=(0, .005, .99), chest=(0, .02, 1.13), neck=(0, .04, 1.355), head=(0, .02, 1.43), top=(0, .0, 1.64),
                   clav=(.03, .025, 1.315), sh=(.168, .04, 1.30), el=(.262, .05, 0.985), wr=(.362, -.0, .862), fi=(.392, -.03, .785), ft=(.415, -.06, .70),
                   hip=(.088, .01, .845), kn=(.118, .0, .465), an=(.140, .045, .085), ba=(.155, -.075, .025), to=(.17, -.14, .02)),
}
SEX = {'player': 'male', 'steward': 'male', 'archivist': 'female'}[WHO]
j = {k: Vector(v) for k, v in J[SEX].items()}


def load_body():
    with bpy.data.libraries.load(HUMAN) as (a, b):
        b.objects = [n for n in a.objects if n.startswith('GEO-body_%s_realistic' % SEX)]
    body = None
    eyes = []
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        if o.parent is None:
            body = o
        else:
            eyes.append(o)
    bpy.context.view_layer.update()
    home = body.matrix_world.inverted()
    local = [home @ e.matrix_world for e in eyes]
    body.matrix_basis = Matrix.Identity(4)
    for e, m in zip(eyes, local):
        e.parent = None
        e.matrix_basis = m
        bake_xf(e)
        mod(e, 'DECIMATE', ratio=.35)
    for m in body.modifiers:
        m.levels = m.render_levels = 0
    apply_mods(body)
    for o in [body] + eyes:
        o.data.materials.clear()
        while len(o.data.uv_layers) > 1:
            o.data.uv_layers.remove(o.data.uv_layers[1])
        o.data.uv_layers[0].name = 'UVMap'
    return body, eyes


def armature():
    a = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
    bpy.context.scene.collection.objects.link(a)
    active(a)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = a.data.edit_bones

    def b(n, h, t, p=None, con=False, deform=True):
        x = eb.new(n)
        x.head, x.tail = h, t
        x.roll = 0
        x.use_deform = deform
        if p:
            x.parent = eb[p]
            x.use_connect = con
        return x
    b('root', (0, 0, 0), (0, .2, 0), deform=False)
    b('hips', j['hips'], j['spine'], 'root')
    b('spine', j['spine'], j['chest'], 'hips')
    b('chest', j['chest'], j['neck'], 'spine')
    b('neck', j['neck'], j['head'], 'chest')
    b('head', j['head'], j['top'], 'neck')
    for s, k in (('L', 1), ('R', -1)):
        f = lambda v: Vector((v.x * k, v.y, v.z))
        b('clav.' + s, f(j['clav']), f(j['sh']), 'chest')
        b('arm.' + s, f(j['sh']), f(j['el']), 'clav.' + s)
        b('fore.' + s, f(j['el']), f(j['wr']), 'arm.' + s)
        b('hand.' + s, f(j['wr']), f(j['fi']), 'fore.' + s)
        b('fing.' + s, f(j['fi']), f(j['ft']), 'hand.' + s)
        b('thigh.' + s, f(j['hip']), f(j['kn']), 'hips')
        b('shin.' + s, f(j['kn']), f(j['an']), 'thigh.' + s)
        b('foot.' + s, f(j['an']), f(j['ba']), 'shin.' + s)
        b('toe.' + s, f(j['ba']), f(j['to']), 'foot.' + s)
    bpy.ops.object.mode_set(mode='OBJECT')
    return a


def arm_t(p):
    """0 at shoulder .. 1 at wrist along the arm; -1 when not on an arm."""
    q = Vector((abs(p.x), p.y, p.z))
    d = j['wr'] - j['sh']
    t = (q - j['sh']).dot(d) / d.length_squared
    near = (q - (j['sh'] + d * t)).length
    return t if q.x > j['sh'].x - .02 and near < .13 and q.z < j['sh'].z + .09 and (q.x > .205 or t < .25) else -1


def shell(body, name, keep, off, iters=6, mat=None, thick=.008):
    """Garment cut from the body surface, pushed out and relaxed."""
    o = copy(body, name)
    o.data.materials.clear()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dl = bm.verts.layers.deform.verify()
    drop = [f for f in bm.faces if not all(keep(v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.normal_update()
    bnd = {v for v in bm.verts if v.is_boundary}
    base = {v: (v.co.copy(), v.normal.copy()) for v in bm.verts}
    for _ in range(iters):  # relax anatomy away so cloth bridges hollows
        new = {}
        for v in bm.verts:
            if v in bnd:
                nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            else:
                nb = [e.other_vert(v) for e in v.link_edges]
            if nb:
                new[v] = v.co.lerp(sum((n.co for n in nb), Vector()) / len(nb), .5)
        for v, c in new.items():
            v.co = c
    for v, (c, n) in base.items():
        d = off(c)
        depth = (v.co - c).dot(n)
        v.co = v.co + n * (d - min(depth, 0) if depth < 0 else max(d - depth * .6, d * .4))
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    # cloth stays single-sided here and renders double-sided: a decimated inner
    # skin would fight the outer one and bake black occlusion triangles
    if mat:
        o.data.materials.append(mat)
    return o


def drape(name, body, rows, seg, prof, frames=46, pin=2, mat=None, gap=None, stiff=6, mass=.35, seed=1, thick=.009, coll=.006):
    """Loose cloth ring simulated over the body. prof(t,a)->Vector. gap=(a0,a1) leaves an opening."""
    bm = bmesh.new()
    vs = []
    n = seg + (1 if gap else 0)
    for r in range(rows + 1):
        t = r / rows
        ring = []
        for i in range(n):
            a = i / seg * math.tau if not gap else gap[1] + (gap[0] + math.tau - gap[1]) * i / seg
            ring.append(bm.verts.new(prof(t, a)))
        vs.append(ring)
    uv = bm.loops.layers.uv.new('UVMap')
    for r in range(rows):
        for i in range(seg):
            k = (i + 1) % n
            f = bm.faces.new((vs[r][i], vs[r + 1][i], vs[r + 1][k], vs[r][k]))
            for lp, (u, w) in zip(f.loops, ((i, r), (i, r + 1), (i + 1, r + 1), (i + 1, r))):
                lp[uv].uv = (u / seg, 1 - w / rows)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(name, bm, mat)
    c = (o.data.vertices[0].normal).dot(o.data.vertices[0].co.to_2d().to_3d())
    if c < 0:
        o.data.flip_normals()
    ra = o.data.attributes.new('row', 'FLOAT', 'POINT')
    for r in range(rows + 1):
        for i in range(n):
            ra.data[r * n + i].value = r / rows
    g = o.vertex_groups.new(name='pin')
    for r in range(pin):
        for i in range(n):
            g.add([r * n + i], 1, 'REPLACE')
    random.seed(seed)
    for v in o.data.vertices:
        v.co += Vector((noise.noise(v.co * 9 + Vector((seed, 0, 0))), noise.noise(v.co * 9 + Vector((0, seed, 0))), 0)) * .008
    if frames:
        cm = body.modifiers.new('Collision', 'COLLISION')
        body.collision.thickness_outer = .012
        body.collision.cloth_friction = 12
        m = o.modifiers.new('Cloth', 'CLOTH')
        s = m.settings
        s.quality = 6
        s.mass = mass
        s.tension_stiffness = s.compression_stiffness = s.shear_stiffness = 18
        s.bending_stiffness = stiff
        s.air_damping = 2
        s.vertex_group_mass = 'pin'
        m.collision_settings.distance_min = coll
        m.collision_settings.use_self_collision = False
        m.point_cache.frame_end = frames
        for f in range(1, frames + 1):
            bpy.context.scene.frame_set(f)
        apply_mods(o)
        body.modifiers.remove(cm)
        bpy.context.scene.frame_set(1)
    # drop any penetration
    dg = bpy.context.evaluated_depsgraph_get()
    be = body.evaluated_get(dg)
    for v in o.data.vertices:
        ok, loc, nr, _ = be.closest_point_on_mesh(v.co)
        if ok and (v.co - loc).dot(nr) < .010 and (v.co - loc).length < .08:
            v.co = loc + nr * .012
    mod(o, 'SMOOTH', factor=.4, iterations=2)
    return o


def transfer(src, dst):
    active(dst)
    for g in src.vertex_groups:
        if g.name not in dst.vertex_groups:
            dst.vertex_groups.new(name=g.name)
    m = dst.modifiers.new('DT', 'DATA_TRANSFER')
    m.object = src
    m.use_vert_data = True
    m.data_types_verts = {'VGROUP_WEIGHTS'}
    m.vert_mapping = 'POLYINTERP_NEAREST'
    m.layers_vgroup_select_src = 'ALL'
    m.layers_vgroup_select_dst = 'NAME'
    apply_mods(dst)


def rigid(o, bone):
    o.vertex_groups.clear()
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1, 'REPLACE')
    return o


def skirt_weights(o, top, knee, split=.05, hold=.35):
    """Hips at the waist easing into each leg, then shins below the knee."""
    o.vertex_groups.clear()
    G = {n: o.vertex_groups.new(name=n) for n in ('hips', 'spine', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R')}
    for v in o.data.vertices:
        z = v.co.z
        t = min(1, max(0, (top - z) / (top - knee)))
        leg = (t * t * (3 - 2 * t)) * (1 - hold)
        s = 1 / (1 + math.exp(-v.co.x / split))
        low = min(1, max(0, (knee + .05 - z) / .30)) * .55
        w = {'hips': 1 - leg, 'thigh.L': leg * s * (1 - low), 'thigh.R': leg * (1 - s) * (1 - low), 'shin.L': leg * s * low, 'shin.R': leg * (1 - s) * low}
        for k, x in w.items():
            if x > .004:
                G[k].add([v.index], x, 'REPLACE')
    return o


# ---------------------------------------------------------------- materials
def nodes(m):
    nt = m.node_tree
    return nt, nt.nodes['Principled BSDF'], nt.nodes.new, nt.links.new


def cloth(name, col, col2=None, scale=260, bump=.35, rough=.88, trim=None, wear=.5):
    m = principled(name, col, rough)
    nt, b, N, L = nodes(m)
    tc = N('ShaderNodeTexCoord')
    nz = N('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 7
    nz.inputs['Detail'].default_value = 7
    L(tc.outputs['Object'], nz.inputs['Vector'])
    r = N('ShaderNodeValToRGB')
    c2 = col2 or tuple(c * .52 for c in col)
    r.color_ramp.elements[0].position = .32
    r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color = (*c2, 1)
    r.color_ramp.elements[1].color = (*col, 1)
    L(nz.outputs['Fac'], r.inputs['Fac'])
    wv = []
    for ax in ('X', 'Z'):
        w = N('ShaderNodeTexWave')
        w.bands_direction = ax
        w.inputs['Scale'].default_value = scale * .33
        w.inputs['Distortion'].default_value = 1.2
        L(tc.outputs['Object'], w.inputs['Vector'])
        wv.append(w)
    mx = N('ShaderNodeMath')
    mx.operation = 'MULTIPLY'
    L(wv[0].outputs['Fac'], mx.inputs[0])
    L(wv[1].outputs['Fac'], mx.inputs[1])
    bp = N('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = .0025
    L(mx.outputs[0], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    # edge wear + dirt toward the ground
    ao = N('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .05
    mu = N('ShaderNodeMixRGB')
    mu.blend_type = 'MULTIPLY'
    mu.inputs['Fac'].default_value = .75
    L(r.outputs['Color'], mu.inputs['Color1'])
    L(ao.outputs['Color'], mu.inputs['Color2'])
    L(mu.outputs['Color'], b.inputs['Base Color'])
    m['cw_last'] = mu.name
    return m


def trim_by_attr(m, col, rough=.5, metal=0.):
    """Blend in a trim colour where the 'trim' vertex attribute is set."""
    nt, b, N, L = nodes(m)
    at = N('ShaderNodeAttribute')
    at.attribute_name = 'trim'
    last = nt.nodes[m['cw_last']]
    mx = N('ShaderNodeMixRGB')
    L(at.outputs['Fac'], mx.inputs['Fac'])
    L(last.outputs['Color'], mx.inputs['Color1'])
    mx.inputs['Color2'].default_value = (*col, 1)
    L(mx.outputs['Color'], b.inputs['Base Color'])
    for key, val in (('Roughness', rough), ('Metallic', metal)):
        mm = N('ShaderNodeMix')
        L(at.outputs['Fac'], mm.inputs['Factor'])
        mm.inputs['A'].default_value = b.inputs[key].default_value
        mm.inputs['B'].default_value = val
        L(mm.outputs['Result'], b.inputs[key])
    return m


def set_trim(o, fn=None, row=None):
    vals = [fn(v.co) for v in o.data.vertices] if fn else [row(d.value) for d in o.data.attributes['row'].data]
    a = o.data.attributes.new('trim', 'FLOAT', 'POINT')
    for i, x in enumerate(vals):
        a.data[i].value = max(0, min(1, x))


def leather(name, col, rough=.55, metal=0.):
    m = principled(name, col, rough, metal)
    nt, b, N, L = nodes(m)
    tc = N('ShaderNodeTexCoord')
    vo = N('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = 180
    nz = N('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 14
    nz.inputs['Detail'].default_value = 8
    for n in (vo, nz):
        L(tc.outputs['Object'], n.inputs['Vector'])
    r = N('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = .3
    r.color_ramp.elements[1].position = .72
    r.color_ramp.elements[0].color = (*[c * .45 for c in col], 1)
    r.color_ramp.elements[1].color = (*[min(1, c * 1.35) for c in col], 1)
    L(nz.outputs['Fac'], r.inputs['Fac'])
    ao = N('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .03
    mu = N('ShaderNodeMixRGB')
    mu.blend_type = 'MULTIPLY'
    mu.inputs['Fac'].default_value = .8
    L(r.outputs['Color'], mu.inputs['Color1'])
    L(ao.outputs['Color'], mu.inputs['Color2'])
    L(mu.outputs['Color'], b.inputs['Base Color'])
    bp = N('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .25
    bp.inputs['Distance'].default_value = .002
    L(vo.outputs['Distance'], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def bronze(name='Bronze', col=(.42, .24, .09)):
    m = leather(name, col, .36, 1.)
    return m


def skin(body, tone, lips, grey=.0, stubble=.0):
    """Vertex painted complexion: lips, brows, warmth, stubble; baked with pore bump."""
    me = body.data
    ca = me.color_attributes.new('skin', 'FLOAT_COLOR', 'POINT')
    H = j['top'].z
    male = SEX == 'male'
    lip_z = H - (.187 if male else .182)
    brow_z = H - (.098 if male else .098)
    eye_z = H - .117
    tone = Vector(tone)
    warm = Vector((tone.x * 1.12, tone.y * .80, tone.z * .74))
    dark = Vector((.045, .032, .025)).lerp(Vector((.38, .37, .35)), grey)
    for v in me.vertices:
        p = v.co
        c = tone.copy()
        n = noise.fractal(p * 16, 1, 2, 4)
        c = c * (1 + n * .09)
        ax = abs(p.x)
        if p.z > H - .30:
            front = p.y < -.03
            if front:
                ch = math.exp(-(((ax - .040) / .022) ** 2 + ((p.z - (H - .145)) / .020) ** 2)) * .45
                ns = math.exp(-((ax / .014) ** 2 + ((p.z - (H - .150)) / .016) ** 2)) * .5
                c = c.lerp(warm, min(1, ch + ns))
                sock = math.exp(-(((ax - .033) / .018) ** 2 + ((p.z - eye_z) / .011) ** 2)) * .42
                c = c * (1 - sock)
                lp = math.exp(-((ax / .020) ** 4 + ((p.z - lip_z) / .0085) ** 4)) * .8 if p.y < -.085 else 0
                c = c.lerp(Vector(lips), lp)
                bx = (ax - .034) / .020
                br = math.exp(-(bx ** 4 + ((p.z - brow_z - .002 * (1 - bx * bx)) / .0045) ** 2)) * .85
                c = c.lerp(dark, br)
                if stubble:
                    jaw = max(0, min(1, (lip_z + .022 - p.z) / .02)) * max(0, min(1, (p.z - (H - .255)) / .03))
                    c = c.lerp(dark, jaw * stubble * (1 - lp))
            if p.y > .0 and ax > .060 and abs(p.z - eye_z) < .04:
                c = c.lerp(warm, .35)
        ca.data[v.index].color = (*[max(0, x) for x in c], 1)
    m = principled('Skin', tone, .48)
    nt, b, N, L = nodes(m)
    at = N('ShaderNodeVertexColor')
    at.layer_name = 'skin'
    ao = N('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .02
    mu = N('ShaderNodeMixRGB')
    mu.blend_type = 'MULTIPLY'
    mu.inputs['Fac'].default_value = .6
    L(at.outputs['Color'], mu.inputs['Color1'])
    L(ao.outputs['Color'], mu.inputs['Color2'])
    L(mu.outputs['Color'], b.inputs['Base Color'])
    tc = N('ShaderNodeTexCoord')
    nz = N('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 420
    nz.inputs['Detail'].default_value = 3
    L(tc.outputs['Object'], nz.inputs['Vector'])
    bp = N('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .18
    bp.inputs['Distance'].default_value = .001
    L(nz.outputs['Fac'], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    me.materials.append(m)
    return m


def eye_mat(eyes, iris):
    for e in eyes:
        c = sum((v.co for v in e.data.vertices), Vector()) / len(e.data.vertices)
        fr = min(v.co.y for v in e.data.vertices)
        ca = e.data.color_attributes.new('skin', 'FLOAT_COLOR', 'POINT')
        for v in e.data.vertices:
            r = math.hypot(v.co.x - c.x, v.co.z - c.z)
            col = (.78, .74, .70)
            if v.co.y < c.y:
                col = (.012, .01, .01) if r < .0026 else iris if r < .0058 else col
            ca.data[v.index].color = (*col, 1)
        m = bpy.data.materials.get('Eye') or principled('Eye', (.8, .8, .8), .08)
        if 'at' not in m:
            nt, b, N, L = nodes(m)
            at = N('ShaderNodeVertexColor')
            at.layer_name = 'skin'
            L(at.outputs['Color'], b.inputs['Base Color'])
            m['at'] = 1
        e.data.materials.append(m)


def hair_shell(body, name, col, line, vol, mat=None):
    H = j['top'].z
    o = shell(body, name, lambda p: p.z > H - .26 and line(p, H), vol, iters=3, thick=0)
    m = principled(name + 'Mat', col, .42)
    nt, b, N, L = nodes(m)
    tc = N('ShaderNodeTexCoord')
    mp = N('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (260, 26, 26)
    nz = N('ShaderNodeTexNoise')
    nz.inputs['Detail'].default_value = 5
    nz.inputs['Scale'].default_value = 1
    L(tc.outputs['Object'], mp.inputs['Vector'])
    L(mp.outputs['Vector'], nz.inputs['Vector'])
    r = N('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = .35
    r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color = (*[c * .35 for c in col], 1)
    r.color_ramp.elements[1].color = (*[min(1, c * 1.5) for c in col], 1)
    L(nz.outputs['Fac'], r.inputs['Fac'])
    L(r.outputs['Color'], b.inputs['Base Color'])
    bp = N('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .8
    bp.inputs['Distance'].default_value = .004
    L(nz.outputs['Fac'], bp.inputs['Height'])
    L(bp.outputs['Normal'], b.inputs['Normal'])
    o.data.materials.append(m)
    return o


def boots(body, mat, top):
    b = shell(body, 'Boots', lambda p: p.z < top and abs(p.x) < .34, lambda p: .010 + .006 * max(0, 1 - p.z / .1), iters=4, thick=0)
    bm = bmesh.new()
    bm.from_mesh(b.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(b.data)
    bm.free()
    mod(b, 'REMESH', mode='VOXEL', voxel_size=.011)
    apply_mods(b)
    for v in b.data.vertices:      # close the gaps between toes before smoothing
        if v.co.y < -.05 and v.co.z < .06:
            v.co += v.normal * .007
    mod(b, 'REMESH', mode='VOXEL', voxel_size=.010)
    mod(b, 'SMOOTH', factor=.6, iterations=9)
    apply_mods(b)
    sole = principled('Sole', (.035, .027, .02), .9)
    b.data.materials.clear()
    b.data.materials.append(mat)
    b.data.materials.append(sole)
    for v in b.data.vertices:
        c = v.co
        if c.z < .024:
            h = Vector((v.normal.x, v.normal.y, 0))
            if h.length > .3:
                c += h.normalized() * .007
            c.z = -.014 if c.z < .006 else c.z
        elif c.z > .12:
            c += v.normal * (.004 * math.sin(c.z * 75) + .006 * noise.noise(c * 24))
    for p in b.data.polygons:
        p.material_index = 1 if p.center.z < .022 else 0
    mod(b, 'DECIMATE', ratio=.3)
    cuff = []
    for s in (1, -1):
        c = Vector((s * (j['kn'].x + (j['an'].x - j['kn'].x) * .18), .018, top - .012))
        ring = [c + Vector((math.cos(a) * .068, math.sin(a) * .074, 0)) for a in [i / 20 * math.tau for i in range(21)]]
        cuff.append(tube('Cuff', ring, .013, 8, mat, cap=False))
    return [b] + cuff


def belt(z, rx, ry, cy, mat, w=.024, th=.007, tilt=0., name='Belt'):
    pts = [Vector((math.cos(a) * rx, cy + math.sin(a) * ry, z + tilt * math.cos(a))) for a in [i / 40 * math.tau for i in range(41)]]
    o = tube(name, pts, [(th, w)] * 41, 8, mat, cap=False, square=.6)
    return o


def strap(body, pts, mat, w=.021, lift=.016, name='Strap', th=.005):
    """Strap hugging the body through control points."""
    dg = bpy.context.evaluated_depsgraph_get()
    be = body.evaluated_get(dg)
    P = [Vector(p) for p in pts]
    dense = []
    for a, b in zip(P, P[1:]):
        for k in range(8):
            dense.append(a.lerp(b, k / 8))
    dense.append(P[-1])
    out, nrm = [], []
    for p in dense:
        ok, loc, n, _ = be.closest_point_on_mesh(p)
        out.append(loc + n * lift)
        nrm.append(n)
    for _ in range(3):
        out = [out[0]] + [(out[i - 1] + out[i] * 2 + out[i + 1]) / 4 for i in range(1, len(out) - 1)] + [out[-1]]
    bm = bmesh.new()
    prev = None
    for i, (p, n) in enumerate(zip(out, nrm)):
        d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized()
        s = d.cross(n).normalized()
        q = [bm.verts.new(p + s * w * x + n * y) for x, y in ((-1, 0), (-.9, th), (.9, th), (1, 0))]
        if prev:
            for k in range(3):
                bm.faces.new((prev[k], prev[k + 1], q[k + 1], q[k]))
        prev = q
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(name, bm, mat)
    return o


def tuck(inner, outer, gap):
    """Pull the cloth underneath back behind the layer worn on top of it."""
    dg = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree
    me = outer.data
    sgn = 1
    bv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
    for v in inner.data.vertices:
        loc, n, i, dist = bv.find_nearest(v.co, .09)
        if loc is None:
            continue
        ax = Vector((0, .02, v.co.z)) if arm_t(v.co) < .15 else None
        if ax is not None and n.dot(loc - ax) < 0:
            n = -n
        d = v.co - loc
        h = d.dot(n)
        if (d - n * h).length < .012 and h > -gap:
            v.co = loc - n * gap


# ------------------------------------------------------------------- outfits
reset()
body, eyes = load_body()
rig = armature()
active(body)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
un = sum(1 for v in body.data.vertices if not v.groups)
print('unweighted body verts', un)
for m in list(body.modifiers):
    body.modifiers.remove(m)
body.parent = None
male = SEX == 'male'
H = j['top'].z
parts = []      # (object, 'transfer' | bone | 'done')
hide = lambda p: False

if WHO == 'player':
    skin(body, (.42, .245, .155), (.34, .13, .10), stubble=.35)
    eye_mat(eyes, (.10, .055, .025))
    linen = cloth('Linen', (.33, .36, .25), (.17, .20, .135))
    tunic = trim_by_attr(cloth('Tunic', (.075, .165, .135), (.035, .085, .075)), (.50, .30, .10), .5)
    wrap = cloth('Wrap', (.42, .30, .17), (.24, .155, .085), scale=150, bump=.6)
    hide_l = leather('Hide', (.165, .085, .042))
    dark = leather('DarkHide', (.060, .042, .032), .6)
    br = bronze()
    glow = principled('Glow', (.10, .9, .68), .3, 0, (.15, 1., .72), 3.)
    trousers = shell(body, 'Trousers', lambda p: .24 < p.z < .985 and arm_t(p) < 0 and abs(p.x) < .28, lambda p: .018 + .012 * math.sin(max(0, min(1, (p.z - .3) / .5)) * math.pi), iters=14, mat=linen)
    for v in trousers.data.vertices:
        v.co += v.normal * noise.fractal(Vector((v.co.x * 9, v.co.y * 9, v.co.z * 26)), 1, 2, 3) * .007
    shirt = shell(body, 'Shirt', lambda p: (p.z > .90 and p.z < H - .245 and arm_t(p) < .93 and abs(p.x) < .40), lambda p: .014 + (.014 if arm_t(p) > .1 else .006), iters=9, mat=linen)
    for v in shirt.data.vertices:
        t = arm_t(v.co)
        v.co += v.normal * noise.fractal(v.co * (22 if t > .1 else 10), 1, 2, 3) * (.010 if t > .1 else .005)
    vest = shell(body, 'Vest', lambda p: .93 < p.z < H - .275 and arm_t(p) < .10 and abs(p.x) < .215, lambda p: .030, iters=16, mat=tunic)
    set_trim(vest, lambda p: 1. if p.y < 0 and abs(p.x) < .011 else 1. if p.z > H - .305 else 0)
    w = j['hips'].z
    skirt = drape('Skirt', body, 26, 84, lambda t, a: Vector(((.172 + .16 * t) * math.cos(a), .012 + (.135 + .15 * t) * math.sin(a), w + .085 - .40 * t)), mat=tunic, gap=(math.radians(262), math.radians(278)), stiff=3)
    zmin = min(v.co.z for v in skirt.data.vertices)
    set_trim(skirt, row=lambda t: 1. if .87 < t < .95 else 0)
    skirt_weights(skirt, w + .04, .47)
    hoodm = trim_by_attr(cloth('Hood', (.40, .255, .10), (.22, .13, .05), scale=170, bump=.55), (.06, .15, .125), .8)
    # hood: raised cowl following the skull, open at the face
    hood = shell(body, 'Hood', lambda p: p.z > H - .255 and not (p.y < -.030 and abs(p.x) < .066 and p.z > H - .215 and p.z < H - .060) and not (p.y < -.055 and p.z < H - .062), lambda p: .020 + .020 * max(0, min(1, (p.y + .02) / .1)) + .006 * noise.noise(p * 30), iters=12, mat=hoodm, thick=.010)
    set_trim(hood, lambda p: 0)
    fringe = hair_shell(body, 'Hair', (.035, .024, .018), lambda p, H: p.z > H - .082 + max(0, (-p.y - .05)) * .3 or (abs(p.x) > .060 and p.y > -.06 and p.z > H - .13), lambda p: .007 + .005 * noise.noise(p * 50))
    parts.append((fringe, 'head'))
    cape = drape('Mantle', body, 22, 96, lambda t, a: Vector(((.085 + .215 * t ** .8) * math.cos(a), .03 + (.085 + .165 * t ** .8) * math.sin(a), H - .235 - .22 * t)), mat=hoodm, stiff=2.2, mass=.3, pin=2, frames=40, seed=5)
    cz = {}
    low = [v.co.z for v in cape.data.vertices]
    set_trim(cape, row=lambda t: 1. if .80 < t < .86 or .90 < t < .94 else 0)
    scarf = drape('Scarf', body, 8, 64, lambda t, a: Vector(((.088 + .022 * math.sin(t * 3.14)) * math.cos(a), .012 + (.098 + .024 * math.sin(t * 3.14)) * math.sin(a) - .010, H - .198 - .085 * t)), mat=wrap, frames=0)
    for v in scarf.data.vertices:
        v.co += v.normal * noise.fractal(Vector((v.co.x * 12, v.co.y * 12, v.co.z * 42)), 1, 2, 3) * .014
    for i_, o_, g_ in ((trousers, skirt, .022), (shirt, vest, .014), (vest, cape, .022), (shirt, cape, .024), (cape, scarf, .016)):
        tuck(i_, o_, g_)
    parts += [(trousers, 'transfer'), (shirt, 'transfer'), (vest, 'transfer'), (skirt, 'done'), (hood, 'head'), (cape, 'transfer'), (scarf, 'neck')]
    for b in boots(body, hide_l, .40):
        parts.append((b, 'transfer'))
    for z, s, t in ((w + .075, 0, .0), (w + .045, .0, .03)):
        parts.append((belt(z, .190, .150, .012, dark, .020, .007, t), 'hips'))
    bk = lathe('Buckle', [(0, 0), (.026, 0), (.030, .004), (.024, .009), (.012, .011), (.010, .007), (0, .007)], 20, br)
    parts.append((xf(bk, (0, -.140, w + .075), (math.pi / 2, 0, 0)), 'hips'))
    for x, y, r in ((.185, .02, 1.5), (-.185, .0, -1.5), (-.15, .11, -2.4)):
        p = box('Pouch', (.085, .046, .095), bevel=.014, seg=3, mat=hide_l)
        f = box('Flap', (.089, .012, .050), (0, -.026, .026), bevel=.005, mat=dark)
        k = xf(lathe('Stud', [(0, 0), (.008, 0), (.006, .004), (0, .005)], 10, br), (0, -.032, .008), (math.pi / 2, 0, 0))
        g = join([p, f, k], 'Pouch')
        parts.append((xf(g, (x, y + .012, w + .01), (0, 0, r)), 'hips'))
    parts.append((strap(body, [(.10, .09, 1.38), (.085, -.02, 1.385), (.03, -.10, 1.25), (-.06, -.13, 1.10), (-.15, -.06, .99)], dark, .020, .036), 'transfer'))
    parts.append((strap(body, [(.10, .09, 1.38), (.02, .14, 1.25), (-.07, .13, 1.10), (-.15, .06, .99)], dark, .020, .036), 'transfer'))
    roll = tube('Roll', [(-.19, .19, 0.985), (-.17, .19, 0.985), (.17, .19, 0.985), (.19, .19, 0.985)], [.05, .062, .062, .05], 18, wrap)
    for v in roll.data.vertices:
        v.co += v.normal * noise.noise(Vector((v.co.x * 30, v.co.y * 8, v.co.z * 8))) * .006
    pack = box('Pack', (.25, .105, .21), (0, .178, 1.115), (.04, 0, 0), hide_l, .035, 4)
    lid = box('Lid', (.265, .12, .08), (0, .182, 1.20), (.04, 0, 0), dark, .035, 4)
    parts += [(roll, 'chest'), (pack, 'chest'), (lid, 'chest')]
    for x in (-.11, .11):
        parts.append((tube('RollTie', [(x, .19 + .066 * math.cos(a), 0.985 + .066 * math.sin(a)) for a in [i / 16 * math.tau for i in range(17)]], .006, 6, dark, cap=False), 'chest'))
    # resonance gauntlet on the right forearm
    d = (j['wr'] - j['el'])
    R = lambda v: Vector((-v.x, v.y, v.z))
    for s, full in ((1, False), (-1, True)):
        m_ = (lambda v: v) if s == 1 else R
        pts = [m_(j['el'] + d * t) for t in (.36, .45, .6, .8, .93)]
        parts.append((tube('Bracer', pts, [.050, .053, .050, .043, .040], 20, hide_l if not full else br, cap=False), 'fore.' + ('L' if s == 1 else 'R')))
        for t in (.42, .68, .9):
            c = m_(j['el'] + d * t)
            parts.append((tube('Band', [c - d * .03, c + d * .03], .0555 - .012 * t, 20, br if not full else dark, cap=False), 'fore.' + ('L' if s == 1 else 'R')))
    c = R(j['el'] + d * .66)
    out = Vector((-.75, .1, .35)).normalized()
    core = lathe('Core', [(0, 0), (.030, 0), (.034, .010), (.026, .020), (.020, .016), (0, .016)], 22, br)
    gem = lathe('Gem', [(0, .012), (.018, .014), (.014, .025), (0, .030)], 14, glow)
    q = out.to_track_quat('Z', 'Y').to_euler()
    for o in (core, gem):
        parts.append((xf(o, c + out * .040, q), 'fore.R'))
    hide = lambda p: (arm_t(p) < .80 and p.z < H - .30)

elif WHO == 'steward':
    skin(body, (.235, .125, .075), (.21, .085, .065), grey=.35, stubble=.75)
    eye_mat(eyes, (.05, .028, .015))
    robe = trim_by_attr(cloth('Robe', (.44, .40, .30), (.28, .25, .175)), (.055, .20, .14), .75)
    mantle = trim_by_attr(cloth('Mantle', (.045, .17, .105), (.022, .085, .055), scale=170, bump=.5), (.55, .36, .12), .4, .6)
    sash = cloth('Sash', (.52, .17, .05), (.30, .085, .03))
    hide_l = leather('Hide', (.14, .075, .04))
    br = bronze()
    jade = principled('Jade', (.10, .42, .26), .22)
    w = j['hips'].z
    under = shell(body, 'Under', lambda p: p.z > .93 and p.z < H - .25 and arm_t(p) < .2 and abs(p.x) < .25, lambda p: .022, iters=14, mat=robe)
    set_trim(under, lambda p: 1. if p.y < 0 and abs(abs(p.x) - .035) < .009 else 0)
    sleeves = shell(body, 'Sleeves', lambda p: arm_t(p) > .03 and arm_t(p) < .97, lambda p: .018 + .038 * max(0, arm_t(p)) ** 1.5, iters=6, mat=robe)
    for v in sleeves.data.vertices:
        v.co += v.normal * noise.fractal(v.co * 20, 1, 2, 3) * .013
        t = arm_t(v.co)
        v.co.z -= .05 * max(0, t - .4) * (1 if v.co.z < (j['sh'] + (j['wr'] - j['sh']) * t).z else .2)
    set_trim(sleeves, lambda p: 1. if .84 < arm_t(p) < .93 else 0)
    gown = drape('Gown', body, 50, 110, lambda t, a: Vector(((.178 + .17 * t) * math.cos(a), .012 + (.142 + .17 * t) * math.sin(a), w + .09 - .90 * t)), mat=robe, stiff=2.5, frames=50, seed=2)
    zl = min(v.co.z for v in gown.data.vertices)
    set_trim(gown, row=lambda t: 1. if .91 < t < .97 or .875 < t < .89 else 0)
    skirt_weights(gown, w + .05, .46)
    cape = drape('Cape', body, 46, 120, lambda t, a: Vector(((.095 + .20 * min(1, t * 2.2) ** .8 + .05 * t) * math.cos(a), .035 + (.09 + .13 * min(1, t * 2.2) ** .8 + .06 * t) * math.sin(a), H - .245 - .92 * t)), mat=mantle, gap=(math.radians(238), math.radians(302)), stiff=2, mass=.35, pin=2, frames=54, seed=7)
    zc = min(v.co.z for v in cape.data.vertices)
    set_trim(cape, row=lambda t: 1. if .92 < t < .97 or .88 < t < .90 else 0)
    for i_, o_, g_ in ((under, cape, .024), (sleeves, cape, .024), (gown, cape, .024)):
        tuck(i_, o_, g_)
    parts += [(under, 'transfer'), (sleeves, 'transfer'), (gown, 'done'), (cape, 'cape')]
    parts.append((belt(w + .09, .196, .158, .012, sash, .050, .012), 'hips'))
    parts.append((tube('SashTail', [(.05, -.165, w + .07), (.055, -.19, w - .10), (.065, -.20, w - .30), (.07, -.205, w - .46)], [(.034, .008), (.040, .007), (.044, .006), (.046, .005)], 10, sash), 'hips'))
    # collar of office: layered bronze leaves with a jade seal
    for ring, (n, r, z, L_) in enumerate(((15, .125, H - .285, .075), (19, .150, H - .312, .080))):
        for i in range(n):
            a = math.pi + math.pi * (i + .5) / n
            lf = lathe('Leaf', [(0, 0), (.013, .012), (.017, .032), (.010, .060), (0, L_)], 8, br)
            xf(lf, scale=(1, .28, 1))
            out = Vector((math.cos(a), math.sin(a), 0))
            tilt = Vector((out.x * .75, out.y * .75, -1)).normalized()
            xf(lf, rot=tilt.to_track_quat('Z', 'Y').to_euler())
            xf(lf, loc=Vector((out.x * r * .92, .03 + out.y * r * .93, z + .03 * (1 - abs(out.y)))))
            parts.append((lf, 'chest'))
    seal = xf(lathe('Seal', [(0, 0), (.032, 0), (.036, .006), (.028, .012), (.022, .009), (0, .016)], 24, br), (0, -.150, H - .375), (math.pi / 2, 0, 0))
    gem = xf(lathe('SealGem', [(0, .01), (.019, .012), (.013, .021), (0, .024)], 16, jade), (0, -.150, H - .375), (math.pi / 2, 0, 0))
    parts += [(seal, 'chest'), (gem, 'chest')]
    hair = hair_shell(body, 'Hair', (.10, .09, .08), lambda p, H: p.z > H - .083 + max(0, (-p.y - .05)) * .35 or (p.y > .01 and p.z > H - .155 and not (abs(p.x) > .068 and p.z < H - .10 and p.y < .03)), lambda p: .008 + .004 * noise.noise(p * 50))
    parts.append((hair, 'head'))
    # woven circlet with three rising leaves
    def skull(a, z, lift):
        o_ = Vector((0, .005, z))
        d_ = Vector((math.sin(a), -math.cos(a), 0))
        hit = body.ray_cast(o_ + d_ * .3, -d_)
        return hit[1] + d_ * lift
    band = lambda a: skull(a, H - .070 + .012 * (1 - math.cos(a)) * .5, .016)
    parts.append((tube('Circlet', [band(i / 48 * math.tau) for i in range(49)], [(.0035, .008)] * 49, 8, br, cap=False, square=.6), 'head'))
    for x, s in ((0, 1.), (.028, .72), (-.028, .72)):
        lf = xf(lathe('CrownLeaf', [(0, 0), (.011, .014), (.013, .030), (.006, .050), (0, .064)], 8, br), scale=(s, .3, s))
        parts.append((xf(lf, band(x * 12) + Vector((0, -.003, -.004)), (-.10, x * 9, x * 12)), 'head'))
    for b in boots(body, hide_l, .20)[:1]:
        parts.append((b, 'transfer'))
    hide = lambda p: (arm_t(p) < .86 and p.z < H - .30)

else:  # archivist
    skin(body, (.50, .315, .215), (.44, .19, .16), grey=.7)
    eye_mat(eyes, (.12, .15, .10))
    robe = trim_by_attr(cloth('Robe', (.30, .155, .085), (.17, .08, .045)), (.62, .48, .24), .7)
    linen = cloth('Linen', (.56, .50, .38), (.38, .33, .24))
    fibre = cloth('PalmFibre', (.46, .37, .19), (.24, .18, .085), scale=70, bump=1.)
    hide_l = leather('Hide', (.20, .11, .055))
    br = bronze()
    glass = principled('Lens', (.55, .70, .62), .05)
    paper = principled('Paper', (.70, .62, .46), .9)
    w = j['hips'].z
    under = shell(body, 'Under', lambda p: p.z > .90 and p.z < H - .235 and arm_t(p) < .2 and abs(p.x) < .24, lambda p: .020, iters=22, mat=robe)
    set_trim(under, lambda p: 1. if p.y < 0 and abs(p.x + .5 * (p.z - 1.0) * .35 + .01) < .010 else 0)
    sleeves = shell(body, 'Sleeves', lambda p: arm_t(p) > .03 and arm_t(p) < .90, lambda p: .016 + .022 * max(0, arm_t(p)) ** 1.5, iters=6, mat=linen)
    for v in sleeves.data.vertices:
        v.co += v.normal * noise.fractal(v.co * 22, 1, 2, 3) * .012
    gown = drape('Gown', body, 48, 104, lambda t, a: Vector(((.165 + .145 * t) * math.cos(a), .012 + (.145 + .145 * t) * math.sin(a), w + .10 - .86 * t)), mat=robe, stiff=2.5, frames=50, seed=3)
    zl = min(v.co.z for v in gown.data.vertices)
    set_trim(gown, row=lambda t: 1. if .93 < t < .97 or .89 < t < .91 else 0)
    skirt_weights(gown, w + .05, .46)
    parts += [(under, 'transfer'), (sleeves, 'transfer'), (gown, 'done')]
    tiers = []
    # palm-fibre mantle in three overlapping tiers
    for k, (r, z, ln) in enumerate(((.17, H - .31, .22), (.135, H - .275, .17), (.095, H - .245, .12))):
        t_ = drape('Tier%d' % k, body, 12, 90, lambda t, a, r=r, z=z, ln=ln: Vector(((r + .085 * t) * math.cos(a) * 1.18, .035 + (r + .06 * t) * .80 * math.sin(a), z - ln * t * .8)), mat=fibre, stiff=5, frames=26, pin=2, seed=10 + k)
        for v in t_.data.vertices:
            a = math.atan2(v.co.y, v.co.x)
            zz = (z - v.co.z) / ln
            v.co += v.normal * .006 * math.sin(a * 46) * min(1, max(0, zz))
            if zz > .7:
                v.co.z += .016 * math.sin(a * 46 + k)
        for u_ in [under, sleeves] + tiers:
            tuck(u_, t_, .020)
        tiers.append(t_)
        parts.append((t_, 'transfer'))
    parts.append((belt(w + .10, .178, .160, .008, hide_l, .022, .008), 'hips'))
    bun = lathe('Bun', [(0, -.045), (.030, -.038), (.045, -.012), (.046, .012), (.032, .036), (0, .044)], 20)
    hair = hair_shell(body, 'Hair', (.42, .40, .37), lambda p, H: p.z > H - .080 + max(0, (-p.y - .05)) * .35 or (p.y > .0 and p.z > H - .17 and not (abs(p.x) > .064 and p.z < H - .095 and p.y < .03)), lambda p: .012 + .005 * noise.noise(p * 40))
    bun.data.materials.append(hair.data.materials[0])
    parts += [(hair, 'head'), (xf(bun, (0, .118, H - .055), (1.2, 0, 0)), 'head')]
    parts.append((tube('HairPin', [(-.085, .125, H - .035), (.085, .125, H - .075)], [.003, .005], 8, br), 'head'))
    for e in eyes:
        c = sum((v.co for v in e.data.vertices), Vector()) / len(e.data.vertices)
        fy = min(v.co.y for v in e.data.vertices) - .016
        k = 1 if c.x > 0 else -1
        ring = [(c.x + .0215 * math.cos(a), fy + .10 * max(0, k * math.cos(a)) * .05, c.z - .003 + .0185 * math.sin(a)) for a in [i / 24 * math.tau for i in range(25)]]
        parts.append((tube('Rim', ring, .0017, 6, br, cap=False), 'head'))
        ear = body.ray_cast(Vector((k * .3, .0, c.z + .004)), Vector((-k, 0, 0)))[1]
        mid = body.ray_cast(Vector((k * .3, -.045, c.z + .004)), Vector((-k, 0, 0)))[1]
        parts.append((tube('Temple', [(c.x + k * .0215, fy + .005, c.z), (mid.x + k * .006, -.045, c.z + .003), (ear.x + k * .005, .0, c.z + .004), (ear.x + k * .004, .02, c.z - .006)], .0015, 6, br), 'head'))
        if k > 0:
            parts.append((tube('Bridge', [(c.x - .0215, fy, c.z + .001), (0, fy - .004, c.z + .005), (-(c.x - .0215), fy, c.z + .001)], .0016, 6, br), 'head'))
    sat = box('Satchel', (.24, .075, .19), bevel=.02, seg=3, mat=hide_l)
    fl = box('SFlap', (.245, .018, .12), (0, -.040, .040), bevel=.007, mat=hide_l)
    sc = [tube('Scroll', [(x, 0, .05), (x + .01, 0, .16)], .015, 12, paper) for x in (-.06, -.02, .05)]
    g = join([sat, fl] + sc, 'Satchel')
    parts.append((xf(g, (.235, .02, w - .02), (0, 0, 1.45)), 'hips'))
    parts.append((strap(body, [(-.09, .08, 1.34), (-.08, -.02, 1.35), (-.02, -.12, 1.22), (.08, -.13, 1.08), (.16, -.03, .96)], hide_l, .016, .040), 'transfer'))
    parts.append((strap(body, [(-.09, .08, 1.34), (-.02, .13, 1.2), (.08, .12, 1.05), (.16, .05, .96)], hide_l, .016, .040), 'transfer'))
    for b in boots(body, hide_l, .20)[:1]:
        parts.append((b, 'transfer'))
    hide = lambda p: (arm_t(p) < .78 and p.z < H - .29)

if WHO in ('steward', 'archivist'):
    # an open hand-bound book carried in the left hand, used by the reading pose
    pass

full = copy(body, 'FullBody')
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(hide(v.co) for v in f.verts)], context='FACES')
bm.to_mesh(body.data)
bm.free()
for o, how in parts:
    if not o.data.uv_layers:
        active(o)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004)
        bpy.ops.object.mode_set(mode='OBJECT')
    if how == 'transfer':
        transfer(full, o)
    elif how == 'cape':
        transfer(full, o)
        # keep the long cape from being dragged by arms and single legs
        names = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            k = max(0, min(1, (1.24 - v.co.z) / .22))
            if k <= 0:
                continue
            old = {names[g.group]: g.weight for g in v.groups}
            low_ = max(0, min(1, (.95 - v.co.z) / .5))
            s = 1 / (1 + math.exp(-v.co.x / .08))
            tgt = {'chest': (1 - low_) * .7, 'hips': (1 - low_) * .3 + low_ * .45, 'thigh.L': low_ * s * .55, 'thigh.R': low_ * (1 - s) * .55}
            for n in set(old) | set(tgt):
                x = old.get(n, 0) * (1 - k) + tgt.get(n, 0) * k
                o.vertex_groups[n].add([v.index], x, 'REPLACE')
    elif how != 'done':
        rigid(o, how)
for e in eyes:
    rigid(e, 'head')
bpy.data.objects.remove(full)
# decimate heavy simulated cloth
for o, how in parts:
    if o.name.split('.')[0] in ('Gown', 'Cape', 'Skirt', 'Mantle', 'Tier0', 'Tier1', 'Tier2', 'Trousers', 'Shirt', 'Vest', 'Sleeves', 'Under', 'Hood'):
        mod(o, 'DECIMATE', ratio=.34)
char = join([body] + eyes + [o for o, _ in parts], WHO.capitalize())
smooth(char, 62)
print('TRIS', WHO, tris(char), 'materials', len(char.data.materials))
active(char)
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

for m_ in char.data.materials:
    for n_ in m_.node_tree.nodes:
        if n_.type == 'AMBIENT_OCCLUSION':
            n_.samples = 4


def views():
    z = H * .5
    stage((1.2, -3.6, 1.25), (0, 0, z), 60, (520, 820))
    shot('/tmp/w/shots/%s_f.png' % WHO, 8)
    stage((-1.8, 3.2, 1.4), (0, 0, z), 60, (520, 820))
    shot('/tmp/w/shots/%s_b.png' % WHO, 8)
    stage((.22, -.95, H - .08), (0, 0, H - .14), 60, (520, 820))
    shot('/tmp/w/shots/%s_h.png' % WHO, 8)


if 'raw' in sys.argv:
    m = char.modifiers.new('Armature', 'ARMATURE')
    m.object = rig
    animate(rig, WHO, j)
    rig.animation_data.action = bpy.data.actions.get('Idle')
    bpy.context.scene.frame_set(1)
    views()
    sys.exit()

# ------------------------------------------------------------ atlas + bake
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=.003, rotate=True)
bpy.ops.object.mode_set(mode='OBJECT')
# face gets extra texel density: handled by averaging, acceptable at 2K


def bake(kind, name, noncolor=True, samples=4):
    img = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=False)
    if noncolor:
        img.colorspace_settings.name = 'Non-Color'
    for m in char.data.materials:
        n = m.node_tree.nodes.get('BAKE') or m.node_tree.nodes.new('ShaderNodeTexImage')
        n.name = 'BAKE'
        n.image = img
        m.node_tree.nodes.active = n
    s = bpy.context.scene
    s.cycles.samples = samples
    active(char)
    kw = dict(type=kind, margin=8)
    if kind == 'DIFFUSE':
        kw['pass_filter'] = {'COLOR'}
    bpy.ops.object.bake(**kw)
    return img


def metal_to_emit(on):
    for m in char.data.materials:
        nt = m.node_tree
        b = nt.nodes['Principled BSDF']
        out = nt.nodes['Material Output']
        if on:
            e = nt.nodes.new('ShaderNodeEmission')
            e.name = 'ME'
            src = b.inputs['Metallic']
            if src.links:
                nt.links.new(src.links[0].from_socket, e.inputs['Color'])
            else:
                e.inputs['Color'].default_value = (*[src.default_value] * 3, 1)
            nt.links.new(e.outputs[0], out.inputs['Surface'])
        else:
            nt.nodes.remove(nt.nodes['ME'])
            nt.links.new(b.outputs[0], out.inputs['Surface'])


import numpy as np
arr = lambda im: np.array(im.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
# metals have no diffuse colour: bake base colour with metallic forced to zero
saved = {}
metal_to_emit(True)
im_m = bake('EMIT', 'met', samples=1)
metal_to_emit(False)
for m in char.data.materials:
    b = m.node_tree.nodes['Principled BSDF']
    i = b.inputs['Metallic']
    for l in list(i.links):
        m.node_tree.links.remove(l)
    saved[m.name] = i.default_value
    i.default_value = 0
im_c = bake('DIFFUSE', WHO + '_color', False, 6)
im_n = bake('NORMAL', WHO + '_normal', samples=4)
im_r = bake('ROUGHNESS', 'rough', samples=1)
im_a = bake('AO', 'ao', samples=12)
orm = np.ones((RES, RES, 4), np.float32)
orm[..., 0] = .25 + .75 * arr(im_a)[..., 0]
orm[..., 1] = arr(im_r)[..., 0]
orm[..., 2] = arr(im_m)[..., 0]
im_o = bpy.data.images.new(WHO + '_orm', RES, RES)
im_o.colorspace_settings.name = 'Non-Color'
im_o.pixels[:] = orm.ravel()
im_e = None
glow_mats = [m for m in char.data.materials if m.name.startswith('Glow')]


def final_mat(glow=False):
    m = principled(WHO + ('_glow' if glow else '_mat'), (1, 1, 1), .8)
    nt, b, N, L = nodes(m)
    if glow:
        b.inputs['Base Color'].default_value = (.1, .8, .6, 1)
        b.inputs['Emission Color'].default_value = (.15, 1, .72, 1)
        b.inputs['Emission Strength'].default_value = 3
        b.inputs['Roughness'].default_value = .3
        return m
    t = N('ShaderNodeTexImage')
    t.image = im_c
    L(t.outputs['Color'], b.inputs['Base Color'])
    t = N('ShaderNodeTexImage')
    t.image = im_n
    nm = N('ShaderNodeNormalMap')
    L(t.outputs['Color'], nm.inputs['Color'])
    L(nm.outputs['Normal'], b.inputs['Normal'])
    t = N('ShaderNodeTexImage')
    t.image = im_o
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


gi = {i for i, m in enumerate(char.data.materials) if m in glow_mats}
isg = [p.material_index in gi for p in char.data.polygons]
char.data.materials.clear()
char.data.materials.append(final_mat())
if gi:
    char.data.materials.append(final_mat(True))
for p, g in zip(char.data.polygons, isg):
    p.material_index = 1 if g else 0
for a in list(char.data.attributes):
    if a.name in ('trim', 'skin', 'pin', 'row'):
        char.data.attributes.remove(a)
for n in ('pin',):
    if n in char.vertex_groups:
        char.vertex_groups.remove(char.vertex_groups[n])
m = char.modifiers.new('Armature', 'ARMATURE')
m.object = rig
char.parent = rig
acts = animate(rig, WHO, j)
for im in (im_c, im_n, im_o):
    im.pack()
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/%s.blend' % WHO)
export([rig, char], OUT + '/%s.glb' % WHO, anim=True)
rig.animation_data.action = bpy.data.actions.get('Idle')
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
views()
