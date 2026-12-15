import bpy, json
for sc in bpy.data.scenes:
    info = {"scene": sc.name, "objects": []}
    for o in sc.objects:
        d = {"name": o.name, "type": o.type, "parent": o.parent.name if o.parent else None}
        if o.type == "ARMATURE":
            d["bones"] = [b.name for b in o.data.bones]
            d["deform"] = [b.name for b in o.data.bones if not b.use_deform]
            ad = o.animation_data
            d["nla"] = [(t.name, [s.action.name if s.action else None for s in t.strips]) for t in ad.nla_tracks] if ad else None
        if o.type == "MESH":
            d["verts"] = len(o.data.vertices)
            d["groups"] = len(o.vertex_groups)
            d["mods"] = [(m.type, getattr(m, "object", None) and m.object.name) for m in o.modifiers]
            d["mats"] = [m.name for m in o.data.materials if m]
        info["objects"].append(d)
    print("[insp] " + json.dumps(info))
print("[insp] actions", len(bpy.data.actions), sorted(a.name for a in bpy.data.actions)[:30])
