"""Viridia architecture and props kit. Geometry only: every surface uses a named
material which the game maps onto shared tiling PBR textures, with ambient
occlusion stored in vertex colour. UVs are in metres.
blender -b --python kit.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cwlib import *
from mathutils.bvhtree import BVHTree
R = math.radians
reset()
random.seed(11)
M = {n: principled(n, c, r, m, e, 3) for n, c, r, m, e in (
    ('Stone', (.42, .40, .33), .85, 0, None), ('Carved', (.50, .46, .36), .8, 0, None), ('Bronze', (.50, .30, .12), .4, 1, None),
    ('Verdigris', (.16, .36, .29), .6, .6, None), ('Wood', (.34, .23, .14), .8, 0, None), ('Planks', (.42, .31, .20), .8, 0, None), ('Thatch', (.48, .40, .22), .95, 0, None),
    ('Bark', (.30, .25, .17), .95, 0, None), ('Cloth', (.60, .48, .30), .95, 0, None), ('Red', (.55, .20, .09), .9, 0, None), ('Leather', (.24, .13, .07), .7, 0, None), ('Paper', (.80, .74, .58), .9, 0, None),
    ('GlowSun', (1, .7, .3), .3, 0, (1, .55, .18)), ('GlowTeal', (.3, .95, .8), .3, 0, (.2, .95, .75)), ('GlowShroom', (.7, .9, .8), .5, 0, (.3, .8, .7)), ('Stem', (.75, .70, .58), .8, 0, None), ('Leaf', (.16, .30, .08), .7, 0, None))}
NODES = []


def done(name, objs, ao=.9, uv=True, keepuv=(), sm=42):
    for o in objs:
        if uv and not o.data.uv_layers:
            boxuv(o, 1.0)
    o = join(objs, name)
    o.name = o.data.name = name
    smooth(o, sm)
    vertex_ao(o, ao)
    NODES.append(o)
    print('KIT', name, tris(o))
    return o


DIRS = []
for i in range(20):
    z = 1 - (i + .5) / 20
    a = i * 2.399963
    DIRS.append(Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)))


def vertex_ao(o, dist):
    me = o.data
    bv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
    att = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
    for v in me.vertices:
        q = v.normal.to_track_quat('Z', 'Y')
        p = v.co + v.normal * .02
        h = 0.
        for d in DIRS:
            r = bv.ray_cast(p, q @ d, dist)
            if r[0] is not None:
                h += 1 - r[3] / dist
        k = 1 - .9 * h / len(DIRS)
        g = .62 + .38 * min(1, max(0, v.co.z / .5)) if o.name not in ('RootVault',) else 1
        k = max(.08, k) * g
        att.data[v.index].color = (k, k, k, 1)
    me.color_attributes.active_color = att


def limb(name, pts, radii, seg, mat, flute=0., nf=5, sub=1, rough=.0, seed=0, cap=False):
    """Organic tube with continuous bark UVs in metres."""
    P = [Vector(p) for p in pts]
    if sub > 1:
        Q, RR = [], []
        n = len(P)
        for i in range(n - 1):
            a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
            for k in range(sub):
                f = k / sub
                Q.append(.5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
                RR.append(radii[i] * (1 - f) + radii[i + 1] * f)
        Q.append(P[-1])
        RR.append(radii[-1])
        P, radii = Q, RR
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    rings, L, side = [], 0., None
    for k, p in enumerate(P):
        d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        if side is None:
            side = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0)))
        side = (side - d * side.dot(d)).normalized()
        oth = d.cross(side)
        if k:
            L += (p - P[k - 1]).length
        ring = []
        for i in range(seg):
            a = i / seg * math.tau
            r = radii[k] * (1 + flute * math.sin(a * nf + L * .25 / max(radii[k], .2)) + rough * noise.noise(Vector((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, L * .5 / max(.3, radii[k])))))
            ring.append(bm.verts.new(p + (side * math.cos(a) + oth * math.sin(a)) * r))
        rings.append((ring, L))
    circ = max(1, round(math.tau * max(radii) * .7))
    for (a, la), (b, lb) in zip(rings, rings[1:]):
        for i in range(seg):
            jn = (i + 1) % seg
            f = bm.faces.new((a[i], a[jn], b[jn], b[i]))
            for lp, uv in zip(f.loops, ((i, la), (i + 1, la), (i + 1, lb), (i, lb))):
                lp[uvl].uv = (uv[0] / seg * circ, uv[1])
    if cap:
        bm.faces.new(rings[-1][0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(name, bm, M[mat])


def block(size, loc, rot=(0, 0, 0), mat='Stone', amp=.02, bevel=.05, seed=None, cuts=None, taper=1.):
    c = cuts if cuts is not None else max(1, min(4, int(max(size) / .7)))
    o = box('B', size, mat=M[mat], bevel=bevel, seg=1, cuts=c)
    if taper != 1:
        for v in o.data.vertices:
            t = v.co.z / size[2] + .5
            v.co.x *= 1 + (taper - 1) * t
            v.co.y *= 1 + (taper - 1) * t
    if amp:
        weather(o, amp, 2.2, random.random() * 40 if seed is None else seed)
    boxuv(o, 1.0)       # project before rotation so courses follow the block
    return xf(o, loc, rot)


def drum(r, h, z, x=0, y=0, mat='Stone', seg=20, amp=.02, top=None):
    t = r if top is None else top
    o = lathe('D', [(r * .96, 0), (r, .05), (t, h - .05), (t * .96, h)], seg, M[mat])
    if h > .5:
        mod(o, 'SUBSURF', levels=0)
    weather(o, amp, 1.8, random.random() * 50)
    me = o.data
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            if abs(p.normal.z) > .7:
                uv.data[li].uv = (c.x, c.y)
            else:
                a = math.atan2(c.y, c.x)
                pa = math.atan2(p.center.y, p.center.x)
                if a - pa > math.pi:
                    a -= math.tau
                if pa - a > math.pi:
                    a += math.tau
                uv.data[li].uv = (a * r, c.z + z)
    return xf(o, (x, y, z))


def hoop(r, w, h, z, x=0, y=0, mat='Bronze', rot=(0, 0, 0), seg=32, arc=(0, 360)):
    full = arc[1] - arc[0] >= 360
    pts = [(math.cos(R(arc[0] + (arc[1] - arc[0]) * i / seg)) * r, math.sin(R(arc[0] + (arc[1] - arc[0]) * i / seg)) * r, 0) for i in range(seg + 1)]
    return xf(tube('H', pts, [(h, w)] * (seg + 1), 6, M[mat], cap=not full, square=.7), (x, y, z), rot)


def sun(r, loc, rot, rays=16, core='GlowSun'):
    o = [lathe('S', [(0, -.04), (r, -.04), (r * 1.02, .01), (r * .93, .05), (r * .86, .02), (r * .56, .02), (r * .50, .06), (r * .42, .06), (r * .40, .01), (0, .01)], 36, M['Bronze'])]
    for i in range(rays):
        a = i / rays * math.tau
        o.append(xf(box('Ray', (r * .30, r * .06, .05), mat=M['Verdigris'], bevel=.008, seg=1), (math.cos(a) * r * .71, math.sin(a) * r * .71, .03), (0, 0, a)))
    o.append(lathe('C', [(0, .01), (r * .38, .01), (r * .30, .07), (0, .11)], 24, M[core]))
    for q in o:
        boxuv(q)
    return [xf(q, loc, rot) for q in o]


def glyphs(w, h, loc, rot, n=5, mat='GlowSun', d=.03, seed=3):
    """A column of angular relief characters, readable as an inscription."""
    rr = random.Random(seed)
    out = []
    for k in range(n):
        z = h * (k + .5) / n - h / 2
        s = h / n * .36
        for _ in range(3):
            if rr.random() < .5:
                out.append(box('G', (w * rr.uniform(.4, .9), d, .035), (rr.uniform(-.1, .1) * w, 0, z + rr.uniform(-s, s)), (0, rr.choice((0, 0, .6, -.6)), 0), M[mat], bevel=0))
            else:
                out.append(box('G', (.035, d, s * rr.uniform(.9, 1.8)), (rr.uniform(-.4, .4) * w, 0, z), (0, rr.choice((0, 0, .5)), 0), M[mat], bevel=0))
    g = join(out, 'Glyphs')
    boxuv(g)
    return xf(g, loc, rot)


FR = (R(90), 0, 0)

# ---------------------------------------------------------------- root vault
# authored in world metres: Blender (x, -z, y)
W = lambda x, y, z: Vector((x, -z, y))
if 1:
    o = []
    trunk = [(0, -2, 88), (0, 4, 87.5), (0, 14, 88), (1, 30, 89), (0, 52, 90), (-3, 78, 92)]
    o.append(limb('T', [W(*p) for p in trunk], [20, 15, 11.5, 10, 9.5, 11], 56, 'Bark', .085, 9, 5, .22))
    roots = []
    for (x, land, hi) in ((7, 28, 15), (-7, 28, 15.5), (11, 28, 18), (-11, 28, 19)):
        s = 1 if x > 0 else -1
        roots.append(([(s * 6, 24, 82), (x * 1.0 + s * 1.5, hi + 8, 66), (x * 1.05 + s * .8, hi + 3, 50), (x + s * .4, hi - 2.5, 37), (x, hi * .52, 29.6), (x, 3.2, 28), (x, .6, 28), (x, -.6, 28)], [4.6, 3.3, 2.5, 1.75, 1.05, .62, .66, .95]))
    # outer buttresses fall well beyond the playable edge
    for k, a in enumerate((25, 62, 118, 155, 205, 335, 290, 250)):
        d = Vector((math.cos(R(a)), 0, math.sin(R(a))))
        c = Vector((0, 0, 88))
        if a in (62, 118):
            pass
        P = [c + d * 8 + Vector((0, 20, 0)), c + d * 19 + Vector((0, 11, 0)), c + d * 29 + Vector((0, 5.5, 0)), c + d * 40 + Vector((0, 1.0, 0)), c + d * 52 + Vector((0, -3, 0))]
        if min(p.z for p in P) < 62 and max(abs(p.x) for p in P) < 64:
            P = [c + d * 8 + Vector((0, 18, 0)), c + d * 14 + Vector((0, 9, 0)), c + d * 19 + Vector((0, 3, 0)), c + d * 23 + Vector((0, -3, 0))]
            roots.append(([tuple(p) for p in P], [4.5, 3.4, 2.4, 1.6]))
        else:
            roots.append(([tuple(p) for p in P], [4.5, 3.6, 2.8, 2.0, 1.2]))
    for k, (p, r) in enumerate(roots):
        o.append(limb('R%d' % k, [W(*q) for q in p], r, 20, 'Bark', .07, 5, 6, .30, k * 3.3))
    # slender aerial roots woven around the arches
    for k in range(26):
        s = random.choice((-1, 1))
        x0 = s * random.uniform(5, 13)
        z0 = random.uniform(40, 60)
        P = [(x0, random.uniform(13, 20), z0), (x0 + random.uniform(-3, 3), random.uniform(12, 17), z0 - 7), (s * random.uniform(6.5, 11.5), random.uniform(8, 13), 31), (s * (7 if k % 2 else 11) + random.uniform(-.5, .5), 4.5, 28.4), (s * (7 if k % 2 else 11) + random.uniform(-.5, .5), -.2, 28 + random.uniform(-.5, .5))]
        o.append(limb('A%d' % k, [W(*q) for q in P], [.30, .26, .2, .15, .12], 7, 'Bark', 0, 3, 6, .3, k))
    # arch lintel: intertwined roots crossing above the threshold, holding a solar seal
    for k in range(7):
        P = [(-11.5 + 15 * i / 7 * 23 / 15, 9.6 + 3.4 * math.sin(i / 7 * math.pi) + .55 * math.sin(i * 1.7 + k * 2.1), 29 + .7 * math.cos(i * 1.6 + k * 1.4)) for i in range(8)]
        o.append(limb('L%d' % k, [W(*q) for q in P], [.5, .42, .36, .33, .33, .36, .42, .5], 8, 'Bark', .05, 4, 4, .3, k * 7))
    o += sun(1.9, W(0, 12.4, 27.3), FR, 24)
    o.append(hoop(2.2, .16, .12, 0, mat='Bronze'))
    xf(o[-1], W(0, 12.4, 27.35), FR)
    for x in (7, -7, 11, -11):
        for z, rr in ((2.25, .80), (2.65, .78)):
            o.append(hoop(rr, .07, .05, z, x, -28, seg=24))
        o.append(glyphs(.5, .28, (x, -28 + .80, 2.45), (0, 0, 0), 1, 'GlowTeal', .05, 5))
        for a in range(6):
            o.append(block((.5, .42, .30), (x + math.cos(a * 1.047) * .62, -28 + math.sin(a * 1.047) * .62, .10), (0, 0, a * 1.047), amp=.03))
    done('RootVault', o, 2.2)

# ------------------------------------------------------------- solar gateway
o = []
for x in (-8.5, 8.5):
    o.append(block((2.0, 2.0, .5), (x, 0, .22), amp=.03))
    z = .45
    for k in range(7):
        h = .82
        w = 1.52 - k * .035
        o.append(block((w, w * .96, h - .03), (x, 0, z + h / 2), (0, 0, random.uniform(-.025, .025)), 'Stone' if k % 3 else 'Carved', .028, .06))
        z += h
    o.append(block((1.95, 1.9, .34), (x, 0, z + .17), mat='Carved'))
    o.append(block((1.6, 1.55, .5), (x, 0, z + .58), mat='Stone'))
    for zz in (1.35, 4.65):
        o.append(hoop(1.08, .10, .05, zz, x, 0, seg=4 * 8))
    o.append(glyphs(.5, 2.6, (x, -.80, 3.0), (0, 0, 0), 6, 'GlowTeal', .05, int(x + 20)))
    o.append(glyphs(.5, 2.6, (x, .80, 3.0), (0, 0, 0), 6, 'GlowTeal', .05, int(x + 30)))
NV = 21
for k in range(NV):
    a = math.pi * (k + .5) / NV
    c, s = math.cos(a), math.sin(a)
    key = k == NV // 2
    o.append(block((1.24 if not key else 1.45, 1.25 if not key else 1.5, 1.55 if not key else 2.0), (c * 8.5, 0, 6.9 + s * 4.6), (0, math.pi / 2 - math.atan2(s * 8.5, c * 4.6) if 0 else -(math.atan2(s / 4.6, c / 8.5) - math.pi / 2), 0), 'Carved' if key or k % 4 == 0 else 'Stone', .03, .06, cuts=2, taper=1.12))
o += sun(1.35, (0, -.95, 11.6), FR, 20)
o += sun(1.35, (0, .95, 11.6), (R(-90), 0, 0), 20)
for s_, (r_, t_) in enumerate(((7.4, .07), (7.2, .045))):
    pts = [(math.cos(math.pi * i / 40) * r_, 0, 6.9 + math.sin(math.pi * i / 40) * (r_ - 3.6)) for i in range(41)]
    o.append(tube('Rim', pts, t_, 6, M['Bronze']))
done('Gateway', o, 1.2)


def column(h, broken=0, seed=1, r=.86):
    random.seed(seed)
    o = [block((r * 2.15, r * 2.15, .4), (0, 0, .18), amp=.04), drum(r * 1.02, .3, .36, mat='Carved')]
    z = .64
    k = 0
    while z < h:
        hh = min(random.uniform(.75, 1.05), h - z + .02)
        o.append(drum(r * (.92 - .012 * k), hh, z, random.uniform(-.03, .03), random.uniform(-.03, .03), amp=.04))
        for i in range(12):
            a = i / 12 * math.tau
            o.append(block((.11, .10, hh * .86), (math.cos(a) * r * (.92 - .012 * k), math.sin(a) * r * (.92 - .012 * k), z + hh / 2), (0, 0, a), amp=.012, bevel=.02, cuts=1))
        z += hh
        k += 1
    if broken:
        for v in o[-1].data.vertices + o[-2].data.vertices if 0 else []:
            pass
        o.append(block((.9, .7, .6), (.1, .05, z), (.3, .35, .4), amp=.09, cuts=3))
    else:
        o.append(block((r * 2.1, r * 2.1, .34), (0, 0, z + .16), mat='Carved'))
        o.append(block((r * 1.8, r * 1.8, .22), (0, 0, z + .42)))
    o.append(hoop(r * .99, .09, .05, 1.35))
    return o


done('RuinA', column(6.4, 0, 4), 1)
done('RuinB', column(4.6, 1, 9), 1)
random.seed(21)
# boss arena: flush engraved ring, nothing above ankle height
o = []
for rr, n, w in ((9.2, 30, .95), (7.0, 22, .55), (3.2, 12, .7)):
    for i in range(n):
        a = (i + .5) / n * math.tau
        o.append(block((math.tau * rr / n * .97, w, .22), (math.cos(a) * rr, math.sin(a) * rr, -.075 + random.uniform(-.015, .01)), (random.uniform(-.01, .01), 0, a + math.pi / 2), 'Carved' if rr < 8 and i % 3 == 0 else 'Stone', .02, .03, cuts=1))
o.append(hoop(5.1, .10, .03, .02, seg=64))
for i in range(12):
    a = i / 12 * math.tau
    o.append(xf(box('Spoke', (2.6, .12, .05), mat=M['Bronze'], bevel=.01, seg=1), (math.cos(a) * 5.1, math.sin(a) * 5.1, .01), (0, 0, a)))
o += sun(1.5, (0, 0, .0), (0, 0, 0), 20)
done('Arena', o, .5)

# ------------------------------------------------------------------- obelisk
o = [block((2.1, 2.1, .45), (0, 0, .2), amp=.035), block((1.85, 1.85, .4), (0, 0, .62), mat='Carved')]
z = .8
for k in range(6):
    w0 = 1.5 - k * .13
    o.append(block((w0, w0, 1.1), (0, 0, z + .55), (0, 0, random.uniform(-.01, .01)), 'Carved' if k in (1, 4) else 'Stone', .02, .07, taper=.915))
    z += 1.1
o.append(block((.74, .74, .9), (0, 0, z + .42), mat='Carved', amp=.01, taper=.08, cuts=2))
for k, zz in enumerate((1.9, 4.1, 6.3)):
    w = (1.5 - (zz - .8) / 1.1 * .13) * .5 + .04
    pts = [(w, w, zz), (-w, w, zz), (-w, -w, zz), (w, -w, zz), (w, w, zz)]
    o.append(tube('Bd', pts, [(.05, .09)] * 5, 6, M['Bronze'], cap=False, square=.7))
done('Obelisk', o, .9)
o = []
for k in range(4):
    a = k * math.pi / 2
    o.append(xf(glyphs(.42, 4.0, (0, -.66, 0), (R(-3.4), 0, 0), 8, 'GlowSun', .07, 50 + k), (0, 0, 3.5), (0, 0, a)))
done('ObeliskGlyphs', o, .2)
o = [hoop(.95, .05, .05, 0, rot=(.3, 0, 0)), hoop(.72, .04, .04, 0, rot=(-.9, .4, 0)), lathe('Core', [(0, -.42), (.20, -.1), (.26, 0), (.20, .1), (0, .42)], 8, M['GlowSun'])]
done('ObeliskCrown', o, .2)

# ------------------------------------------------------- Canopy Archive
# origin = first post (-34, z -11); five posts every 2.5 m toward +x
o = []
for i in range(5):
    x = i * 2.5
    o.append(block((1.12, 1.12, .32), (x, 0, .14), amp=.02))
    o.append(limb('P', [(x, 0, .2), (x + .05, .02, 2), (x - .04, 0, 4.2), (x, .1, 5.2)], [.46, .36, .34, .42], 12, 'Wood', .07, 6, 4, .2, i))
    for s in (-1, 1):
        o.append(limb('Br', [(x, -.1, 3.2), (x + s * .35, -.9, 4.1), (x + s * .5, -2.3, 4.55)], [.16, .13, .09], 8, 'Wood', 0, 3, 4, .2, i + s))
    o.append(hoop(.40, .06, .04, 1.0, x, 0, seg=18))
    o.append(hoop(.40, .06, .04, 2.9, x, 0, seg=18))
for i in range(4):          # book bays in the dead space between the posts
    x = i * 2.5 + 1.25
    for z in (.35, 1.05, 1.75, 2.45, 3.15):
        o.append(box('Sh', (1.75, .42, .06), (x, 0, z), mat=M['Planks'], bevel=.01, seg=1))
        u = x - .80
        while z < 3 and u < x + .74:
            w = random.uniform(.035, .085)
            h = random.uniform(.34, .56)
            if random.random() < .09:
                u += .14
                continue
            b = box('Bk', (w, random.uniform(.24, .32), h), (u + w / 2, -.02, z + .03 + h / 2), (0, random.choice((0, 0, 0, .09)), 0), M[random.choice(('Leather', 'Red', 'Verdigris', 'Cloth', 'Leather', 'Wood'))], bevel=.006, seg=1)
            if b.data.materials[0].name == 'Verdigris':
                b.data.materials[0] = M['Leaf']
            o.append(b)
            u += w + .006
    o.append(box('Back', (1.8, .05, 3.0), (x, .2, 1.8), mat=M['Planks'], bevel=.01, seg=1))
# roof: layered thatch on a swept ridge, cantilevered over the readers
nx, ny = 30, 12
for layer in range(3):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    g = []
    for a in range(nx + 1):
        row = []
        for b in range(ny + 1):
            u, v = a / nx, b / ny
            x = -2.2 + 14.4 * u
            y0, y1 = (1.9, -3.6) if layer == 0 else (1.6, -2.3) if layer == 1 else (1.2, -1.2)
            y = y0 + (y1 - y0) * v
            ridge = 6.1 + .55 * (2 * u - 1) ** 2 + layer * .28
            z = ridge - abs(y - .1) ** 1.25 * .36 + random.uniform(-.03, .03)
            if b in (0, ny):
                z -= random.uniform(.05, .25)
            row.append(bm.verts.new((x, y, z)))
        g.append(row)
    for a in range(nx):
        for b in range(ny):
            f = bm.faces.new((g[a][b], g[a][b + 1], g[a + 1][b + 1], g[a + 1][b]))
            for lp, (i, j_) in zip(f.loops, ((a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b))):
                lp[uvl].uv = (i * 14.4 / nx, j_ * 5.5 / ny)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    t = from_bm('Thatch', bm, M['Thatch'])
    if sum(p.normal.z for p in t.data.polygons) < 0:
        t.data.flip_normals()
    mod(t, 'SOLIDIFY', thickness=.2, offset=-1)
    o.append(t)
o.append(limb('Beam', [(-2.0, .05, 5.45), (5, .05, 5.25), (12, .05, 5.45)], [.2, .2, .2], 10, 'Wood', .05, 5, 4, .1))
o.append(limb('Beam2', [(-2.0, -2.35, 4.72), (5, -2.35, 4.55), (12, -2.35, 4.72)], [.13, .13, .13], 8, 'Wood', .05, 5, 4, .1))
for i in range(13):
    x = -1.6 + i * 1.1
    o.append(tube('Raf', [(x, 1.6, 5.35), (x, .05, 5.72), (x, -2.4, 4.9), (x, -3.5, 4.35)], .06, 6, M['Wood']))
for i in range(6):          # hanging lanterns
    x = i * 2.0
    o.append(tube('Ch', [(x, -2.35, 4.6), (x, -2.35, 3.75)], .012, 4, M['Bronze']))
    o.append(lathe('La', [(.05, 0), (.15, .03), (.15, .05), (.13, .05), (.13, .30), (.16, .30), (.05, .42)], 8, M['Bronze']))
    xf(o[-1], (x, -2.35, 3.38))
    o.append(xf(lathe('Lg', [(0, .06), (.105, .06), (.105, .29), (0, .29)], 8, M['GlowSun']), (x, -2.35, 3.38)))
o.append(box('Sign', (3.4, .10, .62), (5, -2.52, 4.15), mat=M['Planks'], bevel=.03))
o.append(glyphs(.3, 3.0, (5, -2.58, 4.15), (0, R(90), 0), 9, 'Bronze', .05, 77))
for i in range(4):          # woven banners
    x = i * 2.5 + 1.25
    f = box('Ban', (.62, .02, 1.5), (x, -.42, 4.1), mat=M['Red' if i % 2 else 'Cloth'], bevel=0, cuts=3)
    for v in f.data.vertices:
        v.co.y += .05 * math.sin(v.co.z * 5 + v.co.x * 4)
    o.append(f)
done('Archive', o, 1.0)

# lectern with an open book, top at ~1.25
def book(z, col='Leather', w=.30, d=.42):
    o = []
    for s in (-1, 1):
        c = box('Cv', (w + .02, d + .03, .018), (s * w / 2, 0, 0), (0, -s * .10, 0), M[col], bevel=.004, seg=1)
        pts = []
        pg = box('Pg', (w, d, .035), (s * w / 2, 0, .03), (0, -s * .10, 0), M['Paper'], bevel=.008, seg=1, cuts=3)
        for v in pg.data.vertices:
            v.co.z += .022 * math.sin(min(1, abs(v.co.x) / w) * math.pi)
        o += [c, pg]
        for k in range(7):
            o.append(box('Ln', (w * random.uniform(.55, .78), .010, .002), (s * w * .52, d * .36 - k * d * .115, .069 - .0 * k), (0, -s * .06, 0), M['Leather'], bevel=0))
    return [xf(q, (0, 0, z), (R(22), 0, 0)) for q in o]


o = [limb('St', [(0, .12, 0), (.03, .1, .5), (0, .05, 1.1)], [.20, .10, .14], 10, 'Wood', .12, 5, 4, .2),
     box('Tp', (.86, .62, .06), (0, 0, 1.17), (R(22), 0, 0), M['Planks'], .02), box('Lip', (.86, .05, .09), (0, -.30, 1.08), (R(22), 0, 0), M['Bronze'], .01)]
o += book(1.235)
done('Lectern', o, .5)
o = [block((1.15, .95, .55), (0, 0, .26), amp=.03), block((.92, .74, .5), (0, 0, .74), mat='Carved', amp=.02), box('Tp', (1.0, .8, .08), (0, 0, 1.06), (R(14), 0, 0), M['Bronze'], .02)]
o += [xf(q, (0, 0, .10), (0, 0, 0), 1.0) for q in book(1.05, 'Red', .34, .5)]
o.append(glyphs(.3, .7, (0, -.40, .72), (0, R(90), 0), 3, 'GlowSun', .04, 8))
done('ManualStand', o, .5)

# --------------------------------------------------------------- causeway
# world x -9..9, z 4..14, deck a hair above foot height; origin (0, 0, z=9)
o = []
for r_ in range(8):
    x = -9
    while x < 8.9:
        w = min(random.uniform(1.1, 1.9), 9 - x)
        if 9 - x - w < .5:
            w = 9 - x
        o.append(block((w - .03, 1.37, .34), (x + w / 2, -5.5 + 1.39 * (r_ + .5) - .06, -.15 + random.uniform(-.008, .008)), (random.uniform(-.006, .006), random.uniform(-.006, .006), 0), amp=.012, bevel=.035, cuts=1))
        x += w
for s in (-1, 1):
    for k in range(7):      # low kerb stones on the edge
        o.append(block((.42, 1.5, .44), (s * 9.05, -4.8 + k * 1.6, .08), (0, 0, random.uniform(-.03, .03)), 'Carved' if k % 3 == 0 else 'Stone', .03, .06))
    for k in range(3):      # culvert arches visible from the river
        y = -3.6 + k * 3.6
        for i in range(7):
            a = math.pi * (i + .5) / 7
            o.append(block((.5, .34, .5), (s * 8.95, y + math.cos(a) * 1.15, -1.3 + math.sin(a) * .9), (a - math.pi / 2, 0, 0), amp=.02, cuts=1))
done('Causeway', o, .6)

# steward pavilion: a living-wood canopy hung from root arches that spring from the kerbs
o = []
for s in (-1, 1):
    for q in (-1, 1):
        o.append(limb('Arc', [(s * 9.1, q * 3.4, -.3), (s * 8.6, q * 3.0, 2.4), (s * 6.4, q * 2.2, 5.0), (s * 3.0, q * 1.2, 6.5), (0, 0, 6.9)], [.34, .26, .22, .18, .2], 10, 'Bark', .06, 5, 6, .3, s * 3 + q))
for k in range(5):
    r_ = 1.2 + k * .85
    o.append(hoop(r_, .05, .05, 6.95 - k * .30, mat='Bronze', seg=40))
for k in range(16):
    a = k / 16 * math.tau
    lf = bmesh.new()
    rows = []
    uvl = lf.loops.layers.uv.new('UVMap')
    for i in range(7):
        t = i / 6
        w = 1.0 * math.sin(min(1, t * 1.15 + .12) * math.pi) ** .8 if t < .9 else .12
        c = Vector((math.cos(a), math.sin(a), 0)) * (.8 + 4.4 * t)
        sd = Vector((-math.sin(a), math.cos(a), 0))
        z = 7.1 - .25 * t - 1.3 * t * t
        rows.append([lf.verts.new(c + sd * w * u + Vector((0, 0, z - .18 * u * u + .02 * (k % 2)))) for u in (-1, -.4, .4, 1)])
    for i in range(6):
        for j_ in range(3):
            f = lf.faces.new((rows[i][j_], rows[i + 1][j_], rows[i + 1][j_ + 1], rows[i][j_ + 1]))
            for lp, (ii, jj) in zip(f.loops, ((i, j_), (i + 1, j_), (i + 1, j_ + 1), (i, j_ + 1))):
                lp[uvl].uv = (jj * .6, ii * .7)
    L_ = from_bm('Lf', lf, M['Cloth' if k % 2 else 'Red'])
    if sum(p.normal.z for p in L_.data.polygons) < 0:
        L_.data.flip_normals()
    mod(L_, 'SOLIDIFY', thickness=.03, offset=-1)
    o.append(L_)
done('Pavilion', o, 1)
o = [hoop(.24, .02, .02, 0), hoop(.24, .02, .02, 0, rot=(R(90), 0, 0)), lathe('Cr', [(0, -.16), (.13, 0), (0, .16)], 6, M['GlowSun'])]
done('CoreMemory', o, .1)

# ---------------------------------------------------------------- trainers
def trainer(name, head):
    o = [drum(1.0, .16, -.03, amp=.01, seg=28), drum(.74, .22, .11, mat='Carved', seg=24, amp=.01), limb('Pd', [(0, 0, .25), (0, 0, .6), (0, 0, 1.0)], [.50, .30, .40], 16, 'Stone', .10, 8, 3)]
    o.append(hoop(.42, .06, .05, .98, seg=24))
    o.append(box('Desk', (1.0, .56, .07), (0, -.24, 1.12), (R(28), 0, 0), M['Bronze'], .02))
    for k in range(3):
        o.append(xf(lathe('Dl', [(0, 0), (.105, 0), (.105, .02), (.085, .03), (0, .03)], 18, M['GlowTeal' if k != 1 else 'GlowSun']), ((k - 1) * .30, -.27, 1.155), (R(28), 0, 0)))
    o += head()
    done(name, o, .6)


rings = lambda z, *rr: [hoop(r_, .045, .04, z, rot=rt, seg=40) for r_, rt in rr]
orb = lambda r_, z, m='GlowTeal': [xf(lathe('O', [(0, -r_), (r_ * .7, -r_ * .7), (r_, 0), (r_ * .7, r_ * .7), (0, r_)], 14, M[m]), (0, 0, z))]
trainer('TrainerGyro', lambda: rings(1.95, (.62, (R(90), 0, 0)), (.50, (R(60), R(40), 0)), (.38, (R(20), R(70), 0))) + orb(.13, 1.95) + [tube('Ax', [(0, .1, 1.0), (0, .1, 1.35)], .05, 8, M['Bronze'])])
trainer('TrainerSphere', lambda: rings(2.05, (.75, (R(90), 0, 0)), (.75, (R(90), R(0), R(60))), (.75, (R(90), 0, R(120))), (.75, (0, 0, 0)), (.64, (0, R(23), 0))) + orb(.22, 2.05, 'GlowSun') + [tube('Ax', [(0, .1, 1.0), (0, .1, 1.35)], .05, 8, M['Bronze'])])
trainer('TrainerWheel', lambda: [hoop(.58, .06, .05, 1.85, 0, .05, rot=(R(78), 0, 0), seg=36)] + [xf(box('Sp', (1.1, .045, .045), mat=M['Wood'], bevel=.01, seg=1), (0, .05, 1.85), (R(78), 0, 0)) for _ in (0,)] + [xf(xf(box('Sp', (1.1, .045, .045), mat=M['Wood'], bevel=.01, seg=1), rot=(0, 0, a)), (0, .05, 1.85), (R(78), 0, 0)) for a in (1.047, 2.094)] + sun(.17, (0, 0, 1.86), (R(78), 0, 0), 8) + [tube('Ax', [(0, .12, 1.0), (0, .12, 1.8)], .05, 8, M['Bronze'])])
trainer('TrainerMast', lambda: [tube('Ms', [(0, .1, 1.0), (0, .1, 3.2)], [.07, .04], 10, M['Bronze'])] + [hoop(.5 - k * .1, .04, .03, 2.0 + k * .45, 0, .1, seg=28) for k in range(3)] + [xf(q, (0, .1, 3.3)) for q in orb(.15, 0, 'GlowSun')] + [box('Vn', (.8, .02, .28), (.2, .1, 2.75), (0, 0, .5), M['Verdigris'], .01)])

# ------------------------------------------------------------ field objects
o = [block((1.9, 1.9, .3), (0, 0, .1), amp=.03), drum(.80, .9, .22, top=.62, mat='Stone'), drum(.62, .35, 1.1, mat='Carved')]
for k in range(3):
    a = k * math.tau / 3
    o.append(limb('Claw', [(math.cos(a) * .55, math.sin(a) * .55, 1.3), (math.cos(a) * .85, math.sin(a) * .85, 2.2), (math.cos(a) * .55, math.sin(a) * .55, 3.1)], [.13, .10, .04], 8, 'Bronze', 0, 3, 5))
o.append(hoop(.72, .06, .05, 1.4, seg=28))
done('SignalNode', o, .8)
done('SignalCore', [lathe('Cr', [(0, -.5), (.18, -.2), (.30, 0), (.18, .2), (0, .5)], 6, M['GlowTeal']), hoop(.48, .03, .03, 0)], .1)
o = [block((.86, .86, .22), (0, 0, .08), amp=.02), limb('Rl', [(0, 0, .1), (0, 0, 1.2), (0, 0, 2.35)], [.34, .22, .16], 12, 'Stone', .08, 6, 4, .1), hoop(.27, .05, .04, .9, seg=20), hoop(.22, .05, .04, 1.9, seg=20)]
o += [xf(q, (0, -.05, 0)) for q in sun(.34, (0, -.16, 1.7), FR, 10, 'GlowTeal')]
for k in range(4):
    a = k * math.pi / 2 + .4
    o.append(limb('Pt', [(0, 0, 2.3), (math.cos(a) * .24, math.sin(a) * .24, 2.6), (math.cos(a) * .16, math.sin(a) * .16, 2.95)], [.06, .05, .015], 6, 'Bronze', 0, 3, 3))
done('Relay', o, .6)
done('RelayCap', orb(.14, 0, 'GlowTeal'), .1)
o = [block((2.0, 1.6, .16), (0, 0, .02), amp=.02), block((1.6, 1.15, .70), (0, 0, .44), mat='Carved', amp=.02), ]
for x in (-.62, .62):
    o.append(box('Sp', (.12, 1.2, .74), (x, 0, .46), mat=M['Bronze'], bevel=.02))
o += sun(.24, (0, -.60, .48), FR, 10)
done('CacheBase', o, .6)
ld = block((1.66, 1.2, .26), (0, 0, .13), mat='Stone', amp=.02, bevel=.08)
done('CacheLid', [ld] + [box('Sp', (.12, 1.24, .30), (x, 0, .14), mat=M['Bronze'], bevel=.03) for x in (-.62, .62)], .4)
o = [lathe('Rl', [(0, -.22), (.07, -.2), (.16, -.05), (.16, .05), (.07, .2), (0, .22)], 8, M['GlowTeal']), hoop(.24, .025, .025, 0, rot=(R(90), 0, 0)), hoop(.24, .025, .025, 0, rot=(0, R(30), 0))]
done('RelicCore', o, .1)
o = [limb('Ps', [(0, 0, -.1), (.02, 0, 1.3), (-.02, 0, 2.5), (.1, 0, 2.95), (.42, 0, 3.05)], [.10, .07, .055, .05, .03], 8, 'Wood', .05, 4, 4, .2), block((.42, .42, .22), (0, 0, .05), amp=.03)]
o.append(tube('Ch', [(.42, 0, 3.03), (.42, 0, 2.82)], .01, 4, M['Bronze']))
o.append(xf(lathe('La', [(.05, 0), (.15, .03), (.15, .05), (.12, .05), (.12, .32), (.17, .32), (.05, .46)], 6, M['Bronze']), (.42, 0, 2.38)))
o.append(xf(lathe('Lg', [(0, .05), (.11, .05), (.11, .31), (0, .31)], 6, M['GlowSun']), (.42, 0, 2.38)))
done('Lantern', o, .4)

# dwelling inside the 13 x 12 plot; the plot is a furnished open-walled platform
o = []
for k in range(13):
    o.append(box('Dk', (8.4, .56, .07), (0, -3.5 + k * .585, .0), mat=M['Planks'], bevel=.015, seg=1))
done('HomePlatform', o, .4)
o = []
for s in (-1, 1):
    for q in (-1, 1):
        o.append(limb('P', [(s * 3.9, q * 3.3, -.2), (s * 3.8, q * 3.2, 1.8), (s * 3.4, q * 2.8, 3.4)], [.24, .18, .16], 10, 'Wood', .08, 5, 4, .2, s + q * 2))
n = 28
for layer, (r0, r1, z0, z1) in enumerate(((.4, 5.6, 5.6, 2.9), (.3, 4.0, 6.0, 3.95), (.2, 2.4, 6.35, 5.1))):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    rg = []
    for i in range(6):
        t = i / 5
        rr_ = r0 + (r1 - r0) * t
        zz = z0 + (z1 - z0) * t ** 1.2
        rg.append([bm.verts.new((math.cos(a) * rr_ * 1.05, math.sin(a) * rr_ * .9, zz - (random.uniform(0, .22) if i == 5 else 0))) for a in [k / n * math.tau for k in range(n)]])
    for i in range(5):
        for k in range(n):
            f = bm.faces.new((rg[i][k], rg[i + 1][k], rg[i + 1][(k + 1) % n], rg[i][(k + 1) % n]))
            for lp, (a, b) in zip(f.loops, ((k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i))):
                lp[uvl].uv = (a * r1 * 6.28 / n, b * (r1 - r0) / 5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    t = from_bm('Th', bm, M['Thatch'])
    if sum(p.normal.z for p in t.data.polygons) < 0:
        t.data.flip_normals()
    mod(t, 'SOLIDIFY', thickness=.16, offset=-1)
    o.append(t)
for k in range(14):
    a = k / 14 * math.tau
    o.append(tube('Rf', [(0, 0, 5.5), (math.cos(a) * 3, math.sin(a) * 2.6, 4.4), (math.cos(a) * 5.4, math.sin(a) * 4.6, 2.95)], .055, 5, M['Wood']))
for y, l in ((3.1, 6.6),):      # woven back wall
    for k in range(16):
        f = box('Wv', (l, .05, .15), (0, y + (.03 if k % 2 else -.03), .25 + k * .16), mat=M['Cloth' if k % 4 else 'Red'], bevel=.01, seg=1)
        o.append(f)
o.append(box('Bed', (1.3, 2.4, .34), (-2.9, 1.6, .2), mat=M['Planks'], bevel=.03))
o.append(box('Mat', (1.2, 2.3, .16), (-2.9, 1.6, .43), mat=M['Cloth'], bevel=.06, seg=3))
o.append(box('Blk', (1.24, 1.3, .18), (-2.9, 1.2, .44), mat=M['Red'], bevel=.06, seg=3))
o.append(box('Tb', (1.5, .7, .07), (2.6, 2.4, .78), mat=M['Planks'], bevel=.02))
for x in (2.0, 3.2):
    o.append(box('Lg', (.1, .6, .76), (x, 2.4, .38), mat=M['Wood'], bevel=.02))
o += [xf(q, (2.5, 2.3, .78)) for q in book(.06, 'Leaf')]
o.append(xf(lathe('La', [(.05, 0), (.15, .03), (.15, .05), (.12, .05), (.12, .32), (.17, .32), (.05, .46)], 6, M['Bronze']), (0, 0, 3.0)))
o.append(xf(lathe('Lg', [(0, .05), (.11, .05), (.11, .31), (0, .31)], 6, M['GlowSun']), (0, 0, 3.0)))
done('Home', o, 1.0)
o = []
for s in (-1, 1):
    for q in (-1, 1):
        o.append(block((.34, .34, .75), (s * 6.3, q * 5.8, .25), mat='Carved', amp=.02, taper=.8))
        o.append(xf(lathe('Sg', [(0, 0), (.09, .02), (0, .2)], 6, M['GlowTeal']), (s * 6.3, q * 5.8, .64)))
    o.append(tube('Rp', [(s * 6.3, -5.8 + 11.6 * i / 10, .50 - .22 * math.sin(i / 10 * math.pi)) for i in range(11)], .022, 5, M['Cloth']))
done('Plot', o, .5)

# river craft and markers
o = []
for k in range(9):
    o.append(limb('Lg', [(-1.55 + random.uniform(-.1, .1), -.92 + k * .23, 0), (0, -.92 + k * .23, .02), (1.55 + random.uniform(-.1, .1), -.92 + k * .23, 0)], [.10, .125, .11], 9, 'Wood', .04, 5, 3, .2, k, True))
for x in (-1.1, 0, 1.1):
    o.append(box('Cr', (.14, 2.1, .09), (x, 0, .15), mat=M['Planks'], bevel=.02))
    for k in range(9):
        o.append(hoop(.135, .05, .012, 0, rot=(0, R(90), 0), seg=10, mat='Cloth'))
        xf(o[-1], (x + .12, -.92 + k * .23, 0.01))
o.append(limb('Ms', [(-1.1, .5, .1), (-1.12, .52, 1.2), (-1.08, .5, 2.1)], [.06, .05, .03], 7, 'Wood', .05, 4, 3))
f = box('Pn', (.5, .015, .34), (-.82, .5, 1.85), mat=M['Red'], bevel=0, cuts=3)
for v in f.data.vertices:
    v.co.y += .06 * math.sin((v.co.x + .82) * 9)
o.append(f)
o += [box('Bx', (.55, .42, .34), (-.55, -.45, .34), mat=M['Planks'], bevel=.02), xf(lathe('Jr', [(0, 0), (.13, .02), (.18, .15), (.10, .3), (.12, .34), (0, .34)], 14, M['Carved']), (.1, -.5, .17))]
o.append(tube('Pole', [(-1.5, .75, .2), (1.9, .62, .28)], .028, 6, M['Wood']))
done('Raft', o, .5)
o = []
for k in range(9):
    o.append(box('Dk', (2.6, .36, .07), (0, -1.6 + k * .4, .02), (0, 0, random.uniform(-.02, .02)), M['Planks'], .015, 1))
for s in (-1, 1):
    for y in (-1.5, 1.4):
        o.append(limb('Pl', [(s * 1.35, y, -1.4), (s * 1.35, y, .6)], [.11, .09], 8, 'Wood', .05, 5, 3, .2, s, True))
        o.append(hoop(.12, .04, .02, .35, s * 1.35, y, 'Cloth', seg=10))
done('Dock', o, .4)
o = [limb('Lg', [(-1.0, 0, 0), (-.3, .06, .04), (.4, -.04, .02), (1.0, 0, -.03)], [.34, .40, .37, .28], 12, 'Bark', .08, 5, 4, .35, 3, True)]
o += [limb('St', [(.1, 0, .2), (.2, .15, .7), (.32, .28, .95)], [.11, .07, .03], 6, 'Bark', 0, 3, 3), limb('S2', [(-.5, .1, .1), (-.62, .4, .35)], [.09, .04], 6, 'Bark')]
done('Log', o, .5)
o = [block((1.0, 1.0, .7), (0, 0, -.15), amp=.04, taper=.8), block((.62, .62, .75), (0, 0, .5), mat='Carved', amp=.02, taper=.85), hoop(.42, .05, .04, .72, seg=20)]
done('RiverGate', o, .6)
done('RiverGateLight', [lathe('Fl', [(0, -.18), (.20, 0), (.14, .18), (0, .42)], 8, M['GlowTeal']), hoop(.34, .03, .03, 0)], .1)
o = [box('Pd', (.74, .74, .42), (0, 0, .05), mat=M['Planks'], bevel=.06), hoop(.0001, .0001, .0001, 0)]
for s in (-1, 1):
    o.append(box('St', (.09, .80, .48), (s * .22, 0, .05), mat=M['Bronze'], bevel=.02))
o.append(tube('An', [(0, 0, .25), (0, 0, .85)], .02, 6, M['Bronze']))
done('Cargo', o, .4)
o = [lathe('Hl', [(0, -.30), (.9, -.22), (1.35, .0), (1.1, .16), (.5, .26), (0, .28)], 32, M['Bronze'])]
xf(o[0], scale=(1.5, .82, 1))
o.append(xf(lathe('Dk', [(0, .18), (.95, .20), (.9, .26), (0, .26)], 28, M['Planks']), scale=(1.45, .78, 1)))
for k in range(5):
    a = (k - 2) * .55
    o.append(limb('Rb', [(-1.5 + k * .75, -.85, .15), (-1.5 + k * .75, -.7, 1.3), (-1.5 + k * .75, 0, 1.75), (-1.5 + k * .75, .7, 1.3), (-1.5 + k * .75, .85, .15)], [.05] * 5, 6, 'Wood', 0, 3, 4))
c = box('Cn', (3.6, 1.7, .03), (0, 0, 1.55), mat=M['Cloth'], bevel=0, cuts=6)
for v in c.data.vertices:
    v.co.z += .25 * (1 - (v.co.y / .85) ** 2) - .06 * math.cos(v.co.x * 8.4)
o.append(c)
o += [xf(q, (0, 0, -.28)) for q in rings(0, (.9, (0, 0, 0)))] + [xf(lathe('Gl', [(0, -.05), (.6, -.04), (.7, .03), (0, .03)], 24, M['GlowTeal']), (0, 0, -.30))]
done('Skiff', o, .7)
o = [box('Bs', (2.5, .74, .34), (0, 0, .15), mat=M['Bronze'], bevel=.06), box('Tp', (2.6, .5, .18), (0, 0, 3.1), mat=M['Bronze'], bevel=.05)]
for s in (-1, 1):
    o.append(limb('Sd', [(s * 1.16, 0, .2), (s * 1.28, 0, 1.6), (s * 1.16, 0, 3.1)], [.13, .09, .13], 8, 'Bronze', 0, 3, 4))
done('CoverFrame', o, .5)
o = [lathe('Eb', [(0, 0), (.30, .0), (.34, .1), (.26, .28), (.12, .34), (0, .34)], 16, M['Bronze']), xf(lathe('Eg', [(0, 0), (.13, .02), (.10, .16), (0, .2)], 12, M['GlowSun']), (0, 0, .34)), hoop(.40, .03, .03, .2)]
done('EchoBait', o, .3)
# mushrooms
o = []
for k, (x, y, s) in enumerate(((0, 0, 1), (.42, .15, .6), (-.3, .32, .7), (-.15, -.4, .45), (.25, -.35, .35))):
    st = limb('St', [(x, y, -.05), (x + .03 * s, y, .25 * s), (x, y + .03, .5 * s)], [.10 * s, .06 * s, .055 * s], 8, 'Stem', 0, 3, 3)
    cp = lathe('Cp', [(.05, -.02), (.36, -.05), (.44, 0), (.40, .09), (.24, .18), (0, .22)], 18, M['GlowShroom'])
    weather(cp, .02, 4, k)
    o += [st, xf(cp, (x, y + .03, .5 * s), (random.uniform(-.2, .2), random.uniform(-.2, .2), 0), s)]
done('Mushroom', o, .3)

for o in NODES:
    o.location = (0, 0, 0)
print('TOTAL', sum(tris(o) for o in NODES))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/w/out/kit.blend')
for o in bpy.data.objects:
    o.select_set(o in NODES)
bpy.ops.export_scene.gltf(filepath='/tmp/w/out/kit.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
