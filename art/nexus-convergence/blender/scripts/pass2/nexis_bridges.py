"""Nexis: find faces that bridge the orbiting shard props (artifact1-3, 100% on their bones) to body vertices,
report which edges carry the extreme stretch, and delete only the bridging faces (FIGHTER=nexis; --apply to delete)."""
import bpy, bmesh, sys, numpy as np
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

APPLY = "--apply" in sys.argv
body, rig = p2.body(), p2.rig()
me = body.data
gi = {g.name: g.index for g in body.vertex_groups}
props = [p for p in ("artifact1", "artifact2", "artifact3") if p in gi]
nv = len(me.vertices)
owner = np.full(nv, -1)          # index of the prop a vertex is fully on, else -1
for v in me.vertices:
    for g in v.groups:
        for k, p in enumerate(props):
            if g.group == gi[p] and g.weight > .999:
                owner[v.index] = k


def stretch(tag):
    rest = np.empty(nv * 3); me.vertices.foreach_get("co", rest); rest = rest.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
    L0 = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) + 1e-9
    mixed = owner[E[:, 0]] != owner[E[:, 1]]
    res = {}
    for act, frames in (("Run", (0, 5, 10, 15)), ("Light1", (3, 5, 9)), ("Heavy", (6, 11, 15, 18)), ("Idle", (0, 30)), ("Dash", (4, 8))):
        w_all = w_body = 0.0; bad = 0
        for f in frames:
            p2.pose_at(rig, act, f)
            ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
            P = np.empty(len(m2.vertices) * 3); m2.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
            ev.to_mesh_clear()
            q = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
            w_all = max(w_all, float(q.max()))
            w_body = max(w_body, float(q[~mixed].max()))
            bad += int((q > 1.6).sum() + (q < .45).sum())
        res[act] = (round(w_all, 1), round(w_body, 1), bad)
    rig.animation_data.action = None
    print(f"[nx] {tag}: (max ratio all edges, max ratio excluding shard-body edges, #bad edges) {res}")


stretch("before")
bridge = [p.index for p in me.polygons if len({int(owner[i]) for i in p.vertices}) > 1]
print(f"[nx] shard verts: {[(p, int((owner == k).sum())) for k, p in enumerate(props)]}; faces bridging a shard to other verts: {len(bridge)}")
E = np.array([tuple(e.vertices) for e in me.edges])
print(f"[nx] edges between a shard vertex and a non-shard vertex: {int((owner[E[:, 0]] != owner[E[:, 1]]).sum())}")
if APPLY and bridge:
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in bridge], context="FACES_ONLY")
    # edges left with no faces that still join a shard to the body
    bm.edges.ensure_lookup_table()
    loose = [e for e in bm.edges if not e.link_faces and owner[e.verts[0].index] != owner[e.verts[1].index]]
    bmesh.ops.delete(bm, geom=loose, context="EDGES")
    bm.to_mesh(me); bm.free(); me.update()
    print(f"[nx] deleted {len(bridge)} bridging faces and {len(loose)} loose bridging edges")
    stretch("after")
    bpy.ops.wm.save_mainfile()
print("[nx] done")
