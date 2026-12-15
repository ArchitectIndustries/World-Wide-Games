import json, struct, sys
p = sys.argv[1]
b = open(p, "rb").read()
n = struct.unpack_from("<I", b, 12)[0]
j = json.loads(b[20:20 + n])
print("size", len(b))
print("nodes with mesh", [nd["name"] for nd in j["nodes"] if "mesh" in nd])
for m in j["meshes"]:
    print("mesh", m["name"], "targets", m.get("extras", {}).get("targetNames"), "prims", len(m["primitives"]))
print("anims", len(j.get("animations", [])))
for a in j.get("animations", []):
    paths = {}
    for c in a["channels"]:
        paths[c["target"]["path"]] = paths.get(c["target"]["path"], 0) + 1
    print(" ", a["name"], paths)
print("images", [(i.get("mimeType"), j["bufferViews"][i["bufferView"]]["byteLength"]) for i in j.get("images", [])])
