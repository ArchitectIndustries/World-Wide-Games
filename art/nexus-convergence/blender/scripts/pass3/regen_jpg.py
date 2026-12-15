"""art/nexus-convergence/pass3/<key>-regen-compare.jpg: concept crop | old part | TRELLIS part fitted | TRELLIS raw (3 views)."""
from PIL import Image, ImageDraw
import os
W = r"D:\TRELLIS2\outputs\game\pass3\work"
IN = r"D:\TRELLIS2\inputs\pass3"
OUT = r"D:\TRELLIS2\outputs\game\pass3\jpg"
JOBS = [
    ("raijin-kade", "Weapon", "raijin-kade_katana", "raijin-kade_katana", "SWAPPED: clean curved blade, guard and wrapped grip vs the old smeared blade"),
    ("arcanon", "Weapon", "arcanon_staff", "arcanon_staff", "REJECTED: head crystal came out black and the lower crystal tip is missing; old staff is closer to the concept"),
    ("colt-vesper", "Hair", "colt-vesper_hat", "colt-vesper_hat", "REJECTED: TRELLIS produced a flat dish, not a hat (2 seeds); old hat kept"),
    ("hex-volt", "Weapon", "hex-volt_drone", "hex-volt_drone_s7", "REJECTED: rotors merged into a solid disc/puck (2 seeds); old drone kept"),
]
os.makedirs(OUT, exist_ok=True)
for key, part, crop, raw, verdict in JOBS:
    tiles = []
    c = Image.open(os.path.join(IN, crop + ".png")).convert("RGB")
    c.thumbnail((400, 400)); t = Image.new("RGB", (400, 400), (20, 20, 28)); t.paste(c, ((400 - c.width) // 2, (400 - c.height) // 2)); tiles.append(("concept crop", t))
    for v, lab in (("old", "old part (pass 3 split)"), ("new", "TRELLIS part, retopo + bake, fitted")):
        tiles.append((lab, Image.open(os.path.join(W, f"{key}_regen_{part}_{v}.png")).convert("RGB").resize((400, 400))))
    raws = [Image.open(os.path.join(W, f"raw_{raw}_{i}.png")).convert("RGB") for i in range(3)]
    strip = Image.new("RGB", (1200, 400)); [strip.paste(r, (i * 400, 0)) for i, r in enumerate(raws)]
    m = Image.new("RGB", (1200, 860), (12, 12, 16))
    for i, (lab, t) in enumerate(tiles):
        m.paste(t, (i * 400, 30)); ImageDraw.Draw(m).text((i * 400 + 10, 8), lab, fill=(200, 200, 210))
    m.paste(strip.resize((1200, 400)), (0, 460)); ImageDraw.Draw(m).text((10, 438), "TRELLIS output as generated (3 views)", fill=(200, 200, 210))
    ImageDraw.Draw(m).text((10, 842), f"{key} {part}: {verdict}", fill=(240, 220, 120))
    m.save(os.path.join(OUT, f"{key}-regen-compare.jpg"), quality=85)
    print(key, m.size)
