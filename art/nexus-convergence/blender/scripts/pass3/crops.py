"""Crop single props out of the concept art for TRELLIS part regeneration (upscaled, padded square)."""
from PIL import Image
import os
IN = r"D:\TRELLIS2\inputs"
OUT = r"D:\TRELLIS2\inputs\pass3"
os.makedirs(OUT, exist_ok=True)
CROPS = {
    "colt-vesper_hat": ("colt-vesper-concept-crop.png", (380, 60, 596, 172)),
    "hex-volt_drone": ("hex-volt-concept-crop.png", (85, 22, 405, 142)),
    "arcanon_staff": ("arcanon-concept-crop.png", (58, 4, 198, 700)),
    "raijin-kade_katana": ("raijin-kade-concept-crop.png", (8, 180, 165, 365)),
}
BG = (20, 20, 28)


def blank(im, inside):
    """paint concept pixels that are not part of the prop (face below the hat brim, leg next to the katana)"""
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if inside(x, y):
                px[x, y] = BG


MASKS = {
    # under the brim line (in crop coordinates): from (0,52) to (216,104)
    "colt-vesper_hat": lambda x, y: y > 52 + x * 52 / 216 + 6,
    # Raijin's armoured leg at the right edge of the crop
    "raijin-kade_katana": lambda x, y: x > 128 and y > 32,
}
for k, (src, box) in CROPS.items():
    im = Image.open(os.path.join(IN, src)).convert("RGB").crop(box)
    if k in MASKS:
        blank(im, MASKS[k])
    s = 900 / max(im.size)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    sq = Image.new("RGB", (1024, 1024), (20, 20, 28))
    sq.paste(im, ((1024 - im.width) // 2, (1024 - im.height) // 2))
    sq.save(os.path.join(OUT, k + ".png"))
    print(k, im.size)
