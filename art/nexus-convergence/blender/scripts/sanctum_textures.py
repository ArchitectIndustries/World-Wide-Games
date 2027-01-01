"""Author the tiling texture sets for the Arcane Sanctum (numpy + Pillow, no Blender needed).

python3 sanctum_textures.py <out_dir>
Every map is generated here from seeded periodic noise and drawn shapes, so the stage has no
third-party texture. Maps: *_color (sRGB), *_normal (OpenGL +Y), *_orm (AO, roughness, metal).
"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(41)


def noise(n, beta, lo=0, hi=None, aspect=1.0):
    """Periodic fractal noise in 0..1, spectral slope beta, band limited to [lo, hi] cycles."""
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f * aspect, f)
    r = np.hypot(fx, fy)
    r[0, 0] = 1
    amp = r ** (-beta / 2.0)
    amp[r < lo] = 0
    if hi:
        amp[r > hi] = 0
    amp[0, 0] = 0
    s = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((n, n)))).real
    s = (s - s.mean()) / (s.std() + 1e-9)
    return np.clip(s / 5 + .5, 0, 1)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normal(h, strength):
    dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.dstack([dx, dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def save(name, rgb):
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype('uint8')).save(os.path.join(OUT, name + '.png'))


def save_set(name, color, h, strength, rough, metal=None, ao=None):
    save(name + '_color', color)
    save(name + '_normal', normal(h, strength) * .5 + .5)
    o = np.ones_like(h)
    save(name + '_orm', np.dstack([o if ao is None else ao, rough, o * 0 if metal is None else metal]))


def lerp(a, b, t):
    return np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]


# ---------------------------------------------------------------- dressed marble
n = 1024
big, mid, fine = noise(n, 3.2, 1, 24), noise(n, 2.2, 6, 120), noise(n, .8, 60, 420)
warp = noise(n, 3.0, 1, 12)
vein = 1 - np.abs(noise(n, 2.8, 2, 60) - .5) * 2
vein = smooth(.965, 1, vein) * smooth(.42, .62, warp)
pits = smooth(.70, .80, noise(n, 1.1, 40, 260)) * smooth(.45, .6, mid)
scuff = smooth(.60, .74, noise(n, 1.6, 8, 300, aspect=.25))
col = lerp((.76, .74, .76), (.90, .87, .84), smooth(.2, .8, big))
col *= (.90 + .20 * mid)[..., None] * (.95 + .10 * fine)[..., None]
col = lerp(col, (.62, .50, .36), vein * .55)
col *= (1 - .42 * pits)[..., None]
h = mid * .55 + fine * .22 - pits * .55 - vein * .16
save_set('san_marble', col, h, 2.3, np.clip(.50 + .22 * (mid - .5) + .35 * pits - .14 * scuff + .12 * big - .06, .2, .95))

# ---------------------------------------------------------------- cliff rock
strata = noise(n, 2.4, 2, 160, aspect=.22).T
cr = np.abs(noise(n, 2.3, 3, 90) - .5) * 2
crack = 1 - smooth(0, .07, cr)
h = strata * .9 + mid * .5 + fine * .2 - crack * .6
col = lerp((.30, .25, .33), (.66, .57, .58), smooth(.25, .75, strata))
col *= (1 - .6 * crack)[..., None] * (.86 + .28 * fine)[..., None]
save_set('san_rock', col, h, 5.0, np.clip(.84 + .1 * (mid - .5), 0, 1))

# ---------------------------------------------------------------- carved frieze (tiles in U)
W, H = 1024, 256
S = 3
im = Image.new('L', (W * S, H * S), 0)
d = ImageDraw.Draw(im)


def poly(pts, v, width=0, close=True):
    pts = [(x * S, y * S) for x, y in pts]
    if width:
        d.line(pts + ([pts[0]] if close else []), fill=v, width=int(width * S), joint='curve')
    else:
        d.polygon(pts, fill=v)


def star(cx, cy, r0, r1, k, rot=0):
    return [(cx + math.cos(rot + math.pi * i / k) * (r0 if i % 2 == 0 else r1),
             cy + math.sin(rot + math.pi * i / k) * (r0 if i % 2 == 0 else r1)) for i in range(2 * k)]


for y0, y1 in ((8, 26), (230, 248)):
    d.rectangle([0, y0 * S, W * S, y1 * S], fill=205)
for k in range(4):  # convergence star, orbit ring and interlocking wing chevrons
    cx = 128 + 256 * k
    d.ellipse([(cx - 80) * S, (128 - 80) * S, (cx + 80) * S, (128 + 80) * S], outline=190, width=9 * S)
    poly(star(cx, 128, 70, 20, 4), 235)
    poly(star(cx, 128, 44, 17, 4, math.pi / 4), 165)
    d.ellipse([(cx - 13) * S, (128 - 13) * S, (cx + 13) * S, (128 + 13) * S], fill=255)
    for sx in (-1, 1):
        for j in range(3):
            x = cx + sx * (96 + j * 13)
            poly([(x, 50 + j * 14), (x + sx * 16, 128), (x, 206 - j * 14)], 200 - j * 18, 8, False)
im = im.filter(ImageFilter.GaussianBlur(2.2 * S)).resize((W, H), Image.LANCZOS)
relief = np.asarray(im, float) / 255
soft = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), float) / 255
cav = np.clip(1 - 1.5 * np.clip(soft - relief, 0, 1), .25, 1)
m = np.asarray(Image.fromarray((mid * 255).astype('uint8')).resize((W, H)), float) / 255
f = np.asarray(Image.fromarray((fine * 255).astype('uint8')).resize((W, H)), float) / 255
gold = smooth(.45, .62, relief) * smooth(.30, .44, m)
col = lerp((.74, .70, .70), (.96, .70, .32), gold) * (cav * (.85 + .3 * m))[..., None]
save_set('san_frieze', col, relief * 3.4 + m * .25 + f * .08, 3.0, np.clip(.62 - .32 * gold + .12 * (m - .5), .15, .95), gold * .92, cav)

# ---------------------------------------------------------------- blossom cards (alpha), 2 x 2 atlas
n = 512
im = Image.new('RGBA', (n * 2, n * 2), (236, 120, 176, 0))
d = ImageDraw.Draw(im)
r2 = np.random.default_rng(7)
for ax in range(2):
    for ay in range(2):
        cx0, cy0 = n * (ax + .5), n * (ay + .5)
        for i in range(150):
            a, r = r2.random() * 6.283, n * .40 * math.sqrt(r2.random())
            x, y, s, rot = cx0 + math.cos(a) * r, cy0 + math.sin(a) * r, n * (.045 + .035 * r2.random()), r2.random() * 6
            k = i / 150
            base = np.array([168, 62, 128]) * (1 - k) + np.array([255, 190 + 40 * r2.random(), 224]) * k
            for p in range(5):
                t = rot + p * 1.2566
                px, py = x + math.cos(t) * s * .6, y + math.sin(t) * s * .6
                q = [(px + math.cos(t) * s * .7 * math.cos(u) - math.sin(t) * s * .42 * math.sin(u),
                      py + math.sin(t) * s * .7 * math.cos(u) + math.cos(t) * s * .42 * math.sin(u)) for u in np.linspace(0, 6.283, 12)]
                d.polygon(q, fill=tuple(int(c) for c in base * (.9 + .1 * (p % 2))) + (255,))
            d.ellipse([x - s * .2, y - s * .2, x + s * .2, y + s * .2], fill=(255, 226, 150, 255))
im.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'san_blossom.png'))

# ---------------------------------------------------------------- banner cloth
W, H = 256, 512
im = Image.new('RGB', (W * 3, H * 3), (62, 30, 112))
d = ImageDraw.Draw(im)
S = 3
gold_c = (236, 184, 92)
for x0, w in ((10, 8), (24, 3)):
    d.rectangle([x0 * S, 0, (x0 + w) * S, H * S], fill=gold_c)
    d.rectangle([(W - x0 - w) * S, 0, (W - x0) * S, H * S], fill=gold_c)
cx, cy = W / 2, 190
d.ellipse([(cx - 78) * S, (cy - 78) * S, (cx + 78) * S, (cy + 78) * S], outline=gold_c, width=5 * S)
poly(star(cx, cy, 92, 17, 4), gold_c)
poly(star(cx, cy, 52, 16, 4, math.pi / 4), (150, 232, 255))
for j in range(4):
    y = 320 + j * 34
    poly([(cx - 62 + j * 9, y), (cx, y + 34), (cx + 62 - j * 9, y)], gold_c, 6, False)
a = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255
yy, xx = np.mgrid[0:H, 0:W]
weave = .93 + .07 * np.sin(xx * 2.1) * np.sin(yy * 2.1)
save('san_banner', a * weave[..., None])

# ---------------------------------------------------------------- crate wood (planks run in V)
n = 512
grain = noise(n, 1.9, 2, 220, aspect=.12)
yy, xx = np.mgrid[0:n, 0:n]
pl = (xx / n * 4) % 1
gap = np.minimum(pl, 1 - pl)
seam = 1 - smooth(.015, .06, gap)
tint = np.array([.86, 1.06, .94, 1.12])[(xx * 4 // n).astype(int)]
col = lerp((.20, .09, .07), (.56, .31, .19), smooth(.25, .75, grain)) * (tint * (1 - .8 * seam))[..., None]
save_set('san_wood', col, grain * .7 - seam * 2.2, 3.0, np.clip(.56 + .25 * (1 - grain) - .1, .2, .95), None, 1 - .7 * seam)
print('textures written to', OUT)
