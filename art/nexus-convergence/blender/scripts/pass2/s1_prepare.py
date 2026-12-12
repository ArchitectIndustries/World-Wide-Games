"""Step 1: copy one fighter into pass2\\blend\\<key>_pass2.blend (its scene only), make sure its 23 actions exist,
render 'before' poses and a front orthographic head close-up for the face work."""
import bpy, sys, math, json
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2
from mathutils import Vector

sc = p2.scene()
for s in list(bpy.data.scenes):
    if s != sc:
        bpy.data.scenes.remove(s)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
rig = p2.rig()
ad = rig.animation_data_create()
have = all(st.action for t in ad.nla_tracks for st in t.strips) and len(ad.nla_tracks) == 23
if not have:
    # roster6_game.blend keeps only the last-built fighter's actions (fit_trellis.build purges them per
    # fighter): rebuild this fighter's clips from the unchanged pipeline.
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    import anim_roster
    ACT = anim_roster.add_actions(rig, p2.KEY)
    ad.action = None
    for act in ACT:
        act.use_fake_user = True
        tr = ad.nla_tracks.new(); tr.name = act.name
        tr.strips.new(act.name, int(act.frame_range[0]), act)
        tr.mute = True
    print("[s1] regenerated", len(ACT))
ad.action = None
acts = sorted(a.name for a in bpy.data.actions)
print("[s1] actions", len(acts), [(a.name, tuple(a.frame_range), a.get("loop")) for a in bpy.data.actions])
bpy.ops.wm.save_as_mainfile(filepath=p2.BLEND)
p2.snap_poses(p2.WORK + rf"\{p2.KEY}_before")

# geometry facts for later steps
B = {b.name: (tuple(round(c, 3) for c in rig.matrix_world @ b.head_local), tuple(round(c, 3) for c in rig.matrix_world @ b.tail_local), b.parent.name if b.parent else None) for b in rig.data.bones}
print("[s1] bones " + json.dumps(B))
bd = p2.body()
pts = [bd.matrix_world @ Vector(c) for c in bd.bound_box]
print("[s1] bbox", [round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)])

# head close-up, orthographic from the front (-Y), 0.5 m square, centred on the head bone midpoint
p2.setup_render((800, 800))
cam = sc.camera
h, t = rig.matrix_world @ rig.data.bones["head"].head_local, rig.matrix_world @ rig.data.bones["head"].tail_local
c = (h + t) / 2
cam.data.type = "ORTHO"; cam.data.ortho_scale = .5
cam.location = Vector((c.x, -3, c.z)); cam.rotation_euler = (math.radians(90), 0, 0)
print("[s1] facecam centre", tuple(round(v, 3) for v in c), "ortho .5")
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
p2.render(p2.WORK + rf"\{p2.KEY}_face_ortho.png")
cam.data.type = "PERSP"
print("[s1] done")
