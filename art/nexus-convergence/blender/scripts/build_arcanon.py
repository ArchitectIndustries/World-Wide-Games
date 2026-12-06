"""Build ARCANON, Arcane Battle Wizard: mesh, rig, weights, staff, artifacts, Ascendant parts, actions.

blender -b --python build_arcanon.py -- <out_dir>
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

# ------------------------------------------------------------------ materials
M = dict(
    robe=material('ARC_Robe_Violet', (.20, .055, .42), 0, .55),
    robe_in=material('ARC_Robe_Midnight', (.025, .025, .10), 0, .6),
    gold=material('ARC_Gold', (.92, .62, .22), 1, .28),
    white=material('ARC_Tabard_Ivory', (.80, .78, .86), 0, .6),
    skin=material('ARC_Skin', (.72, .50, .40), 0, .5),
    hair=material('ARC_Hair_Silver', (.80, .80, .88), .1, .38),
    leather=material('ARC_Leather', (.10, .06, .05), 0, .7),
    shaft=material('ARC_Staff_Ebony', (.04, .035, .05), .4, .35),
    rune=material('ARC_Rune_Glow', (.55, .32, 1.0), 0, .3, (.62, .38, 1.0), 6),
    crystal=material('ARC_Crystal_Blue', (.35, .65, 1.0), 0, .1, (.4, .7, 1.0), 8),
    eye=material('ARC_Eye', (.30, .18, .55), 0, .15, (.65, .45, 1.0), 1.5),
    astral=material('ARC_Astral_Veil', (.45, .25, 1.0), 0, .2, (.55, .35, 1.0), 5, alpha=.6),
)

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


# ------------------------------------------------------------------ head & face
HC = V(0, -.012, 1.70)


def face(u):
    front = max(0.0, -u.y)
    off = V(0, 0, 0)
    if u.z < 0:  # jaw narrows, chin forward
        off.x -= u.x * .016 * (-u.z)
        off.y -= .010 * front * max(0, -u.z - .4)
    nose = math.exp(-((u.x / .13) ** 2 + ((u.z + .05) / .2) ** 2)) * front ** 3
    off.y -= .03 * nose
    off.z -= .006 * nose
    brow = math.exp(-((u.z - .22) / .08) ** 2) * front ** 2 * (1 - .4 * abs(u.x))
    off.y -= .010 * brow
    for sx in (-1, 1):
        sock = math.exp(-(((u.x - .36 * sx) / .14) ** 2 + ((u.z - .10) / .09) ** 2)) * front
        off.y += .012 * sock
        cheek = math.exp(-(((u.x - .55 * sx) / .16) ** 2 + ((u.z + .08) / .12) ** 2)) * front
        off.x += .006 * sx * cheek
        off.y -= .004 * cheek
    if u.z > .3:  # skull rounder at back
        off.y += .008 * max(0, u.y)
    return off


ellipsoid(part('head', M['skin'], 'head'), HC, (.088, .105, .122), 36, 24, face)
for sx in (-1, 1):
    ellipsoid(part('eye', M['eye'], 'head'), HC + V(.035 * sx, -.088, .012), (.014, .008, .009), 10, 6)
    box(part('brow', M['hair'], 'head'), HC + V(.038 * sx, -.096, .036), V(.04, .012, .008), rot=Matrix.Rotation(-.18 * sx, 3, 'Y'))
    ellipsoid(part('ear', M['skin'], 'head'), HC + V(.088 * sx, .0, .0), (.012, .022, .032), 10, 6)
# beard stubble / goatee for a mature face
ellipsoid(part('goatee', M['hair'], 'head'), HC + V(0, -.086, -.112), (.016, .01, .014), 12, 8)
box(part('mouth', M['robe_in'], 'head'), HC + V(0, -.098, -.068), V(.032, .006, .005))
tube(part('neck', M['skin'], blend_z([('neck', 1.5), ('head', 1.62)])), [V(0, 0, 1.46), V(0, -.005, 1.56), V(0, -.01, 1.64)], [.052, .048, .045], 14)

# hair: swept back silver mane
for i in range(26):
    a = -112 + 224 * i / 25
    ar = math.radians(a)
    sx, cy = math.sin(ar), math.cos(ar)
    root = HC + V(sx * .085, cy * .09 - .015, .06 + .05 * abs(cy))
    mid = root + V(sx * .05, .05 + cy * .03, .05 - .05 * abs(sx))
    low = HC + V(sx * (.12 + .05 * abs(sx)), .10 + .04 * cy, -.12 - .06 * abs(cy))
    end = HC + V(sx * (.15 + .07 * abs(sx)), .14 + .05 * cy - .06 * abs(sx), -.30 - .06 * abs(cy) + .1 * abs(sx))
    tube(part('hair', M['hair'], 'head'), [root, mid, low.lerp(mid, .3), low, end], [.030, .032, .026, .018, .004], 7, flat=.45)
for i in range(9):  # hairline sweeping back over the crown
    x = -.07 + .14 * i / 8
    root = HC + V(x, -.085, .085 - abs(x) * .3)
    tube(part('hair', M['hair'], 'head'), [root, root + V(x * .4, .02, .05), HC + V(x * 1.3, .07, .11), HC + V(x * 1.6, .13, .02)], [.022, .03, .028, .012], 7, flat=.5)
for sx in (-1, 1):  # two loose front locks
    r0 = HC + V(.06 * sx, -.07, .09)
    tube(part('hair', M['hair'], 'head'), [r0, r0 + V(.035 * sx, -.03, -.02), HC + V(.105 * sx, -.07, -.06), HC + V(.11 * sx, -.05, -.16)], [.016, .016, .011, .003], 6, flat=.5)

# ------------------------------------------------------------------ torso
def torso_ring(z):
    rx = .145 + .05 * math.exp(-((z - 1.38) / .12) ** 2) + .012 * (z < 1.05)
    ry = .105 + .025 * math.exp(-((z - 1.33) / .12) ** 2)
    return ring((0, 0, z), rx, ry, 20)


tw = blend_z([('hips', 1.0), ('spine', 1.2), ('chest', 1.38), ('neck', 1.56)])
loft(part('torso', M['robe_in'], tw), [torso_ring(z) for z in (.92, 1.0, 1.1, 1.2, 1.3, 1.4, 1.47)] + [ring((0, 0, 1.52), .09, .07, 20)])
# sculpted gold chest guard (two layered plates) + emissive sigil
plate(part('chestplate', M['gold'], tw), [(.15, -.128, 1.46), (-.15, -.128, 1.46), (-.11, -.14, 1.24), (.11, -.14, 1.24)], .016, 4, .03, V(0, -1, .1))
plate(part('chestplate2', M['robe'], tw), [(.10, -.15, 1.42), (-.10, -.15, 1.42), (-.06, -.158, 1.28), (.06, -.158, 1.28)], .008, 3, .02, V(0, -1, .1))
crystal(part('sigil', M['rune'], 'chest'), V(0, -.17, 1.30), V(0, -.17, 1.42), .025, 4, .5)
# high collar
coll = []
for z, r in ((1.46, .12), (1.56, .14), (1.68, .17)):
    coll.append([V(math.cos(a) * r, math.sin(a) * r * .9 + .02, z) for a in [math.radians(-30 + 240 * i / 15) for i in range(16)]])
loft(part('collar', M['robe'], blend_z([('chest', 1.45), ('neck', 1.6)])), coll, closed=False)
tube(part('collar_trim', M['gold'], blend_z([('chest', 1.45), ('neck', 1.6)])), coll[-1], .008, 6, caps=True)

# long open coat
def coat_w(co):
    if co.z > 1.0:
        return tw(co)
    return skirt_weights(1.0, .15, follow=.8)(co)


rings = []
for z in (1.47, 1.40, 1.28, 1.15, 1.02, .92, .75, .55, .35, .14):
    t = max(0.0, (1.0 - z) / .86)
    gap = math.radians(18 if z > 1.1 else 30)
    rx = .2 + .03 * (z > 1.2) + .22 * t * t + .05 * t
    ry = .14 + .03 * (z > 1.2) + .14 * t
    pts = []
    for i in range(29):
        a = -math.pi / 2 + gap + (TAU - 2 * gap) * i / 28
        zz = z - (.05 * abs(math.sin(a * 3)) if z < .2 else 0)
        pts.append(V(math.cos(a) * rx, math.sin(a) * ry + .015, zz))
    rings.append(pts)
loft(part('coat', M['robe'], coat_w), rings, closed=False)
tube(part('coat_hem', M['gold'], coat_w), rings[-1], .01, 6)
for ringpts in (rings[0], rings[4]):
    pass
# gold coat edge trim down the opening
for side in (0, -1):
    tube(part('coat_edge', M['gold'], coat_w), [r[side] for r in rings], .011, 6)
# runes around the coat skirt (emissive)
for i in range(10):
    a = math.radians(-50 + 280 * i / 9)
    p0 = V(math.cos(a) * .38, math.sin(a) * .26 + .015, .32)
    crystal(part('coat_rune', M['rune'], coat_w), p0 - V(0, 0, .03), p0 + V(0, 0, .05), .016, 4)

# belt, buckle, vials, tabard
loft(part('belt', M['leather'], 'hips'), [ring((0, 0, z), .17, .128, 24) for z in (.95, 1.03)])
box(part('buckle', M['gold'], 'hips'), V(0, -.135, .99), V(.08, .02, .07), .006)
crystal(part('buckle_gem', M['crystal'], 'hips'), V(0, -.15, .97), V(0, -.15, 1.01), .018, 4)
for i, x in enumerate((.10, .13, .155)):
    tube(part('vial', M['rune'], 'hips'), [V(x, -.11 + i * .03, .91), V(x, -.11 + i * .03, .99)], .013, 8)
    tube(part('vial_cap', M['gold'], 'hips'), [V(x, -.11 + i * .03, .99), V(x, -.11 + i * .03, 1.01)], .015, 8)
box(part('pouch', M['leather'], 'hips'), V(-.15, -.05, .93), V(.05, .06, .07), .01)


def tabard_w(co):
    t = max(0.0, min(1.0, (.95 - co.z) / .75))
    return {'hips': 1 - .6 * t, 'thigh.L': .3 * t, 'thigh.R': .3 * t}


plate(part('tabard', M['white'], tabard_w), [(.075, -.145, .94), (-.075, -.145, .94), (-.09, -.2, .22), (.09, -.2, .22)], .01, 4, .01, V(0, -1, -.05))
for x0, x1 in ((.075, .09), (-.075, -.09)):
    tube(part('tabard_trim', M['gold'], tabard_w), [V(x0, -.152, .94), V(x1, -.207, .22)], .009, 6)
for z in (.78, .58, .38):
    y = -.155 - (.94 - z) * .075
    crystal(part('tabard_rune', M['rune'], tabard_w), V(0, y, z - .05), V(0, y, z + .05), .03, 4, .5)

# shoulders: layered gold pauldrons over violet mantle
for s, k in (('L', 1), ('R', -1)):
    sw = blend_z([(f'upper_arm.{s}', 1.38), (f'shoulder.{s}', 1.5)])
    for j, (dx, dz, r) in enumerate(((.20, 1.47, 1.0), (.235, 1.415, .92), (.265, 1.36, .82))):
        ellipsoid(part('pauldron', M['gold'] if j != 1 else M['robe'], sw), V(dx * k, .0, dz), (.1 * r, .12 * r, .06 * r), 20, 10,
                  lambda u: V(0, 0, -.03 * max(0, -u.z)))
    crystal(part('pauldron_gem', M['crystal'], f'shoulder.{s}'), V(.2 * k, -.07, 1.49), V(.2 * k, -.1, 1.53), .015, 4)
    ua, fa, hd = bones[f'upper_arm.{s}'], bones[f'forearm.{s}'], bones[f'hand.{s}']
    tube(part('sleeve_up', M['robe'], f'upper_arm.{s}'), [ua.head_local, ua.head_local.lerp(ua.tail_local, .5), ua.tail_local], [.07, .072, .066], 14)
    tube(part('elbow', M['robe'], f'forearm.{s}'), [ua.tail_local - (ua.tail_local - ua.head_local).normalized() * .03, fa.head_local + (fa.tail_local - fa.head_local).normalized() * .04], .066, 12)
    tube(part('sleeve_lo', M['robe'], f'forearm.{s}'), [fa.head_local, fa.head_local.lerp(fa.tail_local, .55), fa.tail_local + (fa.tail_local - fa.head_local).normalized() * .02], [.064, .085, .12], 16, caps=False)
    tube(part('sleeve_lining', M['robe_in'], f'forearm.{s}'), [fa.head_local.lerp(fa.tail_local, .5), fa.tail_local], [.07, .11], 16, caps=False)
    tube(part('bracer', M['gold'], f'forearm.{s}'), [fa.head_local.lerp(fa.tail_local, .55), fa.tail_local.lerp(fa.head_local, .05)], [.045, .042], 10)
    # hand: palm + four fingers + thumb
    hdir = (hd.tail_local - hd.head_local).normalized()
    side_ax = hdir.cross(V(0, 0, 1)).normalized() if abs(hdir.z) < .95 else V(0, 1, 0)
    side_ax = V(0, 1, 0) if True else side_ax
    palm_n = hdir.cross(side_ax).normalized()
    pc = hd.head_local + hdir * .035
    ellipsoid(part('palm', M['skin'], f'hand.{s}'), pc, (.03, .022, .042), 12, 8)
    for f in range(4):
        base = pc + hdir * .035 + side_ax * (-.024 + .016 * f)
        L = .055 - .008 * abs(f - 1.3)
        tube(part('finger', M['skin'], f'hand.{s}'), [base, base + hdir * L * .5 + palm_n * .006 * k, base + hdir * L + palm_n * .016 * k], [.0085, .0078, .006], 6)
    tb = pc - side_ax * .028
    tube(part('thumb', M['skin'], f'hand.{s}'), [tb, tb - side_ax * .02 + hdir * .02, tb - side_ax * .028 + hdir * .045], [.01, .009, .007], 6)

# legs and armored boots
for s, k in (('L', 1), ('R', -1)):
    th, sh, ft = bones[f'thigh.{s}'], bones[f'shin.{s}'], bones[f'foot.{s}']
    tube(part('trouser', M['robe_in'], f'thigh.{s}'), [th.head_local + V(0, 0, .03), th.head_local.lerp(th.tail_local, .5), th.tail_local], [.09, .075, .06], 14)
    ellipsoid(part('knee', M['gold'], f'shin.{s}'), sh.head_local + V(0, -.045, 0), (.045, .03, .05), 12, 8)
    tube(part('boot', M['leather'], f'shin.{s}'), [sh.head_local, sh.head_local.lerp(sh.tail_local, .5), sh.tail_local + V(0, 0, -.03)], [.058, .055, .058], 14)
    plate(part('greave', M['gold'], f'shin.{s}'), [sh.head_local + V(.045, -.05, -.04), sh.head_local + V(-.045, -.05, -.04), sh.tail_local + V(-.045, -.055, .05), sh.tail_local + V(.045, -.055, .05)], .01, 3, .02, V(0, -1, 0))
    fp = [ft.head_local + V(0, .03, -.02), ft.head_local.lerp(ft.tail_local, .45) + V(0, 0, -.02), ft.tail_local + V(0, -.04, -.005)]
    tube(part('foot', M['leather'], f'foot.{s}'), fp, [.055, .05, .03], 12, flat=.7)
    plate(part('foot_plate', M['gold'], f'foot.{s}'), [fp[1] + V(.035, 0, .03), fp[1] + V(-.035, 0, .03), fp[2] + V(-.02, -.01, .015), fp[2] + V(.02, -.01, .015)], .008, 2, .01, V(0, 0, 1))

# cape
cw = blend_z([('cape3', .3), ('cape2', .75), ('cape1', 1.2), ('chest', 1.45)])
grid = []
NZ, NX = 16, 14
for j in range(NZ + 1):
    v = j / NZ
    z = 1.45 - 1.36 * v
    hw = .2 + .38 * v
    row = []
    for i in range(NX + 1):
        u = -1 + 2 * i / NX
        y = .15 + .22 * v - .10 * u * u * (0.4 + v) + .02 * math.sin(u * 7 + v * 5) * v
        zz = z - (.06 * abs(math.sin(u * 9)) if j == NZ else 0)
        row.append(V(u * hw, y, zz))
    grid.append(row)
cbm = part('cape', M['robe'], cw)
vg = [[cbm.verts.new(p) for p in row] for row in grid]
for j in range(NZ):
    for i in range(NX):
        cbm.faces.new((vg[j][i], vg[j][i + 1], vg[j + 1][i + 1], vg[j + 1][i]))
tube(part('cape_hem_runes', M['rune'], cw), [p + V(0, .004, .03) for p in grid[-3]], .007, 5)
tube(part('cape_clasp', M['gold'], 'chest'), [V(.17, -.02, 1.47), V(.12, .12, 1.47), V(-.12, .12, 1.47), V(-.17, -.02, 1.47)], .016, 8)

# staff (independent weapon bone)
gx, gy = -.58, -.04
sb = part('staff', M['shaft'], 'weapon')
tube(sb, [V(gx, gy, .02), V(gx, gy, 1.0), V(gx, gy, 2.02)], [.016, .019, .018], 10)
for z in (.30, .78, 1.08, 1.6, 1.98):
    torus(part('staff_ring', M['gold'], 'weapon'), V(gx, gy, z), .024, .008, 16, 6)
torus(part('staff_crown', M['gold'], 'weapon'), V(gx, gy, 2.17), .13, .014, 36, 8, axis='Y')
torus(part('staff_crown2', M['gold'], 'weapon'), V(gx, gy, 2.17), .085, .008, 28, 6, axis='Y')
crystal(part('staff_core', M['crystal'], 'weapon'), V(gx, gy, 2.06), V(gx, gy, 2.30), .045, 6)
for sx in (-1, 1):
    tube(part('staff_prong', M['gold'], 'weapon'), [V(gx, gy, 2.0), V(gx + .09 * sx, gy, 2.08), V(gx + .15 * sx, gy, 2.2), V(gx + .1 * sx, gy, 2.34)], [.014, .012, .009, .003], 6)
crystal(part('staff_tip', M['crystal'], 'weapon'), V(gx, gy, 2.29), V(gx, gy, 2.52), .02, 4)
crystal(part('staff_foot', M['crystal'], 'weapon'), V(gx, gy, .06), V(gx, gy, -.12), .016, 4)
tube(part('staff_grip', M['leather'], 'weapon'), [V(gx, gy, .85), V(gx, gy, 1.02)], .021, 10)

# floating artifacts
for i, (bn, kind) in enumerate((('artifact1', 'card'), ('artifact2', 'gem'), ('artifact3', 'card'))):
    c = bones[bn].head_local
    if kind == 'card':
        box(part('artifact_card', M['robe_in'], bn), c, V(.085, .008, .12), .006)
        plate(part('artifact_rune', M['rune'], bn), [c + V(.03, -.006, .045), c + V(-.03, -.006, .045), c + V(-.03, -.006, -.045), c + V(.03, -.006, -.045)], .002, 1, 0, V(0, -1, 0))
        tube(part('artifact_trim', M['gold'], bn), [c + V(.045, -.006, .062), c + V(-.045, -.006, .062), c + V(-.045, -.006, -.062), c + V(.045, -.006, -.062), c + V(.045, -.006, .062)], .004, 4)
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
    A.arm(p, 'L', (.36, -.30, 1.28 + .015 * breathe), (.6, .3, -.6), hand_dir=(.4, -.6, .5))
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
act('Light2', [(0, jab), (4, sweep_a), (8, sweep_b), (12, sweep_b)])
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
act('Special', [(0, idle_pose(0)), (8, s0), (12, s1), (26, s1)])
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
