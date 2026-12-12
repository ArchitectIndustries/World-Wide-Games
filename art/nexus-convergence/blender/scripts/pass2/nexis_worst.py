import bpy, sys, numpy as np
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2
body, rig = p2.body(), p2.rig(); me = body.data; nv = len(me.vertices)
names = [g.name for g in body.vertex_groups]
dom = []
for v in me.vertices:
    gs = sorted(((g.weight, names[g.group]) for g in v.groups), reverse=True)[:2]
    dom.append(" ".join(f"{n}:{w:.2f}" for w, n in gs))
rest = np.empty(nv * 3); me.vertices.foreach_get("co", rest); rest = rest.reshape(-1, 3)
E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
L0 = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) + 1e-9
p2.pose_at(rig, "Idle", 30)
ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
P = np.empty(nv * 3); m2.vertices.foreach_get("co", P); P = P.reshape(-1, 3); ev.to_mesh_clear()
L1 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
q = L1 / L0
o = np.argsort(-q)[:12]
for i in o:
    a, b = E[i]
    print(f"[nw] ratio {q[i]:.0f} rest {L0[i]*1000:.2f} mm posed {L1[i]*100:.1f} cm at {np.round(rest[a],2)} | {dom[a]} || {dom[b]}")
print("[nw] edges with rest length < 1 mm:", int((L0 < .001).sum()), "of", len(E), "; ratio>10:", int((q > 10).sum()), "; ratio>10 with rest >=5 mm:", int(((q > 10) & (L0 >= .005)).sum()))
print("[nw] max posed length of an edge (cm):", round(float(L1.max() * 100), 1), "rest of that edge (cm):", round(float(L0[np.argmax(L1)] * 100), 1))
