"""Shared body-part builders for Nexus Convergence roster fighters (original Architect Industries code)."""
import math
from mathutils import Vector
from nxlib import V, TAU, Part, tube, ellipsoid


def g(x, s=1.0):
    return math.exp(-(x / s) ** 2)


def circle(c, axis, r, n=24, a0=0.0, a1=TAU, close=True):
    axis = Vector(axis).normalized()
    ref = V(0, 0, 1) if abs(axis.z) < .9 else V(1, 0, 0)
    n1 = axis.cross(ref).normalized()
    n2 = axis.cross(n1)
    cnt = n if close else n + 1
    pts = [Vector(c) + (n1 * math.cos(a0 + (a1 - a0) * i / n) + n2 * math.sin(a0 + (a1 - a0) * i / n)) * r for i in range(cnt)]
    return pts + [pts[0]] if close else pts


def human_face(jaw=.03, nose=.048, brow=.016, chin=.011):
    """Sculpt function for a heroic human head (unit-sphere coords, front = -Y)."""
    def face(u):
        front = max(0.0, -u.y)
        off = V(0, 0, 0)
        if u.z < 0:
            k = -u.z
            off.x -= u.x * jaw * k ** 1.3
            off.y += .014 * max(0.0, u.y) * k
            off.y -= .014 * front * max(0.0, min(1.0, (k - .5) / .3))
        off.y -= brow * g(u.z - .25, .07) * front ** 2 * (1 - .3 * abs(u.x))
        nz = max(0.0, min(1.0, (.22 - u.z) / .52))
        prof = nz ** 1.4 if u.z > -.30 else g(u.z + .30, .045)
        off.y -= nose * g(u.x, .085) * prof * front ** 4
        for sx in (-1, 1):
            off.y += .017 * g(u.x - .36 * sx, .13) * g(u.z - .10, .085) * front
            cheek = g(u.x - .55 * sx, .16) * g(u.z + .04, .12) * front
            off.x += .007 * sx * cheek
            off.y -= .006 * cheek
            off.y += .005 * g(u.x - .48 * sx, .14) * g(u.z + .36, .12) * front
        off.y -= .009 * g(u.x, .16) * g(u.z + .56, .06) * front ** 2
        off.y += .003 * g(u.x, .15) * g(u.z + .565, .012) * front ** 2
        off.y -= chin * g(u.x, .22) * g(u.z + .84, .1) * front
        if u.z > .3:
            off.y += .008 * max(0, u.y)
        return off
    return face


def head_uv(HC, HR):
    def f(co):
        d = co - HC
        d = V(d.x / HR.x, d.y / HR.y, d.z / HR.z).normalized()
        return (.5 + math.atan2(d.x, -d.y) / TAU, .5 + math.asin(max(-1, min(1, d.z))) / math.pi)
    return f


def sph(HC, HR, az, el, r=1.0):
    a, e = math.radians(az), math.radians(el)
    return HC + V(math.sin(a) * math.cos(e) * HR.x, -math.cos(a) * math.cos(e) * HR.y, math.sin(e) * HR.z) * r


def hair_clump(part, mat, w, HC, HR, az0, el0, az1, el1, lift=.22, drop=0.0, width=.032, wave=.012, seed=0.0, steps=8, spike=0.0):
    pts, rad = [], []
    for i in range(steps):
        t = i / (steps - 1)
        az = az0 + (az1 - az0) * t
        el = el0 + (el1 - el0) * t
        r = 1.03 + lift * math.sin(math.pi * min(1.0, t * 1.25)) * (1 - .4 * t) + spike * t
        p = sph(HC, HR, az, el, r)
        p.z -= drop * t * t
        p.x += wave * math.sin(t * 7 + seed) * t
        pts.append(p)
        rad.append(width * (0.75 + .5 * math.sin(math.pi * min(1, t * 1.6 + .1))) * (1 - t) ** .7 + .002)
    tube(part('hair', mat, w), pts, rad, 8, flat=.42)


def hand(part, bones, s, mat, fist=0.0, claw=None, scale=1.0, nail_mat=None):
    """Palm, four fingers and thumb on hand.<s>; fist 0..1 curls the fingers."""
    k = 1 if s == 'L' else -1
    hd = bones[f'hand.{s}']
    hdir = (hd.tail_local - hd.head_local).normalized()
    side_ax = V(0, 1, 0)
    palm_n = hdir.cross(side_ax).normalized()
    pc = hd.head_local + hdir * .035 * scale
    ellipsoid(part('palm', mat, f'hand.{s}'), pc, (.03 * scale, .023 * scale, .042 * scale), 12, 8)
    for f in range(4):
        base = pc + hdir * .035 * scale + side_ax * (-.024 + .016 * f) * scale
        L = (.056 - .008 * abs(f - 1.3)) * scale
        c = fist
        p1 = base + hdir * L * .5 * (1 - .4 * c) + palm_n * (.006 + .02 * c) * k
        p2 = p1 + (hdir * (1 - c) + palm_n * k * c).normalized() * L * .5
        tube(part('finger', mat, f'hand.{s}'), [base, p1, p2], [.0088 * scale, .008 * scale, .006 * scale], 6)
        if claw is not None:
            d = (p2 - p1).normalized()
            from nxlib import crystal
            crystal(part('claw', nail_mat or claw, f'hand.{s}'), p2 - d * .004, p2 + d * .03 * scale + palm_n * k * .01, .006 * scale, 4, .2)
    tb = pc - side_ax * .028 * scale
    tube(part('thumb', mat, f'hand.{s}'), [tb, tb - side_ax * .02 * scale + hdir * .02 * scale, tb - side_ax * .028 * scale + hdir * (.045 - .015 * fist) * scale + palm_n * k * .015 * fist], [.01 * scale, .009 * scale, .007 * scale], 6)
