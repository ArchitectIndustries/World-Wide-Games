"""art/nexus-convergence/pass3/<key>-parts.jpg: exploded parts (1000x900) + Run frame (600x900), quality 85, 1600 px wide."""
from PIL import Image, ImageDraw
import os, sys
W = r"D:\TRELLIS2\outputs\game\pass3\work"
OUT = r"D:\TRELLIS2\outputs\game\pass3\jpg"
os.makedirs(OUT, exist_ok=True)
keys = sys.argv[1:] or ["colt-vesper", "aegis-9", "hex-volt", "embermaw", "nexis", "xylar-voss", "arcanon", "raijin-kade"]
for k in keys:
    a = Image.open(os.path.join(W, k + "_exploded.png")).convert("RGB")
    b = Image.open(os.path.join(W, k + "_run5.png")).convert("RGB")
    m = Image.new("RGB", (a.width + b.width, max(a.height, b.height)), (12, 12, 16))
    m.paste(a, (0, 0)); m.paste(b, (a.width, 0))
    d = ImageDraw.Draw(m)
    d.line([(a.width, 0), (a.width, m.height)], fill=(70, 70, 80), width=2)
    d.text((16, 12), f"{k}  -  separated parts (rest pose)", fill=(200, 200, 210))
    d.text((a.width + 16, 12), "Run, frame 5", fill=(200, 200, 210))
    if m.width > 1600:
        m = m.resize((1600, round(m.height * 1600 / m.width)), Image.LANCZOS)
    m.save(os.path.join(OUT, k + "-parts.jpg"), quality=85)
    print(k, m.size, os.path.getsize(os.path.join(OUT, k + "-parts.jpg")))
