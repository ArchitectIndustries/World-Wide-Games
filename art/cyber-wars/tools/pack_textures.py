"""Pack CC0 Poly Haven scans and the rendered leaf cards into game textures.
<name>_c.webp: colour.  <name>_n.webp: normal X, normal Y, roughness.
python3 -I pack_textures.py <polyhaven texture dir> <blender out dir> <polyhaven models dir> <game stream dir>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
T, OUT, PH, DST = map(Path, sys.argv[1:5])
DST.mkdir(parents=True, exist_ok=True)


def load(p, size=None, gray=False):
    im = Image.open(p).convert('L' if gray else 'RGB')
    return np.asarray(im.resize((size, size), Image.LANCZOS) if size else im, np.float32) / 255


def save(a, name, q):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(DST / name, 'WEBP', quality=q, method=6)


def mirror(a):
    a = np.concatenate([a, a[::-1]], 0)
    return np.concatenate([a, a[:, ::-1]], 1)


def grade(c, sat=1, gain=(1, 1, 1), con=1):
    l = c @ np.array([.3, .59, .11], np.float32)
    c = l[..., None] + (c - l[..., None]) * sat
    m = c.mean((0, 1))
    return np.clip((c - m) * con + m, 0, 1) * np.array(gain, np.float32)


def pack(name, src, size=1024, q=78, **g):
    c, n = load(T / f'{src}_diffuse.jpg', size), load(T / f'{src}_nor_gl.jpg', size)
    r = load(T / f'{src}_rough.jpg', size, True)
    save(grade(c, **g), f'{name}_c.webp', q)
    save(np.dstack([n[..., 0], n[..., 1], r]), f'{name}_n.webp', 82)


pack('stone', 'mossy_rock', sat=.55, gain=(1.28, 1.20, 1.05), con=.85)
pack('carved', 'rock_pitted_mossy', sat=.28, gain=(.86, .84, .74))
pack('bark', 'bark_brown_02', sat=.9, gain=(.95, .92, .85))
pack('bark2', 'bark_willow_02', sat=.8, gain=(.66, .60, .50))
pack('planks', 'wood_table_worn', 512, sat=.55, gain=(1.9, 1.75, 1.5))
pack('metal', 'rusty_metal_04', 512, sat=0, gain=(1.5, 1.5, 1.5), con=.55)
pack('litter', 'forest_leaves_03', sat=.9, gain=(1.05, 1.0, .9))
pack('mud', 'brown_mud_leaves_01', sat=.8, gain=(.72, .74, .68))
pack('grass', 'forrest_ground_01', sat=.9, gain=(.62, .70, .50))
pack('path', 'stone_tiles_03', sat=.7, gain=(.80, .80, .74))
pack('pebble', 'ganges_river_pebbles', sat=.7, gain=(.8, .82, .78))
pack('linen', 'rough_linen', 512, sat=0, gain=(1.25, 1.25, 1.25))
pack('leather', 'brown_leather', 512, sat=.9, gain=(1.5, 1.4, 1.3))
# thatch and moss come from seam-free crops, mirrored so they tile
for name, src, box, g in (('thatch', 'reed_roof_03', (0, 330, 1024, 1024), dict(gain=(1.05, .98, .80))), ('moss', 'moss_wood', (480, 60, 830, 1000), dict(sat=.62, gain=(.50, .62, .48)))):
    def crop(k, gray=False):
        im = Image.open(T / f'{src}_{k}.jpg').convert('L' if gray else 'RGB').crop(box).resize((512, 512), Image.LANCZOS)
        return np.asarray(im, np.float32) / 255
    c, n, r = crop('diffuse'), crop('nor_gl'), crop('rough', True)
    c, r = mirror(c), mirror(r)
    nx = np.concatenate([n[..., 0], n[::-1, :, 0]], 0)
    nx = np.concatenate([nx, 1 - nx[:, ::-1]], 1)
    ny = np.concatenate([n[..., 1], 1 - n[::-1, :, 1]], 0)
    ny = np.concatenate([ny, ny[:, ::-1]], 1)
    save(grade(c, **g), f'{name}_c.webp', 78)
    save(np.dstack([nx, ny, r]), f'{name}_n.webp', 80)


def bleed(im):
    """Fill transparent texels with neighbouring leaf colour so mipmaps stay green."""
    a = np.asarray(im, np.float32) / 255
    rgb, al = a[..., :3] * a[..., 3:], a[..., 3]
    out, w = rgb.copy(), al.copy()
    blur = lambda x, r: np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    for rad in (2, 6, 18, 60):
        b, bw = np.dstack([blur(rgb[..., i], rad) for i in range(3)]), blur(al, rad)
        k = np.clip(1 - w, 0, 1) * (bw > .02)
        out += b / np.maximum(bw, .02)[..., None] * k[..., None]
        w = np.minimum(1, w + k)
    return np.dstack([np.clip(out, 0, 1), al])


at = np.zeros((2048, 2048, 4), np.float32)
for k in range(4):
    c = bleed(Image.open(OUT / f'card{k}.png').convert('RGBA'))
    y, x = k // 2 * 1024, k % 2 * 1024
    at[y:y + 1024, x:x + 1024] = c
Image.fromarray((at * 255 + .5).astype(np.uint8)).resize((1536, 1536), Image.LANCZOS).save(DST / 'leaves.webp', 'WEBP', quality=80, method=6, alpha_quality=80)
for pid, nm, sat, gain in (('fern_02', 'fern', .9, .9), ('anthurium_botany_01', 'anthurium', .9, .85), ('calathea_orbifolia_01', 'calathea', .85, .9), ('rock_moss_set_01', 'rock', .8, 1.0)):
    d = PH / pid / 'textures'
    print(pid, [p.name for p in d.iterdir()])
    c = Image.open(next(d.glob('*diff*')))
    al = next(iter(d.glob('*alpha*')), None)
    rgb = np.asarray(c.convert('RGB').resize((1024 if nm == 'rock' else 512,) * 2, Image.LANCZOS), np.float32) / 255
    rgb = grade(rgb, sat, (gain,) * 3)
    if c.mode == 'RGBA' or al:
        A = np.asarray((Image.open(al).convert('L') if al else c.getchannel('A')).resize((512, 512), Image.LANCZOS), np.float32) / 255
        rgb = np.dstack([rgb, A])
    save(rgb, nm + '_c.webp', 78)
    s = 1024 if nm == 'rock' else 512
    n = load(next(d.glob('*nor_gl*')), s)
    rf = next(iter(list(d.glob('*arm*')) + list(d.glob('*rough*'))))
    r = load(rf, s)[..., 1]
    save(np.dstack([n[..., 0], n[..., 1], r]), nm + '_n.webp', 80)
print(sum(p.stat().st_size for p in DST.glob('*.webp')) / 1e6, 'MB')
