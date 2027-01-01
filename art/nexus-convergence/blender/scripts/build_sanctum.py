"""Build the ARCANE SANCTUM stage and its interactable props in Blender.

blender -b --python build_sanctum.py -- <out_dir> <path/to/sanctum-layout.js> <texture_dir>

Gameplay geometry (floor, daises, altar, pillars, launch pads) comes from the same layout the
simulation collides with. Everything is modelled as real geometry (bevelled slabs, lathed
columns, pointed arches) with tiling texture sets from sanctum_textures.py, and per-vertex
colour that carries the slab tint and ray-traced ambient occlusion.
Writes arcane-sanctum.glb (playfield and temple), sanctum-vista.glb (distant islands) and
sanctum-props.glb. Original Architect Industries asset.
"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix, noise as mnoise
from mathutils.bvhtree import BVHTree
from nxlib import V, TAU, reset_scene, export_glb, stats

args = sys.argv[sys.argv.index('--') + 1:]
OUT, LAYOUT, TEX = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
src = open(LAYOUT).read()
L = json.loads(src.split('/*LAYOUT-BEGIN*/')[1].split('/*LAYOUT-END*/')[0])
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(7)
R = L['floorRadius']


def G(x, y, z):
    """Game (Y-up, camera toward -Z) -> Blender (Z-up)."""
    return V(x, -z, y)


def P(r, a, z=0.0):
    return V(math.cos(a) * r, math.sin(a) * r, z)


# ------------------------------------------------------------------ materials
def image(name, data):
    im = bpy.data.images.load(os.path.join(TEX, name + '.png'), check_existing=True)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return im


def textured(name, base, alpha=None, far=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = image(base if alpha or base == 'san_banner' else base + '_color', False)
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    col = nt.nodes.new('ShaderNodeVertexColor')
    col.layer_name = 'Color'
    nt.links.new(tex.outputs['Color'], mix.inputs['A'])
    nt.links.new(col.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .75
    if alpha:
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        m.blend_method = 'CLIP'
        m.alpha_threshold = .5
        m.use_backface_culling = False
    elif base != 'san_banner' and not far:
        orm = nt.nodes.new('ShaderNodeTexImage')
        orm.image = image(base + '_orm', True)
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
        nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
        nor = nt.nodes.new('ShaderNodeTexImage')
        nor.image = image(base + '_normal', True)
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(nor.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def flat(name, color, metal=0, rough=.5, emit=None, strength=0, alpha=1):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if emit:
        bsdf.inputs['Base Color'].default_value = (*color, 1)
        bsdf.inputs['Emission Color'].default_value = (*emit, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
    else:
        rgb = nt.nodes.new('ShaderNodeMix')
        rgb.data_type, rgb.blend_type = 'RGBA', 'MULTIPLY'
        rgb.inputs['Factor'].default_value = 1
        rgb.inputs['A'].default_value = (*color, 1)
        col = nt.nodes.new('ShaderNodeVertexColor')
        col.layer_name = 'Color'
        nt.links.new(col.outputs['Color'], rgb.inputs['B'])
        nt.links.new(rgb.outputs['Result'], bsdf.inputs['Base Color'])
    if alpha < 1:
        bsdf.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
    return m


# ------------------------------------------------------------------ mesh builder
class Mesh:
    """Face soup with per-corner UV and per-face tint; box-projected UVs unless given."""

    def __init__(self, name, mat, scale=.4, smooth=False, role='stage'):
        self.name, self.mat, self.scale, self.smooth, self.role = name, mat, scale, smooth, role
        self.v, self.f, self.uv, self.c, self.sm = [], [], [], [], []
        ALL.append(self)

    def face(self, pts, tint=(1, 1, 1), uv=None, off=None, rot=0.0, smooth=None, shade=None):
        i0 = len(self.v)
        self.v += [Vector(p) for p in pts]
        self.f.append(tuple(range(i0, i0 + len(pts))))
        if uv is None:
            n = Vector((0, 0, 0))
            for a, b in zip(self.v[i0:], self.v[i0 + 1:] + [self.v[i0]]):
                n.x += (a.y - b.y) * (a.z + b.z)
                n.y += (a.z - b.z) * (a.x + b.x)
                n.z += (a.x - b.x) * (a.y + b.y)
            ox, oy = off or (0, 0)
            cr, sr = math.cos(rot), math.sin(rot)
            uv = []
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for p in self.v[i0:]:
                q = (p.x, p.y) if az >= max(ax, ay) else ((p.y, p.z) if ax > ay else (p.x, p.z))
                uv.append(((q[0] * cr - q[1] * sr) * self.scale + ox, (q[0] * sr + q[1] * cr) * self.scale + oy))
        self.uv += uv
        shade = shade or [1] * len(pts)
        self.c += [(tint[0] * s, tint[1] * s, tint[2] * s, 1) for s in shade]
        self.sm.append(self.smooth if smooth is None else smooth)

    def strip(self, rows, tint=(1, 1, 1), closed=True, uvf=None, flip=False, smooth=None):
        """Quads between successive rows of points (lathe, sweep, extrusion)."""
        for j in range(len(rows) - 1):
            a, b = rows[j], rows[j + 1]
            k = len(a)
            for i in range(k if closed else k - 1):
                i2 = (i + 1) % k
                q = [a[i], a[i2], b[i2], b[i]]
                u = [uvf(i, j), uvf(i + 1, j), uvf(i + 1, j + 1), uvf(i, j + 1)] if uvf else None
                if flip:
                    q.reverse()
                    u = u and u[::-1]
                self.face(q, tint, u, smooth=smooth)

    def slab(self, poly, z, depth=.2, bevel=.03, tint=(1, 1, 1), tilt=None, off=None, rot=None):
        """Paving stone: bevelled top from a CCW outline, with darker joints."""
        c = sum((Vector(p) for p in poly), Vector()) / len(poly)
        off = off or (rnd.random() * 7, rnd.random() * 7)
        rot = rnd.random() * TAU if rot is None else rot
        tilt = tilt or V(0, 0, 0)

        def inset(p, d):
            q = Vector(p)
            e = c - q
            e.z = 0
            return q + e.normalized() * d
        top = [inset(p, bevel * 1.5) for p in poly]
        for p in top:
            p.z = z + tilt.x * (p.x - c.x) + tilt.y * (p.y - c.y)
        rim = [Vector((p.x, p.y, z - bevel)) for p in map(Vector, poly)]
        low = [Vector((p.x, p.y, z - depth)) for p in rim]
        self.face(top, tint, off=off, rot=rot, shade=[.93] * len(top))
        k = len(poly)
        for i in range(k):
            j = (i + 1) % k
            self.face([rim[i], rim[j], top[j], top[i]], tint, off=off, shade=[.5, .5, .9, .9])
            self.face([low[i], low[j], rim[j], rim[i]], tint, off=off, shade=[.18, .18, .5, .5])

    def block(self, c, size, rot=None, bevel=.04, tint=(1, 1, 1), taper=1.0):
        """Chamfered box centred at c."""
        m = rot or Matrix.Identity(3)
        hx, hy, hz = [s / 2 for s in size]
        b = min(bevel, hx * .6, hy * .6, hz * .6)
        off = (rnd.random() * 7, rnd.random() * 7)

        def ringz(z, d, t):
            x, y = hx * t - d, hy * t - d
            pts = [(-x + b, -y), (x - b, -y), (x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b)]
            return [Vector(c) + m @ V(px, py, z) for px, py in pts]
        rows = [ringz(-hz, b, 1), ringz(-hz + b, 0, 1), ringz(hz - b, 0, taper), ringz(hz, b, taper)]
        for j in range(3):
            for i in range(8):
                k = (i + 1) % 8
                e = .82 if j != 1 else 1
                self.face([rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]], tint, off=off, shade=[e] * 4)
        self.face(rows[3], tint, off=off)
        self.face(rows[0][::-1], tint, off=off)

    def lathe(self, c, prof, n=24, tint=(1, 1, 1), flute=None, u=6.0, smooth=True):
        """Revolve (radius, height) pairs; flute = (count, depth, z0, z1)."""
        rows = []
        for r, z in prof:
            row = []
            for i in range(n):
                a = TAU * i / n
                k = 1
                if flute and flute[2] <= z <= flute[3]:
                    k = 1 - flute[1] * (.5 + .5 * math.cos(a * flute[0]))
                row.append(Vector(c) + P(r * k, a, z))
            rows.append(row)
        self.strip(rows, tint, True, lambda i, j: (i / n * u * prof[0][0] * self.scale * 2, prof[j][1] * self.scale), smooth=smooth)
        self.face(rows[-1], tint, smooth=False)

    def torus(self, c, rad, r, seg=48, side=8, axis='Z', arc=(0, TAU), tint=(1, 1, 1), sq=1.0):
        rot = {'Z': Matrix.Identity(3), 'Y': Matrix.Rotation(math.pi / 2, 3, 'X'), 'X': Matrix.Rotation(math.pi / 2, 3, 'Y')}[axis]
        rows = []
        for i in range(seg + 1):
            a = arc[0] + (arc[1] - arc[0]) * i / seg
            rows.append([Vector(c) + rot @ (P(rad + math.cos(TAU * k / side) * r, a, math.sin(TAU * k / side) * r * sq)) for k in range(side)])
        self.strip(rows, tint, True, lambda i, j: (j / seg * 12, i / side), flip=True, smooth=True)

    def band(self, r0, r1, z, a0=0, a1=TAU, seg=96, tint=(1, 1, 1), u=1.0):
        for i in range(seg):
            a, b = a0 + (a1 - a0) * i / seg, a0 + (a1 - a0) * (i + 1) / seg
            q = [P(r0, a, z), P(r1, a, z), P(r1, b, z), P(r0, b, z)]
            self.face(q, tint, [(i / seg * u, 0), (i / seg * u, 1), ((i + 1) / seg * u, 1), ((i + 1) / seg * u, 0)])

    def ribbon(self, p, q, w, z, tint=(1, 1, 1), u=1.0):
        d = (q - p).normalized()
        s = V(-d.y, d.x, 0) * w / 2
        up = V(0, 0, z)
        self.face([p - s + up, q - s + up, q + s + up, p + s + up], tint, [(0, 0), (u, 0), (u, 1), (0, 1)])

    def crystal(self, base, tip, r, n=6, mid=.3, tint=(1, 1, 1)):
        base, tip = Vector(base), Vector(tip)
        t = (tip - base).normalized()
        ref = V(1, 0, 0) if abs(t.x) < .9 else V(0, 1, 0)
        a = t.cross(ref).normalized()
        b = t.cross(a)
        m = [base + (tip - base) * mid + (a * math.cos(TAU * i / n) + b * math.sin(TAU * i / n)) * r * rnd.uniform(.85, 1.1) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            self.face([m[i], m[j], tip], tint, smooth=False)
            self.face([m[j], m[i], base], tint, smooth=False)

    def build(self, bvh=None, ao_dist=2.6, rays=20, floor=.30):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', [x for t in self.uv for x in t])
        ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        cols = self.c
        if bvh:
            cache = {}
            cols = []
            fi = 0
            for poly in me.polygons:
                n = poly.normal
                cen = poly.center
                for li in poly.loop_indices:
                    p = me.vertices[me.loops[li].vertex_index].co
                    key = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                    k = cache.get(key)
                    if k is None:
                        o = p.lerp(cen, .06) + n * .02
                        occ = 0
                        for d in DIRS[:rays]:
                            d = d if d.dot(n) > 0 else -d
                            hit = bvh.ray_cast(o, d, ao_dist)
                            if hit[0] is not None:
                                occ += (1 - hit[3] / ao_dist) * d.dot(n) * 2
                        k = cache[key] = floor + (1 - floor) * max(0, 1 - occ / rays * 1.25)
                    c = self.c[li]
                    # occlusion keeps a little violet bounce so the shadows are never grey
                    cols.append((c[0] * k, c[1] * (k * .985), c[2] * min(1, k * 1.04), 1))
        ca.data.foreach_set('color', [x for c in cols for x in c])
        me.polygons.foreach_set('use_smooth', self.sm)
        me.materials.append(self.mat)
        me.validate()
        o = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(o)
        if any(self.sm):  # weld so smooth faces share normals; corner data is kept
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
            bm.to_mesh(me)
            bm.free()
        o['nexus_role'] = self.role
        return o


DIRS = []
for i in range(32):
    z = 1 - 2 * (i + .5) / 32
    a = i * 2.39996
    DIRS.append(Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)))
rnd.shuffle(DIRS)
ALL = []

reset_scene()
marble, frieze_m = textured('SAN_Marble', 'san_marble'), textured('SAN_Frieze', 'san_frieze')
rock_m = textured('SAN_Rock', 'san_rock')
gold_m = flat('SAN_Gold', (.95, .64, .26), 1, .27)
inlay_m = flat('SAN_Inlay', (1.0, .66, .26), .45, .36)
slate = textured('SAN_Slate', 'san_marble')
banner_m = textured('SAN_Banner', 'san_banner')
banner_m.use_backface_culling = False
energy = flat('SAN_Energy', (.05, .3, .5), 0, .4, (.20, .78, 1.0), 2.2)
pad_m = flat('SAN_Pad_Energy', (.05, .4, .5), 0, .4, (.25, .95, 1.0), 2.6)
crystal_m = flat('SAN_Crystal', (.36, .20, .80), 0, .12, (.42, .20, 1.0), 1.1)
portal_m = flat('SAN_Portal', (.3, .2, .8), 0, .4, (.45, .35, 1.0), 2, alpha=.8)
flame_m = flat('SAN_Flame', (1, .6, .25), 0, .5, (1.0, .52, .16), 5)

IVORY, WARM, DUSK, NIGHT = (.80, .74, .70), (.78, .64, .53), (.46, .42, .58), (.13, .14, .34)
PAVE, CLAY, PLUM = (.50, .47, .50), (.52, .42, .37), (.27, .24, .40)  # walked surfaces stay darker than the cast


def vary(c, k=.09):
    s = 1 + rnd.uniform(-k, k)
    return tuple(min(1, x * s * (1 + rnd.uniform(-.02, .02))) for x in c)


# ------------------------------------------------------------------ playfield floor
floor = Mesh('Sanctum_Floor', marble, .34)
inlay = Mesh('Sanctum_Floor_Gold', inlay_m, .5)
lines = Mesh('Sanctum_Runes', energy)
dark = Mesh('Sanctum_Floor_Slate', slate, .34)


def voussoirs(r0, r1, count, pick, phase=0.0, sub=3, gap=.012, m=None):
    for i in range(count):
        a0, a1 = phase + TAU * i / count + gap / r1, phase + TAU * (i + 1) / count - gap / r1
        inner = [P(r0 + gap, a0 + (a1 - a0) * k / sub) for k in range(sub, -1, -1)]
        outer = [P(r1 - gap, a0 + (a1 - a0) * k / sub) for k in range(sub + 1)]
        (m or floor).slab(outer + inner, rnd.uniform(-.012, 0), tint=vary(pick(i)), bevel=.028, rot=(a0 + a1) / 2 + rnd.choice((0, math.pi)))


# compass star: faceted gold and pale points over a night-blue medallion
tips = [P(2.86 if i % 4 == 0 else 2.35 if i % 2 == 0 else .92, TAU * i / 16) for i in range(16)]
for i in range(16):
    a, b = tips[i], tips[(i + 1) % 16]
    light = (1, .97, .9) if i % 2 else (.62, .50, .46)
    inlay.face([V(0, 0, .035), a + V(0, 0, .004), b + V(0, 0, .004)], light)
for i in range(32):
    a0, a1 = TAU * i / 32, TAU * (i + 1) / 32
    dark.face([V(0, 0, 0), P(2.95, a0), P(2.95, a1)], NIGHT, shade=[1, .8, .8])
inlay.band(2.93, 3.16, .006)
lines.band(3.20, 3.34, .002, u=24)
inlay.band(3.38, 3.50, .006)
voussoirs(3.50, 5.15, 20, lambda i: PAVE if i % 2 else CLAY)
voussoirs(5.15, 6.95, 28, lambda i: PLUM if i % 4 == 0 else PAVE, .1)
voussoirs(6.95, 8.60, 36, lambda i: CLAY if i % 3 == 0 else PAVE, .05)
inlay.band(8.60, 8.74, .006)
voussoirs(8.74, 9.56, 48, lambda i: NIGHT if i % 2 else (.24, .22, .44), 0, m=dark)
inlay.band(9.56, 9.70, .006)
voussoirs(9.70, 11.9, 44, lambda i: PLUM if i % 11 == 0 else PAVE if i % 2 else CLAY, .03)
voussoirs(11.9, 14.15, 52, lambda i: PAVE if i % 3 else PLUM, .07)
inlay.band(14.15, 14.26, .006)
lines.band(14.29, 14.40, .002, u=90)
inlay.band(14.43, 14.54, .006)
voussoirs(14.54, 15.45, 64, lambda i: PLUM, 0)
# glyphs of the convergence script in the night band
for i in range(24):
    a = TAU * (i + .5) / 24
    c, t, u = P(9.15, a), P(1, a + math.pi / 2), P(1, a)
    k = i % 4
    def g(x0, y0, x1, y1, w=.05):
        lines.ribbon(c + t * x0 + u * y0, c + t * x1 + u * y1, w, .006, u=.5)
    g(-.28, 0, 0, .26); g(0, .26, .28, 0); g(-.28, 0, 0, -.26); g(0, -.26, .28, 0)
    if k == 0: g(0, -.14, 0, .14)
    if k == 1: g(-.14, 0, .14, 0)
    if k == 2: g(-.4, -.2, -.4, .2); g(.4, -.2, .4, .2)
    if k == 3: g(-.1, -.1, .1, .1); g(-.1, .1, .1, -.1)
# ley conduits: gold-framed energy lines from the medallion to the springs, altar and gate
for dst in [G(p['x'], 0, p['z']) for p in L['launchPads']] + [G(0, 0, -7.7), P(8.6, -math.pi * .5), P(8.6, -math.pi * .25), P(8.6, -math.pi * .75)]:
    d = dst.normalized()
    stop = 1.2 if dst.length < 6 else 0
    inlay.ribbon(d * 3.5, dst - d * stop, .30, .010)
    lines.ribbon(d * 3.42, dst - d * stop, .11, .016, u=(dst.length - 3.4) * .8)
# a solid bed under the joints, then the cliff the sanctum stands on
dark.band(0.01, 15.9, -.10, seg=64, tint=(.10, .08, .14))
cliff = Mesh('Sanctum_Isle_Cliff', rock_m, .11, smooth=True)


def island(m, c, r, depth, n=56, steps=9, seed=0.0, tint=(1, .96, 1), squash=1.0):
    rows = []
    for j in range(steps + 1):
        t = j / steps
        prof = (1 - t) ** .62 * (1 - .10 * math.sin(t * 9 + seed))
        row = []
        for i in range(n):
            a = TAU * i / n
            d = mnoise.noise(V(math.cos(a) * 1.9 + seed, math.sin(a) * 1.9, t * 3.2)) * .34 + mnoise.noise(V(math.cos(a) * 6 + seed, math.sin(a) * 6, t * 8)) * .14
            k = max(.015, prof * (1 + d * min(1, t * 5 + .1)))
            row.append(Vector(c) + V(math.cos(a) * r * k, math.sin(a) * r * k * squash, -depth * t))
        rows.append(row)
    m.strip(rows, tint, True, lambda i, j: (i / n * r * .9 * m.scale * 6.28 / 1.2, -j / steps * depth * m.scale), flip=True)


island(cliff, V(0, 0, -.35), 22.3, 21, 84, 13, 3.1)

# ------------------------------------------------------------------ rim, terrace and balustrade
stone = Mesh('Sanctum_Masonry', marble, .36)
trim = Mesh('Sanctum_Trim_Gold', gold_m, .5)
fr = Mesh('Sanctum_Friezes', frieze_m)
BACK0, BACK1 = math.radians(-14), math.radians(194)  # Blender angles; +Y is upstage


def sweep(m, prof, a0, a1, seg, tint=(1, 1, 1), jitter=0.0, u=.36):
    """Sweep a (radius, z) profile round the arena in separate bevelled lengths."""
    for s in range(seg):
        b0, b1 = a0 + (a1 - a0) * s / seg + .0012, a0 + (a1 - a0) * (s + 1) / seg - .0012
        col = vary(tint, .07)
        rows = []
        dz = rnd.uniform(-jitter, jitter)
        for k in range(4):
            a = b0 + (b1 - b0) * k / 3
            rows.append([P(r, a, z + dz) for r, z in prof])
        off = rnd.random() * 5
        lens = [0]
        for (r, z), (r2, z2) in zip(prof, prof[1:]):
            lens.append(lens[-1] + math.hypot(r2 - r, z2 - z))
        m.strip(rows, col, False, lambda i, j: (lens[i] * u + off, (b0 + (b1 - b0) * j / 3) * prof[0][0] * u))
        m.face(rows[0], col)
        m.face(rows[-1][::-1], col)


curb = [(15.42, -.12), (15.42, .22), (15.50, .30), (15.98, .30), (16.06, .22), (16.06, -.3)]
sweep(stone, curb, 0, TAU, 56, DUSK, .008)
sweep(trim, [(15.66, .29), (15.66, .325), (15.82, .325), (15.82, .29)], 0, TAU, 28)
# terrace paving behind the rail and its outer step
for r0, r1, c, col in ((16.06, 18.3, 62, PAVE), (18.3, 20.4, 66, CLAY), (20.4, 22.2, 70, PLUM)):
    k = int(c)
    for i in range(k):
        a = TAU * i / k
        if not (BACK0 - .25 < a < BACK1 + .25 or a > TAU + BACK0 - .25):
            continue
        b = a + TAU / k
        if r0 > 20 and rnd.random() < .12:
            continue  # lost to the cliff
        pts = [P(r1 - .01, a + .001), P(r1 - .01, (a + b) / 2), P(r1 - .01, b - .001), P(r0 + .01, b - .001), P(r0 + .01, (a + b) / 2), P(r0 + .01, a + .001)]
        floor.slab(pts, .02 + rnd.uniform(-.02, .01), .4, tint=vary(col), rot=a)
sweep(stone, [(16.0, -.6), (16.0, -.16), (22.35, -.16), (22.35, -.6)], BACK0 - .22, BACK1 + .22, 40, (.3, .27, .36))
# balustrade upstage only, so the camera rail stays clear
n_post = 40
for i in range(n_post + 1):
    a = BACK0 + (BACK1 - BACK0) * i / n_post
    big_post = i % 5 == 0
    c = P(15.75, a, .3)
    if big_post:
        rot = Matrix.Rotation(a, 3, 'Z')
        stone.block(c + V(0, 0, .55), (.46, .46, 1.1), rot, .05, DUSK)
        stone.block(c + V(0, 0, 1.15), (.58, .58, .14), rot, .04, IVORY)
        trim.lathe(c + V(0, 0, 1.22), [(.16, 0), (.2, .06), (.1, .12), (.19, .24), (.15, .36), (.03, .58)], 12)
    else:
        stone.lathe(c, [(.15, 0), (.15, .07), (.085, .14), (.14, .36), (.07, .66), (.12, .74), (.12, .80)], 10, IVORY)
for s in range(n_post // 5):
    a0, a1 = BACK0 + (BACK1 - BACK0) * (s * 5 + .25) / n_post, BACK0 + (BACK1 - BACK0) * (s * 5 + 4.75) / n_post
    sweep(stone, [(15.58, 1.10), (15.58, 1.19), (15.64, 1.25), (15.86, 1.25), (15.92, 1.19), (15.92, 1.10)], a0, a1, 3, IVORY)
# low lanterns on the downstage curb mark the edge without blocking the view
for i in range(9):
    a = BACK1 + (TAU - (BACK1 - BACK0)) * (i + 1) / 10
    c = P(15.75, a, .3)
    trim.lathe(c, [(.17, 0), (.2, .05), (.08, .1), (.06, .18), (.14, .24)], 10)
    Mesh_f = None

# ------------------------------------------------------------------ daises and altar
def frieze_box(cx, cy, hx, hy, z0, z1, out=.0):
    c = [V(cx - hx - out, cy - hy - out, 0), V(cx + hx + out, cy - hy - out, 0), V(cx + hx + out, cy + hy + out, 0), V(cx - hx - out, cy + hy + out, 0)]
    for a, b in zip(c, c[1:] + c[:1]):
        u = round((b - a).length / ((z1 - z0) * 4) * 4) / 4 or .25
        fr.face([a + V(0, 0, z0), b + V(0, 0, z0), b + V(0, 0, z1), a + V(0, 0, z1)], (1, 1, 1), [(0, 0), (u, 0), (u, 1), (0, 1)])


def plinth(pl):
    c = G(pl['x'], 0, pl['z'])
    hx, hy, h = pl['w'] / 2, pl['d'] / 2, pl['h']
    core = V(c.x, c.y, h / 2 - .1)
    stone.block(core, (2 * hx - .22, 2 * hy - .22, h - .25), None, .02, (.42, .37, .50))
    stone.block(V(c.x, c.y, .13), (2 * hx, 2 * hy, .26), None, .05, DUSK)  # base course
    # corner piers and mid pilasters
    for sx in (-1, 1):
        for sy in (-1, 1):
            stone.block(V(c.x + sx * (hx - .22), c.y + sy * (hy - .22), h / 2), (.44, .44, h - .2), None, .04, IVORY)
    fh = min(.5, (h - .5) * .42)
    z1 = h - .18
    frieze_box(c.x, c.y, hx - .07, hy - .07, z1 - fh, z1)
    for z in (z1 - fh - .03, ):
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            p = V(c.x + a[0] * (hx - .06), c.y + a[1] * (hy - .06), z)
            q = V(c.x + b[0] * (hx - .06), c.y + b[1] * (hy - .06), z)
            d = q - p
            trim.block((p + q) / 2, (abs(d.x) + .06, abs(d.y) + .06, .06), None, .015)
    # recessed energy panels
    for side in range(4):
        along = V(1, 0, 0) if side % 2 == 0 else V(0, 1, 0)
        nrm = V(0, -1, 0) if side == 0 else V(1, 0, 0) if side == 1 else V(0, 1, 0) if side == 2 else V(-1, 0, 0)
        ln, face = (hx, hy) if side % 2 == 0 else (hy, hx)
        cnt = max(1, int(ln * 2 / 1.7))
        zlo, zhi = .30, z1 - fh - .08
        if zhi - zlo < .2:
            continue
        for i in range(cnt):
            u = -ln + .44 + (2 * ln - .88) * (i + .5) / cnt
            w = (2 * ln - .88) / cnt - .22
            m = V(c.x, c.y, 0) + along * u + nrm * (face - .10)
            stone.block(m + V(0, 0, (zlo + zhi) / 2), (w, .1, zhi - zlo) if side % 2 == 0 else (.1, w, zhi - zlo), None, .035, WARM)
            s = min(w, zhi - zlo) * .30
            o = m + nrm * .056 + V(0, 0, (zlo + zhi) / 2)
            up = V(0, 0, 1)
            for p, q in ((-along, up), (up, along), (along, -up), (-up, -along)):
                e = [o + p * s, o + q * s, o + q * s * .68, o + p * s * .68]
                nn = (e[1] - e[0]).cross(e[2] - e[0])
                lines.face(e if nn.dot(nrm) > 0 else e[::-1], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # paved top with a gold fillet and a bevelled cornice
    nx, ny = max(2, round(hx * 2 / 1.1)), max(1, round(hy * 2 / 1.1))
    e = .34
    for i in range(nx):
        for j in range(ny):
            x0, x1 = -hx + e + (2 * hx - 2 * e) * i / nx, -hx + e + (2 * hx - 2 * e) * (i + 1) / nx
            y0, y1 = -hy + e + (2 * hy - 2 * e) * j / ny, -hy + e + (2 * hy - 2 * e) * (j + 1) / ny
            g = .010
            floor.slab([V(c.x + x0 + g, c.y + y0 + g, 0), V(c.x + x1 - g, c.y + y0 + g, 0), V(c.x + x1 - g, c.y + y1 - g, 0), V(c.x + x0 + g, c.y + y1 - g, 0)],
                       h - rnd.uniform(0, .008), .12, tint=vary((.60, .55, .55) if (i + j) % 2 else (.60, .50, .44)), rot=rnd.choice((0, 1.5708, 3.1416)))
    for a, b, ax in ((V(0, -hy + .15, 0), (2 * hx, .30), 0), (V(0, hy - .15, 0), (2 * hx, .30), 0), (V(-hx + .15, 0, 0), (.30, 2 * hy - .60), 1), (V(hx - .15, 0, 0), (.30, 2 * hy - .60), 1)):
        k = max(2, round(max(b) / 1.25))
        for i in range(k):
            t = (i + .5) / k - .5
            s = (b[0] / k - .012, b[1], .20) if ax == 0 else (b[0], b[1] / k - .012, .20)
            o = V(c.x, c.y, h - .10) + a + (V(b[0] * t, 0, 0) if ax == 0 else V(0, b[1] * t, 0))
            stone.block(o, s, None, .03, vary(DUSK))
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        p = V(c.x + a[0] * (hx - .32), c.y + a[1] * (hy - .32), 0)
        q = V(c.x + b[0] * (hx - .32), c.y + b[1] * (hy - .32), 0)
        inlay.ribbon(p, q, .05, h + .006)
    return c


for pl in L['platforms']:
    plinth(pl)

# ------------------------------------------------------------------ the convergence gate
alt = next(p for p in L['platforms'] if p['id'] == 'altar')
gz = alt['h']
gc = G(0, gz + 3.55, -14.9)
gate_r = 3.1
for i in range(28):  # wedge blocks with every fourth one proud
    a0, a1 = TAU * i / 28 + .012, TAU * (i + 1) / 28 - .012
    proud = i % 4 == 0
    r0, r1, hd = gate_r, gate_r + (1.05 if proud else .78), .52 if proud else .42
    def q(r, a, y):
        return gc + V(math.cos(a) * r, y, math.sin(a) * r)
    col = vary(IVORY if proud else DUSK)
    for y, s in ((-hd, 1), (hd, -1)):
        f_ = [q(r0, a0, y), q(r1, a0, y), q(r1, a1, y), q(r0, a1, y)]
        stone.face(f_ if s > 0 else f_[::-1], col, rot=a0)
    stone.face([q(r1, a0, -hd), q(r1, a0, hd), q(r1, a1, hd), q(r1, a1, -hd)], col)
    stone.face([q(r0, a1, -hd), q(r0, a1, hd), q(r0, a0, hd), q(r0, a0, -hd)], col)
    stone.face([q(r0, a0, -hd), q(r0, a0, hd), q(r1, a0, hd), q(r1, a0, -hd)], col)
    stone.face([q(r1, a1, -hd), q(r1, a1, hd), q(r0, a1, hd), q(r0, a1, -hd)], col)
    if proud:
        am = (a0 + a1) / 2
        d = V(math.cos(am), 0, math.sin(am))
        if d.z > -.5:
            trim.crystal(gc + d * (r1 - .05), gc + d * (r1 + (1.5 if i == 7 - 7 % 4 + 3 else .95)), .17, 4, .15)
        lines.crystal(gc + d * (gate_r + .5) + V(0, -hd - .07, 0) - d * .28, gc + d * (gate_r + .5) + V(0, -hd - .07, 0) + d * .28, .12, 4, .5)
trim.torus(gc + V(0, -.42, 0), gate_r + .06, .085, 72, 8, 'Y')
trim.torus(gc + V(0, -.42, 0), gate_r + .80, .055, 72, 6, 'Y')
lines.torus(gc + V(0, -.30, 0), gate_r - .07, .045, 72, 6, 'Y')
veil = Mesh('Sanctum_Portal_Veil', portal_m)
for i in range(48):
    a0, a1 = TAU * i / 48, TAU * (i + 1) / 48
    f_ = [gc, gc + V(math.cos(a0), 0, math.sin(a0)) * gate_r, gc + V(math.cos(a1), 0, math.sin(a1)) * gate_r]
    veil.face(f_, uv=[(.5, .5), (.5 + .5 * math.cos(a0), .5 + .5 * math.sin(a0)), (.5 + .5 * math.cos(a1), .5 + .5 * math.sin(a1))])
# gate foot, steps and two crystal obelisks
stone.block(G(0, gz * .5 + .1, -15.2), (8.6, 2.4, gz + .6), None, .1, (.5, .44, .58))
stone.block(G(0, gz + .45, -15.0), (5.0, 1.7, .5), None, .08, IVORY)
frieze_box(0, 15.2, 4.32, 1.22, gz - .55, gz + .1)
ob = Mesh('Sanctum_Gate_Crystals', crystal_m)
for sx in (-1, 1):
    b = G(3.95 * sx * 1.28, gz, -14.6)
    stone.block(V(b.x, b.y, gz / 2), (1.7, 1.7, gz + .1), None, .08, DUSK)
    stone.block(b + V(0, 0, .25), (1.35, 1.35, .5), None, .08, IVORY)
    stone.block(b + V(0, 0, 2.3), (.92, .92, 3.7), None, .07, DUSK, .72)
    trim.block(b + V(0, 0, .62), (1.02, 1.02, .12), None, .03)
    trim.block(b + V(0, 0, 4.15), (.84, .84, .14), None, .03)
    for s in range(4):
        rot = Matrix.Rotation(s * math.pi / 2, 3, 'Z')
        o = b + rot @ V(0, -.40, 0)
        lines.crystal(o + V(0, 0, 1.1), o + V(0, 0, 3.6), .07, 4, .5)
    ob.crystal(b + V(0, 0, 4.35), b + V(0, 0, 6.7), .44, 6, .28)
    for k in range(5):
        a = TAU * k / 5 + sx
        ob.crystal(b + P(.3, a, 4.2), b + P(.62, a, 4.9 + .3 * (k % 2)), .12, 5)

# ------------------------------------------------------------------ gameplay pillars
for k, p in enumerate(L['pillars']):
    b, r, h = G(p['x'], 0, p['z']), p['r'], p['h']
    pil = Mesh(f'Sanctum_Pillars_{k}', marble, .36, smooth=True)  # separate, so only a blocking column fades
    pgold = Mesh(f'Sanctum_Pillar_Gold_{k}', gold_m)
    pcry = Mesh(f'Sanctum_Pillar_Crystals_{k}', crystal_m)
    pil.block(b + V(0, 0, .16), (r * 2.5, r * 2.5, .32), None, .05, DUSK)
    pil.lathe(b, [(r * 1.2, .32), (r * 1.24, .40), (r * 1.2, .50), (r * 1.02, .56), (r * 1.10, .64), (r * 1.02, .72)], 24, IVORY)
    n = 40
    zs = [.72 + (h - .72) * j / 6 for j in range(7)]
    rows = []
    for j, z in enumerate(zs):
        row = []
        for i in range(n):
            a = TAU * i / n
            rr = r * (1 - .05 * j / 6) * (1 - .075 * (.5 + .5 * math.cos(a * 20)))
            dz = 0
            if j == 6:  # sheared crown
                dz = -.55 * (.5 + .5 * math.sin(a * 2 + k)) + .28 * mnoise.noise(V(math.cos(a) * 3, math.sin(a) * 3, k))
            row.append(b + P(rr, a, z + dz))
        rows.append(row)
    pil.strip(rows, vary(IVORY), True, lambda i, j: (i / n * r * 2.3, zs[j] * .36), smooth=False)
    cen = sum(rows[-1], Vector()) / n - V(0, 0, .12)
    for i in range(n):
        pil.face([cen, rows[-1][i], rows[-1][(i + 1) % n]], (.62, .54, .56), smooth=False)
    for z in (.78, h * .5):
        pgold.torus(b + V(0, 0, z), r * 1.02, .065, 36, 8, tint=(1, 1, 1))
    for i in range(5):  # drifting fragments of the lost capital
        a = TAU * i / 5 + k
        o = b + P(r * (.45 + .3 * (i % 2)), a, h + .5 + .36 * i)
        pil.block(o, (.52 - .05 * i, .42 - .04 * i, .30), Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(.5 * i, 3, 'X'), .05, vary(IVORY))
    pcry.crystal(b + V(0, 0, h - .2), b + V(0, 0, h + 1.5), .27, 6)
    for i in range(4):
        a = TAU * i / 4 + k
        pcry.crystal(b + P(.2, a, h - .25), b + P(.48, a, h + .5), .10, 5)

# ------------------------------------------------------------------ ley springs (launch pads)
padb = Mesh('Sanctum_Pad_Base', gold_m)
pads = Mesh('Sanctum_Pad_Runes', pad_m)
padd = Mesh('Sanctum_Pad_Stone', slate, .5, smooth=True)
for lp in L['launchPads']:
    c, r = G(lp['x'], 0, lp['z']), lp['r']
    padd.lathe(c, [(r + .22, 0), (r + .22, .05), (r + .14, .10), (r * .98, .10), (r * .94, .06)], 48, (.30, .26, .44))
    padb.torus(c + V(0, 0, .10), r + .06, .045, 48, 6)
    for i in range(8):
        a = TAU * i / 8
        padb.crystal(c + P(r * .48, a, .085), c + P(r * .90, a, .085), .085, 4, .5)
    pads.band(0, 0, 0, seg=1)
    for r0, r1 in ((r * .30, r * .40), (r * .74, r * .80)):
        for i in range(40):
            a, b = TAU * i / 40, TAU * (i + 1) / 40
            pads.face([c + P(r0, a, .075), c + P(r1, a, .075), c + P(r1, b, .075), c + P(r0, b, .075)], uv=[(0, 0), (0, 1), (1, 1), (1, 0)])
    for i in range(8):
        a = TAU * (i + .5) / 8
        pads.crystal(c + P(r * .50, a, .07), c + P(r * .70, a, .07), .06, 4, .6)

# ------------------------------------------------------------------ the arcade
arc = Mesh('Sanctum_Arcade', marble, .30)
arcg = Mesh('Sanctum_Arcade_Gold', gold_m)
cloth = Mesh('Sanctum_Banners', banner_m, smooth=True)
flame = Mesh('Sanctum_Flames', flame_m, smooth=True)
AR, BAYS = 20.2, 13
SPRING, APEX, TOP = 5.0, 8.1, 9.1
bays = [BACK0 + (BACK1 - BACK0) * i / BAYS for i in range(BAYS + 1)]
broken = {0: 1, 3: 1, 9: 1, 12: 1}  # bays whose crown has fallen
open_bays = {5, 6, 7}  # the gate stands here
present = [i for i in range(BAYS) if i not in open_bays and i not in broken]
col_used = set()
for i in range(BAYS + 1):
    near = [j for j in (i - 1, i) if 0 <= j < BAYS]
    c = P(AR, bays[i], 0)
    if all(j in open_bays for j in near):
        continue
    ruin = all(j not in present for j in near)
    h = SPRING if not ruin else rnd.uniform(2.2, 4.0)
    rot = Matrix.Rotation(bays[i], 3, 'Z')
    arc.block(c + V(0, 0, .25), (1.7, 1.7, .5), rot, .07, DUSK)
    arc.block(c + V(0, 0, .62), (1.45, 1.45, .26), rot, .06, IVORY)
    prof = [(.66, .75), (.70, .83), (.56, .92)] + [(.56 - .05 * t / 5, .92 + (h - 1.5) * t / 5) for t in range(6)]
    if not ruin:
        prof += [(.58, h - .48), (.52, h - .42), (.74, h - .12), (.80, h)]
    arc.lathe(c, prof, 24, vary(IVORY), (12, .12, 1.0, h - .6))
    arcg.torus(c + V(0, 0, 1.0), .60, .055, 24, 6)
    if not ruin:
        arcg.torus(c + V(0, 0, h - .46), .58, .06, 24, 6)
        arcg.torus(c + V(0, 0, h * .55), .56, .045, 24, 6)
        arc.block(c + V(0, 0, h + .14), (1.5, 1.5, .28), rot, .05, DUSK)
    if i % 2 == 0 and not ruin:
        # brazier on the terrace in front of the column
        b = P(AR - 1.7, bays[i], .02)
        arcg.lathe(b, [(.30, 0), (.34, .07), (.12, .18), (.09, .9), (.16, 1.0), (.40, 1.22), (.46, 1.38), (.40, 1.38)], 14)
        for s in range(3):
            flame.crystal(b + V(0, 0, 1.25) + P(.08 * s, s * 2.1), b + V(0, 0, 1.95 - .18 * s) + P(.15 * s, s * 2.1), .19 - .03 * s, 6, .3)
for i in range(BAYS):
    if i in open_bays:
        continue
    a0, a1 = bays[i], bays[i + 1]
    p0, p1 = P(AR, a0), P(AR, a1)
    ex = (p1 - p0).normalized()
    nrm = V(-math.cos((a0 + a1) / 2), -math.sin((a0 + a1) / 2), 0)
    span = (p1 - p0).length
    th = .52
    def at(u, z, side):
        return p0 + ex * u + nrm * th * side + V(0, 0, z)
    half = span / 2
    w = half - .58  # opening half width
    rise = APEX - SPRING
    rad = (w * w + rise * rise) / (2 * w)
    crv = []
    N = 9
    amax = math.asin(min(1, rise / rad))
    for s in range(N + 1):
        t = amax * s / N
        crv.append((half - w + rad - rad * math.cos(t), SPRING + .28 + rad * math.sin(t)))
    crv += [(span - u, z) for u, z in crv[-2::-1]]
    crv = [(0, SPRING + .28)] + crv + [(span, SPRING + .28)] if False else crv
    keep = range(len(crv) - 1)
    if i in broken:
        keep = [s for s in keep if (s < rnd.randint(3, 6) or (s > len(crv) - 3 and rnd.random() < .6))]
    col = vary(IVORY, .05)
    us = [0] + [u for u, _ in crv] + [span]
    for s in keep:
        (u0, z0), (u1, z1) = crv[s], crv[s + 1]
        t0, t1 = TOP, TOP
        if i in broken:
            t0, t1 = z0 + .9 + .3 * math.sin(s * 2.1), z1 + .8 + .3 * math.sin(s * 2.1 + 2.1)
        ua, ub = (0 if s == 0 else u0), (span if s == len(crv) - 2 else u1)
        for side in (1, -1):
            q = [at(ua, z0, side), at(ub, z1, side), at(ub, t1, side), at(ua, t0, side)]
            arc.face(q if side < 0 else q[::-1], col)
        arc.face([at(u0, z0, 1), at(u1, z1, 1), at(u1, z1, -1), at(u0, z0, -1)][::-1], DUSK)
        if i in broken:
            arc.face([at(ua, t0, 1), at(ub, t1, 1), at(ub, t1, -1), at(ua, t0, -1)], (.6, .5, .55))
            for e_ in ([at(ub, z1, 1), at(ub, t1, 1), at(ub, t1, -1), at(ub, z1, -1)], [at(ua, z0, 1), at(ua, z0, -1), at(ua, t0, -1), at(ua, t0, 1)]):
                arc.face(e_, (.6, .5, .55))
                arc.face(e_[::-1], (.6, .5, .55))
        # gold archivolt
        o = .11
        q = [at(u0, z0, 1.06), at(u1, z1, 1.06), at(u1, z1 + o, 1.06), at(u0, z0 + o, 1.06)]
        arcg.face(q[::-1])
        arcg.face([at(u0, z0, 1.06), at(u0, z0, .9), at(u1, z1, .9), at(u1, z1, 1.06)])
    if i not in broken:
        # frieze, cornice and finials
        u = round(span / 2.6 * 2) / 2 * .5
        for side in (1, -1):
            q = [at(0, TOP - .78, 1.03 * side), at(span, TOP - .78, 1.03 * side), at(span, TOP - .08, 1.03 * side), at(0, TOP - .08, 1.03 * side)]
            uv = [(0, 0), (u, 0), (u, 1), (0, 1)]
            fr.face(q if side < 0 else q[::-1], (1, 1, 1), uv if side < 0 else uv[::-1])
        rot = Matrix((ex, nrm, V(0, 0, 1))).transposed()
        mid = (p0 + p1) / 2
        arc.block(mid + V(0, 0, TOP + .12), (span + .12, 1.5, .26), rot, .07, DUSK)
        arc.block(mid + V(0, 0, TOP + .34), (span, 1.15, .20), rot, .05, IVORY)
        arcg.block(mid + V(0, 0, TOP - .84), (span, 1.12, .07), rot, .02)
        for e in (0, 1):
            f0 = p0.lerp(p1, e) + V(0, 0, TOP + .44)
            arc.block(f0 + V(0, 0, .35), (.62, .62, .7), rot, .05, IVORY)
            arc.block(f0 + V(0, 0, 1.25), (.5, .5, 1.1), rot, .03, DUSK, .12)
            arcg.lathe(f0 + V(0, 0, 1.75), [(.08, 0), (.11, .08), (.02, .35)], 8)
        # keystone crystal and a banner in alternating bays
        ks = mid + nrm * (th + .1) + V(0, 0, APEX + .28)
        arcg.crystal(ks + V(0, 0, -.45), ks + V(0, 0, .5), .24, 4, .6)
        if i % 2 == 1:
            bw, bh, nx, ny = 1.55, 3.7, 6, 12
            base = mid + nrm * .15 + V(0, 0, APEX - 1.1)
            rows = []
            for y in range(ny + 1):
                t = y / ny
                row = []
                for x in range(nx + 1):
                    s = x / nx - .5
                    zz = -bh * t - (0 if y < ny else (.5 - abs(s)) * .7)
                    row.append(base + ex * s * bw + nrm * (.16 * math.sin(t * 5 + s * 3.5) * t + .07 * math.cos(s * 12)) + V(0, 0, zz))
                rows.append(row)
            cloth.strip(rows, (1, 1, 1), False, lambda x, y: (x / nx, 1 - y / ny), smooth=True)
            arcg.block(base + V(0, 0, .05), (bw + .5, .1, .1), rot, .03)
            arcg.block(base + V(0, 0, 1.0), (.05, .05, 1.9), rot, .01)
# fallen masonry near the broken bays
for i in broken:
    for k in range(7):
        a = bays[i] + rnd.uniform(.02, .2)
        c = P(rnd.uniform(17, 20.5), a, .15)
        s = rnd.uniform(.35, .95)
        arc.block(c + V(0, 0, s * .2), (s * 1.3, s, s * .8), Matrix.Rotation(rnd.random() * 6, 3, 'Z') @ Matrix.Rotation(rnd.uniform(-.5, .5), 3, 'X'), .08, vary(IVORY))

# ------------------------------------------------------------------ blossom trees
blossom_m = textured('SAN_Blossom', 'san_blossom', alpha=True)
trunk = Mesh('Sanctum_Trunks', rock_m, .5, smooth=True)
petals = Mesh('Sanctum_Blossoms', blossom_m)
petal_norm = []


def limb(m, pts, r0, r1, n=8, tint=(.42, .30, .32)):
    rows = []
    for j, p in enumerate(pts):
        t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
        a = t.cross(V(.3, 1, .1)).normalized()
        b = t.cross(a)
        r = r0 + (r1 - r0) * j / (len(pts) - 1)
        rows.append([p + (a * math.cos(TAU * i / n) + b * math.sin(TAU * i / n)) * r * (1 + .15 * math.sin(i * 2.4 + j)) for i in range(n)])
    m.strip(rows, tint, True, lambda i, j: (i / n, j * .5), flip=True)


def tree(c, s, seed, cards=34, tm=None, pm=None):
    r = random.Random(seed)
    top = []
    p = Vector(c)
    lean = V(r.uniform(-.35, .35), r.uniform(-.35, .35), 1)
    path = [p + lean * s * t + V(math.sin(t * 5 + seed) * .22, math.cos(t * 4 + seed) * .2, 0) * s * .5 for t in (0, .3, .6, .9, 1.2)]
    limb(tm or trunk, path, .30 * s, .15 * s)
    for k in range(5):
        a = TAU * k / 5 + r.random()
        b0 = path[2].lerp(path[4], k / 5)
        e = b0 + V(math.cos(a) * 1.25, math.sin(a) * 1.25, .75 + .5 * r.random()) * s
        limb(tm or trunk, [b0, b0.lerp(e, .5) + V(0, 0, .12 * s), e], .11 * s, .04 * s, 5)
        top.append((e, .95 * s))
    top.append((path[4] + V(0, 0, .55) * s, 1.15 * s))
    for cen, rad in top:
        for i in range(int(cards * (.8 if rad < s else 1.3))):
            d = V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(.25, .8)).normalized()
            o = cen + V(d.x, d.y, d.z * .62) * rad * r.uniform(.55, 1)
            n = (d + V(r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(-.3, .5))).normalized()
            x = n.cross(V(0, 0, 1)).normalized()
            y = n.cross(x)
            th = r.random() * 6
            x, y = x * math.cos(th) + y * math.sin(th), y * math.cos(th) - x * math.sin(th)
            w = rad * r.uniform(.26, .40)
            u0, v0 = r.choice((0, .5)), r.choice((0, .5))
            lit = .50 + .50 * max(0, min(1, (o.z - cen.z) / rad * .8 + .5))
            (pm or petals).face([o - x * w - y * w, o + x * w - y * w, o + x * w + y * w, o - x * w + y * w], (lit, lit * .94, lit),
                                [(u0, v0), (u0 + .5, v0), (u0 + .5, v0 + .5), (u0, v0 + .5)])


for a, s, sd in ((BACK0 + .02, 2.3, 3), (BACK0 + .47, 1.7, 8), (BACK1 - .03, 2.4, 5), (BACK1 - .5, 1.8, 11)):
    c = P(18.6, a, .0)
    stone.lathe(c, [(1.25, 0), (1.3, .35), (1.18, .45), (1.02, .45), (1.0, .30)], 20, DUSK)
    trim.torus(c + V(0, 0, .42), 1.24, .05, 32, 6)
    tree(c + V(0, 0, .25), s, sd, 60)

# ------------------------------------------------------------------ bake occlusion and export
print('building', len(ALL), 'meshes')
verts, faces = [], []
for m in ALL:
    if m.mat in (portal_m, blossom_m, energy, flame_m, pad_m):
        continue
    i0 = len(verts)
    verts += m.v
    faces += [tuple(i + i0 for i in f) for f in m.f]
bvh = BVHTree.FromPolygons(verts, faces)
objs = []
for m in ALL:
    if not m.f:
        continue
    lit = m.mat not in (portal_m, blossom_m, energy, flame_m, pad_m, crystal_m)
    objs.append(m.build(bvh if lit else None, floor=.42 if m.mat is gold_m else .26))


def save(name, objs):
    for o in objs:
        if o.name.split('.')[0].endswith('Blossoms'):  # canopy reads as one soft volume
            me = o.data
            ns = []
            for p in me.polygons:
                c = p.center
                near = min(CANOPY, key=lambda q: (q - c).length)
                d = (c - near + V(0, 0, .35)).normalized()
                ns += [d] * len(p.loop_indices)
            me.normals_split_custom_set(ns)
    print(name, 'tris', stats(objs))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + '.blend'), compress=True, relative_remap=True)  # textures stay linked: sanctum_textures.py regenerates them
    export_glb(os.path.join(OUT, name + '.glb'), objs, animations=False)


CANOPY = [P(18.6, a, .25 + s * 1.5) for a, s in ((BACK0 + .02, 2.3), (BACK0 + .47, 1.7), (BACK1 - .03, 2.4), (BACK1 - .5, 1.8))]
save('arcane-sanctum', objs)

# ================================================================== vista: distant floating isles
reset_scene()
ALL.clear()
rock_m = textured('VIS_Rock', 'san_rock', far=True)
marble = textured('VIS_Marble', 'san_marble', far=True)
grass = flat('VIS_Moss', (.22, .34, .30), 0, .95)
gold_m = flat('VIS_Gold', (.95, .64, .26), 1, .3)
glow = flat('VIS_Windows', (1, .7, .35), 0, .5, (1.0, .62, .26), 3)
water = flat('VIS_Water_Veil', (.7, .85, 1), 0, .2, (.55, .75, 1.0), .7, alpha=.7)
blossom_m = textured('VIS_Blossom', 'san_blossom', alpha=True)
vr, vt, vg = Mesh('Vista_Isle_Rock', rock_m, .07, True), Mesh('Vista_Towers', marble, .12), Mesh('Vista_Isle_Moss', grass, .1, True)
va, vw, vf = Mesh('Vista_Gold', gold_m), Mesh('Vista_Windows', glow), Mesh('Vista_Water_Veil', water, smooth=True)
trunk, petals = Mesh('Vista_Trunks', rock_m, .4, True), Mesh('Vista_Blossoms', blossom_m)
CANOPY = []


def tower(c, r, h, roof=True):
    vt.lathe(c, [(r * 1.25, -.4), (r * 1.25, .4), (r, .6), (r * .92, h * .72), (r * 1.2, h * .76), (r * 1.2, h * .84), (r * .85, h * .86), (r * .8, h)], 10, vary((.72, .66, .76)), smooth=False)
    if roof:
        va.lathe(c + V(0, 0, h), [(r * 1.05, 0), (r * .55, h * .16), (r * .16, h * .42), (.02, h * .62)], 10, (.62, .5, .75), smooth=False)
    va.torus(c + V(0, 0, h * .8), r * 1.22, r * .05, 16, 5)
    for k in range(5):
        a = TAU * k / 5 + .3
        for zz in (.35, .58, .92):
            o = c + P(r * (1.0 if zz < .7 else .86), a, h * zz)
            d, t = P(1, a), P(1, a + math.pi / 2)
            s = r * .11
            vw.face([o - t * s + d * .03, o + t * s + d * .03, o + t * s + d * .03 + V(0, 0, s * 4), o - t * s + d * .03 + V(0, 0, s * 4)])


def isle(x, y, z, r, depth, seed, towers=1, trees=2, fall=True):
    """x, y, z in game space (z negative = upstage)."""
    c = G(x, y, z)
    island(vr, c, r, depth, 34, 8, seed)
    rows = []
    for t, hgt in ((.93, -.75), (1.0, -.22), (.93, .16), (.6, .5), (.02, .8)):
        rows.append([c + V(math.cos(TAU * i / 34) * r * t * (1 + .10 * min(1, 1) * mnoise.noise(V(math.cos(TAU * i / 34) * 1.9 + seed, math.sin(TAU * i / 34) * 1.9, 0))), math.sin(TAU * i / 34) * r * t, hgt * (.6 + r * .05)) for i in range(34)])
    vg.strip(rows, vary((1, 1, 1)), True)
    rr = random.Random(seed * 13)
    for k in range(towers):
        a = rr.random() * 6.283
        q = 0 if k == 0 else rr.uniform(.3, .6)
        h = r * (1.5 if k == 0 else rr.uniform(.6, 1.1))
        tower(c + P(r * q, a, .5), h * .13, h)
    for k in range(trees):
        a = rr.random() * 6.283
        s = r * .2
        b = c + P(r * rr.uniform(.45, .75), a, .4)
        CANOPY.append(b + V(0, 0, s * 1.5))
        tree(b, s, int(seed * 7 + k), 14, trunk, petals)
    if fall:
        a = math.atan2(-c.y, -c.x) + rr.uniform(-.5, .5)
        t = P(1, a + math.pi / 2)
        rows = []
        for j in range(10):
            k = j / 9
            o = c + P(r * (.9 + .22 * min(1, k * 4)), a, .25 - depth * 1.5 * k * k - .4 * k)
            rows.append([o + t * r * .13 * (1 + k * .8) * s_ for s_ in (-1, -.33, .33, 1)])
        vf.strip(rows, (1, 1, 1), False, lambda i, j: (i / 3, 1 - j / 9))


isle(-30, 3, -38, 6.5, 12, 1.3, 2, 2)
isle(31, 6, -42, 7.0, 13, 2.6, 2, 2)
isle(-52, 12, -74, 12, 20, 4.2, 4, 3)
isle(13, 15, -104, 19, 30, 7.7, 7, 4)
isle(58, 1, -70, 10, 16, 5.1, 3, 2)
isle(-15, -3, -58, 5, 9, 6.4, 1, 2)
isle(-78, -4, -40, 11, 18, 8.8, 2, 2, False)
isle(80, 10, -34, 11, 17, 9.5, 3, 2)
isle(-38, -7, 4, 5, 9, 11.1, 1, 1, False)
isle(40, -6, 2, 5.5, 10, 12.3, 1, 1, False)
# one colossal broken armillary ring behind the palace isle
for rad, tilt, a0, a1 in ((34, .25, .2, 5.3), (29, -.5, 1.0, 6.9)):
    m = Matrix.Rotation(tilt, 3, 'X')
    c = G(13, 24, -112)
    rows = []
    for i in range(73):
        a = a0 + (a1 - a0) * i / 72
        d = V(math.cos(a), 0, math.sin(a))
        rows.append([c + m @ (d * (rad + o) + V(0, y, 0)) for o, y in ((0, -1), (1.3, -1), (1.3, 1), (0, 1))])
    va.strip(rows, (.8, .74, .9), True, flip=True, smooth=False)
objs = [m.build(None) for m in ALL if m.f]
save('sanctum-vista', objs)

# ================================================================== interactable props
reset_scene()
ALL.clear()
wood = textured('PROP_Rune_Wood', 'san_wood')
gold_m = flat('PROP_Gold', (.95, .64, .26), 1, .28)
rune = flat('PROP_Rune', (.3, .12, .6), 0, .3, (.50, .24, 1.0), 2.6)
urn = flat('PROP_Urn_Ceramic', (.07, .16, .40), .15, .16)
core = flat('PROP_Urn_Core', (.1, .5, .6), 0, .2, (.25, .88, 1.0), 3)
frag = flat('PROP_Nexus_Fragment', (.7, .15, .5), 0, .08, (1.0, .22, .68), 2.4)
rnd.seed(3)
groups = []


def group(name, parts, x):
    bvh = None
    vs, fs = [], []
    for m in parts:
        i0 = len(vs)
        vs += m.v
        fs += [tuple(i + i0 for i in f) for f in m.f]
    bvh = BVHTree.FromPolygons(vs, fs)
    made = []
    for m in parts:
        made.append(m.build(bvh if m.mat in (wood, gold_m, urn) else None, .5, floor=.4))
    for o in made[1:]:
        o.parent = made[0]
    made[0].location.x = x
    groups.extend(made)


# Rune crate (0.9 m): planked panels recessed in a gold-cornered frame
w, g_, r_ = Mesh('Prop_Crate', wood, 1.1), Mesh('Prop_Crate_Bands', gold_m), Mesh('Prop_Crate_Glyphs', rune)
C = V(0, 0, .45)
w.block(C, (.80, .80, .80), None, .01)
for ax in range(3):  # twelve frame beams
    for s1 in (-1, 1):
        for s2 in (-1, 1):
            p = [0, 0, 0]
            p[(ax + 1) % 3], p[(ax + 2) % 3] = s1 * .395, s2 * .395
            size = [.11, .11, .11]
            size[ax] = .9
            w.block(C + V(*p), size, None, .018, (1.25, 1.15, 1.1))
for sx in (-1, 1):
    for sy in (-1, 1):
        for sz in (-1, 1):
            g_.block(C + V(sx, sy, sz) * .385, (.17, .17, .17), None, .035)
faces_ = [(V(1, 0, 0), V(0, 1, 0)), (V(-1, 0, 0), V(0, -1, 0)), (V(0, 1, 0), V(-1, 0, 0)), (V(0, -1, 0), V(1, 0, 0)), (V(0, 0, 1), V(1, 0, 0))]
for n, t in faces_:
    u = n.cross(t)
    o = C + n * .408
    k = 24
    for i in range(k):
        a, b = TAU * i / k, TAU * (i + 1) / k
        f_ = lambda rr, q, e=0: o + (t * math.cos(q) + u * math.sin(q)) * rr + n * e
        g_.face([f_(.20, a, .012), f_(.25, a, .012), f_(.25, b, .012), f_(.20, b, .012)])
        g_.face([f_(.25, a, .012), f_(.25, a, 0), f_(.25, b, 0), f_(.25, b, .012)])
    for d, e in ((t, u), (u, t)):
        for s in (-1, 1):
            f_ = [o + d * .19 * s + n * .012, o + e * .045 + n * .03, o - e * .045 + n * .03]
            nn = (f_[1] - f_[0]).cross(f_[2] - f_[0])
            r_.face(f_ if nn.dot(n) > 0 else f_[::-1])
group('Prop_Crate', [w, g_, r_], 0)
# Arcane urn: lathed ceramic with gold foot, neck and handles round a glowing waist
u_, ug, uc = Mesh('Prop_Urn', urn, 1, True), Mesh('Prop_Urn_Gold', gold_m, 1, True), Mesh('Prop_Urn_Core', core, 1, True)
u_.lathe(V(0, 0, 0), [(.20, .06), (.27, .14), (.345, .30), (.37, .44), (.35, .56), (.27, .68), (.17, .76), (.15, .84), (.19, .92), (.20, .95), (.15, .95), (.12, .86)], 28)
ug.lathe(V(0, 0, 0), [(.24, 0), (.25, .04), (.19, .08)], 28)
for r, z, q in ((.355, .33, .018), (.352, .55, .018), (.165, .80, .022), (.20, .945, .018)):
    ug.torus(V(0, 0, z), r, q, 32, 6)
for s in (-1, 1):
    rows = []
    for i in range(11):
        a = -1.25 + 2.5 * i / 10
        p = V(s * (.27 + .17 * math.cos(a)), 0, .70 + .16 * math.sin(a))
        rows.append([p + V(s * math.cos(a) * .022 * math.cos(q), .022 * math.sin(q), math.sin(a) * .022 * math.cos(q)) for q in [TAU * k / 6 for k in range(6)]])
    ug.strip(rows, flip=s > 0)
uc.torus(V(0, 0, .44), .362, .035, 36, 6)
for i in range(8):
    a = TAU * i / 8
    uc.crystal(P(.372, a, .385), P(.372, a, .50), .03, 4, .5)
group('Prop_Urn', [u_, ug, uc], 2)
# Nexus Fragment: twin-pointed shard cluster with armillary rings
f_, fg = Mesh('Prop_Fragment', frag), Mesh('Prop_Fragment_Rings', gold_m, 1, True)
f_.crystal(V(0, 0, -.36), V(0, 0, .36), .15, 6, .5)
for i in range(3):
    a = TAU * i / 3
    f_.crystal(P(.17, a, -.13), P(.20, a, .15), .05, 5, .5)
fg.torus(V(0, 0, 0), .33, .014, 44, 6, 'X')
fg.torus(V(0, 0, 0), .28, .012, 44, 6, 'Y')
group('Prop_Fragment', [f_, fg], 4)
save('sanctum-props', groups)
print('EXPORTED')
