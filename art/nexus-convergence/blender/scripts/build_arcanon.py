"""Build ARCANON, Arcane Battle Wizard: mesh, rig, weights, staff, artifacts, Ascendant parts, actions.

blender -b --python build_arcanon.py -- <out_dir>
Original Architect Industries asset; procedural modeling and texturing in Blender via bpy/numpy.
Visual target: the owner's Nexus Fighters roster concept (deep violet and gold battle wizard,
swept silver hair, open coat with split tails, ivory tabard, glowing astral veils, crescent staff).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import numpy as np
from mathutils import Vector, Matrix
from nxlib import *
from nxtex import (pbr_set, fabric, filigree, strands, runes, face_sheet, image, tex_material,
                   normal_from_height, grid, smooth, fbm)
import nxanim as A

OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/nx')
os.makedirs(OUT, exist_ok=True)
reset_scene()

# ------------------------------------------------------------------ materials (textures generated here)
T = 512
VIOLET = (.33, .13, .66)
M = dict(
    robe=pbr_set('ARC_Robe_Violet', T, fabric, .05, 11, 0, .6, .8, threads=22, base=VIOLET),
    robe_in=pbr_set('ARC_Robe_Midnight', T, fabric, .04, 12, 0, .7, .8, threads=26, base=(.11, .09, .22)),
    gold=pbr_set('ARC_Gold', T, filigree, .07, 13, 1, .28, 1.2, base=(1.0, .78, .38)),
    ivory=pbr_set('ARC_Lining_Ivory', T, fabric, .04, 14, 0, .65, .6, threads=30, base=(.93, .90, .86)),
    leather=pbr_set('ARC_Leather', T, fabric, .03, 15, 0, .72, 1.0, threads=70, base=(.24, .15, .2), var=.35),
    hair=pbr_set('ARC_Hair_Silver', T, strands, (.09, .35), 16, .05, .36, .8, base=(.90, .90, .96), tip=(1, 1, 1)),
    skin=material('ARC_Skin', (.82, .58, .47), 0, .5),
    shaft=pbr_set('ARC_Staff_Ebony', T, filigree, .09, 17, .3, .35, .8, base=(.10, .08, .14), deep=.3),
    rune=material('ARC_Rune_Glow', (.55, .32, 1.0), 0, .3, (.62, .38, 1.0), 2),
    rune_soft=material('ARC_Rune_Inlay', (.4, .2, .85), 0, .3, (.5, .28, 1.0), .8),
    crystal=material('ARC_Crystal_Blue', (.35, .65, 1.0), 0, .1, (.4, .7, 1.0), 4),
    eye=material('ARC_Eye', (.30, .18, .55), 0, .15, (.65, .45, 1.0), 1.5),
    astral=material('ARC_Astral_Veil', (.45, .25, 1.0), 0, .2, (.55, .35, 1.0), 5, alpha=.6),
)
# face sheet (lat-long) for the sculpted head
fc, _ = face_sheet(512, skin=(.95, .79, .68), brow=(.62, .62, .70), iris=(.55, .42, .95), lips=(.80, .52, .50), seed=21)
M['face'] = tex_material('ARC_Face', image('ARC_Face_col', fc), tile=(1, 1), rough=.5)
# ivory tabard: gold border, chevron runes and violet diamond emblems (non-tiling, mapped to the panel)
u, v = grid(256, 1024)
cloth, ch = fabric(256, 40, (.94, .91, .86), 31, .12, .85)
cloth = np.tile(cloth, (4, 1, 1))
gold_c = np.array((.95, .72, .32))
au = np.abs(u - .5)
border = ((np.abs(au - .43) < .018) | (np.abs(au - .37) < .009)).astype(float)
chev = np.abs(np.modf(v * 7 + au * 1.4)[0] - .5)
chev_m = ((chev > .47) & (au < .30)).astype(float)
for vc, s in ((.22, 1.0), (.5, .7), (.78, .7)):
    d = au / (.24 * s) + np.abs(v - vc) / (.075 * s)
    chev_m *= (d > 1.25)
    cloth = np.where((d < 1)[..., None], np.array((.36, .16, .70)) * (.8 + .3 * (1 - d))[..., None], cloth)
    border = np.maximum(border, ((d > 1) & (d < 1.18)).astype(float))
lines = np.clip(border + chev_m, 0, 1)
tab = cloth * (1 - lines[..., None]) + gold_c * lines[..., None]
M['white'] = tex_material('ARC_Tabard', image('ARC_Tabard_col', tab), image('ARC_Tabard_nrm', normal_from_height(lines * .8 + np.tile(ch, (4, 1)) * .2, 2), colorspace='Non-Color'),
                          tile=(.15, .72), rough=.55)
# astral veil cape: translucent violet with glowing rune circles
rc, ra = runes(512, 41, cells=2)
vc_ = np.array((.42, .22, .95))[None, None, :] * (.75 + .25 * fbm(512, 3, 42, 3)[..., None])
veil_col = vc_ * (1 - ra[..., None]) + np.array((.85, .7, 1.0)) * ra[..., None]
veil_a = .38 + .55 * ra
emit = np.array((.55, .3, 1.0))[None, None, :] * (.12 + ra[..., None])
M['cape'] = tex_material('ARC_Astral_Cape_Veil', image('ARC_Cape_col', veil_col, veil_a), tile=(.55, .55),
                         emit_img=image('ARC_Cape_emit', emit), strength=3.0, alpha_img=True, rough=.35)
cc_, ca_ = runes(256, 43, cells=1)
card_col = np.array((.08, .05, .18)) * (1 - ca_[..., None]) + np.array((.8, .6, 1.0)) * ca_[..., None]
M['card'] = tex_material('ARC_Rune_Card', image('ARC_Card_col', card_col), tile=(.12, .12),
                         emit_img=image('ARC_Card_emit', np.array((.6, .35, 1.0)) * ca_[..., None] + .04), strength=5.0, rough=.3)

# ------------------------------------------------------------------ rig
extra = {
    'cape1': ((0, .15, 1.44), (0, .22, 1.00), 'chest', False),
    'cape2': ((0, .22, 1.00), (0, .30, .55), 'cape1', True),
    'cape3': ((0, .30, .55), (0, .36, .12), 'cape2', True),
    'weapon': ((-.58, -.04, .93), (-.58, -.04, 1.33), 'hand.R', False),
    'artifact1': ((.55, .10, 1.72), (.55, .10, 1.80), 'hips', False),
    'artifact2': ((-.48, .22, 1.95), (-.48, .22, 2.03), 'hips', False),
    'artifact3': ((.34, .30, 2.14), (.34, .30, 2.22), 'hips', False),
}
rig = build_armature('Arcanon', extra)
bones = {b.name: b for b in rig.data.bones}
parts = []


def part(name, mat, w):
    p = Part(name, mat, w)
    parts.append(p)
    return p.bm


def circle(c, axis, r, n=24, a0=0.0, a1=TAU, close=True):
    axis = Vector(axis).normalized()
    ref = V(0, 0, 1) if abs(axis.z) < .9 else V(1, 0, 0)
    n1 = axis.cross(ref).normalized()
    n2 = axis.cross(n1)
    cnt = n if close else n + 1
    pts = [Vector(c) + (n1 * math.cos(a0 + (a1 - a0) * i / n) + n2 * math.sin(a0 + (a1 - a0) * i / n)) * r for i in range(cnt)]
    return pts + [pts[0]] if close else pts


def g(x, s=1.0):
    return math.exp(-(x / s) ** 2)


# ------------------------------------------------------------------ head & face
HC = V(0, -.012, 1.70)
HR = V(.083, .099, .116)


def face(u):
    front = max(0.0, -u.y)
    off = V(0, 0, 0)
    if u.z < 0:
        k = -u.z
        off.x -= u.x * .03 * k ** 1.3
        off.y += .014 * max(0.0, u.y) * k
        off.y -= .014 * front * max(0.0, min(1.0, (k - .5) / .3))
    off.y -= .016 * g(u.z - .25, .07) * front ** 2 * (1 - .3 * abs(u.x))
    nz = max(0.0, min(1.0, (.22 - u.z) / .52))
    prof = nz ** 1.4 if u.z > -.30 else g(u.z + .30, .045)
    off.y -= .048 * g(u.x, .085) * prof * front ** 4
    for sx in (-1, 1):
        off.y += .017 * g(u.x - .36 * sx, .13) * g(u.z - .10, .085) * front
        cheek = g(u.x - .55 * sx, .16) * g(u.z + .04, .12) * front
        off.x += .007 * sx * cheek
        off.y -= .006 * cheek
        off.y += .005 * g(u.x - .48 * sx, .14) * g(u.z + .36, .12) * front
    off.y -= .009 * g(u.x, .16) * g(u.z + .56, .06) * front ** 2
    off.y += .003 * g(u.x, .15) * g(u.z + .565, .012) * front ** 2
    off.y -= .011 * g(u.x, .22) * g(u.z + .84, .1) * front
    if u.z > .3:
        off.y += .008 * max(0, u.y)
    return off


def head_uv(co):
    d = co - HC
    d = V(d.x / HR.x, d.y / HR.y, d.z / HR.z).normalized()
    return (.5 + math.atan2(d.x, -d.y) / TAU, .5 + math.asin(max(-1, min(1, d.z))) / math.pi)


ellipsoid(part('head', M['face'], 'head'), HC, tuple(HR), 48, 32, face)
parts[-1].uv_fn = head_uv
for sx in (-1, 1):
    ellipsoid(part('ear', M['skin'], 'head'), HC + V(.084 * sx, .005, -.005), (.012, .022, .032), 10, 6,
              lambda u, sx=sx: V(0, .006 * max(0, u.y), .01 * max(0, u.z)))
tube(part('neck', M['skin'], blend_z([('neck', 1.5), ('head', 1.62)])), [V(0, .005, 1.46), V(0, 0, 1.56), V(0, -.008, 1.64)], [.054, .049, .046], 16)

# hair: voluminous swept-back silver mane built from tapered, flattened clumps


def sph(az, el, r=1.0):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e) * HR.x, -math.cos(a) * math.cos(e) * HR.y, math.sin(e) * HR.z) * r


hair_w = blend_z([('neck', 1.55), ('head', 1.66)])


def clump(az0, el0, az1, el1, lift=.22, drop=.0, width=.032, wave=.012, seed=0.0, steps=8):
    pts, rad = [], []
    for i in range(steps):
        t = i / (steps - 1)
        az = az0 + (az1 - az0) * t
        el = el0 + (el1 - el0) * t
        r = 1.03 + lift * math.sin(math.pi * min(1.0, t * 1.25)) * (1 - .4 * t)
        p = HC + sph(az, el, r)
        p.z -= drop * t * t
        p.x += wave * math.sin(t * 7 + seed) * t
        pts.append(p)
        rad.append(width * (0.75 + .5 * math.sin(math.pi * min(1, t * 1.6 + .1))) * (1 - t) ** .7 + .002)
    tube(part('hair', M['hair'], hair_w), pts, rad, 8, flat=.42)


ellipsoid(part('hair_cap', M['hair'], 'head'), HC + V(0, .004, .006), (HR.x * 1.04, HR.y * 1.05, HR.z * 1.04), 28, 18,
          lambda u: 1.0 if (u.z > .38 - .55 * max(0, u.y) or u.y > .25) else .86)
for i, az in enumerate((-70, -48, -26, -8, 8, 26, 48, 70)):  # hairline: lift then sweep back over the crown
    clump(az * .9, 38 + 8 * (abs(az) < 30), az * 1.25, 198, lift=.46 - .003 * abs(az), drop=.07, width=.04, seed=i)
for i, az in enumerate((-60, -30, 0, 30, 60)):  # crown layer
    clump(az, 80, az * 1.6, 212, lift=.24, drop=.1, width=.038, seed=i + 3)
for s in (-1, 1):  # sides and nape, swept back and down
    for j, az in enumerate((92, 118, 142, 165)):
        clump(az * s, 26 + 6 * j, (az + 30) * s, -38 - 6 * j, lift=.16, drop=.04, width=.034, seed=j * s)
    clump(40 * s, 46, 74 * s, -40, lift=.12, drop=.02, width=.016, wave=.004, seed=1.5 * s)  # face-framing lock
    clump(18 * s, 50, 44 * s, 8, lift=.2, drop=.0, width=.014, wave=.006, seed=2.5 * s)  # loose forelock

# ------------------------------------------------------------------ torso, collar, chest
tw = blend_z([('hips', 1.0), ('spine', 1.2), ('chest', 1.38), ('neck', 1.56)])


def torso_ring(z, k=1.0, n=24):
    rx = (.142 + .055 * g(z - 1.38, .12) + .01 * (z < 1.05)) * k
    ry = (.104 + .026 * g(z - 1.33, .12)) * k
    return ring((0, 0, z), rx, ry, n)


loft(part('torso', M['robe_in'], tw), [torso_ring(z) for z in (.92, 1.0, 1.1, 1.2, 1.3, 1.4, 1.47)] + [ring((0, 0, 1.52), .09, .07, 24)])
plate(part('chestplate', M['gold'], tw), [(.14, -.13, 1.48), (-.14, -.13, 1.48), (-.10, -.142, 1.25), (.10, -.142, 1.25)], .016, 5, .03, V(0, -1, .1))
plate(part('chestplate2', M['robe'], tw), [(.095, -.152, 1.42), (-.095, -.152, 1.42), (-.055, -.16, 1.29), (.055, -.16, 1.29)], .008, 4, .02, V(0, -1, .1))
loft(part('cravat', M['robe'], blend_z([('chest', 1.46), ('neck', 1.56)])), [ring((0, .008, 1.455), .105, .085, 20), ring((0, .006, 1.51), .074, .066, 20), ring((0, .004, 1.565), .062, .058, 20)], False, False)
tube(part('cravat_trim', M['gold'], 'neck'), ring((0, .004, 1.565), .064, .06, 20) + [ring((0, .004, 1.565), .064, .06, 20)[0]], .006, 5)
crystal(part('cravat_gem', M['crystal'], 'chest'), V(0, -.09, 1.47), V(0, -.098, 1.51), .014, 4)
crystal(part('sigil', M['rune'], 'chest'), V(0, -.172, 1.30), V(0, -.172, 1.42), .026, 4, .5)
# tall flared collar standing up behind the head
coll = []
for z, r in ((1.46, .12), (1.55, .145), (1.63, .175), (1.70, .2)):
    coll.append([V(math.cos(a) * r, math.sin(a) * r * .88 + .03 + .02 * (z - 1.46), z) for a in [math.radians(-22 + 224 * i / 19) for i in range(20)]])
cw_ = blend_z([('chest', 1.45), ('neck', 1.62)])
loft(part('collar', M['robe'], cw_), coll, closed=False)
tube(part('collar_trim', M['gold'], cw_), coll[-1], .009, 6)
for side in (0, -1):
    tube(part('collar_edge', M['gold'], cw_), [r[side] for r in coll], .008, 6)
tube(part('collar_glow', M['rune'], cw_), [p.lerp(q, .5) + V(0, .004, 0) for p, q in zip(coll[-2][2:-2], coll[-1][2:-2])], .004, 4)


# open coat: fitted bodice + six split tails that flare and end in points
def coat_w(co):
    if co.z > 1.0:
        return tw(co)
    return skirt_weights(1.0, .15, follow=.8)(co)


bod = []
for z in (1.47, 1.40, 1.30, 1.20, 1.10, 1.00, .94):
    gap = math.radians(16 + 24 * max(0, (1.36 - z) / .42))
    r0 = torso_ring(z, 1.12)
    rx = max(p.x for p in r0)
    ry = max(p.y for p in r0)
    bod.append([V(math.cos(a) * rx, math.sin(a) * ry + .01, z) for a in [-math.pi / 2 + gap + (TAU - 2 * gap) * i / 30 for i in range(31)]])
loft(part('coat', M['robe'], coat_w), bod, closed=False)
for side in (0, -1):
    tube(part('coat_edge', M['gold'], coat_w), [r[side] for r in bod], .012, 6)
    tube(part('coat_edge_glow', M['rune'], coat_w), [r[side + (3 if side == 0 else -3)] + V(0, -.004, 0) for r in bod], .0035, 4)
PANELS = [(-66, -12, .34), (-18, 42, .20), (36, 92, .12), (88, 144, .12), (138, 198, .20), (192, 246, .34)]
for pi_, (a0, a1, zb) in enumerate(PANELS):
    K, NI = 9, 9
    grid_ = []
    lift = 1.035 if pi_ % 2 else 1.0
    for k in range(K + 1):
        t = k / K
        row = []
        for i in range(NI + 1):
            s = -1 + 2 * i / NI
            a = math.radians(a0 + (a1 - a0) * i / NI)
            zbot = zb + .11 * abs(s) * (1 if zb < .3 else .6)
            z = .985 + (zbot - .985) * t
            tt = max(0.0, (1.0 - z) / .86)
            rx = (.196 + .19 * tt ** 1.4 + .05 * tt) * lift * (1 + .05 * math.cos(s * math.pi / 2) * tt)
            ry = (.15 + .12 * tt) * lift * (1 + .05 * math.cos(s * math.pi / 2) * tt)
            row.append(V(math.cos(a) * rx, math.sin(a) * ry + .015, z))
        grid_.append(row)
    loft(part('coat_tail', M['robe'], coat_w), grid_, closed=False)
    tube(part('coat_tail_hem', M['gold'], coat_w), grid_[-1], .011, 6)
    for side in (0, -1):
        tube(part('coat_tail_edge', M['gold'], coat_w), [r[side] for r in grid_], .01, 6)
    glow = [r[1] * .5 + r[2] * .5 for r in grid_[1:]] + list(grid_[-2][2:-1]) + [r[-2] * .5 + r[-3] * .5 for r in reversed(grid_[1:])]
    tube(part('coat_tail_runes', M['rune'], coat_w), [V(p.x * 1.01, p.y * 1.01, p.z) for p in glow], .0035, 4)

# belt, buckle, vials, pouch
loft(part('belt', M['leather'], 'hips'), [ring((0, 0, z), .172, .13, 28) for z in (.94, 1.03)])
for z in (.945, 1.025):
    tube(part('belt_trim', M['gold'], 'hips'), ring((0, 0, z), .175, .133, 28) + [ring((0, 0, z), .175, .133, 28)[0]], .005, 5)
box(part('buckle', M['gold'], 'hips'), V(0, -.137, .985), V(.085, .02, .075), .008)
crystal(part('buckle_gem', M['crystal'], 'hips'), V(0, -.152, .965), V(0, -.152, 1.005), .02, 4)
for i, x in enumerate((.10, .128, .155)):
    y = -.11 + i * .03
    tube(part('vial', M['rune'], 'hips'), [V(x, y, .89), V(x, y, .985)], .015, 10)
    tube(part('vial_cap', M['gold'], 'hips'), [V(x, y, .985), V(x, y, 1.01)], .017, 10)
box(part('pouch', M['leather'], 'hips'), V(-.15, -.06, .92), V(.055, .06, .075), .012)


def tabard_w(co):
    t = max(0.0, min(1.0, (.95 - co.z) / .75))
    return {'hips': 1 - .6 * t, 'thigh.L': .3 * t, 'thigh.R': .3 * t}


plate(part('tabard', M['white'], tabard_w), [(.075, -.147, .94), (-.075, -.147, .94), (-.09, -.2, .22), (.09, -.2, .22)], .01, 6, .012, V(0, -1, -.05))
for x0, x1 in ((.077, .092), (-.077, -.092)):
    tube(part('tabard_trim', M['gold'], tabard_w), [V(x0, -.154, .94), V(x1, -.207, .22)], .008, 6)
for z in (.78, .58, .38):
    y = -.158 - (.94 - z) * .075
    crystal(part('tabard_rune', M['rune'], tabard_w), V(0, y, z - .035), V(0, y, z + .035), .02, 4, .5)

# shoulders: big layered pauldrons with upturned gold edges and crystal studs
for s, k in (('L', 1), ('R', -1)):
    sw = blend_z([(f'upper_arm.{s}', 1.36), (f'shoulder.{s}', 1.5)])
    for j, (dx, dz, r, mat) in enumerate(((.19, 1.485, .92, 'gold'), (.22, 1.44, .84, 'robe'), (.245, 1.395, .76, 'gold'), (.265, 1.35, .68, 'robe'))):
        ellipsoid(part('pauldron', M[mat], sw), V(dx * k, .0, dz), (.11 * r, .135 * r, .062 * r), 24, 12,
                  lambda u, k=k: V(.012 * k * max(0, u.x * k) ** 2, 0, -.035 * max(0, -u.z) + .03 * max(0, u.x * k) ** 3))
        if mat == 'robe':
            edge = [V(dx * k, 0, dz) + V(math.cos(a) * .112 * r, math.sin(a) * .136 * r, -.004) for a in [TAU * i / 28 for i in range(29)]]
            tube(part('pauldron_trim', M['gold'], sw), edge, .007, 5)
    crystal(part('pauldron_gem', M['crystal'], f'shoulder.{s}'), V(.2 * k, -.085, 1.5), V(.2 * k, -.12, 1.545), .017, 4)
    crystal(part('pauldron_spike', M['gold'], f'shoulder.{s}'), V(.27 * k, .0, 1.5), V(.36 * k, .02, 1.62), .022, 4)
    ua, fa, hd = bones[f'upper_arm.{s}'], bones[f'forearm.{s}'], bones[f'hand.{s}']
    fdir = (fa.tail_local - fa.head_local).normalized()
    tube(part('sleeve_up', M['robe'], f'upper_arm.{s}'), [ua.head_local, ua.head_local.lerp(ua.tail_local, .5), ua.tail_local], [.072, .074, .068], 16)
    tube(part('elbow', M['robe'], f'forearm.{s}'), [ua.tail_local - (ua.tail_local - ua.head_local).normalized() * .03, fa.head_local + fdir * .04], .068, 14)
    bell_end = fa.tail_local + fdir * .03
    tube(part('sleeve_lo', M['robe'], f'forearm.{s}'), [fa.head_local, fa.head_local.lerp(fa.tail_local, .45), fa.head_local.lerp(fa.tail_local, .8), bell_end], [.066, .076, .095, .112], 20, caps=False)
    tube(part('sleeve_lining', M['ivory'], f'forearm.{s}'), [fa.head_local.lerp(fa.tail_local, .55), bell_end - fdir * .004], [.07, .105], 20, caps=False)
    tube(part('sleeve_cuff', M['gold'], f'forearm.{s}'), circle(bell_end, fdir, .112, 28), .008, 6)
    tube(part('sleeve_cuff_glow', M['rune'], f'forearm.{s}'), circle(bell_end - fdir * .035, fdir, .097, 28), .004, 4)
    tube(part('bracer', M['gold'], f'forearm.{s}'), [fa.head_local.lerp(fa.tail_local, .6), fa.tail_local.lerp(fa.head_local, .04)], [.044, .041], 12)
    hdir = (hd.tail_local - hd.head_local).normalized()
    side_ax = V(0, 1, 0)
    palm_n = hdir.cross(side_ax).normalized()
    pc = hd.head_local + hdir * .035
    ellipsoid(part('palm', M['skin'], f'hand.{s}'), pc, (.03, .022, .042), 12, 8)
    for f in range(4):
        base = pc + hdir * .035 + side_ax * (-.024 + .016 * f)
        L = .056 - .008 * abs(f - 1.3)
        tube(part('finger', M['skin'], f'hand.{s}'), [base, base + hdir * L * .5 + palm_n * .006 * k, base + hdir * L + palm_n * .016 * k], [.0085, .0078, .0055], 6)
    tb = pc - side_ax * .028
    tube(part('thumb', M['skin'], f'hand.{s}'), [tb, tb - side_ax * .02 + hdir * .02, tb - side_ax * .028 + hdir * .045], [.01, .009, .0065], 6)

# legs: dark trousers, tall armoured boots with gold greaves
for s, k in (('L', 1), ('R', -1)):
    th, sh, ft = bones[f'thigh.{s}'], bones[f'shin.{s}'], bones[f'foot.{s}']
    tube(part('trouser', M['robe_in'], f'thigh.{s}'), [th.head_local + V(0, 0, .03), th.head_local.lerp(th.tail_local, .5), th.tail_local], [.092, .078, .062], 16)
    ellipsoid(part('knee', M['gold'], f'shin.{s}'), sh.head_local + V(0, -.048, .0), (.048, .032, .056), 14, 8, lambda u: V(0, -.01 * max(0, -u.y) * max(0, u.z), 0))
    tube(part('boot', M['leather'], f'shin.{s}'), [sh.head_local + V(0, 0, -.02), sh.head_local.lerp(sh.tail_local, .5), sh.tail_local + V(0, 0, -.03)], [.064, .058, .06], 16)
    tube(part('boot_cuff', M['gold'], f'shin.{s}'), circle(sh.head_local + V(0, 0, -.035), V(0, 0, 1), .066, 20), .008, 5)
    plate(part('greave', M['gold'], f'shin.{s}'), [sh.head_local + V(.048, -.054, -.05), sh.head_local + V(-.048, -.054, -.05), sh.tail_local + V(-.046, -.06, .05), sh.tail_local + V(.046, -.06, .05)], .01, 4, .024, V(0, -1, 0))
    crystal(part('greave_gem', M['rune'], f'shin.{s}'), sh.head_local.lerp(sh.tail_local, .35) + V(0, -.088, 0), sh.head_local.lerp(sh.tail_local, .35) + V(0, -.088, .05), .012, 4)
    fp = [ft.head_local + V(0, .035, -.02), ft.head_local.lerp(ft.tail_local, .45) + V(0, 0, -.02), ft.tail_local + V(0, -.045, -.005)]
    tube(part('foot', M['leather'], f'foot.{s}'), fp, [.058, .052, .03], 14, flat=.7)
    plate(part('foot_plate', M['gold'], f'foot.{s}'), [fp[1] + V(.037, 0, .032), fp[1] + V(-.037, 0, .032), fp[2] + V(-.02, -.012, .016), fp[2] + V(.02, -.012, .016)], .008, 3, .012, V(0, 0, 1))

# astral veil cape (translucent, glowing runes) plus two sweeping veil ribbons
cw = blend_z([('cape3', .3), ('cape2', .75), ('cape1', 1.2), ('chest', 1.45)])
grid_ = []
NZ, NX = 18, 16
for j in range(NZ + 1):
    vv = j / NZ
    z = 1.45 - 1.38 * vv
    hw = .21 + .4 * vv
    row = []
    for i in range(NX + 1):
        uu = -1 + 2 * i / NX
        y = .16 + .24 * vv - .12 * uu * uu * (0.4 + vv) + .035 * math.sin(uu * 7 + vv * 5) * vv
        zz = z - (.09 * abs(math.sin(uu * 7.5)) if j == NZ else 0)
        row.append(V(uu * hw, y, zz))
    grid_.append(row)
loft(part('cape', M['cape'], cw), [list(r) for r in grid_], closed=False)
tube(part('cape_hem_runes', M['rune'], cw), [p + V(0, .004, .02) for p in grid_[-2]], .006, 5)
tube(part('cape_clasp', M['gold'], 'chest'), [V(.17, -.02, 1.47), V(.12, .12, 1.47), V(-.12, .12, 1.47), V(-.17, -.02, 1.47)], .016, 8)
for k in (1, -1):
    path = [V(.19 * k, .04, 1.0), V(.42 * k, .16, .86), V(.66 * k, .3, .62), V(.72 * k, .44, .36), V(.55 * k, .62, .2), V(.3 * k, .78, .2)]
    width = [.05, .12, .18, .2, .16, .06]
    rings_ = []
    for p, wdt, (t_, n_, b_) in zip(path, width, frame_along(path)):
        up = V(0, 0, 1) - t_ * t_.z
        up = up.normalized() if up.length > 1e-4 else n_
        rings_.append([p + up * wdt * .5, p - up * wdt * .5])
    rw = blend_z([('cape3', .3), ('cape2', .7), ('hips', 1.0)])
    loft(part('veil_ribbon', M['cape'], rw), rings_, closed=False)
    tube(part('veil_ribbon_edge', M['rune'], rw), [r[0] for r in rings_], .004, 4)

# staff: ebony shaft, armillary head with crescent cradle, astral orb and crystal spear tip
gx, gy = -.58, -.04
O = V(gx, gy, 2.2)
tube(part('staff', M['shaft'], 'weapon'), [V(gx, gy, .02), V(gx, gy, 1.0), V(gx, gy, 2.06)], [.016, .019, .018], 12)
for z in (.30, .78, 1.08, 1.6, 1.98):
    torus(part('staff_ring', M['gold'], 'weapon'), V(gx, gy, z), .025, .008, 18, 6)
for z0 in (.4, 1.25, 1.7):
    tube(part('staff_rune', M['rune_soft'], 'weapon'), [V(gx, gy, z0), V(gx, gy, z0 + .08)], .0198, 10)
tube(part('staff_collar', M['gold'], 'weapon'), [V(gx, gy, 1.98), V(gx, gy, 2.06), V(gx, gy, 2.1)], [.024, .034, .012], 12)
tube(part('staff_ring_big', M['gold'], 'weapon'), circle(O, (0, 1, 0), .105, 40), .011, 7)
tube(part('staff_ring_cross', M['gold'], 'weapon'), circle(O, (1, 0, 0), .095, 36), .006, 6)
cres = circle(O + V(0, 0, -.01), (0, 1, 0), .175, 30, math.radians(190), math.radians(350), close=False)
cres = [cres[0] + V(0, 0, .14)] + cres + [cres[-1] + V(0, 0, .14)]
tube(part('staff_crescent', M['gold'], 'weapon'), cres, [.004, .008] + [.012 + .01 * math.sin(math.pi * i / (len(cres) - 5)) for i in range(len(cres) - 4)] + [.008, .004], 7, flat=.55)
for sx in (-1, 1):
    crystal(part('staff_horn_gem', M['crystal'], 'weapon'), cres[0 if sx < 0 else -1], cres[0 if sx < 0 else -1] + V(0, 0, .09), .014, 4)
ellipsoid(part('staff_orb', M['crystal'], 'weapon'), O, (.055, .055, .055), 16, 10)
crystal(part('staff_tip', M['crystal'], 'weapon'), O + V(0, 0, .1), O + V(0, 0, .46), .032, 4, .25)
for sx in (-1, 1):
    crystal(part('staff_fin', M['crystal'], 'weapon'), O + V(.03 * sx, 0, .14), O + V(.09 * sx, 0, .3), .012, 4, .3)
crystal(part('staff_foot', M['crystal'], 'weapon'), V(gx, gy, .06), V(gx, gy, -.16), .018, 4)
tube(part('staff_grip', M['leather'], 'weapon'), [V(gx, gy, .85), V(gx, gy, 1.02)], .022, 12)

# floating rune cards (diamond, glowing glyph face) and a crystal shard
for i, (bn, kind) in enumerate((('artifact1', 'card'), ('artifact2', 'gem'), ('artifact3', 'card'))):
    c = bones[bn].head_local
    if kind == 'card':
        dmd = [c + V(0, -.006, .08), c + V(-.055, -.006, 0), c + V(0, -.006, -.08), c + V(.055, -.006, 0)]
        plate(part('artifact_card', M['card'], bn), [dmd[0], dmd[1], dmd[2], dmd[3]], .008, 2, 0, V(0, -1, 0))
        tube(part('artifact_trim', M['gold'], bn), dmd + [dmd[0]], .004, 4)
    else:
        crystal(part('artifact_gem', M['crystal'], bn), c - V(0, 0, .07), c + V(0, 0, .09), .04, 6)

body = finalize_mesh('Arcanon', rig, parts)

# ------------------------------------------------------------------ Ascendant: Astral Archmage
parts = []
halo_c = V(0, .16, 1.80)
torus(part('asc_halo', M['rune'], 'head'), halo_c, .27, .012, 48, 6, axis='Y')
torus(part('asc_halo2', M['gold'], 'head'), halo_c, .21, .007, 40, 6, axis='Y')
for i in range(12):
    a = TAU * i / 12
    d = V(math.cos(a), 0, math.sin(a))
    crystal(part('asc_halo_spike', M['crystal'], 'head'), halo_c + d * .21, halo_c + d * (.36 if i % 2 == 0 else .3), .016, 4)
for k in (1, -1):
    for j in range(3):
        root = V(.12 * k, .17, 1.42 - .06 * j)
        tip = V((.75 - .14 * j) * k, .42 + .05 * j, 1.95 - .35 * j)
        mid = V((.45 - .08 * j) * k, .36, 1.62 - .2 * j)
        plate(part('asc_wing', M['astral'], 'chest'), [root, root + V(0, 0, -.12), mid + V(0, .02, -.18), tip], .006, 4, .04, V(0, 1, 0))
        tube(part('asc_wing_edge', M['rune'], 'chest'), [root, mid, tip], [.008, .01, .003], 5)
torus(part('asc_waist_ring', M['rune'], 'hips'), V(0, 0, 1.0), .42, .01, 48, 5)
torus(part('asc_waist_ring2', M['rune'], 'hips'), V(0, 0, .97), .5, .006, 48, 5)
for i in range(5):
    a = math.radians(-60 + 30 * i)
    p0 = HC + V(math.sin(a) * .08, -math.cos(a) * .06 + .01, .1)
    crystal(part('asc_crown', M['gold'], 'head'), p0, p0 + V(math.sin(a) * .03, -.01, .07 + .04 * (i == 2)), .012, 4)
for k, s in ((1, 'L'), (-1, 'R')):
    crystal(part('asc_shoulder_spike', M['crystal'], f'shoulder.{s}'), V(.22 * k, .02, 1.5), V(.36 * k, .06, 1.66), .025, 5)
asc = finalize_mesh('Arcanon_Ascendant', rig, parts)
asc['nexus_role'] = 'ascendant'

# ------------------------------------------------------------------ animation
poser = Poser(rig)
FW = A.fwd(0)


def staff_upright(p, hand=(-.36, -.22, 1.02), tilt_deg=6, elbow=(-.7, .4, -.4)):
    A.arm(p, 'R', hand, elbow, hand_dir=(-.1, -.3, -.9))
    p['weapon'] = {'dir': ang_dir(-90, 90 - tilt_deg), 'z': V(0, -1, 0)}
    return p


def cape_hang(p, sway=0.0, flare=0.0):
    p['cape1'] = {'dir': V(math.sin(sway) * .2, .25 + flare * .5, -1)}
    p['cape2'] = {'dir': V(math.sin(sway * 1.3) * .25, .2 + flare * .9, -1)}
    p['cape3'] = {'dir': V(math.sin(sway * 1.6) * .3, .15 + flare * 1.3, -1)}
    return p


def artifacts(p, t, radius=1.0, lift=0.0):
    for i, n in enumerate(('artifact1', 'artifact2', 'artifact3')):
        a = TAU * (t + i / 3)
        p[n] = {'loc': V(math.cos(a) * .12 * radius, math.sin(a) * .12 * radius, .06 * math.sin(a * 2) + lift), 'dir': V(math.sin(a) * .3, 0, 1)}
    return p


def idle_pose(t, s=1.0):
    breathe = math.sin(TAU * t)
    p = A.torso(hip=(0, 0, -.025 + .006 * breathe), yaw=-8, lean=3 + 1.2 * breathe, twist=6, look=10, nod=-2)
    A.legs(p, (.16, -.06, .10), (-.13, .07, .10), yaw_l=-12, yaw_r=10)
    staff_upright(p)
    # concept pose: staff planted, free hand open and extended, palm up, channelling
    A.arm(p, 'L', (.5, -.27, 1.31 + .02 * breathe), (.8, .1, -.5), hand_dir=(.55, -.35, .75))
    cape_hang(p, .25 * breathe)
    artifacts(p, t)
    return p


def run_pose(t):
    fl, fr = A.run_feet(t, .36, .22)
    bob = A.run_bob(t, .04)
    sw = math.sin(TAU * t)
    p = A.torso(hip=(0, 0, -.06 + bob), yaw=0, lean=14, twist=-8 * sw, nod=-6)
    A.legs(p, fl, fr, toe_l=-12 + 25 * max(0, -math.sin(TAU * t)), toe_r=-12 + 25 * max(0, math.sin(TAU * t)))
    # staff carried diagonally, trailing; left arm swings
    A.arm(p, 'R', (-.30, -.10 + .05 * sw, 1.05), (-.6, .5, -.3), hand_dir=(0, -.3, -.9))
    p['weapon'] = {'dir': ang_dir(-150, 35), 'z': V(-1, 0, 0)}
    A.arm(p, 'L', (.30, -.25 * sw, 1.02 + .05 * abs(sw)), (.6, .5, -.3), hand_dir=(.2, -.4 * sw, -.8))
    cape_hang(p, .3 * sw, .7)
    artifacts(p, t * .5, .8, .05)
    return p


def cast_pose(hand_l, lean=8, twist=-20, hip=(0, 0, -.06), staff_dir=None, stride=.2, look=0):
    p = A.torso(hip=hip, lean=lean, twist=twist, look=look)
    A.legs(p, (.15, -stride, .10), (-.15, stride * .8, .10), yaw_l=-10, yaw_r=20)
    A.arm(p, 'L', hand_l, (.7, .3, -.4), hand_dir=(.1, -1, .2))
    if staff_dir is None:
        staff_upright(p, (-.34, -.18, 1.08))
    else:
        A.arm(p, 'R', (-.28, -.36, 1.12), (-.7, .3, -.3), hand_dir=(0, -1, 0))
        p['weapon'] = {'dir': V(*staff_dir), 'z': V(0, 0, 1)}
    cape_hang(p, 0, .2)
    return p


ACT = []


def act(name, keys, loop=False):
    ACT.append(make_action(rig, poser, name, keys, loop))


act('Idle', [(f, idle_pose(f / 60)) for f in range(0, 61, 10)], True)
act('Run', [(f, run_pose(f / 20)) for f in range(0, 21, 4)], True)
# Jump: crouch-load, rise with staff overhead
jp = A.torso(hip=(0, 0, -.2), lean=18)
A.legs(jp, (.15, -.1, .10), (-.15, .1, .10))
staff_upright(jp, (-.33, -.2, .92))
A.arm(jp, 'L', (.3, -.1, .9), (.6, .4, -.3))
cape_hang(jp)
up = A.torso(hip=(0, 0, .05), lean=-4, nod=8)
A.legs(up, (.12, -.05, .35), (-.12, .12, .2), toe_l=-50, toe_r=-50)
staff_upright(up, (-.3, -.2, 1.35))
A.arm(up, 'L', (.45, -.1, 1.55), (.6, .4, -.3), hand_dir=(.3, 0, 1))
cape_hang(up, 0, -.3)
act('Jump', [(0, jp), (6, up), (12, up)])
fall = A.torso(hip=(0, 0, 0), lean=4)
A.legs(fall, (.14, -.15, .22), (-.12, .1, .30), toe_l=-35, toe_r=-40)
staff_upright(fall, (-.34, -.2, 1.2))
A.arm(fall, 'L', (.5, -.05, 1.35), (.6, .4, -.3))
cape_hang(fall, 0, .9)
fall2 = dict(fall)
fall2 = cape_hang(dict(fall), .2, 1.1)
act('Fall', [(0, fall), (10, fall2), (20, fall)], True)
land = A.torso(hip=(0, 0, -.22), lean=20)
A.legs(land, (.17, -.12, .10), (-.17, .1, .10))
staff_upright(land, (-.34, -.25, .85))
A.arm(land, 'L', (.38, -.2, .85), (.6, .4, -.3))
cape_hang(land, 0, .3)
act('Land', [(0, land), (8, idle_pose(0))])
# Dash / teleport blink: compress, vanish-lean, reform
d0 = A.torso(hip=(0, 0, -.12), lean=30, twist=-10)
A.legs(d0, (.14, -.3, .10), (-.14, .35, .18), toe_r=10)
staff_upright(d0, (-.3, -.1, 1.0), 25)
A.arm(d0, 'L', (.25, .2, 1.0), (.5, .6, 0))
cape_hang(d0, 0, 1.2)
act('Dash', [(0, idle_pose(0)), (4, d0), (10, d0), (14, idle_pose(0))])
# Light combo: staff jab, backhand sweep, overhead crack
def strike(staff_dir, hand_r, hand_l, lean=10, twist=0, stride=.25, zr=(0, 0, 1)):
    p = A.torso(hip=(0, 0, -.07), lean=lean, twist=twist)
    A.legs(p, (.15, -stride, .10), (-.15, stride * .7, .10), yaw_l=-8, yaw_r=25)
    A.arm(p, 'R', hand_r, (-.6, .4, -.3), hand_dir=(0, -1, 0))
    A.arm(p, 'L', hand_l, (.6, .4, -.3), hand_dir=(0, -1, 0))
    p['weapon'] = {'dir': V(*staff_dir), 'z': V(*zr)}
    cape_hang(p, 0, .25)
    return p


wind = strike((0, .6, .8), (-.25, .05, 1.15), (.1, -.1, 1.05), 0, 25, .15)
jab = strike((-.05, -1, .15), (-.18, -.48, 1.15), (.05, -.30, 1.12), 14, -10, .32)
act('Light1', [(0, idle_pose(0)), (4, wind), (7, jab), (12, jab)])
sweep_a = strike((-1, -.3, .3), (-.42, -.2, 1.1), (-.1, -.2, 1.05), 8, 35, .25)
sweep_b = strike((1, -.4, .1), (.15, -.45, 1.08), (.32, -.25, 1.0), 12, -40, .3)
spin = strike((-.2, -.2, 1), (-.25, -.3, 1.25), (.05, -.3, 1.2), 6, 0, .28, (1, 0, 0))
act('Light2', [(0, jab), (3, sweep_a), (5, spin), (8, sweep_b), (12, sweep_b)])
over_a = strike((0, .4, 1), (-.12, -.05, 1.62), (.08, -.05, 1.55), -8, 0, .2)
over_b = strike((0, -1, -.35), (-.1, -.5, 1.0), (.08, -.4, .95), 26, 0, .42)
act('Light3', [(0, sweep_b), (6, over_a), (10, over_b), (18, over_b)])
# Heavy: Rune Burst, staff slammed into the ground
h0 = strike((0, .2, 1), (-.15, -.2, 1.55), (.12, -.15, 1.5), -10, 0, .1)
h0['hips']['loc'] = V(0, 0, .03)
h1 = strike((0, -.25, -1), (-.08, -.42, .82), (.08, -.4, .8), 34, 0, .38)
h1['hips']['loc'] = V(0, 0, -.25)
act('Heavy', [(0, idle_pose(0)), (10, h0), (15, h1), (28, h1)])
# Special: Arcane Bolt, left palm thrust with staff raised
s0 = cast_pose((.22, .05, 1.3), 0, 30)
s1 = cast_pose((.02, -.62, 1.36), 12, -25, stride=.32)
sg = cast_pose((.1, -.22, 1.22), 4, 10)
act('Special', [(0, idle_pose(0)), (4, sg), (8, s0), (12, s1), (26, s1)])
# Air attack: downward staff spike
a0 = strike((0, -.6, -.8), (-.12, -.35, 1.0), (.1, -.3, .95), 25, 0, .1)
A.legs(a0, (.12, -.1, .40), (-.12, .1, .30), toe_l=-40, toe_r=-40)
act('AirAttack', [(0, fall), (5, a0), (14, a0)])
# Barrier: staff horizontal before body
b0 = strike((1, 0, .05), (-.25, -.35, 1.25), (.25, -.35, 1.25), 4, 0, .2, (0, -1, 0))
act('Guard', [(0, b0), (10, b0)], True)
# Hit reactions
hit = A.torso(hip=(0, .08, -.05), lean=-18, twist=15, nod=-15)
A.legs(hit, (.14, -.05, .10), (-.14, .15, .10))
staff_upright(hit, (-.38, -.1, 1.0), 18)
A.arm(hit, 'L', (.4, .05, 1.1), (.6, .4, 0))
cape_hang(hit, 0, -.4)
act('Hit', [(0, idle_pose(0)), (3, hit), (12, idle_pose(0))])
kd1 = A.torso(hip=(0, .3, -.55), lean=-70, nod=-20)
A.legs(kd1, (.18, -.45, .10), (-.15, -.55, .16), toe_l=40, toe_r=40)
staff_upright(kd1, (-.45, .2, .5), 70)
A.arm(kd1, 'L', (.5, .3, .55), (.6, .4, 0))
cape_hang(kd1, 0, 1.5)
kd2 = A.torso(hip=(0, .45, -.82), lean=-88, nod=-5)
A.legs(kd2, (.2, -.6, .10), (-.16, -.7, .10), toe_l=60, toe_r=60)
staff_upright(kd2, (-.55, .3, .25), 85)
A.arm(kd2, 'L', (.55, .45, .25), (.6, .4, 0))
cape_hang(kd2, 0, 1.8)
act('Knockdown', [(0, hit), (6, kd1), (14, kd2), (24, kd2)])
gu = A.torso(hip=(0, .15, -.4), lean=30)
A.legs(gu, (.18, -.2, .10), (-.16, .2, .10))
staff_upright(gu, (-.35, -.2, .7), 10)
A.arm(gu, 'L', (.3, -.2, .5), (.6, .4, 0))
cape_hang(gu)
act('GetUp', [(0, kd2), (10, gu), (20, idle_pose(0))])
# Object interaction: pick up, carry overhead (telekinetic + hand), throw
pk = A.torso(hip=(0, .05, -.35), lean=40)
A.legs(pk, (.17, -.15, .10), (-.17, .12, .10))
staff_upright(pk, (-.35, -.25, .8), 15)
A.arm(pk, 'L', (.12, -.45, .45), (.6, .3, -.2), hand_dir=(0, -.3, -1))
cape_hang(pk, 0, .4)


def carry_pose(t):
    p = run_pose(t) if t >= 0 else idle_pose(0)
    A.arm(p, 'L', (.12, -.08, 1.85), (.7, .3, .1), hand_dir=(0, 0, 1))
    return p


act('Pickup', [(0, idle_pose(0)), (6, pk), (14, carry_pose(-1))])
act('Carry', [(f, carry_pose(f / 20)) for f in range(0, 21, 4)], True)
th0 = carry_pose(-1)
th0 = A.torso(th0, hip=(0, .05, -.05), lean=-12, twist=20)
A.arm(th0, 'L', (.18, .15, 1.9), (.7, .4, .1), hand_dir=(0, 0, 1))
th1 = A.torso(dict(th0), hip=(0, -.05, -.1), lean=22, twist=-15)
A.arm(th1, 'L', (.12, -.6, 1.3), (.7, .2, -.2), hand_dir=(0, -1, -.2))
A.legs(th1, (.15, -.3, .10), (-.15, .2, .10))
act('Throw', [(0, th0), (5, th1), (14, th1)])
# Transformation into the Astral Archmage: rise and spread arms
tr0 = A.torso(hip=(0, 0, -.15), lean=20, nod=-25)
A.legs(tr0, (.15, -.05, .10), (-.15, .05, .10))
staff_upright(tr0, (-.25, -.2, 1.0), 0)
A.arm(tr0, 'L', (.18, -.25, 1.05), (.6, .3, -.3))
cape_hang(tr0)
artifacts(tr0, 0, .6)
tr1 = A.torso(hip=(0, 0, .18), lean=-10, nod=25)
A.legs(tr1, (.1, -.02, .30), (-.1, .02, .30), toe_l=-60, toe_r=-60)
A.arm(tr1, 'R', (-.62, -.05, 1.75), (-.6, .3, -.3), hand_dir=(0, 0, 1))
tr1['weapon'] = {'dir': V(-.3, 0, 1)}
A.arm(tr1, 'L', (.62, -.05, 1.75), (.6, .3, -.3), hand_dir=(0, 0, 1))
cape_hang(tr1, 0, 1.4)
artifacts(tr1, .3, 2.2, .3)
act('Transform', [(0, idle_pose(0)), (14, tr0), (30, tr1), (40, tr1)])


def asc_idle(t):
    p = idle_pose(t)
    hover = .12 + .03 * math.sin(TAU * t)
    p['hips']['loc'] = V(0, 0, hover)
    A.legs(p, (.10, -.04, .10 + hover + .06), (-.10, .05, .10 + hover + .02), toe_l=-55, toe_r=-50)
    A.arm(p, 'L', (.48, -.18, 1.42 + .04 * math.sin(TAU * t)), (.6, .3, -.6), hand_dir=(.3, -.4, .8))
    cape_hang(p, .3 * math.sin(TAU * t), .5)
    artifacts(p, t * 2, 1.8, .15)
    return p


act('AscIdle', [(f, asc_idle(f / 40)) for f in range(0, 41, 8)], True)
# Victory: floating meditation
def vic(t):
    p = A.torso(hip=(0, 0, .02 + .04 * math.sin(TAU * t)), lean=-2, nod=12)
    A.legs(p, (.26, -.22, .62 + .04 * math.sin(TAU * t)), (-.26, -.2, .60 + .04 * math.sin(TAU * t)), knee_l=V(.8, -.6, 0), knee_r=V(-.8, -.6, 0), toe_l=-10, toe_r=-10, yaw_l=60, yaw_r=-60)
    A.arm(p, 'L', (.25, -.25, 1.05), (.7, .2, -.3), hand_dir=(0, -.4, .9))
    A.arm(p, 'R', (-.25, -.25, 1.05), (-.7, .2, -.3), hand_dir=(0, -.4, .9))
    p['weapon'] = {'dir': V(.1, 0, 1)}
    cape_hang(p, .2 * math.sin(TAU * t), .2)
    artifacts(p, t, 2.5, .3)
    return p


act('Victory', [(f, vic(f / 60)) for f in range(0, 61, 10)], True)
act('KO', [(0, hit), (8, kd1), (20, kd2), (40, kd2)])

push_actions_to_nla(rig)
rig['nexus_fighter'] = 'arcanon'
rig['nexus_actions'] = ','.join(a.name for a in ACT)
bpy.context.scene.frame_set(0)

tris = stats([body, asc])
print('ARCANON tris', tris, 'body', stats([body]), 'actions', len(ACT))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'arcanon.blend'))
export_glb(os.path.join(OUT, 'arcanon.glb'), [rig, body, asc])
print('EXPORTED', os.path.join(OUT, 'arcanon.glb'))
