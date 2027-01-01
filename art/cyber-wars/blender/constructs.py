"""Relic constructs: the hovering Sentinel and the towering Relic Warden.
blender -b --python constructs.py -- sentinel|warden [preview]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cwlib import *

WHO = sys.argv[sys.argv.index('--') + 1]
PREVIEW = 'preview' in sys.argv
R = math.radians
reset()
ST = stone('Stone', moss=.55)
ST2 = stone('StonePale', lo=(.16, .15, .115), hi=(.50, .46, .35), moss=.25, scale=3)
BR = metal('Bronze')
DK = metal('DarkBronze', (.13, .085, .05), (.05, .11, .09), .35, .42)
GL = principled('GlowCore', (1, .62, .22), .25, 0, (1, .48, .12), 4)
GJ = principled('GlowJam', (.2, .9, .8), .25, 0, (.10, .85, .75), 3)

parts = []   # (obj, bone)


def put(o, bone):
    parts.append((o, bone))
    return o


def slab(size, loc, rot=(0, 0, 0), mat=None, seed=0, amp=.018, bevel=.04, taper=(1, 1), cuts=5, curve=0.):
    """Carved block: tapered, optionally curved, eroded at the edges."""
    o = box('Slab', size, mat=mat or ST, bevel=bevel, seg=2, cuts=cuts)
    for v in o.data.vertices:
        t = v.co.z / size[2] + .5
        v.co.x *= 1 + (taper[0] - 1) * t
        v.co.y *= 1 + (taper[1] - 1) * t
        if curve:
            v.co.y += curve * (v.co.x / size[0]) ** 2 * 4
    weather(o, amp, 2.6, seed)
    return xf(o, loc, rot)


def ring(r, w, h, loc, rot=(0, 0, 0), mat=None, seg=36, arc=(0, 360)):
    full = arc[1] - arc[0] >= 360
    n = seg + 1
    pts = [(math.cos(R(arc[0] + (arc[1] - arc[0]) * i / seg)) * r, math.sin(R(arc[0] + (arc[1] - arc[0]) * i / seg)) * r, 0) for i in range(n)]
    o = tube('Ring', pts, [(h, w)] * n, 8, mat or BR, cap=not full, square=.75)
    return xf(o, loc, rot)


def disc_glyph(r, loc, rot, mat=None, core=GL, rays=12):
    """Solar glyph: stepped bronze dish, raised rays and a lit centre."""
    o = [lathe('Dish', [(0, -.02), (r, -.02), (r * 1.02, .01), (r * .93, .03), (r * .86, .012), (r * .55, .012), (r * .50, .035), (r * .42, .035), (r * .40, .005), (0, .005)], 40, mat or BR)]
    for i in range(rays):
        a = i / rays * math.tau
        o.append(xf(box('Ray', (r * .28, r * .07, .025), mat=mat or BR, bevel=.005, seg=1), (math.cos(a) * r * .70, math.sin(a) * r * .70, .018), (0, 0, a)))
    o.append(lathe('Lit', [(0, .0), (r * .37, .006), (r * .30, .05), (r * .14, .075), (0, .08)], 24, core))
    g = join(o, 'Glyph')
    return xf(g, loc, rot)


FRONT = (R(90), 0, 0)     # dish +Z -> -Y (character front)

if WHO == 'sentinel':
    # local origin = hover centre. front = -Y. overall ~2 m wide
    bones = {'root': ((0, 0, 0), (0, .2, 0), None), 'body': ((0, 0, 0), (0, 0, .4), 'root'), 'head': ((0, -.55, .02), (0, -.9, .02), 'body')}
    core = lathe('Hull', [(0, -.36), (.16, -.34), (.34, -.24), (.46, -.06), (.47, .08), (.38, .24), (.20, .34), (0, .36)], 40, DK)
    put(core, 'body')
    for z, r in ((-.16, .44), (.02, .50), (.18, .445)):
        put(ring(r, .018, .03, (0, 0, z)), 'body')
    # split carapace: five overlapping relic plates like a seed husk
    for i, (a, tilt, s) in enumerate(((0, -.50, 1.), (62, -.42, .95), (-62, -.42, .95), (128, -.35, .86), (-128, -.35, .86))):
        bm = bmesh.new()
        U, V = 16, 14
        g = []
        for v in range(V + 1):
            row = []
            t = v / V
            for u in range(U + 1):
                x = (u / U - .5) * 2
                w = .50 * math.sin(math.pi * min(.98, t * .86 + .10)) ** .7
                row.append(bm.verts.new((x * w, -.10 - .62 * t + .10 * x * x * (1 - t), .40 - .42 * t ** 1.9 - .13 * x * x - .02 * abs(math.sin(x * 9)))))
            g.append(row)
        for v in range(V):
            for u in range(U):
                bm.faces.new((g[v][u], g[v][u + 1], g[v + 1][u + 1], g[v + 1][u]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        p = from_bm('Plate', bm, ST)
        if p.data.polygons[0].normal.z < 0:
            p.data.flip_normals()
        mod(p, 'SOLIDIFY', thickness=.085, offset=-1)
        mod(p, 'BEVEL', width=.012, segments=2, limit_method='ANGLE')
        weather(p, .022, 3, i)
        xf(p, scale=s)
        put(xf(p, (0, 0, .04), (0, 0, R(180 + a))), 'body')
        rib = tube('Rib', [(0, -.12, .415), (0, -.35, .385), (0, -.56, .25), (0, -.72, .03)], [.012, .024, .020, .008], 8, BR)
        put(xf(xf(rib, scale=s), (0, 0, .05), (0, 0, R(180 + a))), 'body')
    # scan head under the prow
    hb = xf(lathe('Brow', [(0, -.16), (.12, -.15), (.21, -.07), (.235, .03), (.20, .10), (.12, .13), (0, .13)], 28, DK), (0, 0, 0), (R(90), 0, 0))
    put(xf(hb, (0, -.56, -.02)), 'head')
    put(xf(disc_glyph(.185, (0, 0, 0), FRONT, rays=10), (0, -.70, -.02)), 'head')
    put(ring(.235, .03, .022, (0, -.66, -.02), FRONT), 'head')
    put(slab((.52, .16, .11), (0, -.66, .20), (R(-22), 0, 0), ST2, 9, .012, .03, (.72, .9), curve=.10), 'head')
    # rear jam node
    put(disc_glyph(.15, (0, .49, .04), (R(-90), 0, 0), DK, GJ, 8), 'body')
    put(ring(.19, .024, .03, (0, .48, .04), FRONT, BR), 'body')
    # crest sprouting a few relic reeds
    # three jointed landing limbs
    for i, a in enumerate((60, 180, -60)):
        d = Vector((math.sin(R(a)), -math.cos(R(a)), 0))
        n = 'limb%d' % i
        h = d * .36 + Vector((0, 0, -.16))
        k = d * .78 + Vector((0, 0, -.30))
        f = d * .88 + Vector((0, 0, -.86))
        bones[n] = (h, k, 'body')
        bones[n + 'b'] = (k, f, n)
        put(tube('Up', [h, h.lerp(k, .5) + Vector((0, 0, .05)), k], [.060, .075, .05], 12, DK), n)
        put(slab((.16, .42, .09), (0, 0, 0), mat=ST, seed=20 + i, amp=.012, bevel=.025, taper=(.8, .9)), n)
        o = parts[-1][0]
        q = (k - h).to_track_quat('-Y', 'Z')
        o.data.transform(Matrix.LocRotScale(h.lerp(k, .55) + Vector((0, 0, .10)), q, None))
        put(xf(lathe('Joint', [(0, -.075), (.07, -.07), (.085, 0), (.07, .07), (0, .075)], 18, BR), k, (R(90), 0, R(a))), n + 'b')
        mid = k.lerp(f, .45) + d * .05
        put(tube('Lo', [k, mid, f], [.045, .050, .018], 10, DK), n + 'b')
        put(tube('Shin', [k.lerp(mid, .25) + d * .035, mid + d * .045, k.lerp(f, .8) + d * .025], [(.04, .03), (.065, .035), (.02, .015)], 10, ST2, square=.5), n + 'b')
        for s in (-1, 1):
            side = Vector((-d.y, d.x, 0)) * s
            put(tube('Claw', [f + Vector((0, 0, .05)), f + side * .06 + d * .04 - Vector((0, 0, .03)), f + side * .05 + d * .02 - Vector((0, 0, .14))], [.018, .016, .003], 7, BR), n + 'b')
    budget = 15000
    name = 'sentinel'
else:
    # Relic Warden: 4.5 m guardian. front = -Y.
    J = dict(hips=(0, 0, 1.95), chest=(0, .02, 2.55), neck=(0, -.05, 3.72), head=(0, -.10, 3.80), top=(0, -.1, 4.5),
             sh=(.98, .02, 3.35), el=(1.30, .05, 2.25), wr=(1.42, -.12, 1.25), ft=(1.45, -.2, .75), hip=(.42, 0, 1.85), kn=(.50, -.05, 1.02), an=(.54, .04, .26), to=(.56, -.38, .06))
    j = {k: Vector(v) for k, v in J.items()}
    bones = {'root': ((0, 0, 0), (0, .3, 0), None), 'hips': (j['hips'], j['chest'], 'root'), 'chest': (j['chest'], j['neck'], 'hips'), 'head': (j['head'], j['top'], 'chest'), 'halo': ((0, .55, 3.3), (0, .8, 3.3), 'chest')}
    for s, k in (('L', 1), ('R', -1)):
        f = lambda v: Vector((v.x * k, v.y, v.z))
        bones['arm.' + s] = (f(j['sh']), f(j['el']), 'chest')
        bones['fore.' + s] = (f(j['el']), f(j['wr']), 'arm.' + s)
        bones['hand.' + s] = (f(j['wr']), f(j['ft']), 'fore.' + s)
        bones['thigh.' + s] = (f(j['hip']), f(j['kn']), 'hips')
        bones['shin.' + s] = (f(j['kn']), f(j['an']), 'thigh.' + s)
        bones['foot.' + s] = (f(j['an']), f(j['to']), 'shin.' + s)
        bones['rib.' + s] = (f(Vector((.25, -.25, 2.9))), f(Vector((.7, -.45, 2.9))), 'chest')
    # pelvis
    put(lathe('Pelvis', [(0, 1.66), (.22, 1.66), (.36, 1.78), (.40, 1.95), (.30, 2.10), (.22, 2.2), (0, 2.2)], 28, DK), 'hips')
    put(slab((.95, .62, .34), (0, 0, 1.98), (0, 0, 0), ST, 1, .02, .05, (1.12, 1.05)), 'hips')
    put(slab((.44, .12, .80), (0, -.34, 1.52), (R(4), 0, 0), ST2, 2, .014, .03, (1.35, 1.2)), 'hips')
    put(disc_glyph(.15, (0, -.43, 1.72), (R(94), 0, 0), BR, GL, 8), 'hips')
    put(slab((.50, .11, .70), (0, .33, 1.58), (R(-4), 0, 0), ST, 3, .016, .03, (1.3, 1.2)), 'hips')
    for s in (1, -1):
        put(slab((.12, .50, .62), (s * .50, 0, 1.68), (0, R(-9 * s), 0), ST, 4 + s, .016, .03, (1, 1.25)), 'hips')
    for z in (2.17, 2.27, 2.37):
        put(ring(.30 + (z - 2.17) * .25, .05, .04, (0, 0, z), mat=DK), 'hips')
    # torso: open rib cage around the solar core
    put(lathe('Spine', [(0, 2.3), (.24, 2.3), (.20, 2.6), (.20, 3.1), (.30, 3.45), (.34, 3.6), (0, 3.62)], 20, DK), 'chest')
    parts[-1][0].data.transform(Matrix.Translation((0, .20, 0)))
    put(lathe('Core', [(0, 2.60), (.13, 2.63), (.26, 2.74), (.32, 2.90), (.32, 3.0), (.26, 3.16), (.13, 3.27), (0, 3.30)], 32, GL), 'chest')
    parts[-1][0].data.transform(Matrix.Translation((0, -.18, 0)))
    for z, r in ((2.72, .31), (2.95, .37), (3.18, .31)):
        put(ring(r, .028, .035, (0, -.18, z)), 'chest')
    for a in range(0, 360, 60):
        put(xf(ring(.36, .024, .03, (0, 0, 0), (R(90), 0, 0), BR, 24, (-90, 90)), (0, -.18, 2.95), (0, 0, R(a + 30))), 'chest')
    put(slab((1.72, .88, .52), (0, .06, 3.50), (R(5), 0, 0), ST, 6, .03, .07, (.80, .84), cuts=7), 'chest')
    put(slab((1.05, .34, .95), (0, .46, 3.02), (R(-5), 0, 0), ST, 7, .03, .06, (1.35, 1.1), cuts=7), 'chest')
    put(slab((.62, .30, .30), (0, .34, 2.50), (0, 0, 0), ST2, 8, .018, .05), 'chest')
    for s, k in (('L', 1), ('R', -1)):
        for i, (z, w, y) in enumerate(((3.18, .46, -.44), (2.90, .42, -.42), (2.63, .34, -.36))):
            p = slab((w, .13, .20), (k * (.50 - .02 * i), y + .02, z), (0, R(k * (10 - 6 * i)), R(k * 32)), ST2 if i % 2 else ST, 10 + i + k, .012, .03, (.9, .9), 4)
            put(p, 'rib.' + s)
            q = box('Inlay', (w * .80, .03, .035), mat=BR, bevel=.008, seg=1)
            put(xf(q, (k * (.50 - .02 * i) - k * .035, y - .055, z), (0, R(k * (10 - 6 * i)), R(k * 32))), 'rib.' + s)
        f = lambda v: Vector((v.x * k, v.y, v.z))
        # shoulder: cantilevered stepped pauldron
        for i, (w, h, x, z, t) in enumerate(((.92, .24, .98, 3.58, 14), (.74, .20, 1.02, 3.78, 17), (.50, .17, 1.04, 3.94, 20))):
            put(slab((w, .96 - i * .17, h), (k * x, .04, z), (0, R(k * t), 0), ST if i != 1 else ST2, 30 + i + k, .022, .045, (.90, .90), 6), 'arm.' + s)
        put(xf(disc_glyph(.17, (0, 0, 0), FRONT, BR, GL, 10), (k * 1.06, -.47, 3.60)), 'arm.' + s)
        put(lathe('ShBall', [(0, -.26), (.20, -.20), (.27, 0), (.20, .20), (0, .26)], 20, DK), 'arm.' + s)
        xf(parts[-1][0], f(j['sh']))
        U = f(j['sh']).lerp(f(j['el']), .1)
        E_ = f(j['el'])
        W = f(j['wr'])
        put(tube('UpArm', [U, U.lerp(E_, .5), E_], [.20, .17, .16], 16, DK), 'arm.' + s)
        o = slab((.46, .48, .62), (0, 0, 0), mat=ST, seed=40 + k, amp=.022, bevel=.05, taper=(1.15, 1.1))
        o.data.transform(Matrix.LocRotScale(U.lerp(E_, .60), (U - E_).to_track_quat('Z', 'Y'), None))
        put(o, 'arm.' + s)
        put(xf(lathe('Elbow', [(0, -.24), (.17, -.22), (.21, -.10), (.19, 0), (.21, .10), (.17, .22), (0, .24)], 22, BR), E_, (0, R(90), 0)), 'fore.' + s)
        # massive gauntlet forearm
        ax = (E_ - W).to_track_quat('Z', 'Y')
        for (sz, t, m_, sd, tp) in (((.60, .62, .72), .62, ST, 50, (.78, .80)), ((.68, .70, .20), .92, ST2, 52, (.94, .94)), ((.52, .54, .12), .24, ST2, 54, (.95, .95))):
            o = slab(sz, (0, 0, 0), mat=m_, seed=sd + k, amp=.022, bevel=.05, taper=tp)
            o.data.transform(Matrix.LocRotScale(E_.lerp(W, t), ax, None))
            put(o, 'fore.' + s)
        for t in (.34, .80):
            o = ring(.335 if t > .5 else .30, .03, .03, (0, 0, 0), mat=BR)
            o.data.transform(Matrix.LocRotScale(E_.lerp(W, t), ax, None))
            put(o, 'fore.' + s)
        put(lathe('Wrist', [(0, -.12), (.16, -.1), (.18, .0), (.16, .1), (0, .12)], 16, DK), 'hand.' + s)
        xf(parts[-1][0], W + Vector((0, 0, -.06)))
        put(slab((.36, .44, .30), W + Vector((k * .01, -.03, -.26)), (0, 0, 0), ST, 60 + k, .016, .05, (1.1, 1.05), 4), 'hand.' + s)
        for i in range(4):
            y = -.20 + i * .125
            b0 = W + Vector((k * .05, y - .03, -.38))
            put(tube('Finger', [b0, b0 + Vector((k * .05, 0, -.14)), b0 + Vector((-k * .03, 0, -.28)), b0 + Vector((-k * .10, 0, -.34))], [.058, .060, .052, .035], 10, ST2, square=.6), 'hand.' + s)
            put(xf(lathe('Kn', [(0, -.045), (.06, -.04), (.066, 0), (.06, .04), (0, .045)], 12, BR), b0 + Vector((k * .05, 0, -.14)), (R(90), 0, 0)), 'hand.' + s)
        b0 = W + Vector((-k * .15, -.20, -.28))
        put(tube('Thumb', [b0, b0 + Vector((-k * .07, -.07, -.12)), b0 + Vector((-k * .03, -.10, -.25))], [.062, .058, .035], 10, ST2, square=.6), 'hand.' + s)
        # legs
        H_, K, A = f(j['hip']), f(j['kn']), f(j['an'])
        put(tube('ThighCore', [H_, H_.lerp(K, .5), K], [.19, .17, .15], 16, DK), 'thigh.' + s)
        o = slab((.54, .58, .60), (0, 0, 0), mat=ST, seed=70 + k, amp=.022, bevel=.05, taper=(1.15, 1.12))
        o.data.transform(Matrix.LocRotScale(H_.lerp(K, .48), (H_ - K).to_track_quat('Z', 'Y'), None))
        put(o, 'thigh.' + s)
        put(xf(lathe('Knee', [(0, -.25), (.16, -.23), (.20, -.10), (.18, 0), (.20, .10), (.16, .23), (0, .25)], 22, BR), K, (0, R(90), 0)), 'shin.' + s)
        put(slab((.34, .15, .36), K + Vector((0, -.25, .03)), (R(8), 0, 0), ST2, 72 + k, .014, .04, (.8, .8), 4), 'shin.' + s)
        o = slab((.58, .62, .66), (0, 0, 0), mat=ST, seed=74 + k, amp=.024, bevel=.05, taper=(.80, .82))
        o.data.transform(Matrix.LocRotScale(K.lerp(A, .56), (K - A).to_track_quat('Z', 'Y'), None))
        put(o, 'shin.' + s)
        o = ring(.325, .03, .03, (0, 0, 0), mat=BR)
        o.data.transform(Matrix.LocRotScale(K.lerp(A, .80), (K - A).to_track_quat('Z', 'Y'), None))
        put(o, 'shin.' + s)
        put(slab((.62, .92, .25), (A.x, -.12, .125), (0, 0, R(k * 5)), ST, 76 + k, .02, .05, (.84, .80), 6), 'foot.' + s)
        for i in range(3):
            put(slab((.17, .28, .17), (A.x + (i - 1) * .19 - k * .02, -.60, .09), (0, 0, R(k * 5)), ST2, 78 + i + k, .012, .04, (.85, .8), 3), 'foot.' + s)
    # head: low brow, single eye slit, broken crown
    put(lathe('Neck', [(0, 3.58), (.22, 3.58), (.18, 3.74), (.20, 3.86), (0, 3.86)], 18, DK), 'head')
    put(slab((.56, .58, .56), (0, -.14, 4.06), (R(6), 0, 0), ST, 90, .018, .07, (.86, .86), 6), 'head')
    put(slab((.64, .22, .15), (0, -.40, 4.20), (R(18), 0, 0), ST2, 91, .012, .035, (.94, .8), 5, curve=.05), 'head')
    put(slab((.40, .16, .26), (0, -.42, 3.90), (R(-10), 0, 0), ST2, 92, .012, .035, (1.35, 1.1), 5, curve=.04), 'head')
    put(xf(box('Eye', (.40, .05, .05), mat=GL, bevel=.016), (0, -.435, 4.075)), 'head')
    put(box('EyeBack', (.48, .10, .15), (0, -.39, 4.07), mat=DK, bevel=.02), 'head')
    for i, (x, h, t) in enumerate(((-.25, .34, -12), (-.13, .50, -6), (0, .62, 0), (.13, .42, 6), (.25, .22, 12))):
        put(slab((.115, .16, h), (x, -.10, 4.34 + h * .42), (R(4), R(t), 0), ST if i % 2 else ST2, 94 + i, .010, .025, (.62, .6), 3), 'head')
    put(ring(.33, .03, .028, (0, -.12, 4.33), (R(6), 0, 0)), 'head')
    # halo: broken solar ring floating behind the shoulders
    for a0, a1 in ((-38, 58), (70, 172), (186, 262)):
        put(ring(1.02, .07, .045, (0, .66, 3.42), FRONT, BR, 26, (a0, a1)), 'halo')
        put(ring(.84, .025, .03, (0, .66, 3.42), FRONT, DK, 26, (a0 + 6, a1 - 10)), 'halo')
    for i in range(12):
        a = R(i * 30 + 15)
        if i in (8, 9):
            continue
        r = 1.20
        o = slab((.13, .09, .34 if i % 2 else .24), (0, 0, 0), mat=ST2, seed=110 + i, amp=.008, bevel=.02, taper=(.4, .7), cuts=2)
        o.data.transform(Matrix.LocRotScale(Vector((math.cos(a) * r, .66, 3.42 + math.sin(a) * r)), Euler((0, math.pi / 2 - a, 0)), None))
        put(o, 'halo')
    budget = 30000
    name = 'warden'

rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
bpy.context.scene.collection.objects.link(rig)
active(rig)
bpy.ops.object.mode_set(mode='EDIT')
for n, (h, t, p) in bones.items():
    b = rig.data.edit_bones.new(n)
    b.head, b.tail = h, t
    b.roll = 0
    if p:
        b.parent = rig.data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
for o, bn in parts:
    o.vertex_groups.clear()
    o.vertex_groups.new(name=bn).add(range(len(o.data.vertices)), 1, 'REPLACE')
    for p in o.data.polygons:
        p.use_smooth = True
ch = join([o for o, _ in parts], name.capitalize())
t0 = tris(ch)
if t0 > budget:
    mod(ch, 'DECIMATE', ratio=budget / t0)
smooth(ch, 42)
print('TRIS', name, t0, '->', tris(ch))
if 'raw' not in sys.argv:
    unwrap(ch)
    bake_atlas(ch, name, 1024 if PREVIEW or WHO == 'sentinel' else 2048, 12 if PREVIEW else 20)
m = ch.modifiers.new('Armature', 'ARMATURE')
m.object = rig
ch.parent = rig

# ---------------------------------------------------------------- animation
pb = rig.pose.bones
rest = {b.name: b.bone.matrix_local.to_3x3() for b in pb}
for b in pb:
    b.rotation_mode = 'QUATERNION'


def pose(d, loc):
    for b in pb:
        M = rest[b.name]
        q = Euler([R(a) for a in d.get(b.name, (0, 0, 0))]).to_quaternion().to_matrix()
        b.rotation_quaternion = (M.inverted() @ q @ M).to_quaternion()
        b.location = M.inverted() @ Vector(loc.get(b.name, (0, 0, 0)))


def clip(nm, frames, fn):
    a = bpy.data.actions.new(nm)
    a.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = a
    for f in range(frames + 1):
        pose(*fn(f / frames))
        for b in pb:
            if b.name != 'root':
                b.keyframe_insert('rotation_quaternion', frame=f + 1)
                if b.name in ('hips', 'body', 'halo', 'rib.L', 'rib.R'):
                    b.keyframe_insert('location', frame=f + 1)
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    tr = rig.animation_data.nla_tracks.new()
    tr.name = nm
    tr.strips.new(nm, 1, a)
    tr.mute = True
    rig.animation_data.action = None


S = lambda t, h=1, p=0: math.sin((t * h + p) * math.tau)
ez = lambda x: max(0, min(1, x)) ** 2 * (3 - 2 * max(0, min(1, x)))
bpy.context.scene.render.fps = 30
if WHO == 'sentinel':
    def limbs(d, sp, cu, t, amp=5):
        for i, a in enumerate((60, 180, -60)):
            w = S(t, 1, i / 3) * amp
            x, y = math.cos(R(a)), math.sin(R(a))
            d['limb%d' % i] = (-x * (sp + w), -y * (sp + w), 0)
            d['limb%db' % i] = (x * (cu + w * 1.4), y * (cu + w * 1.4), 0)

    def patrol(t):
        d = {'body': (2.5 * S(t), 2 * S(t, 1, .25), 0), 'head': (4 * S(t, 1, .1), 0, 26 * S(t))}
        limbs(d, 0, 14, t)
        return d, {'body': (0, 0, .05 * S(t, 2))}

    def alert(t):
        d = {'body': (9 + 1.5 * S(t, 2), 0, 2 * S(t, 2, .2)), 'head': (-4, 0, 3 * S(t, 3))}
        limbs(d, 34, 46, t, 7)
        return d, {'body': (0, 0, .03 * S(t, 2))}

    def jam(t):
        d = {'body': (24 + 5 * S(t, 3), 13 * S(t, 2), 6 * S(t)), 'head': (28, 9 * S(t, 4), 0)}
        limbs(d, -26, -12, t, 11)
        return d, {'body': (.03 * S(t, 5), 0, -.16 + .03 * S(t, 3))}
    clip('Patrol', 120, patrol)
    clip('Alert', 48, alert)
    clip('Jammed', 50, jam)
else:
    def base(t, br=1.):
        b = S(t) * br
        d = {'chest': (1.5 * b, 0, 1.2 * S(t, 1, .2)), 'head': (-2 * b, 0, 5 * S(t, 1, .4)), 'halo': (0, 0, 0)}
        for s, k in (('L', 1), ('R', -1)):
            d['arm.' + s] = (2 * b, -k * (4 + b), 0)
            d['fore.' + s] = (-12 + b, 0, -k * 4)
            d['hand.' + s] = (-6, 0, 0)
        return d, {'halo': (0, .02 * S(t, 1, .3), .05 * b), 'rib.L': (.025 * b, -.02 * b, 0), 'rib.R': (-.025 * b, -.02 * b, 0)}

    def idle(t):
        return base(t)
    TH, KN = [22, 17, 6, -8, -15, -3, 14, 23], [6, 14, 10, 6, 12, 36, 44, 18]

    def cur(k, t):
        x = (t % 1) * 8
        i = int(x)
        f = x - i
        a, b, c, e = (k[(i + q - 1) % 8] for q in range(4))
        return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - e) * f * f + (3 * b - a - 3 * c + e) * f ** 3)

    def walk(t):
        d, l = base(t, .4)
        drop = -9
        for s, ph, k in (('R', 0, -1), ('L', .5, 1)):
            th, kn = cur(TH, t + ph), cur(KN, t + ph)
            d['thigh.' + s] = (-th, 0, 0)
            d['shin.' + s] = (kn, 0, 0)
            d['foot.' + s] = (th - kn if 0 <= (t + ph) % 1 < .52 else (th - kn) * .4, 0, 0)
            sw = cur(TH, t + ph + .5)
            d['arm.' + s] = (-sw * .7, -k * 5, 0)
            d['fore.' + s] = (-16 - max(0, sw) * .7, 0, 0)
            drop = max(drop, .83 * math.cos(R(th)) + .76 * math.cos(R(th - kn)))
        tw = S(t, 1, .25)
        d['hips'] = (4, 3.5 * S(t), 5 * tw)
        d['chest'] = (5, -3 * S(t), -9 * tw)
        d['head'] = (-5, 0, 4 * tw)
        l['hips'] = (.05 * S(t), 0, drop - 1.59)
        return d, l

    def attack(t):
        d, l = base(0)
        w = ez(t / .34) * (1 - ez((t - .42) / .10))
        s_ = ez((t - .42) / .10) * (1 - ez((t - .62) / .38))
        d['chest'] = (-16 * w + 18 * s_, 0, 0)
        d['head'] = (12 * w - 12 * s_, 0, 0)
        for s, k in (('L', 1), ('R', -1)):
            d['arm.' + s] = (-30 * w - 62 * s_, -k * (4 + 30 * w - 6 * s_), 0)
            d['fore.' + s] = (-12 - 62 * w - 8 * s_, 0, -k * 26 * w)
            d['hand.' + s] = (-6 - 26 * w + 30 * s_, 0, 0)
            d['thigh.' + s] = (-8 * w - 14 * s_ * (1 if k > 0 else -1), 0, 0)
            d['shin.' + s] = (16 * w + 12 * s_, 0, 0)
            d['foot.' + s] = (-8 * w, 0, 0)
        l['rib.L'] = (.22 * (w + s_), -.10 * (w + s_), 0)
        l['rib.R'] = (-.22 * (w + s_), -.10 * (w + s_), 0)
        l['halo'] = (0, .1 * w, .18 * w)
        l['hips'] = (0, 0, -.05 * w - .06 * s_)
        return d, l
    clip('Idle', 130, idle)
    clip('Walk', 50, walk)
    clip('Attack', 48, attack)
pose({}, {})
if 'raw' not in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + '/%s.blend' % name)
    export([rig, ch], OUT + '/%s.glb' % name, anim=True)
h, c, d = (4.6, 2.4, 9.6) if WHO == 'warden' else (1.5, -.1, 4.2)
stage((d * .35, -d, c + d * .06), (0, 0, c), 60, (620, 760))
shot('/tmp/w/shots/%s_f.png' % name, 14)
stage((-d * .5, d * .9, c + d * .12), (0, 0, c), 60, (620, 760))
shot('/tmp/w/shots/%s_b.png' % name, 14)
