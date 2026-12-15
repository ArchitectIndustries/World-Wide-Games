"""Deformation check: edge stretch of the skinned body in posed frames (lower body = rest z < 1.05)."""
import bpy, numpy as np
import common as C

POSES = (("Run", (0, 5, 10, 15)), ("Light1", (3, 5, 9)), ("Heavy", (6, 11, 15, 18)), ("Idle", (0, 30)))


def edge_stretch(tag):
    body = bpy.data.objects[C.BODY]; rig = bpy.data.objects[C.RIG]
    me = body.data
    n = len(me.vertices)
    rest = np.empty(n * 3); me.vertices.foreach_get("co", rest); rest = rest.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
    low = (rest[E[:, 0], 2] < 1.05) & (rest[E[:, 1], 2] < 1.05)
    L0 = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) + 1e-9
    out = {}
    for act, frames in POSES:
        worst, bad = 0.0, 0
        for f in frames:
            C.pose_at(rig, act, f)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = body.evaluated_get(dg); m2 = ev.to_mesh()
            P = np.empty(n * 3); m2.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
            ev.to_mesh_clear()
            r = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
            r = r[low]
            worst = max(worst, float(r.max()))
            bad += int((r > 1.6).sum() + (r < .45).sum())
        out[act] = (round(worst, 2), bad)
    print(f"[m] {tag} lower-body edge stretch (max ratio, #edges >1.6x or <.45x over sampled frames): {out}")
    return out
