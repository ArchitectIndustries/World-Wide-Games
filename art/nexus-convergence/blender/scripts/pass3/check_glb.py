"""Check pass-3 GLBs against pass 2: animations, meshes, triangles, morph targets, size."""
import json, struct, os, sys

P2 = r"D:\TRELLIS2\outputs\game\pass2"
P3 = r"D:\TRELLIS2\outputs\game\pass3"


def load(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + n]), len(data)


def stats(path):
    g, size = load(path)
    tris, meshes = 0, {}
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        m = g["meshes"][node["mesh"]]
        t = 0
        for p in m["primitives"]:
            if "indices" in p:
                t += g["accessors"][p["indices"]]["count"] // 3
            morph = len(p.get("targets", []))
        meshes[node.get("name", m.get("name"))] = (t, morph)
        tris += t
    anims = sorted(a["name"] for a in g.get("animations", []))
    return dict(size=size, tris=tris, meshes=meshes, anims=anims, skins=len(g.get("skins", [])))


keys = sys.argv[1:] or ["colt-vesper", "aegis-9", "hex-volt", "embermaw", "nexis", "xylar-voss", "arcanon", "raijin-kade"]
ok = True
for k in keys:
    a = stats(os.path.join(P2, k + "_pass2.glb"))
    b = stats(os.path.join(P3, k + "_pass3.glb"))
    dt = (b["tris"] - a["tris"]) / a["tris"] * 100
    good = b["anims"] == a["anims"] and len(b["anims"]) == 23 and dt <= 10 and b["size"] < 4 * 1024 * 1024
    ok &= good
    print(f"{k:12s} {'OK ' if good else 'BAD'} anims {len(b['anims'])} size {b['size']/1048576:.2f} MB (p2 {a['size']/1048576:.2f}) "
          f"tris {b['tris']} (p2 {a['tris']}, {dt:+.1f}%) skins {b['skins']}")
    for nm, (t, mo) in b["meshes"].items():
        print(f"    {nm:28s} tris {t:6d} morphs {mo}")
print("ALL OK" if ok else "SOME FAILED")
