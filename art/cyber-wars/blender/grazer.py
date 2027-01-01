"""Moss-backed canopy browser: Viridia's passive forest grazer.
blender -b --python grazer.py [-- raw]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cwlib import *
from kitlimb import limb
R = math.radians
reset()
SK = principled('Hide', (.3, .2, .12), .8)
body = []


def L(pts, rad, seg=14):
    body.append(limb('x', pts, rad, seg, SK, 0, 3, 5, 0, 0, True))
    o = body[-1]
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(o.data); bm.free()


# facing -Y; withers 1.12 m
L([(0, .74, .86), (0, .62, .88), (0, .38, .90), (0, .05, .84), (0, -.28, .88), (0, -.50, .92), (0, -.60, .95)], [.10, .215, .262, .285, .262, .20, .12])
L([(0, .34, 1.0), (0, 0, 1.02), (0, -.34, 1.07), (0, -.52, 1.06)], [.10, .13, .13, .10])
L([(0, -.42, .98), (0, -.62, 1.13), (0, -.78, 1.32), (0, -.86, 1.42)], [.17, .145, .108, .10])
L([(0, -.80, 1.46), (0, -.93, 1.45), (0, -1.07, 1.37), (0, -1.20, 1.29), (0, -1.27, 1.25)], [.08, .112, .088, .062, .045])
LEG = {}
for s, n in ((1, 'L'), (-1, 'R')):
    f = [(s * .13, -.40, .86), (s * .165, -.38, .68), (s * .16, -.36, .50), (s * .155, -.385, .26), (s * .155, -.37, .09), (s * .155, -.41, .0)]
    h = [(s * .13, .50, .90), (s * .18, .47, .70), (s * .175, .40, .54), (s * .165, .60, .34), (s * .165, .57, .10), (s * .165, .53, .0)]
    L(f, [.13, .105, .064, .046, .043, .058])
    L(h, [.16, .15, .088, .050, .045, .060])
    LEG['f' + n], LEG['h' + n] = f, h
    body.append(xf(lathe('ey', [(0, -.03), (.03, -.02), (.04, 0), (.03, .02), (0, .03)], 10, SK), (s * .088, -.955, 1.485)))
L([(0, .74, .93), (0, .84, .84), (0, .87, .70)], [.05, .035, .02], 8)
o = join(body, 'Grazer')
mod(o, 'REMESH', mode='VOXEL', voxel_size=.017)
mod(o, 'SMOOTH', factor=.5, iterations=8)
weather(o, .010, 7, 3, .2)
mod(o, 'DECIMATE', ratio=6500 / tris(o))
# coat: dark legs, warm flank, pale belly, dapples, mossy saddle
ca = o.data.color_attributes.new('coat', 'FLOAT_COLOR', 'POINT')
for v in o.data.vertices:
    p = v.co
    c = Vector((.215, .125, .062))
    c = c.lerp(Vector((.45, .34, .20)), max(0, min(1, (-v.normal.z - .1) * 1.2)) * (p.z > .55))
    c = c.lerp(Vector((.055, .038, .028)), max(0, min(1, (.62 - p.z) / .25)))
    if p.y < -1.1:
        c = c.lerp(Vector((.05, .035, .03)), min(1, (-1.1 - p.y) / .09))
    d = noise.noise(p * 11)
    if .74 < p.z < 1.1 and -.5 < p.y < .75 and d > .22 and v.normal.z < .8:
        c = c.lerp(Vector((.62, .50, .33)), min(1, (d - .22) * 5))
    ms = (v.normal.z - .35) * 1.6 + noise.fractal(p * 7, 1, 2, 3) * .6
    if p.z > .95 and p.y > -.72:
        c = c.lerp(Vector((.085, .145, .030)), max(0, min(1, ms)) * .92)
    ca.data[v.index].color = (*[x * (1 + noise.noise(p * 40) * .2) for x in c], 1)
nt = SK.node_tree
b = nt.nodes['Principled BSDF']
N, K = nt.nodes.new, nt.links.new
at = N('ShaderNodeVertexColor'); at.layer_name = 'coat'
ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .15; ao.samples = 6
mu = N('ShaderNodeMixRGB'); mu.blend_type = 'MULTIPLY'; mu.inputs['Fac'].default_value = .7
K(at.outputs[0], mu.inputs['Color1']); K(ao.outputs['Color'], mu.inputs['Color2']); K(mu.outputs[0], b.inputs['Base Color'])
tc, mp, nz, bp = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexNoise'), N('ShaderNodeBump')
mp.inputs['Scale'].default_value = (150, 34, 60)
nz.inputs['Scale'].default_value = 1; nz.inputs['Detail'].default_value = 4
bp.inputs['Strength'].default_value = .7; bp.inputs['Distance'].default_value = .006
K(tc.outputs['Object'], mp.inputs[0]); K(mp.outputs[0], nz.inputs['Vector']); K(nz.outputs[0], bp.inputs['Height']); K(bp.outputs[0], b.inputs['Normal'])
extra = []
EY = principled('EyeG', (.015, .01, .008), .08)
HR = principled('Horn', (.10, .17, .05), .7)
IN = principled('EarIn', (.35, .20, .13), .8)
for s in (1, -1):
    extra.append((xf(lathe('E', [(0, -.021), (.016, -.014), (.022, 0), (.016, .014), (0, .021)], 12, EY), (s * .101, -.963, 1.487)), 'head'))
    for m_, off in ((SK, 0), (IN, -.006)):
        bm = bmesh.new()
        rows = []
        for i in range(7):
            t = i / 6
            w = .060 * math.sin(min(1, t ** .7 * .96 + .04) * math.pi) ** .7 + .003
            c = Vector((s * (.07 + .19 * t), -.82 + .03 * t, 1.53 + .10 * t - .07 * t * t))
            rows.append([bm.verts.new(c + Vector((0, off + .028 * (1 - abs(u)), u * w * (1 if m_ is SK else .75)))) for u in (-1, 0, 1)])
        for i in range(6):
            for k in range(2):
                bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
        e = from_bm('Ear', bm, m_)
        if m_ is SK:
            c_ = e.data.color_attributes.new('coat', 'FLOAT_COLOR', 'POINT')
            for d_ in c_.data: d_.color = (.17, .10, .05, 1)
        mod(e, 'SOLIDIFY', thickness=.006)
        extra.append((e, 'ear.' + ('L' if s > 0 else 'R')))
    # budding branch antlers
    extra.append((limb('H', [(s * .045, -.84, 1.55), (s * .09, -.80, 1.68), (s * .17, -.80, 1.79), (s * .19, -.86, 1.90)], [.018, .015, .011, .004], 7, HR, 0, 3, 4, .2, 1, True), 'head'))
    extra.append((limb('H2', [(s * .10, -.80, 1.70), (s * .09, -.90, 1.78), (s * .10, -.95, 1.86)], [.012, .009, .003], 6, HR, 0, 3, 3, .2, 1, True), 'head'))
# rig
a = bpy.data.objects.new('GrazerRig', bpy.data.armatures.new('GrazerRig'))
bpy.context.scene.collection.objects.link(a)
active(a)
bpy.ops.object.mode_set(mode='EDIT')
eb = a.data.edit_bones


def B(n, h, t, p=None):
    x = eb.new(n); x.head, x.tail, x.roll = h, t, 0
    if p: x.parent = eb[p]


B('root', (0, .1, .9), (0, .3, .9))
B('pelvis', (0, .15, .92), (0, .72, .9), 'root')
B('chest', (0, .1, .92), (0, -.5, .98), 'root')
B('neck', (0, -.45, 1.02), (0, -.80, 1.40), 'chest')
B('head', (0, -.82, 1.45), (0, -1.25, 1.27), 'neck')
B('tail', (0, .74, .93), (0, .87, .70), 'pelvis')
for s, n in ((1, 'L'), (-1, 'R')):
    B('ear.' + n, (s * .07, -.82, 1.53), (s * .26, -.8, 1.56), 'head')
    f, h = LEG['f' + n], LEG['h' + n]
    B('f1.' + n, f[0], f[2], 'chest'); B('f2.' + n, f[2], f[4], 'f1.' + n); B('f3.' + n, f[4], f[5], 'f2.' + n)
    B('h1.' + n, h[0], h[2], 'pelvis'); B('h2.' + n, h[2], h[3], 'h1.' + n); B('h3.' + n, h[3], h[4], 'h2.' + n); B('h4.' + n, h[4], h[5], 'h3.' + n)
bpy.ops.object.mode_set(mode='OBJECT')
active(o); a.select_set(True); bpy.context.view_layer.objects.active = a
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
print('unweighted', sum(1 for v in o.data.vertices if not v.groups))
for m in list(o.modifiers): o.modifiers.remove(m)
o.parent = None
for e, bn in extra:
    e.vertex_groups.new(name=bn).add(range(len(e.data.vertices)), 1, 'REPLACE')
o = join([o] + [e for e, _ in extra], 'Grazer')
smooth(o, 60)
if 'raw' not in sys.argv:
    unwrap(o)
    bake_atlas(o, 'grazer', 1024, 12)
m = o.modifiers.new('Armature', 'ARMATURE'); m.object = a; o.parent = a
pb = a.pose.bones
rest = {q.name: q.bone.matrix_local.to_3x3() for q in pb}
for q in pb: q.rotation_mode = 'QUATERNION'


def pose(d, z=0):
    for q in pb:
        M = rest[q.name]
        e = Euler([R(x) for x in d.get(q.name, (0, 0, 0))]).to_matrix()
        q.rotation_quaternion = (M.inverted() @ e @ M).to_quaternion()
    pb['root'].location = rest['root'].inverted() @ Vector((0, 0, z))


def clip(n, fr, fn):
    act = bpy.data.actions.new(n); act.use_fake_user = True
    a.animation_data_create(); a.animation_data.action = act
    for f in range(0, fr + 1, 2):
        d, z = fn(f / fr)
        pose(d, z)
        for q in pb: q.keyframe_insert('rotation_quaternion', frame=f + 1)
        pb['root'].keyframe_insert('location', frame=f + 1)
    t = a.animation_data.nla_tracks.new(); t.name = n
    t.strips.new(n, 1, act); t.mute = True
    a.animation_data.action = None


S = lambda t, k=1, p=0: math.sin((t * k + p) * math.tau)
def gait(amp, bounce, ph):
    def f(t):
        d = {}
        for n, p in ph.items():
            s = S(t, 1, p); lift = max(0, S(t, 1, p + .25))
            sd = n[1]
            if n[0] == 'f':
                d['f1.' + sd] = (-s * amp, 0, 0); d['f2.' + sd] = (-lift * amp * 1.9, 0, 0) ; d['f3.' + sd] = (lift * amp * 1.2, 0, 0)
                d['f2.' + sd] = (lift * amp * 1.9, 0, 0)
            else:
                d['h1.' + sd] = (-s * amp * .9 - lift * amp * .5, 0, 0); d['h2.' + sd] = (lift * amp * 1.3, 0, 0); d['h3.' + sd] = (-lift * amp * 1.2, 0, 0); d['h4.' + sd] = (lift * amp, 0, 0)
        d['neck'] = (S(t, 2, .1) * amp * .16, 0, 0); d['head'] = (-S(t, 2, .1) * amp * .1, 0, 0)
        d['chest'] = (S(t, 2) * bounce * 30, 0, S(t) * amp * .07); d['tail'] = (0, 0, S(t, 2) * 9)
        return d, S(t, 2, .2) * bounce
    return f
def idle(t):
    br = S(t)
    return {'chest': (br * .8, 0, 0), 'neck': (br * 1.2, 0, S(t) * 5), 'head': (0, 0, S(t, 1, .2) * 11), 'ear.L': (0, S(t, 3) * 8 * max(0, S(t, 1)), S(t, 4) * 10), 'ear.R': (0, 0, S(t, 3, .4) * 10 * max(0, S(t, 1, .5))), 'tail': (0, 0, S(t, 3) * 15)}, 0
def graze(t):
    c = S(t, 4)
    return {'chest': (9, 0, 0), 'neck': (74 + S(t) * 3, 0, S(t) * 9), 'head': (-22 + c * 3.5, 0, S(t, 1, .3) * 6), 'f1.L': (-13, 0, 0), 'f1.R': (9, 0, 0), 'h1.L': (4, 0, 0), 'tail': (0, 0, S(t, 2) * 18), 'ear.L': (0, 0, S(t, 3) * 12)}, -.03
def rest_(t):
    d = {'neck': (18 + S(t) * 2, 0, 0), 'head': (8, 0, S(t) * 5), 'chest': (S(t) * 1.2, 0, 0)}
    for s in 'LR':
        d['f1.' + s] = (-62, 0, 0); d['f2.' + s] = (128, 0, 0); d['f3.' + s] = (20, 0, 0)
        d['h1.' + s] = (-52, 0, 0); d['h2.' + s] = (92, 0, 0); d['h3.' + s] = (-118, 0, 0); d['h4.' + s] = (0, 0, 0)
    return d, -.56
clip('Idle', 120, idle); clip('Graze', 120, graze); clip('Rest', 120, rest_)
clip('Walk', 32, gait(19, .012, {'hL': 0, 'fL': .25, 'hR': .5, 'fR': .75}))
clip('Run', 16, gait(40, .05, {'hL': 0, 'hR': .1, 'fL': .5, 'fR': .6}))
pose({})
if 'raw' not in sys.argv:
    export([a, o], '/tmp/w/out/grazer.glb', anim=True)
for i, (n, fr, cam) in enumerate((('Idle', 1, (2.6, -2.4, 1.5)), ('Graze', 20, (3.2, -1, 1.2)), ('Walk', 9, (3.4, 0, 1.1)), ('Rest', 9, (2.8, -2, 1.5)))):
    a.animation_data.action = bpy.data.actions[n]
    bpy.context.scene.frame_set(fr)
    stage(cam, (0, -.15, .8), 50, (560, 480))
    shot('/tmp/w/shots/graz%d.png' % i, 8)
