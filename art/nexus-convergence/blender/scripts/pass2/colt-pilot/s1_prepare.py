"""Step 1: make colt_pass2.blend (Colt's scene only), regenerate his 23 actions, render 'before' poses.
blender -b roster6_game.blend --factory-startup -P s1_prepare.py"""
import bpy, sys, importlib
sys.path.insert(0, r"D:\TRELLIS2\tools\colt")
import common as C

sc = C.scene()
if bpy.context.window is not None:
    bpy.context.window.scene = sc
for s in list(bpy.data.scenes):
    if s != sc:
        bpy.data.scenes.remove(s)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

rig = bpy.data.objects[C.RIG]
# roster6_game.blend kept only the last-built fighter's actions (fit_trellis.build purges actions per
# fighter), so Colt's NLA strips are empty: rebuild his clips from the unchanged pipeline.
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
rig.animation_data_create()
for tr in list(rig.animation_data.nla_tracks):
    rig.animation_data.nla_tracks.remove(tr)
import anim_roster
ACT = anim_roster.add_actions(rig, "colt-vesper")
rig.animation_data.action = None
for act in ACT:
    act.use_fake_user = True
    tr = rig.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, int(act.frame_range[0]), act)
    tr.mute = True
print("[s1] actions", len(ACT), [a.name for a in ACT])
print("[s1] objects", [o.name for o in sc.objects])
bpy.ops.wm.save_as_mainfile(filepath=C.GAME + r"\colt_pass2.blend")
C.snap_poses(C.GAME + r"\pass2_work\before")
bpy.ops.wm.save_mainfile()
print("[s1] done")
