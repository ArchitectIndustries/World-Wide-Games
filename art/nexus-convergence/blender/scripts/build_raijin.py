"""Build RAIJIN KADE, Futuristic Samurai: mesh, rig, weights, katana + saya, Ascendant parts, actions.

blender -b --python build_raijin.py -- <out_dir>
Original Architect Industries asset; procedural modeling in Blender via bpy.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Matrix
from nxlib import *
import nxanim as A

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/nx'
os.makedirs(OUT, exist_ok=True)
reset_scene()

M = dict(
    armor=material('RAI_Armor_Pearl', (.80, .80, .84), .55, .28),
    dark=material('RAI_Armor_Graphite', (.05, .05, .065), .6, .35),
    red=material('RAI_Lacquer_Red', (.55, .03, .045), .1, .35),
    glow=material('RAI_Blade_Glow', (1.0, .12, .14), 0, .2, (1.0, .1, .12), 7),
    hakama=material('RAI_Hakama', (.04, .04, .055), 0, .8),
    under=material('RAI_Underlayer', (.10, .085, .10), 0, .7),
    skin=material('RAI_Skin', (.68, .46, .36), 0, .5),
    hair=material('RAI_Hair', (.018, .016, .02), .1, .4),
    gold=material('RAI_Gold', (.85, .6, .2), 1, .3),
    steel=material('RAI_Steel', (.75, .76, .8), 1, .18),
    eye=material('RAI_Eye', (.6, .05, .06), 0, .2, (1, .15, .1), 2),
    storm=material('RAI_Storm', (.55, .8, 1.0), 0, .1, (.5, .78, 1.0), 8),
    storm_veil=material('RAI_Storm_Veil', (.5, .75, 1.0), 0, .1, (.45, .7, 1.0), 4, alpha=.45),
)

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


HC = V(0, -.01, 1.70)


def face(u):
    front = max(0.0, -u.y)
    off = V(0, 0, 0)
    if u.z < 0:
        off.x -= u.x * .022 * (-u.z)
        off.y -= .008 * front * max(0, -u.z - .5)
    nose = math.exp(-((u.x / .12) ** 2 + ((u.z + .05) / .2) ** 2)) * front ** 3
    off.y -= .026 * nose
    brow = math.exp(-((u.z - .22) / .07) ** 2) * front ** 2
    off.y -= .009 * brow
    for sx in (-1, 1):
        sock = math.exp(-(((u.x - .36 * sx) / .13) ** 2 + ((u.z - .10) / .08) ** 2)) * front
        off.y += .011 * sock
        cheek = math.exp(-(((u.x - .58 * sx) / .15) ** 2 + ((u.z + .1) / .12) ** 2)) * front
        off.x += .007 * sx * cheek
    return off


ellipsoid(part('head', M['skin'], 'head'), HC, (.084, .1, .118), 36, 24, face)
for sx in (-1, 1):
    ellipsoid(part('eye', M['eye'], 'head'), HC + V(.034 * sx, -.085, .012), (.014, .007, .007), 10, 6)
    box(part('brow', M['hair'], 'head'), HC + V(.036 * sx, -.093, .034), V(.038, .01, .007), rot=Matrix.Rotation(-.3 * sx, 3, 'Y'))
    ellipsoid(part('ear', M['skin'], 'head'), HC + V(.084 * sx, .0, .0), (.011, .02, .03), 10, 6)
tube(part('neck', M['skin'], blend_z([('neck', 1.5), ('head', 1.62)])), [V(0, 0, 1.46), V(0, -.005, 1.56), V(0, -.01, 1.64)], [.05, .046, .043], 14)

# storm mask (lower face guard) with red lightning marks and vents
mask = []
for z in (1.575, 1.61, 1.65, 1.685):
    t = (z - 1.575) / .11
    r = .095 + .01 * t
    mask.append([HC + V(math.cos(a) * r, math.sin(a) * (r + .008), z - 1.70) for a in [math.radians(-90 - 85 + 170 * i / 16) for i in range(17)]])
loft(part('mask', M['armor'], 'head'), mask, closed=False)
for i in range(3):
    z = 1.595 + .025 * i
    tube(part('mask_vent', M['dark'], 'head'), [HC + V(-.03, -.11, z - 1.70), HC + V(.03, -.11, z - 1.70)], .004, 5)
for sx in (-1, 1):
    tube(part('mask_mark', M['glow'], 'head'), [HC + V(.05 * sx, -.095, -.03), HC + V(.07 * sx, -.08, -.055), HC + V(.06 * sx, -.085, -.075), HC + V(.08 * sx, -.07, -.1)], .004, 4)
    tube(part('mask_edge', M['red'], 'head'), [m[0 if sx < 0 else -1] for m in mask], .006, 5)
# hachigane forehead plate with swept crest horns
band = [HC + V(math.cos(a) * .093, math.sin(a) * .107, .055 + .01 * math.cos(a + math.pi / 2)) for a in [math.radians(-90 - 110 + 220 * i / 18) for i in range(19)]]
tube(part('headband', M['dark'], 'head'), band, .014, 6, flat=1.6)
plate(part('brow_plate', M['armor'], 'head'), [HC + V(.05, -.112, .085), HC + V(-.05, -.112, .085), HC + V(-.04, -.104, .045), HC + V(.04, -.104, .045)], .006, 2, .006, V(0, -1, 0))
crystal(part('brow_emblem', M['glow'], 'head'), HC + V(0, -.12, .05), HC + V(0, -.12, .085), .012, 4)
for sx in (-1, 1):
    tube(part('crest', M['red'], 'head'), [HC + V(.045 * sx, -.1, .08), HC + V(.08 * sx, -.07, .14), HC + V(.11 * sx, .0, .19), HC + V(.12 * sx, .06, .22)], [.012, .010, .006, .002], 6, flat=.4)
# hair: tight top, topknot and long ponytail; loose bangs
ellipsoid(part('hair_cap', M['hair'], 'head'), HC + V(0, .008, .03), (.09, .106, .1), 24, 14, lambda u: V(0, 0, 0) if u.z > -.1 or u.y > 0 else V(0, .02, .03))
ellipsoid(part('topknot', M['hair'], 'head'), V(0, .07, 1.86), (.032, .04, .03), 12, 8)
torus(part('topknot_tie', M['red'], 'head'), V(0, .09, 1.85), .028, .008, 16, 6, axis='Y')
pw = chain_weights([('head', 1.84), ('hair1', 1.72), ('hair2', 1.5)])
for i in range(9):
    a = TAU * i / 9
    o = V(math.cos(a) * .018, math.sin(a) * .012, 0)
    tube(part('ponytail', M['hair'], pw), [V(0, .1, 1.85) + o, V(0, .16, 1.80) + o * 1.4, V(0, .2, 1.68) + o * 1.6, V(0, .22, 1.55) + o * 1.2, V(o.x * .5, .23, 1.42)], [.013, .015, .013, .009, .002], 6)
for sx in (-1, 0, 1):
    r0 = HC + V(.04 * sx, -.085, .095)
    tube(part('bang', M['hair'], 'head'), [r0, r0 + V(.02 * sx, -.03, -.03), r0 + V(.03 * sx + .01, -.025, -.08)], [.013, .01, .002], 5, flat=.5)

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
plate(part('do_collar', M['dark'], tw), [(.13, -.115, 1.52), (-.13, -.115, 1.52), (-.15, -.14, 1.44), (.15, -.14, 1.44)], .012, 3, .02, V(0, -1, .2))
crystal(part('do_emblem', M['glow'], 'chest'), V(.0, -.175, 1.27), V(.0, -.175, 1.37), .022, 4, .6)
for sx in (-1, 1):
    tube(part('do_bolt', M['glow'], 'chest'), [V(.02 * sx, -.172, 1.36), V(.07 * sx, -.168, 1.31), V(.05 * sx, -.17, 1.28), V(.10 * sx, -.16, 1.22)], .0045, 4)
# back plate
plate(part('back_plate', M['armor'], tw), [(-.15, .135, 1.47), (.15, .135, 1.47), (.13, .125, 1.18), (-.13, .125, 1.18)], .012, 3, .02, V(0, 1, 0))

# obi sash, knot, tassels and saya (scabbard)
loft(part('obi', M['red'], 'hips'), [ring((0, 0, z), .165, .125, 24) for z in (.95, 1.06)])
ellipsoid(part('obi_knot', M['red'], 'hips'), V(.11, -.1, 1.0), (.04, .025, .035), 12, 8)
for i in range(3):
    tube(part('tassel', M['red'], skirt_weights(1.0, .6, follow=.5)), [V(.12 + .01 * i, -.11, .98), V(.13 + .015 * i, -.13, .85), V(.135 + .02 * i, -.13, .72)], [.006, .005, .009], 5)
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
poser = Poser(rig)


def grip(p, W, bdir, z=(0, 0, 1), elbow_r=(-.7, .4, -.4), elbow_l=(.7, .4, -.4), one_hand=False, left=None):
    bdir = V(*bdir).normalized()
    W = V(*W)
    A.arm(p, 'R', W, elbow_r, hand_dir=bdir)
    p['weapon'] = {'dir': bdir, 'z': V(*z)}
    if not one_hand:
        A.arm(p, 'L', W - bdir * .14, elbow_l, hand_dir=bdir)
    elif left:
        A.arm(p, 'L', *left)
    return p


def hair(p, sway=0.0, lift=0.0):
    p['hair1'] = {'dir': V(math.sin(sway) * .3, .7 + lift * .4, -.7 + lift * .5)}
    p['hair2'] = {'dir': V(math.sin(sway * 1.4) * .4, .3 + lift, -1 + lift * .6)}
    return p


def stance(t=0.0, s=1.0):
    br = math.sin(TAU * t)
    p = A.torso(hip=(0, .02, -.1 + .006 * br), yaw=18, lean=6 + br, twist=-14, look=-4)
    A.legs(p, (.16, -.24, .10), (-.15, .18, .10), yaw_l=-5, yaw_r=40)
    grip(p, (-.03, -.30, 1.06 + .01 * br), (.15, -.65, .75), (1, 0, 0))
    hair(p, .2 * br)
    return p


def run_pose(t):
    fl, fr = A.run_feet(t, .4, .24)
    sw = math.sin(TAU * t)
    p = A.torso(hip=(0, 0, -.08 + A.run_bob(t, .045)), lean=22, twist=-10 * sw, nod=-10)
    A.legs(p, fl, fr, toe_l=-12 + 30 * max(0, -math.sin(TAU * t)), toe_r=-12 + 30 * max(0, math.sin(TAU * t)))
    grip(p, (-.28, .05, .95), (-.25, .9, -.35), (0, 0, 1), one_hand=True, left=((.28, -.28 * sw, 1.05 + .06 * abs(sw)), (.6, .5, -.3), (.1, -.4 * sw, -.8)))
    hair(p, .4 * sw, .8)
    return p


ACT = []


def act(name, keys, loop=False):
    ACT.append(make_action(rig, poser, name, keys, loop))


act('Idle', [(f, stance(f / 50)) for f in range(0, 51, 10)], True)
act('Run', [(f, run_pose(f / 18)) for f in range(0, 19, 3)], True)
jp = A.torso(hip=(0, 0, -.24), lean=20)
A.legs(jp, (.16, -.12, .10), (-.16, .12, .10))
grip(jp, (-.2, -.1, .85), (-.2, .6, -.6), one_hand=True, left=((.3, -.1, .9), (.6, .4, -.3), None))
hair(jp)
up = A.torso(hip=(0, 0, .06), lean=-6, nod=6)
A.legs(up, (.12, -.08, .4), (-.12, .1, .22), toe_l=-55, toe_r=-50)
grip(up, (-.25, -.05, 1.2), (-.3, .5, .8), one_hand=True, left=((.42, -.05, 1.45), (.6, .4, -.3), None))
hair(up, 0, -.4)
act('Jump', [(0, jp), (6, up), (12, up)])
fall = A.torso(hip=(0, 0, 0), lean=8)
A.legs(fall, (.14, -.16, .26), (-.12, .1, .32), toe_l=-40, toe_r=-40)
grip(fall, (-.3, -.1, 1.1), (-.4, .4, .5), one_hand=True, left=((.45, -.05, 1.25), (.6, .4, -.3), None))
hair(fall, 0, 1)
act('Fall', [(0, fall), (10, hair(dict(fall), .3, 1.2)), (20, fall)], True)
land = A.torso(hip=(0, 0, -.26), lean=24)
A.legs(land, (.18, -.14, .10), (-.18, .12, .10))
grip(land, (-.25, -.2, .8), (-.3, -.3, -.9), one_hand=True, left=((.35, -.25, .75), (.6, .4, -.3), None))
hair(land, 0, .4)
act('Land', [(0, land), (8, stance(0))])
# Lightning dash: low lunge, blade trailing
dl = A.torso(hip=(0, -.05, -.25), lean=40, twist=10)
A.legs(dl, (.15, -.45, .10), (-.15, .42, .2), toe_r=15)
grip(dl, (-.3, .1, .85), (-.3, .9, .05), (0, 0, 1), one_hand=True, left=((.3, -.35, .9), (.6, .5, 0), (0, -1, 0)))
hair(dl, 0, 1.5)
act('Dash', [(0, stance(0)), (3, dl), (10, dl), (14, stance(0))])


def cut(W, bdir, z=(0, 0, 1), lean=10, twist=0, stride=.3, hip=-.12, yaw=0):
    p = A.torso(hip=(0, 0, hip), yaw=yaw, lean=lean, twist=twist)
    A.legs(p, (.16, -stride, .10), (-.15, stride * .75, .10), yaw_l=-5, yaw_r=35)
    grip(p, W, bdir, z)
    hair(p, -twist / 60, .3)
    return p


# Light1: horizontal slash right->left
l1a = cut((-.35, -.15, 1.2), (-.95, .2, .1), (0, 0, 1), 6, 45, .25)
l1b = cut((.2, -.4, 1.1), (.9, -.45, 0), (0, 0, 1), 14, -45, .35)
act('Light1', [(0, stance(0)), (3, l1a), (6, l1b), (12, l1b)])
# Light2: rising diagonal
l2a = cut((.2, -.2, .85), (.6, -.3, -.75), (-1, 0, 0), 14, -30, .3)
l2b = cut((-.25, -.35, 1.45), (-.6, -.4, .7), (1, 0, 0), 2, 35, .32, -.06)
act('Light2', [(0, l1b), (4, l2a), (7, l2b), (12, l2b)])
# Light3: vertical cleave
l3a = cut((-.05, -.05, 1.62), (0, .45, .9), (0, -1, 0), -10, 0, .22, -.04)
l3b = cut((-.02, -.45, .95), (0, -.7, -.7), (0, -1, 0), 30, 0, .45, -.24)
act('Light3', [(0, l2b), (6, l3a), (9, l3b), (18, l3b)])
# Heavy: spinning rising launcher
hv0 = cut((.25, .1, .8), (.5, .5, -.7), (0, 0, 1), 18, -70, .28, -.22)
hv1 = cut((-.3, -.3, 1.25), (-.7, -.5, .5), (0, 0, 1), 0, 90, .3, -.1, yaw=180)
hv2 = cut((-.05, -.3, 1.7), (-.1, -.3, 1), (1, 0, 0), -14, 0, .2, .02)
act('Heavy', [(0, stance(0)), (8, hv0), (13, hv1), (17, hv2), (28, hv2)])
# Special: iai thrust (Lightning Dash attack)
sp0 = cut((-.15, .05, 1.0), (-.2, .95, .1), (0, 0, 1), 18, 30, .3, -.2)
sp1 = A.torso(hip=(0, -.05, -.3), lean=30, twist=-25)
A.legs(sp1, (.16, -.6, .10), (-.15, .5, .14), toe_r=20)
grip(sp1, (-.05, -.62, 1.15), (0, -1, .05), (0, 0, 1), one_hand=True, left=((.35, .25, 1.1), (.6, .5, 0), (0, 1, 0)))
hair(sp1, 0, 1.6)
act('Special', [(0, stance(0)), (8, sp0), (12, sp1), (26, sp1)])
aa = cut((-.05, -.35, 1.0), (0, -.55, -.85), (0, -1, 0), 25, 0, .1, 0)
A.legs(aa, (.12, -.1, .42), (-.12, .1, .3), toe_l=-40, toe_r=-40)
act('AirAttack', [(0, fall), (5, aa), (14, aa)])
# Guard / parry: blade vertical across centerline
gd = cut((-.05, -.32, 1.2), (.05, -.1, 1), (0, -1, 0), 4, -10, .25, -.14)
act('Guard', [(0, gd), (10, gd)], True)
hit = A.torso(hip=(0, .08, -.08), lean=-20, twist=18, nod=-12)
A.legs(hit, (.15, -.06, .10), (-.15, .16, .10))
grip(hit, (-.35, -.05, 1.0), (-.4, -.3, -.8), one_hand=True, left=((.4, .1, 1.15), (.6, .4, 0), None))
hair(hit, .5, 0)
act('Hit', [(0, stance(0)), (3, hit), (12, stance(0))])
kd1 = A.torso(hip=(0, .3, -.55), lean=-70, nod=-20)
A.legs(kd1, (.18, -.45, .10), (-.15, -.55, .16), toe_l=40, toe_r=40)
grip(kd1, (-.45, .2, .55), (-.6, -.5, -.3), one_hand=True, left=((.5, .3, .55), (.6, .4, 0), None))
hair(kd1, 0, 1.2)
kd2 = A.torso(hip=(0, .45, -.82), lean=-88, nod=-5)
A.legs(kd2, (.2, -.6, .10), (-.16, -.7, .10), toe_l=60, toe_r=60)
grip(kd2, (-.55, .3, .25), (-.7, -.6, 0), one_hand=True, left=((.55, .45, .25), (.6, .4, 0), None))
hair(kd2, 0, 1.4)
act('Knockdown', [(0, hit), (6, kd1), (14, kd2), (24, kd2)])
gu = A.torso(hip=(0, .15, -.4), lean=30)
A.legs(gu, (.18, -.2, .10), (-.16, .2, .10))
grip(gu, (-.35, -.2, .7), (-.3, -.3, -.9), one_hand=True, left=((.3, -.2, .5), (.6, .4, 0), None))
hair(gu)
act('GetUp', [(0, kd2), (10, gu), (20, stance(0))])
pk = A.torso(hip=(0, .05, -.38), lean=42)
A.legs(pk, (.17, -.16, .10), (-.17, .12, .10))
grip(pk, (-.3, .0, .85), (-.3, .9, -.3), one_hand=True, left=((.12, -.45, .42), (.6, .3, -.2), (0, -.3, -1)))
hair(pk, 0, .5)


def carry_pose(t):
    p = run_pose(t) if t >= 0 else stance(0)
    if t < 0:
        grip(p, (-.3, .0, .95), (-.3, .9, -.3), one_hand=True)
    A.arm(p, 'L', (.12, -.08, 1.85), (.7, .3, .1), hand_dir=(0, 0, 1))
    return p


act('Pickup', [(0, stance(0)), (6, pk), (14, carry_pose(-1))])
act('Carry', [(f, carry_pose(f / 18)) for f in range(0, 19, 3)], True)
th0 = A.torso(carry_pose(-1), hip=(0, .05, -.06), lean=-12, twist=22)
A.arm(th0, 'L', (.18, .15, 1.9), (.7, .4, .1), hand_dir=(0, 0, 1))
th1 = A.torso(dict(th0), hip=(0, -.05, -.12), lean=24, twist=-15)
A.arm(th1, 'L', (.12, -.6, 1.3), (.7, .2, -.2), hand_dir=(0, -1, -.2))
A.legs(th1, (.16, -.32, .10), (-.15, .22, .10))
act('Throw', [(0, th0), (5, th1), (14, th1)])
# Transform: blade raised to the storm
t0 = cut((-.05, -.2, .95), (0, -.2, -1), (0, -1, 0), 25, 0, .2, -.2)
t1 = A.torso(hip=(0, 0, .02), lean=-12, nod=25)
A.legs(t1, (.2, -.1, .10), (-.2, .1, .10))
grip(t1, (-.05, -.05, 1.9), (0, 0, 1), (0, -1, 0))
hair(t1, 0, 1.4)
act('Transform', [(0, stance(0)), (14, t0), (30, t1), (40, t1)])


def asc_idle(t):
    p = stance(t)
    p['hips']['loc'] = V(0, .02, -.16 + .01 * math.sin(TAU * t))
    A.legs(p, (.2, -.3, .10), (-.19, .22, .10), yaw_l=-5, yaw_r=45)
    hair(p, .5 * math.sin(TAU * t), .9)
    return p


act('AscIdle', [(f, asc_idle(f / 30)) for f in range(0, 31, 6)], True)


def vic(t):
    p = A.torso(hip=(0, 0, -.02), lean=2, twist=-10, look=-25, nod=-6)
    A.legs(p, (.14, -.04, .10), (-.14, .06, .10))
    grip(p, (.08, -.14, 1.0), (.95, .15, 0), (0, 0, 1), one_hand=True, left=((.14, -.08, 1.0), (.6, .4, -.3), (0, .3, -1)))
    hair(p, .3 * math.sin(TAU * t), .3 + .2 * math.sin(TAU * t))
    return p


act('Victory', [(f, vic(f / 60)) for f in range(0, 61, 15)], True)
act('KO', [(0, hit), (8, kd1), (20, kd2), (40, kd2)])

push_actions_to_nla(rig)
rig['nexus_fighter'] = 'raijin-kade'
rig['nexus_actions'] = ','.join(a.name for a in ACT)
bpy.context.scene.frame_set(0)
print('RAIJIN tris', stats([body, asc]), 'body', stats([body]), 'actions', len(ACT))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'raijin-kade.blend'))
export_glb(os.path.join(OUT, 'raijin-kade.glb'), [rig, body, asc])
print('EXPORTED')
