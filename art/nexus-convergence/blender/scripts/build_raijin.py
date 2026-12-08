"""Build RAIJIN KADE, Futuristic Samurai: mesh, rig, weights, katana + saya, Ascendant parts, actions.

blender -b --python build_raijin.py -- <out_dir>
Original Architect Industries asset; procedural modeling in Blender via bpy.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix
from nxlib import *
import numpy as np
from nxtex import pbr_set, fabric, filigree, strands, lamellar, clouds, image, tex_material, grid, fbm
import nxanim as A

OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/nx')
os.makedirs(OUT, exist_ok=True)
reset_scene()

T = 512
M = dict(
    armor=pbr_set('RAI_Armor_Pearl', T, lamellar, .2, 51, .55, .3, 1.2, rows=3, base=(.90, .90, .93)),
    dark=pbr_set('RAI_Armor_Graphite', T, lamellar, .09, 52, .6, .38, 1.0, rows=3, base=(.16, .16, .19), seam=(.03, .03, .035), rivet=(.7, .55, .3)),
    red=pbr_set('RAI_Lacquer_Red', T, filigree, .08, 53, .1, .32, .5, base=(.80, .07, .09), deep=.18),
    glow=material('RAI_Blade_Glow', (1.0, .12, .14), 0, .2, (1.0, .1, .14), 4),
    hakama=pbr_set('RAI_Hakama', T, clouds, .42, 54, 0, .8, .6, base=(.05, .05, .065), line=(.52, .52, .58)),
    under=pbr_set('RAI_Underlayer', T, fabric, .04, 55, 0, .75, .8, threads=28, base=(.13, .11, .14)),
    skin=material('RAI_Skin', (.68, .46, .36), 0, .5),
    hair=pbr_set('RAI_Hair', T, strands, (.08, .3), 56, .1, .34, .8, base=(.07, .065, .08), tip=(.1, .1, .12), sheen=.18),
    gold=pbr_set('RAI_Gold', T, filigree, .06, 57, 1, .3, 1.0, base=(.95, .72, .32)),
    steel=material('RAI_Steel', (.75, .76, .8), 1, .18),
    eye=material('RAI_Eye', (.6, .05, .06), 0, .2, (1, .15, .1), 2),
    storm=material('RAI_Storm', (.55, .8, 1.0), 0, .1, (.5, .78, 1.0), 6),
    storm_veil=material('RAI_Storm_Veil', (.5, .75, 1.0), 0, .1, (.45, .7, 1.0), 4, alpha=.45),
)


# oni menpo sheet: pearl mask with red lacquer markings, dark eye slits with ember irises, fanged mouth
def oni_sheet(n=512):
    w, h = n * 2, n
    u, v = grid(w, h)
    lon, lat = (u - .5) * TAU, (v - .5) * math.pi
    X, Y, Z = np.sin(lon) * np.cos(lat), -np.cos(lon) * np.cos(lat), np.sin(lat)
    front = np.clip(-Y, 0, 1)
    nz = fbm(w, 6, 61, 3, h)
    pearl = np.array((.92, .92, .94)) * (.9 + .12 * nz)[..., None]
    col = np.array((.08, .07, .09)) * np.ones((h, w, 3))
    mask_m = (front > .32) & (Z < .40)
    col = np.where(mask_m[..., None], pearl, col)
    red = np.array((.78, .05, .08))
    em = np.zeros((h, w, 3))
    for s in (-1, 1):
        ex, ez = X - .34 * s, Z - .09
        # slanted angry eye slit
        r_ = (ex / .13) ** 2 + ((ez + .35 * s * ex) / .042) ** 2
        slit = (r_ < 1) & (front > .3)
        col = np.where(slit[..., None], np.array((.02, .01, .02)), col)
        iris = ((ex / .05) ** 2 + ((ez + .35 * s * ex) / .026) ** 2 < 1) & slit
        col = np.where(iris[..., None], np.array((1.0, .25, .2)), col)
        em = np.where(iris[..., None], np.array((1.0, .15, .1)), em)
        rim = (r_ > 1) & (r_ < 1.55) & (front > .3)
        col = np.where(rim[..., None], red, col)
        # flame brow sweeping up and out
        b = (np.abs(ez - .1 - .55 * s * ex) < .022) & (np.abs(ex) < .16) & (front > .3)
        col = np.where(b[..., None], red, col)
        # cheek war-stripes
        for k in (0, 1):
            st = (np.abs((Z + .16 + .1 * k) - (-.55) * (X - .5 * s) * s) < .016) & (np.abs(X - .5 * s) < .12) & mask_m
            col = np.where(st[..., None], red, col)
    # snarling mouth with fangs
    my = Z + .5
    mouth = (np.abs(X / .2) < 1) & (np.abs(my) < .07 * np.clip(1 - (X / .2) ** 2, .2, 1)) & (front > .4)
    col = np.where(mouth[..., None], np.array((.03, .02, .03)), col)
    tooth = mouth & (np.abs(np.modf((X + 1) * 30)[0] - .5) < .26) & (np.abs(my) > .025)
    col = np.where(tooth[..., None], np.array((.95, .93, .88)), col)
    fang = (np.abs(np.abs(X) - .1) < .02 * np.clip(1 - (my + .07) / .1, 0, 1)) & (my < .03) & (my > -.09) & (front > .4)
    col = np.where(fang[..., None], np.array((.97, .95, .9)), col)
    lip = (np.abs(X / .23) < 1) & (np.abs(np.abs(my) - .075 * np.clip(1 - (X / .23) ** 2, .2, 1)) < .012) & (front > .4)
    col = np.where(lip[..., None], red, col)
    return col, em


oc, oe = oni_sheet()
M['mask'] = tex_material('RAI_Oni_Mask', image('RAI_Oni_col', oc), tile=(1, 1), metal=.25, rough=.3,
                         emit_img=image('RAI_Oni_emit', oe), strength=6.0)

extra = {
    'weapon': ((-.58, -.04, .93), (-.58, -.44, .93), 'hand.R', False),
    'hair1': ((0, .07, 1.86), (0, .17, 1.72), 'head', False),
    'hair2': ((0, .17, 1.72), (0, .21, 1.50), 'hair1', True),
}
rig = build_armature('RaijinKade', extra)
bones = {b.name: b for b in rig.data.bones}
parts = []


def part(name, mat, w):
    p = Part(name, mat, w)
    parts.append(p)
    return p.bm


def g(x, s=1.0):
    return math.exp(-(x / s) ** 2)


HC = V(0, -.01, 1.70)
HR = V(.084, .1, .118)


def face(u):
    """Oni menpo sculpt: heavy frowning brow, cheek ridges, flared nose and a jutting snarl."""
    front = max(0.0, -u.y)
    off = V(0, 0, 0)
    if u.z < 0:
        k = -u.z
        off.x -= u.x * .022 * k
        off.y -= .012 * front * max(0.0, min(1.0, (k - .45) / .3))
    for sx in (-1, 1):
        off.y -= .02 * g(u.x - .3 * sx, .17) * g(u.z - .22 - .12 * abs(u.x - .3 * sx), .06) * front ** 2
        off.y += .014 * g(u.x - .34 * sx, .12) * g(u.z - .09, .07) * front
        off.y -= .012 * g(u.x - .5 * sx, .14) * g(u.z + .12, .1) * front
        off.y -= .01 * g(u.x - .1 * sx, .05) * g(u.z + .3, .06) * front ** 3
    nz = max(0.0, min(1.0, (.2 - u.z) / .5))
    off.y -= .04 * g(u.x, .09) * (nz ** 1.3 if u.z > -.3 else g(u.z + .3, .05)) * front ** 4
    off.y -= .02 * g(u.x, .24) * g(u.z + .5, .14) * front ** 2
    off.y -= .008 * g(u.x, .2) * g(u.z + .84, .1) * front
    return off


def head_uv(co):
    d = co - HC
    d = V(d.x / HR.x, d.y / HR.y, d.z / HR.z).normalized()
    return (.5 + math.atan2(d.x, -d.y) / TAU, .5 + math.asin(max(-1, min(1, d.z))) / math.pi)


ellipsoid(part('head', M['mask'], 'head'), HC, tuple(HR), 48, 32, face)
parts[-1].uv_fn = head_uv
for sx in (-1, 1):
    ellipsoid(part('ear', M['skin'], 'head'), HC + V(.084 * sx, .005, -.005), (.011, .02, .03), 10, 6)
    # small swept oni horns from the brow
    b0 = HC + V(.04 * sx, -.094, .085)
    tube(part('horn', M['red'], 'head'), [b0, b0 + V(.01 * sx, -.01, .03), b0 + V(.024 * sx, -.004, .062), b0 + V(.042 * sx, .015, .088)], [.012, .009, .005, .001], 8)
tube(part('neck', M['skin'], blend_z([('neck', 1.5), ('head', 1.62)])), [V(0, 0, 1.46), V(0, -.005, 1.56), V(0, -.01, 1.64)], [.05, .046, .043], 14)
# gorget (nodowa) around the neck
loft(part('gorget', M['dark'], blend_z([('chest', 1.46), ('neck', 1.56)])), [ring((0, .005, 1.45), .1, .085, 22), ring((0, .003, 1.52), .072, .066, 22), ring((0, 0, 1.585), .064, .06, 22)], False, False)
tube(part('gorget_trim', M['red'], 'neck'), ring((0, 0, 1.585), .066, .062, 22) + [ring((0, 0, 1.585), .066, .062, 22)[0]], .006, 5)
# hachimaki band with pearl brow plate and glowing emblem
band = [HC + V(math.cos(a) * .094, math.sin(a) * .108, .06 + .01 * math.cos(a + math.pi / 2)) for a in [math.radians(-90 - 110 + 220 * i / 18) for i in range(19)]]
tube(part('headband', M['dark'], 'head'), band, .013, 6, flat=1.6)
crystal(part('brow_emblem', M['glow'], 'head'), HC + V(0, -.118, .055), HC + V(0, -.118, .085), .011, 4)


# hair: slick black top, tall topknot and a long wild ponytail; loose strands at the temples
def sph(az, el, r=1.0):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e) * HR.x, -math.cos(a) * math.cos(e) * HR.y, math.sin(e) * HR.z) * r


ellipsoid(part('hair_cap', M['hair'], 'head'), HC + V(0, .006, .01), (HR.x * 1.05, HR.y * 1.05, HR.z * 1.04), 28, 18,
          lambda u: 1.0 if (u.z > .42 - .6 * max(0, u.y) or u.y > .2) else .86)
for i, az in enumerate((-60, -30, 0, 30, 60)):  # combed toward the crown
    pts = [HC + sph(az * 1.1, 36, 1.03), HC + sph(az * .8, 60, 1.06), HC + sph(az * .4, 80, 1.07), HC + V(0, .05, .14)]
    tube(part('hair_comb', M['hair'], 'head'), pts, [.03, .034, .026, .012], 8, flat=.4)
for s in (-1, 1):
    for j, az in enumerate((100, 135, 165)):
        pts = [HC + sph(az * s, 0, 1.04), HC + sph(az * s * .8, 40, 1.07), HC + sph(az * s * .3, 72, 1.07), HC + V(0, .06, .14)]
        tube(part('hair_comb', M['hair'], 'head'), pts, [.032, .036, .026, .012], 8, flat=.4)
    for j, (dz, ln) in enumerate(((.03, .14), (-.01, .2))):
        r0 = HC + sph(62 * s, 34 + 8 * j, 1.04)
        tube(part('hair_temple', M['hair'], 'head'), [r0, r0 + V(.018 * s, -.012, -.04), r0 + V(.03 * s, -.02, -ln * .6), r0 + V(.028 * s, -.01, -ln)], [.012, .011, .007, .001], 6, flat=.5)
pw = chain_weights([('head', 1.84), ('hair1', 1.72), ('hair2', 1.5)])
knot = V(0, .07, 1.865)
ellipsoid(part('topknot', M['hair'], 'head'), knot + V(0, 0, .015), (.032, .036, .04), 14, 10)
torus(part('topknot_tie', M['red'], 'head'), knot + V(0, .01, -.005), .03, .009, 18, 6, axis='Z')
tube(part('topknot_tie_tail', M['red'], pw), [knot + V(.02, .03, 0), knot + V(.04, .07, -.06), knot + V(.035, .09, -.14)], [.006, .005, .003], 5)
for i in range(14):
    a = TAU * i / 14
    o = V(math.cos(a) * .02, math.sin(a) * .014, 0)
    spread = 1 + .5 * (i % 3)
    tube(part('ponytail', M['hair'], pw), [knot + V(0, 0, .03) + o, V(0, .09, 1.95) + o * 1.3, V(0, .16, 1.9) + o * 1.8 * spread,
                                         V(0, .22, 1.76) + o * 2.2 * spread, V(o.x * 1.6 * spread, .25, 1.6), V(o.x * 2.4 * spread + .02 * math.sin(i), .27, 1.44)],
         [.012, .016, .017, .014, .009, .001], 6, flat=.6)

# torso: underlayer + segmented chest armor (do)
tw = blend_z([('hips', 1.0), ('spine', 1.2), ('chest', 1.38), ('neck', 1.56)])


def torso_ring(z, k=1.0):
    rx = (.14 + .05 * math.exp(-((z - 1.38) / .13) ** 2)) * k
    ry = (.10 + .028 * math.exp(-((z - 1.33) / .12) ** 2)) * k
    return ring((0, 0, z), rx, ry, 22)


loft(part('torso', M['under'], tw), [torso_ring(z) for z in (.92, 1.0, 1.1, 1.2, 1.3, 1.4, 1.47)] + [ring((0, 0, 1.52), .085, .065, 22)])
for i, (z0, z1) in enumerate(((1.12, 1.2), (1.19, 1.27), (1.26, 1.35), (1.34, 1.45))):
    k = 1.12 + .01 * i
    arc = lambda z: [V(p.x, p.y, z) for p in [V(math.cos(a) * (.14 + .05 * math.exp(-((z - 1.38) / .13) ** 2)) * k, math.sin(a) * (.10 + .028 * math.exp(-((z - 1.33) / .12) ** 2)) * k, 0) for a in [math.radians(-90 - 118 + 236 * j / 20) for j in range(21)]]]
    loft(part('do_band', M['armor'], tw), [arc(z0), arc(z1)], closed=False)
    tube(part('do_lace', M['red'], tw), arc(z0 + .004), .005, 4)
plate(part('do_collar', M['armor'], tw), [(.13, -.115, 1.52), (-.13, -.115, 1.52), (-.15, -.14, 1.44), (.15, -.14, 1.44)], .012, 3, .02, V(0, -1, .2))
crystal(part('do_emblem', M['glow'], 'chest'), V(.0, -.175, 1.27), V(.0, -.175, 1.37), .022, 4, .6)
for sx in (-1, 1):
    tube(part('do_bolt', M['glow'], 'chest'), [V(.02 * sx, -.172, 1.36), V(.07 * sx, -.168, 1.31), V(.05 * sx, -.17, 1.28), V(.10 * sx, -.16, 1.22)], .0045, 4)
# back plate
plate(part('back_plate', M['armor'], tw), [(-.15, .135, 1.47), (.15, .135, 1.47), (.13, .125, 1.18), (-.13, .125, 1.18)], .012, 3, .02, V(0, 1, 0))

# obi sash, knot, tassels and saya (scabbard)
loft(part('obi', M['under'], 'hips'), [ring((0, 0, z), .165, .125, 24) for z in (.95, 1.06)])
for ph in (0, math.pi):  # twisted red rope belt
    rope = []
    for i in range(97):
        a = TAU * i / 96
        tw_ = 22 * a + ph
        rope.append(V(math.cos(a) * (.172 + .009 * math.cos(tw_)), math.sin(a) * (.132 + .009 * math.cos(tw_)), 1.0 + .009 * math.sin(tw_)))
    tube(part('rope', M['red'], 'hips'), rope, .0105, 6)
kn = V(.07, -.15, .985)
ellipsoid(part('rope_knot', M['red'], 'hips'), kn, (.03, .022, .03), 12, 8)
for sx in (-1, 1):
    ellipsoid(part('rope_bow', M['red'], 'hips'), kn + V(.045 * sx, -.004, .012), (.045, .016, .028), 12, 8)
tw2 = skirt_weights(1.0, .5, follow=.55)
for i, (dx, ln) in enumerate(((-.012, .40), (.016, .34))):
    p0 = kn + V(dx, -.012, -.02)
    path = [p0, p0 + V(dx * .5, -.02, -.12), p0 + V(dx, -.03, -ln * .75), p0 + V(dx, -.03, -ln * .85), p0 + V(dx, -.03, -ln)]
    tube(part('tassel', M['red'], tw2), path, [.008, .008, .009, .022, .026], 8)
    torus(part('tassel_cap', M['gold'], tw2), path[2] + V(0, 0, .005), .012, .005, 12, 4)
# hakama aprons (front and back) carrying the grey cloud/dragon pattern
def apron_w(co):
    t = max(0.0, min(1.0, (.95 - co.z) / .75))
    return {'hips': 1 - .6 * t, 'thigh.L': .3 * t, 'thigh.R': .3 * t}


plate(part('apron', M['hakama'], apron_w), [(.15, -.145, .97), (-.15, -.145, .97), (-.19, -.2, .2), (.19, -.2, .2)], .01, 6, .02, V(0, -1, -.05))
plate(part('apron_back', M['hakama'], apron_w), [(-.15, .14, .97), (.15, .14, .97), (.2, .2, .16), (-.2, .2, .16)], .01, 6, .02, V(0, 1, -.05))
for sy, (pa, pb) in ((-1, ((.19, -.2, .2), (-.19, -.2, .2))), (1, ((.2, .2, .16), (-.2, .2, .16)))):
    tube(part('apron_hem', M['red'], apron_w), [V(*pa) + V(0, .006 * sy, .01), V(*pb) + V(0, .006 * sy, .01)], .006, 5)
saya = [V(.17, -.30, 1.06), V(.19, -.05, .98), V(.21, .25, .88), V(.24, .56, .76)]
tube(part('saya', M['dark'], 'hips'), saya, [.022, .024, .023, .02], 8, flat=.55)
for t in (.15, .5, .85):
    p = saya[0].lerp(saya[-1], t)
    torus(part('saya_band', M['red'], 'hips'), p, .026, .005, 12, 4, axis='Y')
crystal(part('saya_tip', M['gold'], 'hips'), saya[-1], saya[-1] + V(.01, .04, -.015), .02, 6)

# kusazuri (armored tassets): seven panels of three overlapping plates
skw = skirt_weights(.96, .55, follow=.85)
for i in range(7):
    a = math.radians(-90 - 120 + 240 * i / 6)
    if abs(math.degrees(a) + 90) < 20:
        continue
    c, s_ = math.cos(a), math.sin(a)
    tang = V(-s_, c, 0) * .065
    for j in range(3):
        z0 = .95 - .11 * j
        r0, r1 = .19 + .025 * j, .21 + .03 * j
        top = V(c * r0, s_ * r0 * .78, z0)
        bot = V(c * r1, s_ * r1 * .78, z0 - .13)
        plate(part('kusazuri', M['armor'] if j % 2 == 0 else M['dark'], skw), [top + tang, top - tang, bot - tang * 1.1, bot + tang * 1.1], .01, 2, .01, V(c, s_, 0))
        tube(part('kusazuri_cord', M['red'], skw), [top + tang + V(0, 0, -.01), top - tang + V(0, 0, -.01)], .004, 4)

# shoulders (sode), sleeves, kote, gloves
for s, k in (('L', 1), ('R', -1)):
    sw = blend_z([(f'upper_arm.{s}', 1.32), (f'shoulder.{s}', 1.5)])
    for j in range(3):
        z0 = 1.50 - .07 * j
        x0, x1 = .15 + .035 * j, .30 + .04 * j
        plate(part('sode', M['armor'] if j != 1 else M['dark'], sw), [(x0 * k, -.1, z0), (x0 * k, .1, z0), (x1 * k, .11, z0 - .12), (x1 * k, -.11, z0 - .12)], .012, 3, .015, V(k, 0, .6))
        tube(part('sode_lace', M['red'], sw), [V(x1 * k - .005 * k, -.11, z0 - .118), V(x1 * k - .005 * k, .11, z0 - .118)], .005, 4)
    ua, fa, hd = bones[f'upper_arm.{s}'], bones[f'forearm.{s}'], bones[f'hand.{s}']
    tube(part('sleeve', M['under'], f'upper_arm.{s}'), [ua.head_local, ua.head_local.lerp(ua.tail_local, .5), ua.tail_local], [.062, .066, .056], 12)
    ellipsoid(part('elbow', M['dark'], f'forearm.{s}'), fa.head_local, (.05, .05, .05), 12, 8)
    tube(part('kote', M['dark'], f'forearm.{s}'), [fa.head_local, fa.tail_local], [.05, .04], 12)
    for t in (.25, .55, .85):
        p0 = fa.head_local.lerp(fa.tail_local, t)
        torus(part('kote_ring', M['armor'], f'forearm.{s}'), p0, .05 - .01 * t, .008, 14, 4, axis='Z')
    hdir = (hd.tail_local - hd.head_local).normalized()
    side_ax = V(0, 1, 0)
    palm_n = hdir.cross(side_ax).normalized()
    pc = hd.head_local + hdir * .035
    ellipsoid(part('glove', M['dark'], f'hand.{s}'), pc, (.03, .023, .042), 12, 8)
    for f in range(4):
        base = pc + hdir * .035 + side_ax * (-.024 + .016 * f)
        L = .055 - .008 * abs(f - 1.3)
        tube(part('finger', M['dark'], f'hand.{s}'), [base, base + hdir * L * .5 + palm_n * .01 * k, base + hdir * L + palm_n * .024 * k], [.009, .008, .0065], 6)
    tb = pc - side_ax * .028
    tube(part('thumb', M['dark'], f'hand.{s}'), [tb, tb - side_ax * .02 + hdir * .02, tb - side_ax * .028 + hdir * .045], [.01, .009, .007], 6)

# legs: flared hakama, suneate shin guards, tabi boots
for s, k in (('L', 1), ('R', -1)):
    th, sh, ft = bones[f'thigh.{s}'], bones[f'shin.{s}'], bones[f'foot.{s}']
    lw = blend_z([(f'shin.{s}', .3), (f'thigh.{s}', .62), ('hips', 1.02)])
    path = [th.head_local + V(0, 0, .04), th.head_local.lerp(th.tail_local, .5), th.tail_local, sh.head_local.lerp(sh.tail_local, .5), sh.tail_local + V(0, 0, .02)]
    tube(part('hakama', M['hakama'], lw), path, [.11, .11, .1, .11, .12], 16, caps=False)
    plate(part('haidate', M['armor'], f'thigh.{s}'), [th.head_local + V(.06 * k, -.12, -.05), th.head_local + V(-.03 * k, -.12, -.05), th.tail_local + V(-.03 * k, -.11, .1), th.tail_local + V(.07 * k, -.11, .1)], .01, 3, .02, V(0, -1, 0))
    plate(part('suneate', M['armor'], f'shin.{s}'), [sh.head_local + V(.05, -.06, -.06), sh.head_local + V(-.05, -.06, -.06), sh.tail_local + V(-.045, -.065, .12), sh.tail_local + V(.045, -.065, .12)], .01, 3, .025, V(0, -1, 0))
    for xe in (.05, -.05):
        tube(part('suneate_trim', M['red'], f'shin.{s}'), [sh.head_local + V(xe, -.064, -.06), sh.tail_local + V(xe * .9, -.07, .12)], .0055, 5)
    tube(part('suneate_glow', M['glow'], f'shin.{s}'), [sh.head_local + V(0, -.075, -.08), sh.tail_local + V(0, -.085, .14)], .004, 4)
    tube(part('ankle', M['dark'], f'shin.{s}'), [sh.tail_local + V(0, 0, .1), sh.tail_local + V(0, 0, -.03)], .05, 10)
    fp = [ft.head_local + V(0, .03, -.02), ft.head_local.lerp(ft.tail_local, .45) + V(0, 0, -.02), ft.tail_local + V(0, -.04, -.005)]
    tube(part('tabi', M['dark'], f'foot.{s}'), fp, [.05, .047, .028], 12, flat=.7)
    tube(part('sandal_strap', M['red'], f'foot.{s}'), [fp[1] + V(.045, 0, .0), fp[1] + V(0, -.01, .045), fp[1] + V(-.045, 0, 0)], .006, 4)

# katana: tsuka (wrapped grip), tsuba, energy blade with steel spine
G = V(-.58, -.04, .93)
ax = V(0, -1, 0)
tube(part('tsuka', M['dark'], 'weapon'), [G - ax * .17, G + ax * .055], [.017, .016], 8, flat=.8)
for i in range(6):
    crystal(part('tsuka_wrap', M['red'], 'weapon'), G + ax * (-.15 + .035 * i) + V(0, 0, -.017), G + ax * (-.15 + .035 * i) + V(0, 0, .017), .009, 4)
torus(part('tsuba', M['gold'], 'weapon'), G + ax * .065, .045, .01, 24, 6, axis='Y')
tube(part('tsuba_disc', M['dark'], 'weapon'), [G + ax * .058, G + ax * .072], .042, 12)
tube(part('habaki', M['gold'], 'weapon'), [G + ax * .072, G + ax * .1], .014, 6, flat=.6)
blade_pts = [G + ax * (.1 + .9 * t) + V(0, 0, .05 * t * t) for t in (0, .25, .5, .75, .95, 1)]
tube(part('blade_glow', M['glow'], 'weapon'), blade_pts, [.012, .012, .011, .01, .006, .001], 6, flat=2.6)
tube(part('blade_spine', M['steel'], 'weapon'), [p + V(0, 0, .022) for p in blade_pts[:-1]], [.006, .006, .0055, .005, .002], 5, flat=.6)
crystal(part('pommel', M['gold'], 'weapon'), G - ax * .17, G - ax * .2, .02, 6, .2)

body = finalize_mesh('RaijinKade', rig, parts)

# ---------------------------------------------------------- Ascendant: Thunder Sovereign
parts = []
for sx in (-1, 1):
    tube(part('asc_crest', M['storm'], 'head'), [HC + V(.06 * sx, -.1, .1), HC + V(.12 * sx, -.06, .2), HC + V(.17 * sx, .02, .3), HC + V(.2 * sx, .1, .38)], [.012, .01, .006, .001], 6, flat=.4)
c = V(0, .22, 1.45)
pts = []
for i in range(49):
    a = TAU * i / 48
    r = .42 + (.05 if i % 2 else -.03)
    pts.append(c + V(math.cos(a) * r, 0, math.sin(a) * r))
tube(part('asc_ring', M['storm'], 'chest'), pts, .009, 5)
for i in range(8):
    a = TAU * i / 8 + .2
    d = V(math.cos(a), 0, math.sin(a))
    tube(part('asc_bolt', M['storm'], 'chest'), [c + d * .48, c + d * .56 + V(.03, 0, .02), c + d * .62 - V(.02, 0, .02), c + d * .72], [.008, .007, .005, .001], 4)
for z0 in (1.2, 1.36):
    arc = [V(math.cos(a) * .2, math.sin(a) * .15, z0) for a in [math.radians(-90 - 100 + 200 * j / 16) for j in range(17)]]
    tube(part('asc_do_glow', M['storm'], tw), arc, .006, 4)
for s, k in (('L', 1), ('R', -1)):
    fa = bones[f'forearm.{s}']
    zig = [fa.head_local.lerp(fa.tail_local, t) + V(.06 * k * math.cos(t * 18), .06 * math.sin(t * 18), 0) for t in [i / 12 for i in range(13)]]
    tube(part('asc_arc', M['storm'], f'forearm.{s}'), zig, .005, 4)
    plate(part('asc_sode_veil', M['storm_veil'], f'shoulder.{s}'), [(.18 * k, -.12, 1.56), (.18 * k, .12, 1.56), (.42 * k, .14, 1.3), (.42 * k, -.14, 1.3)], .004, 3, .03, V(k, 0, .6))
ext = [G + ax * (.1 + 1.25 * t) + V(0, 0, .07 * t * t) for t in (0, .3, .6, .85, 1)]
tube(part('asc_blade', M['storm_veil'], 'weapon'), ext, [.03, .03, .026, .016, .001], 6, flat=2.2)
asc = finalize_mesh('RaijinKade_Ascendant', rig, parts)
asc['nexus_role'] = 'ascendant'

# ---------------------------------------------------------- animation
import anim_raijin
ACT = anim_raijin.add_actions(rig)
push_actions_to_nla(rig)
rig['nexus_fighter'] = 'raijin-kade'
rig['nexus_actions'] = ','.join(a.name for a in ACT)
bpy.context.scene.frame_set(0)
print('RAIJIN tris', stats([body, asc]), 'body', stats([body]), 'actions', len(ACT))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'raijin-kade.blend'))
export_glb(os.path.join(OUT, 'raijin-kade.glb'), [rig, body, asc])
print('EXPORTED')
