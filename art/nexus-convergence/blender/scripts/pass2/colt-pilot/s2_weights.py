"""Step 2: skin-weight cleanup for Colt Vesper (legs vs long coat, strays, revolvers).
blender -b colt_pass2.blend --factory-startup -P s2_weights.py"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.geometry import intersect_point_line
sys.path.insert(0, r"D:\TRELLIS2\tools\colt")
import common as C, metrics, os
R0, R1 = float(os.environ.get("COLT_R0", ".13")), float(os.environ.get("COLT_R1", ".19"))

body = bpy.data.objects[C.BODY]; rig = bpy.data.objects[C.RIG]
me = body.data
before = metrics.edge_stretch("before")

B = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones}
names = [g.name for g in body.vertex_groups]
gi = {n: i for i, n in enumerate(names)}
nv, ng = len(me.vertices), len(names)
W = np.zeros((nv, ng))
for v in me.vertices:
    for g in v.groups:
        W[v.index, g.group] = g.weight
P = np.array([tuple(body.matrix_world @ v.co) for v in me.vertices])


def seg(p, bone):
    h, t = B[bone]
    q, f = intersect_point_line(Vector(p), h, t)
    f = min(max(f, 0.0), 1.0)
    return (Vector(p) - (h + (t - h) * f)).length, f


def ss(e0, e1, x):  # smoothstep
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


LEGS = {"L": ("thigh.L", "shin.L", "foot.L"), "R": ("thigh.R", "shin.R", "foot.R")}
CAPE = ("cape1", "cape2", "cape3")
WEAP = ("weapon", "weapon2")
locked = (W[:, gi["weapon"]] > .999) | (W[:, gi["weapon2"]] > .999)

# distance to each leg (thigh+shin+foot) and which side is nearest
dleg = np.zeros((nv, 2))
for i, p in enumerate(P):
    for k, side in enumerate("LR"):
        dleg[i, k] = min(seg(p, b)[0] for b in LEGS[side])
near_side = np.where(dleg[:, 0] <= dleg[:, 1], 0, 1)
d = dleg.min(axis=1)
z, y = P[:, 2], P[:, 1]

below = (z < 1.02) & ~locked
# 0 = leg core, 1 = coat; trousers/boots are within ~11 cm of the leg bones, the coat hangs farther out
coat = ss(R0, R1, d)
# boots and shins below the coat hem: always leg
coat = np.where(z < .16, 0.0, coat)

# --- leg weights for the leg core: keep the existing leg/hips mix, drop cape and other-side weights
legW = W.copy()
for i in np.where(below)[0]:
    side = "LR"[near_side[i]]
    keep = set(LEGS[side]) | {"hips"}
    row = np.array([legW[i, gi[n]] if n in keep else 0.0 for n in names])
    if row.sum() < 1e-6:  # fall back to the nearest leg bone
        best = min(LEGS[side], key=lambda b: seg(P[i], b)[0])
        row[gi[best]] = 1.0
    legW[i] = row / row.sum()

# --- coat weights: hips at the waist, sliding down the cape chain; back and sides fully on the cape,
# front flaps keep a little thigh so a raised knee does not poke through the cloth
coatW = np.zeros_like(W)
back = ss(-.22, .08, y)                         # 0 front flap .. 1 back/side
down = ss(1.0, .80, z)                          # 0 waist .. 1 below the upper coat
cape_total = down * (.40 + .60 * back)
# position along the cape chain by height: cape1 1.05-.78, cape2 .78-.52, cape3 .52-hem, 8 cm blends
j1, j2 = .78, .52
c3 = ss(j2 + .08, j2 - .08, z)
c2 = ss(j1 + .08, j1 - .08, z) - c3
c1 = 1 - c2 - c3
thigh_front = (1 - back) * ss(.30, .12, d) * .30 * down
for i in np.where(below)[0]:
    row = np.zeros(ng)
    row[gi["cape1"]] = cape_total[i] * c1[i]
    row[gi["cape2"]] = cape_total[i] * c2[i]
    row[gi["cape3"]] = cape_total[i] * c3[i]
    row[gi["thigh." + "LR"[near_side[i]]]] = thigh_front[i]
    row[gi["hips"]] = max(0.0, 1 - row.sum())
    coatW[i] = row

newW = W.copy()
m = coat[:, None]
newW[below] = (legW * (1 - m) + coatW * m)[below]

# --- strays in the upper body (e.g. scarf tails): dominant bone more than 35 cm away -> chest/neck/spine
upper_fix = 0
for i in np.where(~below & ~locked)[0]:
    dom = names[int(np.argmax(newW[i]))]
    if dom in B and seg(P[i], dom)[0] > .35:
        cand = ("chest", "neck", "spine", "hips", "head")
        best = min(cand, key=lambda b: seg(P[i], b)[0])
        row = np.zeros(ng); row[gi[best]] = 1.0
        newW[i] = row; upper_fix += 1

# --- Laplacian smoothing of the coat region only (weapons and leg core stay fixed)
E = np.array([tuple(e.vertices) for e in me.edges])
nbr = [[] for _ in range(nv)]
for a, b in E:
    nbr[a].append(b); nbr[b].append(a)
free = below & (coat > .05)
for it in range(6):
    avg = np.array([newW[n].mean(axis=0) if n else newW[i] for i, n in enumerate(nbr)])
    newW[free] = .5 * newW[free] + .5 * avg[free]
    newW[locked] = W[locked]

# --- limit to 4 influences, normalise, write back
for i in range(nv):
    row = newW[i]
    if (row > 0).sum() > 4:
        row[np.argsort(row)[:-4]] = 0
    row[row < .01] = 0
    s = row.sum()
    newW[i] = row / s if s > 0 else W[i]
for g in body.vertex_groups:
    g.remove(list(range(nv)))
for j, n in enumerate(names):
    g = body.vertex_groups[n]
    idx = np.where(newW[:, j] > 0)[0]
    for i in idx:
        g.add([int(i)], float(newW[i, j]), "REPLACE")

after = metrics.edge_stretch("after")
legs_on_coat = int(((newW[:, [gi[b] for b in ("thigh.L", "shin.L", "thigh.R", "shin.R")]].sum(1) > .3) & (d > R1) & (z < 1.0) & (back > .5)).sum())
print(f"[s2] coat-back verts >16cm from legs with leg weight >.3: {legs_on_coat}")
print(f"[s2] upper strays fixed: {upper_fix}; weapon verts locked: {int(locked.sum())}")
weap_ok = all(abs(newW[i, gi['weapon']] - 1) < 1e-6 or abs(newW[i, gi['weapon2']] - 1) < 1e-6 for i in np.where(locked)[0])
print(f"[s2] revolvers 100% on weapon/weapon2: {weap_ok}")
bpy.ops.wm.save_mainfile()
C.snap_poses(C.GAME + r"\pass2_work\weights_%d" % int(R0 * 100))
print("[s2] done")

