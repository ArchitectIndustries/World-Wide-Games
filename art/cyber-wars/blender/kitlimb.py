"""Organic bark-wrapped limbs shared by the architecture kit and the trees."""
from cwlib import *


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
    return from_bm(name, bm, mat)

