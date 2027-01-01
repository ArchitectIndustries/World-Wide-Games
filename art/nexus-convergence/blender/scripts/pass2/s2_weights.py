"""Step 2: generic skin-weight cleanup (FIGHTER=<key>).
 - props (weapons, held orbs, drones) 100% on their bone
 - leg cross-talk: a vertex clearly on one leg loses the other leg's weights
 - strays: vertices whose dominant bone is far away while another bone is right next to them
 - long coats/robes (cfg coat): back/side cloth on hips + cape chain by height, legs keep only the leg core
 - light Laplacian smoothing on changed vertices, max 4 influences, normalised."""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.geometry import intersect_point_line
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

POSES = (("Run", (0, 5, 10, 15)), ("Light1", (3, 5, 9)), ("Heavy", (6, 11, 15, 18)), ("Idle", (0, 30)), ("Dash", (4, 8)))


def edge_stretch(tag):
    b = p2.body(); r = p2.rig(); me = b.data
    n = len(me.vertices)
    rest = np.empty(n * 3); me.vertices.foreach_get("co", rest); rest = rest.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
    L0 = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) + 1e-9
    out = {}
    for act, frames in POSES:
        worst, bad = 0.0, 0
        for f in frames:
            p2.pose_at(r, act, f)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = b.evaluated_get(dg); m2 = ev.to_mesh()
            P = np.empty(n * 3); m2.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
            ev.to_mesh_clear()
            q = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
            worst = max(worst, float(q.max()))
            bad += int((q > 1.6).sum() + (q < .45).sum())
        out[act] = (round(worst, 2), bad)
    r.animation_data.action = None
    print(f"[s2] {tag} edge stretch (max ratio, #edges >1.6x or <.45x over sampled frames): {out}")
    return out


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


cfg = p2.CFG
body, rig = p2.body(), p2.rig()
me = body.data
if '--nobefore' not in sys.argv:
    p2.snap_poses(p2.WORK + rf'\{p2.KEY}_before')
before = edge_stretch("before")
B = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones if b.use_deform}
names = [g.name for g in body.vertex_groups]
gi = {n: i for i, n in enumerate(names)}
nv, ng = len(me.vertices), len(names)
W = np.zeros((nv, ng))
for v in me.vertices:
    for g in v.groups:
        W[v.index, g.group] = g.weight
P = np.array([tuple(body.matrix_world @ v.co) for v in me.vertices])
bones = [n for n in names if n in B]
bi = np.array([gi[n] for n in bones])


def segd(p, bone):
    h, t = B[bone]
    q, f = intersect_point_line(Vector(p), h, t)
    f = min(max(f, 0.0), 1.0)
    return (Vector(p) - (h + (t - h) * f)).length


D = np.array([[segd(p, b) for b in bones] for p in P])   # nv x nbones distances
newW = W.copy()
changed = np.zeros(nv, bool)

# ---- 1. props 100% on their bone
props = [p for p in cfg["props"] if p in gi]
locked = np.zeros(nv, bool)
for pr in props:
    c = W[:, gi[pr]]
    sel = c > .5
    print(f"[s2] prop {pr}: {int((c > .999).sum())} verts at 100% before, {int(sel.sum())} after")
    newW[sel] = 0; newW[sel, gi[pr]] = 1.0
    locked |= sel
    changed |= sel & (c <= .999)

# ---- 2. leg cross-talk (below the hips)
LEGS = {"L": ("thigh.L", "shin.L", "foot.L"), "R": ("thigh.R", "shin.R", "foot.R")}
hip_z = (rig.matrix_world @ rig.data.bones["hips"].head_local).z
dL = D[:, [bones.index(b) for b in LEGS["L"]]].min(1)
dR = D[:, [bones.index(b) for b in LEGS["R"]]].min(1)
cross = 0
# tested on all 7 fighters: moving the other leg's weights increased stretched/crushed edges, so it is off
for i in (np.where((P[:, 2] < hip_z) & ~locked)[0] if os.environ.get("LEG_XTALK") else []):
    own, other = ("L", "R") if dL[i] < dR[i] else ("R", "L")
    if abs(dL[i] - dR[i]) < .08:
        continue
    ow = sum(newW[i, gi[b]] for b in LEGS[other] if b in gi)
    if ow > .02:
        for bo, bn in zip(LEGS[other], LEGS[own]):
            if bo in gi and bn in gi:
                newW[i, gi[bn]] += newW[i, gi[bo]]; newW[i, gi[bo]] = 0
        cross += 1; changed[i] = True
print(f"[s2] leg cross-talk fixed on {cross} verts")

# ---- 3. coat / robe on the cape chain
coat_n = 0
if cfg["coat"]:
    R0, R1 = .13, .19
    c1n, c2n, c3n = cfg["coat"]
    top = B[c1n][0].z
    j1, j2 = B[c2n][0].z, B[c3n][0].z
    hy = (rig.matrix_world @ rig.data.bones["hips"].head_local).y
    d = np.minimum(dL, dR)
    near = np.where(dL <= dR, 0, 1)
    capesum = sum(W[:, gi[c]] for c in cfg["coat"])
    z, y = P[:, 2], P[:, 1] - hy
    domn = np.array([names[int(k)] for k in np.argmax(W, 1)])
    lowbody = np.isin(domn, ['hips', 'spine', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R'] + list(cfg['coat']))
    region = (z < top + .02) & ~locked & lowbody & ((capesum > .2) | ((z < hip_z) & (d > R0)))
    coat = np.where(z < hip_z, ss(R0, R1, d), 1.0)
    coat = np.where(z < .16, 0.0, coat)
    back = ss(*cfg.get("coat_back", (-.22, .08)), y)
    if cfg.get("coat_front_keep"):  # front flaps keep their original weights; only the back/side coat is redone
        region &= back > .35
    down = ss(top, top - .2, z)
    fr = cfg.get("coat_front", .40)
    cape_total = down * (fr + (1 - fr) * back)
    c3 = ss(j2 + .08, j2 - .08, z)
    c2 = ss(j1 + .08, j1 - .08, z) - c3
    c1 = 1 - c2 - c3
    thigh_front = (1 - back) * ss(.30, .12, d) * .30 * down
    root = rig.data.bones[c1n].parent.name
    for i in np.where(region)[0]:
        side = "LR"[near[i]]
        leg = np.zeros(ng)
        if z[i] < hip_z:
            for b in LEGS[side] + ("hips",):
                leg[gi[b]] = newW[i, gi[b]]
            if leg.sum() < 1e-6:
                leg[gi[min(LEGS[side], key=lambda b: D[i, bones.index(b)])]] = 1
            leg /= leg.sum()
        else:
            leg = newW[i] / max(newW[i].sum(), 1e-9)
        cw = np.zeros(ng)
        cw[gi[c1n]] = cape_total[i] * c1[i]; cw[gi[c2n]] = cape_total[i] * c2[i]; cw[gi[c3n]] = cape_total[i] * c3[i]
        if z[i] < hip_z:
            cw[gi["thigh." + side]] = thigh_front[i]
        cw[gi["hips" if z[i] < hip_z else root]] += max(0.0, 1 - cw.sum())
        newW[i] = leg * (1 - coat[i]) + cw * coat[i]
        changed[i] = True; coat_n += 1
    print(f"[s2] coat region reweighted: {coat_n} verts (top z {top:.2f}, joints {j1:.2f}/{j2:.2f}, root {root})")

# ---- 4. strays: dominant bone far away while another (non-prop) bone is right next to the vertex
stray = 0
nonprop = np.array([b not in props for b in bones])
for i in np.where(~locked)[0]:
    dom = names[int(np.argmax(newW[i]))]
    if dom not in B:
        continue
    dd = D[i, bones.index(dom)]
    j = int(np.argmin(np.where(nonprop, D[i], 9)))
    if dd > .30 and D[i, j] < .12 and D[i, j] < dd * .4:
        newW[i] = 0; newW[i, gi[bones[j]]] = 1.0
        stray += 1; changed[i] = True
print(f"[s2] strays reassigned: {stray}")

# ---- 5. smoothing on changed verts (+1 ring), locked props restored
E = np.array([tuple(e.vertices) for e in me.edges])
nbr = [[] for _ in range(nv)]
for a, b in E:
    nbr[a].append(b); nbr[b].append(a)
free = changed.copy()
for a, b in E:
    if changed[a] or changed[b]:
        free[a] = free[b] = True
free &= ~locked
for it in range(4 if cfg["coat"] else 2):
    avg = np.array([newW[n].mean(axis=0) if n else newW[k] for k, n in enumerate(nbr)])
    newW[free] = .5 * newW[free] + .5 * avg[free]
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
    for i in np.where(newW[:, j] > 0)[0]:
        g.add([int(i)], float(newW[i, j]), "REPLACE")
ok = all(any(abs(newW[i, gi[p]] - 1) < 1e-6 for p in props) for i in np.where(locked)[0])
print(f"[s2] props 100% on their bones: {ok} ({int(locked.sum())} verts); changed verts {int(free.sum())}")
after = edge_stretch("after")
bpy.ops.wm.save_mainfile()
print("[s2] done")





