"""Viridia rainforest: trees, leaf-cluster atlas, grass, vines, broadleaf plants,
plus decimated Poly Haven (CC0) ferns, understory plants and rocks.
blender -b --python plants.py -- cards|mesh"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cwlib import *
R = math.radians
MODE = sys.argv[sys.argv.index('--') + 1]
PH = os.environ.get('PH', '/tmp/w/ph')
reset()
random.seed(5)


def leaf_mesh(l, w, fold=.25, droop=.3, seg=6, tip=.9):
    bm = bmesh.new()
    rows = []
    for i in range(seg + 1):
        t = i / seg
        ww = w * (math.sin(min(1, t ** .8) * math.pi) ** .75) * (1 - .25 * t) + .002
        y = l * t
        z = -droop * l * t * t
        rows.append([bm.verts.new((-ww, y, z + fold * ww)), bm.verts.new((0, y, z)), bm.verts.new((ww, y, z + fold * ww))])
    uv = bm.loops.layers.uv.new('UVMap')
    for i in range(seg):
        for k in (0, 1):
            f = bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
            for lp, (a, b) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = (a / 2, b / seg)
    me = bpy.data.meshes.new('leaf')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


if MODE == 'cards':
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.image_settings.color_mode = 'RGBA'
    lm = bpy.data.materials.new('L')
    lm.use_nodes = True
    nt = lm.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    oi, uvn, sep = N('ShaderNodeObjectInfo'), N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ')
    L(uvn.outputs['UV'], sep.inputs[0])
    ramp = N('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].color, el[1].color = (.022, .070, .016, 1), (.22, .25, .06, 1)
    for p, c in ((.45, (.045, .125, .026)), (.80, (.085, .185, .038))):
        el.new(p).color = (*c, 1)
    L(oi.outputs['Random'], ramp.inputs[0])
    # pale midrib and side veins
    m1 = N('ShaderNodeMath'); m1.operation = 'SUBTRACT'; m1.inputs[1].default_value = .5; L(sep.outputs['X'], m1.inputs[0])
    m2 = N('ShaderNodeMath'); m2.operation = 'ABSOLUTE'; L(m1.outputs[0], m2.inputs[0])
    m3 = N('ShaderNodeMath'); m3.operation = 'LESS_THAN'; m3.inputs[1].default_value = .035; L(m2.outputs[0], m3.inputs[0])
    vs = N('ShaderNodeMath'); vs.operation = 'MULTIPLY_ADD'; vs.inputs[1].default_value = -.8; L(m2.outputs[0], vs.inputs[0]); L(sep.outputs['Y'], vs.inputs[2])
    vm = N('ShaderNodeMath'); vm.operation = 'MULTIPLY'; vm.inputs[1].default_value = 60; L(vs.outputs[0], vm.inputs[0])
    vsn = N('ShaderNodeMath'); vsn.operation = 'SINE'; L(vm.outputs[0], vsn.inputs[0])
    vg = N('ShaderNodeMath'); vg.operation = 'GREATER_THAN'; vg.inputs[1].default_value = .86; L(vsn.outputs[0], vg.inputs[0])
    vh = N('ShaderNodeMath'); vh.operation = 'MULTIPLY'; vh.inputs[1].default_value = .35; L(vg.outputs[0], vh.inputs[0])
    mxv = N('ShaderNodeMath'); mxv.operation = 'MAXIMUM'; L(vh.outputs[0], mxv.inputs[0]); L(m3.outputs[0], mxv.inputs[1])
    mu = N('ShaderNodeMixRGB'); mu.inputs['Color2'].default_value = (.24, .33, .11, 1); L(mxv.outputs[0], mu.inputs['Fac']); L(ramp.outputs[0], mu.inputs['Color1'])
    # cheap depth cue: leaves further from the viewer sit in shade
    gp, gs = N('ShaderNodeNewGeometry'), N('ShaderNodeSeparateXYZ'); L(gp.outputs['Position'], gs.inputs[0])
    pw = N('ShaderNodeMapRange'); L(gs.outputs['Y'], pw.inputs['Value'])
    for nm_, v_ in (('From Min', -.28), ('From Max', .26), ('To Min', 1.15), ('To Max', .22)): pw.inputs[nm_].default_value = v_
    mm = N('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs['Fac'].default_value = 1; L(mu.outputs[0], mm.inputs['Color1']); L(pw.outputs[0], mm.inputs['Color2'])
    em = N('ShaderNodeEmission'); L(mm.outputs[0], em.inputs['Color'])
    L(em.outputs[0], N('ShaderNodeOutputMaterial').inputs[0])
    tw = principled('Tw', (0, 0, 0), 1, 0, (.07, .05, .03), 1)
    cam = bpy.data.objects.new('C', bpy.data.cameras.new('C'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.0
    cam.location = (0, -4, 0)
    cam.rotation_euler = (R(90), 0, 0)
    kinds = [dict(n=560, l=.25, w=.068), dict(n=380, l=.32, w=.095), dict(n=900, l=.18, w=.044), dict(n=360, l=.40, w=.055)]
    for k, K in enumerate(kinds):
        for o in list(bpy.data.objects):
            if o != cam:
                bpy.data.objects.remove(o)
        me = leaf_mesh(K['l'], K['w'])
        me.materials.append(lm)
        tips = []
        for b in range(9):      # twigs radiating in the card plane from the lower middle
            a = R(-78 + 156 * b / 8 + random.uniform(-7, 7))
            ln = random.uniform(.9, 1.45) * (1 - .22 * abs(math.sin(a)))
            pts = []
            for i in range(7):
                t = i / 6
                aa = a * (1 + .25 * t)
                pts.append(Vector((math.sin(aa) * ln * t, random.uniform(-.1, .1), -.72 + math.cos(aa) * ln * t)))
            obj('tw', tube('tw', pts, [.018 * (1 - .8 * i / 6) for i in range(7)], 5, tw).data)
            tips.append(pts)
        for i in range(K['n']):
            p = random.choice(tips)
            t = random.uniform(.06, 1) ** .7 * 5.99
            a, f = int(t), t % 1
            q = p[a].lerp(p[a + 1], f)
            d = (p[a + 1] - p[a]).normalized()
            s = random.choice((-1, 1))
            di = (d * random.uniform(.3, 1) + Vector((d.z, 0, -d.x)) * s * random.uniform(.4, 1.1) + Vector((0, random.uniform(-.7, .2), random.uniform(-.35, .1)))).normalized()
            o = obj('lf', me)
            lim = .96 - K['l'] * .8
            if abs(q.x) > lim or q.z > lim:
                q = Vector((max(-lim, min(lim, q.x)), q.y, min(lim, q.z)))
            o.location = q + Vector((random.gauss(0, .05), random.uniform(-.28, .26), random.gauss(0, .05)))
            qt = di.to_track_quat('Y', 'Z')
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = qt @ Euler((0, random.uniform(-.7, .7), 0)).to_quaternion() @ Euler((random.uniform(-.3, .3), 0, 0)).to_quaternion()
            o.scale = (random.uniform(.75, 1.15),) * 3
        sc.render.filepath = '/tmp/w/out/card%d.png' % k
        bpy.ops.render.render(write_still=True)
    sys.exit()

# ------------------------------------------------------------------- meshes
BARK, LEAF, BROAD, GRASS, VINE = (principled(n, (.5, .5, .5), .9) for n in ('Bark', 'LeafCard', 'Broad', 'Grass', 'VineStem'))
OUT_ = []
from kitlimb import limb as _limb
limb = lambda *a, **k: _limb(*a, **k)


def finish(o, name):
    o.name = o.data.name = name
    OUT_.append(o)
    print('PLANT', name, tris(o))
    return o


def vcol(o, fn):
    a = o.data.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
    for v in o.data.vertices:
        c = fn(v.co)
        a.data[v.index].color = (c, c, c, 1)
    o.data.color_attributes.active_color = a


def cards(places, name, cen, rad, lod=False):
    """Crossed leaf-cluster cards with normals bent outward so a crown shades as one mass."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    nrm, shade = [], []
    for c, size, out, var in places:
        for k in range(2):
            d = (out + Vector((random.uniform(-.8, .8), random.uniform(-.8, .8), random.uniform(-.2, .7)))).normalized()
            s = d.cross(Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))).normalized()
            n_ = d.cross(s)
            bend = n_ * size * .22
            g = [[bm.verts.new(c + s * size * (u - .5) + d * size * (v - .38) - bend * ((u - .5) ** 2 * 4 + (v - .4) ** 2 * 2)) for v in (0, .5, 1)] for u in (0, .5, 1)]
            ox, oy = (var % 2) * .5, (1 - var // 2) * .5
            st = 2 if lod else 1
            if lod:
                for r_ in (g[0][1], g[1][0], g[1][1], g[1][2], g[2][1]):
                    bm.verts.remove(r_)
            for a in range(0, 2, st):
                for b in range(0, 2, st):
                    f = bm.faces.new((g[a][b], g[a + st][b], g[a + st][b + st], g[a][b + st]))
                    for lp, (i, j) in zip(f.loops, ((a, b), (a + st, b), (a + st, b + st), (a, b + st))):
                        lp[uv].uv = (ox + i * .25, oy + j * .25)
            for ri, r in enumerate(g):
                for vi, v in enumerate(r):
                    if lod and (ri == 1 or vi == 1):
                        continue
                    q = Vector(((v.co.x - cen.x) / rad.x, (v.co.y - cen.y) / rad.y, (v.co.z - cen.z) / rad.z))
                    nrm.append((Vector((q.x / rad.x, q.y / rad.y, q.z / rad.z + .12)).normalized() * .8 + n_ * (.2 if n_.z > 0 else -.2)).normalized())
                    shade.append(min(1, .34 + .62 * min(1, q.length) ** 2 * (.75 + .25 * max(-1, min(1, q.z)))))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me)
    me.materials.append(LEAF)
    for p in me.polygons:
        p.use_smooth = True
    me.normals_split_custom_set_from_vertices(nrm)
    a = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
    for i, c in enumerate(shade):
        a.data[i].color = (c, c, c, 1)
    me.color_attributes.active_color = a
    return o


def tree(name, H, spread, seed, flare, nb, var, flat=.45):
    random.seed(seed)
    lean = Vector((random.uniform(-.8, .8), random.uniform(-.8, .8), 0))
    P = [Vector((0, 0, -.3)), Vector((0, 0, .15)), Vector((0, 0, .8)), Vector((.03, 0, 1.8)) + lean * .03, Vector((0, .05, 4)) + lean * .15, Vector((0, 0, H * .45)) + lean * .5, Vector((0, 0, H * .72)) + lean]
    rr = [.62, .52, .44, .37, .31, .26, .20]
    parts = [limb('T', P, rr, 14, BARK, .06, 5, 3, .25, seed)]
    for k in range(flare):          # buttress fins
        a = k / flare * math.tau + random.uniform(-.25, .25)
        d = Vector((math.cos(a), math.sin(a), 0))
        ln = random.uniform(.9, 1.25)
        parts.append(limb('F', [d * .18 + Vector((0, 0, random.uniform(1.7, 2.9))), d * .36 + Vector((0, 0, 1.0)), d * .58 + Vector((0, 0, .38)), d * ln * .85 + Vector((0, 0, .06)), d * (ln + .35) + Vector((-d.y * .2, d.x * .2, -.18))], [.10, .17, .17, .13, .05], 7, BARK, 0, 3, 3, .3, seed + k))
    top = P[-1]
    places = []
    cen = top + Vector((0, 0, H * .10))
    rad = Vector((spread, spread, spread * flat))
    for b in range(nb):
        a = b * 2.39996 + random.uniform(-.3, .3)
        t = b / (nb - 1)
        el = R(12 + 58 * t)
        st = P[5].lerp(top, .25 + .75 * t)
        ln = spread * (.95 - .35 * t) * random.uniform(.85, 1.1)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        e = st + d * ln + Vector((0, 0, ln * .10))
        mid = st.lerp(e, .5) + Vector((random.uniform(-.3, .3), random.uniform(-.3, .3), .10 * ln))
        parts.append(limb('B', [st, mid, e], [.13, .085, .03], 6, BARK, 0, 3, 3, .2, b))
        for k in range(random.randint(8, 10)):
            f = random.uniform(.42, 1.08)
            c = (st.lerp(mid, f * 2) if f < .5 else mid.lerp(e, f * 2 - 1)) + Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(.25, .5))) * spread * .17
            out = Vector(((c.x - cen.x) / rad.x, (c.y - cen.y) / rad.y, (c.z - cen.z) / rad.z + .25)).normalized()
            places.append((c, random.uniform(1.9, 2.9) * spread / 5.0, out, random.choice(var)))
    o = join(parts, name + 'Trunk')
    smooth(o, 60)
    vcol(o, lambda c: .55 + .45 * min(1, max(0, c.z / 1.2)) if c.z < 2 else max(.5, 1 - max(0, c.z - H * .6) / H))
    finish(o, name + 'Trunk')
    # crown geometry tightly follows actual card bounds for lighting
    finish(cards(places, name + 'Leaves', cen, rad), name + 'Leaves')
    far = copy(o, name + 'FarTrunk')
    mod(far, 'DECIMATE', ratio=.16)
    finish(far, name + 'FarTrunk')
    finish(cards([(c, s * 1.28, d, v) for c, s, d, v in places[::2]], name + 'FarLeaves', cen, rad, True), name + 'FarLeaves')


tree('TreeA', 19, 5.6, 3, 5, 10, (0, 0, 2))
tree('TreeB', 23, 6.6, 8, 6, 11, (1, 1, 0), .36)
tree('TreeC', 14.5, 4.4, 14, 4, 9, (2, 2, 3), .6)

# hanging liana with leaves
random.seed(3)
o = []
pl = []
for k in range(5):
    x = k * .35 - .7 + random.uniform(-.1, .1)
    ln = random.uniform(3.5, 6.5)
    P = [Vector((x + .12 * math.sin(i * .9 + k), .1 * math.cos(i * .7 + k), -ln * i / 8)) for i in range(9)]
    o.append(limb('V', P, [.028] * 8 + [.01], 5, VINE, 0, 3, 1))
    for i in range(1, 9):
        pl.append((P[i], random.uniform(.5, .85), Vector((random.uniform(-1, 1), random.uniform(-1, 1), -.8)).normalized(), 3))
v_ = join(o, 'VineStems')
vcol(v_, lambda c: .8)
finish(v_, 'VineStems')
finish(cards(pl, 'VineLeaves', Vector((0, 0, -3)), Vector((1, 1, 3))), 'VineLeaves')

# grass tufts
random.seed(9)
for t in range(3):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    nr = []
    for i in range(26 if t < 2 else 12):
        a = random.uniform(0, math.tau)
        r = random.uniform(0, .26) ** .9
        b = Vector((math.cos(a) * r, math.sin(a) * r, -.02))
        h = random.uniform(.16, .42) * (1 if t < 2 else 1.5)
        w = random.uniform(.007, .014) * (1 if t < 2 else 2.4)
        d = Vector((math.cos(a + random.uniform(-1, 1)), math.sin(a + random.uniform(-1, 1)), 0))
        s = Vector((-d.y, d.x, 0))
        row = []
        for k in range(4):
            f = k / 3
            c = b + d * h * .62 * f * f + Vector((0, 0, h * (f - .18 * f * f)))
            ww = w * (1 - f) ** .7
            row.append((bm.verts.new(c - s * ww), bm.verts.new(c + s * ww)) if k < 3 else (bm.verts.new(c),))
            nr += [(d * .35 + Vector((0, 0, 1))).normalized()] * (2 if k < 3 else 1)
        tone = random.random()
        for k in range(3):
            f = bm.faces.new((row[k][0], row[k][1], row[k + 1][1], row[k + 1][0]) if k < 2 else (row[2][0], row[2][1], row[3][0]))
            for lp in f.loops:
                lp[uv].uv = (tone, max(0, lp.vert.co.z / .5))
    me = bpy.data.meshes.new('Grass')
    bm.to_mesh(me)
    bm.free()
    g = obj('Grass%d' % t, me)
    me.materials.append(GRASS)
    for p in me.polygons:
        p.use_smooth = True
    me.normals_split_custom_set_from_vertices(nr)
    vcol(g, lambda c: .30 + .70 * min(1, max(0, c.z / .28)))
    finish(g, 'Grass%d' % t)

# banana-like broadleaf plants: big silhouettes for the understory
for t in range(2):
    random.seed(40 + t)
    o = []
    for k in range(7 + t * 2):
        a = k * 2.39996
        ln = random.uniform(1.2, 1.9) * (1 + .25 * t)
        el = R(random.uniform(38, 78))
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('UVMap')
        rows = []
        n = 12
        p = Vector((0, 0, 0))
        e = el
        pos = [p.copy()]
        for i in range(n):
            e -= R(7.5 if i > 3 else 2)
            p = p + (d * math.cos(e) + Vector((0, 0, math.sin(e)))) * ln / n * 1.25
            pos.append(p.copy())
        for i, c in enumerate(pos):
            f = i / n
            w = .02 if f < .25 else .25 * ln / 1.5 * math.sin(min(1, (f - .25) / .75 * .93 + .07) * math.pi) ** .6 + .004
            tear = .03 * math.sin(i * 5.1 + k) * (f > .3)
            rows.append([bm.verts.new(c + s * w * u + Vector((0, 0, abs(u) * w * .45 + tear * abs(u)))) for u in (-1, -.5, 0, .5, 1)])
        for i in range(n):
            for j in range(4):
                f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
                for lp, (x, y) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                    lp[uv].uv = (x / 4, max(0, (y / n - .2) / .8))
        q = from_bm('L', bm, BROAD)
        if sum(p_.normal.z for p_ in q.data.polygons) < 0:
            q.data.flip_normals()
        o.append(q)
    g = join(o, 'Broad%d' % t)
    smooth(g, 80)
    vcol(g, lambda c: .35 + .65 * min(1, c.length / .9))
    finish(g, 'Broad%d' % t)

# Poly Haven understory and rocks, decimated for instancing
for pid, names, target, h in (('fern_02', ('a', 'b', 'c'), (784, 1100, 1100), 1.5), ('anthurium_botany_01', ('a', 'c'), (1500, 1100), 1.5), ('calathea_orbifolia_01', ('a', 'b'), (1300, 900), 1.8),
                              ('rock_moss_set_01', ('rock01', 'rock03', 'rock04'), (900, 600, 800), 1.)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath='%s/%s/%s.gltf' % (PH, pid, pid))
    new = [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
    for n_, tg in zip(names, target):
        o = [q for q in new if q.name.endswith('_' + n_)][0]
        o = copy(o)
        o.parent = None
        bake_xf(o)
        m_ = o.data.materials[0]
        mm_ = bpy.data.materials.get('PH_' + pid) or principled('PH_' + pid, (.5, .5, .5), .8)
        o.data.materials.clear()
        o.data.materials.append(mm_)
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        if 'rock' in pid:
            xf(o, loc=(-c.x, -c.y, 0))
        k = min(1, tg / tris(o))
        if k < 1:
            mod(o, 'DECIMATE', ratio=k)
        zt = max(v.co.z for v in o.data.vertices)
        vcol(o, (lambda c: 1.) if 'rock' in pid else (lambda c: .30 + .70 * min(1, max(0, c.length / .32))))
        finish(o, pid.split('_')[0].capitalize() + n_.capitalize())
for o in bpy.data.objects:
    o.select_set(o in OUT_)
bpy.ops.export_scene.gltf(filepath='/tmp/w/out/plants.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
