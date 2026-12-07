"""Procedural texture authoring for Nexus Convergence fighters (original Architect Industries code).

Everything here is generated inside Blender with numpy: tileable fabric weaves, engraved
gold filigree, lamellar armour plates, hakama cloud patterns, rune glyph sheets, hair strand
maps and painted face sheets. Images are packed into the .blend and exported in the GLB
(as WebP), so the game uses the same surface detail the Cycles renders show.

UV convention (see nxlib.loft/plate): UVs are in metres, so `tile` is the texture repeat
size in metres. Faces use a lat-long sheet (u = longitude from the front, v = latitude).
"""
import math
import numpy as np
import bpy

TAU = math.pi * 2


# ------------------------------------------------------------------ numpy helpers
def grid(n, m=None):
    m = m or n
    y, x = np.mgrid[0:m, 0:n].astype(np.float64)
    return x / n, y / m


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def noise(n, feat, seed, m=None, aniso=(1.0, 1.0)):
    """Tileable band-limited noise in 0..1; `feat` is roughly features per tile."""
    m = m or n
    rng = np.random.default_rng(seed)
    w = rng.standard_normal((m, n))
    fx = np.fft.fftfreq(n) * n
    fy = np.fft.fftfreq(m) * m
    FX, FY = np.meshgrid(fx, fy)
    k = np.sqrt((FX / aniso[0]) ** 2 + (FY / aniso[1]) ** 2)
    amp = np.exp(-(k / feat) ** 2)
    amp[0, 0] = 0
    out = np.real(np.fft.ifft2(np.fft.fft2(w) * amp))
    out -= out.min()
    return out / (out.max() + 1e-9)


def fbm(n, feat, seed, octaves=4, m=None):
    acc, a, tot = 0, 1.0, 0
    for o in range(octaves):
        acc = acc + a * noise(n, feat * 2 ** o, seed + o, m)
        tot += a
        a *= .5
    return acc / tot


def normal_from_height(h, strength=2.0):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength * h.shape[1] / 256
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength * h.shape[0] / 256
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * .5 + .5


def srgb(c):
    return np.array(c, dtype=np.float64)


def colorize(h, c0, c1):
    return srgb(c0)[None, None, :] * (1 - h[..., None]) + srgb(c1)[None, None, :] * h[..., None]


def image(name, rgb, alpha=None, colorspace='sRGB'):
    """Create a packed Blender image from an (H, W, 3) array in 0..1 (row 0 = v 0)."""
    h, w = rgb.shape[:2]
    a = np.ones((h, w)) if alpha is None else alpha
    px = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]).astype(np.float32)
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    im.colorspace_settings.name = colorspace
    im.pixels.foreach_set(px.ravel())
    im.file_format = 'PNG'
    im.pack()
    return im


# ------------------------------------------------------------------ patterns
def fabric(n, threads, base, seed, var=.18, dark=.75):
    x, y = grid(n)
    tx, ty = np.modf(x * threads)[0], np.modf(y * threads)[0]
    cell = (np.floor(x * threads) + np.floor(y * threads)) % 2
    warp = np.sin(np.pi * tx) * (.65 + .35 * np.sin(np.pi * ty))
    weft = np.sin(np.pi * ty) * (.65 + .35 * np.sin(np.pi * tx))
    h = np.where(cell > 0, warp, weft)
    nz = fbm(n, 3, seed, 3)
    shade = dark + (1 - dark) * h
    col = srgb(base)[None, None, :] * (shade * (1 - var / 2 + var * nz))[..., None]
    return col, h * .6 + nz * .4


def filigree(n, base, seed, lines=7, width=.07, deep=.45):
    """Engraved scrollwork: contour lines of smooth tileable noise."""
    f = noise(n, 3.2, seed) * .7 + noise(n, 6, seed + 9) * .3
    d = np.abs(np.modf(f * lines)[0] - .5)
    line = smooth(.5 - width, .5, d)  # 1 on each contour line
    wear = fbm(n, 4, seed + 3, 3)
    shade = (1 - deep * line) * (.86 + .22 * wear)
    col = srgb(base)[None, None, :] * shade[..., None]
    return col, 1 - line


def lamellar(n, rows, base, seed, seam=(.06, .06, .07), rivet=(.75, .72, .7)):
    """Overlapping armour lames with seams, bevel shading, rivets and wear."""
    x, y = grid(n)
    fv = np.modf(y * rows)[0]
    h = .25 + .75 * smooth(0, .9, fv) - .5 * smooth(.88, 1, fv)
    seam_m = 1 - smooth(0, .07, fv)
    cols = rows * 3
    fu = np.modf(x * cols)[0]
    rv = np.exp(-(((fu - .5) / .09) ** 2 + ((fv - .78) / .07) ** 2))
    wear = fbm(n, 5, seed, 4)
    scratch = noise(n, 40, seed + 5, aniso=(6, .4))
    scratch = smooth(.78, .9, scratch)
    col = srgb(base)[None, None, :] * (.72 + .3 * h + .08 * wear - .12 * scratch)[..., None]
    col = col * (1 - seam_m[..., None]) + srgb(seam)[None, None, :] * seam_m[..., None]
    col = col * (1 - rv[..., None]) + srgb(rivet)[None, None, :] * rv[..., None]
    return col, h * .7 + rv * .5 - scratch * .1


def clouds(n, base, line, seed, bands=4, width=.08):
    """Stylised swirling cloud/dragon-scale bands (grey on black) for the hakama."""
    f = noise(n, 2.4, seed) * .75 + noise(n, 5, seed + 1) * .25
    d = np.abs(np.modf(f * bands)[0] - .5)
    m = smooth(.5 - width, .5 - width * .4, d)
    fill = smooth(.3, .45, np.modf(f * bands)[0]) * (1 - smooth(.45, .6, np.modf(f * bands)[0]))
    wv, _ = fabric(n, 48, (1, 1, 1), seed + 7, .1, .82)
    col = colorize(np.clip(m + fill * .25, 0, 1), base, line) * wv
    return col, m


def runes(n, seed, cells=2, ink=(1, 1, 1)):
    """Glyph sheet: magic circles with spokes and rune strokes; returns (rgb, alpha)."""
    rng = np.random.default_rng(seed)
    x, y = grid(n)
    cx, cy = np.modf(x * cells)[0] - .5, np.modf(y * cells)[0] - .5
    r = np.sqrt(cx ** 2 + cy ** 2)
    ang = np.arctan2(cy, cx)
    a = np.zeros_like(x)
    a = np.maximum(a, 1 - smooth(.008, .02, np.abs(r - .40)))
    a = np.maximum(a, 1 - smooth(.005, .014, np.abs(r - .33)))
    a = np.maximum(a, 1 - smooth(.004, .012, np.abs(r - .16)))
    spokes = np.abs(np.modf((ang / TAU + .5) * 8)[0] - .5)
    a = np.maximum(a, (1 - smooth(.01, .04, spokes * r * 2)) * ((r > .16) & (r < .33)))
    # small glyph ticks between the two outer rings
    tick = np.abs(np.modf((ang / TAU + .5) * 24)[0] - .5)
    a = np.maximum(a, (1 - smooth(.04, .09, tick)) * ((r > .345) & (r < .385)))
    # diamond at centre
    dmd = np.abs(cx) + np.abs(cy)
    a = np.maximum(a, 1 - smooth(.004, .014, np.abs(dmd - .09)))
    col = np.ones((n, n, 3)) * srgb(ink)[None, None, :]
    return col, np.clip(a, 0, 1)


def strands(n, base, tip, seed, sheen=.25):
    """Hair strand map: fine lines along v with clumping and a root-to-tip gradient (v in metres)."""
    s = noise(n, 60, seed, aniso=(1, .05))
    c = noise(n, 10, seed + 1, aniso=(1, .1))
    h = s * .65 + c * .35
    x, y = grid(n)
    col = colorize(h, np.array(base) * .55, base)
    col = col + sheen * smooth(.6, .95, s)[..., None]
    return col, h


# ------------------------------------------------------------------ face sheets
def face_sheet(n, skin, brow, iris, lips, seed, lash=(.10, .07, .09), mask=None, scar=False):
    """Lat-long face texture matching nxlib head sculpts (front = u .5, v .5 = equator).

    Feature positions are in unit-sphere coordinates as used by the sculpt functions:
    eyes at x=+-.36 z=.10, brows z~.22, mouth z~-.56.
    """
    w, h = n * 2, n
    u, v = grid(w, h)
    lon = (u - .5) * TAU
    lat = (v - .5) * math.pi
    X = np.sin(lon) * np.cos(lat)
    Y = -np.cos(lon) * np.cos(lat)
    Z = np.sin(lat)
    front = np.clip(-Y, 0, 1)
    nz = fbm(w, 6, seed, 3, h)
    col = srgb(skin)[None, None, :] * (.94 + .1 * nz)[..., None]
    # soft modelling: warmer cheeks, cooler jaw underside, darker temples
    blush = sum(np.exp(-(((X - .5 * s) / .2) ** 2 + ((Z + .12) / .15) ** 2)) for s in (-1, 1)) * front
    col = col * (1 - .10 * blush[..., None]) + srgb((.85, .35, .35))[None, None, :] * (.10 * blush)[..., None]
    jaw = smooth(-.55, -.95, Z)
    col = col * (1 - .22 * jaw[..., None])
    eye_l = []
    for s in (-1, 1):
        ex = X - .36 * s
        dx = ex / .135
        upper = .10 + .062 * np.clip(1 - dx ** 2, 0, 1) - .012 * s * ex / .12
        lower = .10 - .034 * np.clip(1 - dx ** 2, 0, 1)
        inside = (np.abs(dx) < 1) & (Z < upper) & (Z > lower) & (front > .3)
        sclera = inside.astype(float)
        col = col * (1 - sclera[..., None]) + srgb((.93, .92, .95))[None, None, :] * sclera[..., None]
        ir = np.sqrt((ex / .055) ** 2 + ((Z - .11) / .055) ** 2)
        iris_m = (ir < 1) & inside
        ring = np.clip(1 - ir, 0, 1)
        ic = srgb(iris)[None, None, :] * (.55 + .7 * ring)[..., None]
        col = np.where(iris_m[..., None], ic, col)
        col = np.where(((ir < .42) & inside)[..., None], srgb((.03, .02, .04))[None, None, :], col)
        glint = np.exp(-(((ex + .015) / .012) ** 2 + ((Z - .125) / .012) ** 2)) * inside
        col = col + glint[..., None] * .8
        # upper lash line + lid crease
        lid = (np.abs(dx) < 1.08) & (np.abs(Z - upper) < .011) & (front > .3)
        col = np.where(lid[..., None], srgb(lash)[None, None, :], col)
        crease = (np.abs(dx) < .9) & (np.abs(Z - upper - .035) < .006) & (front > .3)
        col = col * (1 - .25 * crease[..., None])
        # brows: thick, angled up and out
        by = .22 + .035 * np.clip(1 - ((ex - .02 * s) / .14) ** 2, 0, 1) + .03 * s * ex / .14
        brow_m = (np.abs(ex / .15) < 1) & (np.abs(Z - by) < .03 - .012 * np.abs(ex / .15)) & (front > .3)
        col = np.where(brow_m[..., None], srgb(brow)[None, None, :] * (.85 + .3 * nz[..., None]), col)
    # nose shading and nostrils
    ns = np.exp(-((X / .05) ** 2 + ((Z + .30) / .03) ** 2)) * front
    col = col * (1 - .25 * ns[..., None])
    for s in (-1, 1):
        nos = np.exp(-(((X - .05 * s) / .022) ** 2 + ((Z + .30) / .014) ** 2)) * front
        col = col * (1 - .5 * nos[..., None])
    # lips
    ly = Z + .56
    lip_up = (np.abs(X / .15) < 1) & (ly < .02 + .012 * np.cos(X / .15 * math.pi)) & (ly > -.004) & (front > .5)
    lip_lo = (np.abs(X / .13) < 1) & (ly < -.004) & (ly > -.045 * np.clip(1 - (X / .13) ** 2, 0, 1) - .004) & (front > .5)
    col = np.where((lip_up | lip_lo)[..., None], srgb(lips)[None, None, :] * (.9 + .15 * nz[..., None]), col)
    seam = (np.abs(X / .15) < 1) & (np.abs(ly + .004) < .006) & (front > .5)
    col = col * (1 - .55 * seam[..., None])
    if scar:
        sc = (np.abs(X - .42 - (Z - .1) * .25) < .008) & (Z > -.15) & (Z < .32) & (front > .3)
        col = col * (1 - .3 * sc[..., None])
    return col, nz


# ------------------------------------------------------------------ materials
def tex_material(name, color_img=None, normal_img=None, tile=(.2, .2), metal=0.0, rough=.5,
                 normal_strength=1.0, emit_img=None, emit_color=(1, 1, 1), strength=0.0,
                 alpha_img=False, alpha=1.0, base=(1, 1, 1)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N['Principled BSDF']
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Base Color'].default_value = (*base, 1)
    m.diffuse_color = (*base, 1)
    uv = N.new('ShaderNodeUVMap')
    uv.uv_map = 'UVMap'
    mp = N.new('ShaderNodeMapping')
    mp.vector_type = 'POINT'
    if not isinstance(tile, (tuple, list)):
        tile = (tile, tile)
    mp.inputs['Scale'].default_value = (1 / tile[0], 1 / tile[1], 1)
    L.new(uv.outputs['UV'], mp.inputs['Vector'])

    def tex(img, cs=None):
        t = N.new('ShaderNodeTexImage')
        t.image = img
        if cs:
            img.colorspace_settings.name = cs
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    if color_img is not None:
        t = tex(color_img)
        L.new(t.outputs['Color'], bsdf.inputs['Base Color'])
        if alpha_img:
            L.new(t.outputs['Alpha'], bsdf.inputs['Alpha'])
    if normal_img is not None:
        t = tex(normal_img, 'Non-Color')
        nm = N.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = normal_strength
        L.new(t.outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if emit_img is not None:
        t = tex(emit_img)
        L.new(t.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = strength
    elif strength > 0:
        bsdf.inputs['Emission Color'].default_value = (*emit_color, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
    if alpha_img or alpha < 1:
        if alpha < 1:
            bsdf.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
    return m


def pbr_set(name, n, kind, tile, seed, metal=0.0, rough=.5, nstr=1.0, **kw):
    """Convenience: build colour + normal images for a pattern and return a material."""
    col, h = kind(n, seed=seed, **kw)
    ci = image(name + '_col', col)
    ni = image(name + '_nrm', normal_from_height(h, 2.0), colorspace='Non-Color')
    return tex_material(name, ci, ni, tile, metal, rough, nstr)
