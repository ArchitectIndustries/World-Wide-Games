"""render poses: blender -b <blend> -P snap.py -- <prefix> Act:frame ...  (FIGHTER env)"""
import bpy, sys
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2
args = sys.argv[sys.argv.index("--") + 1:]
prefix, poses = args[0], [(a.split(":")[0], int(a.split(":")[1])) for a in args[1:]]
r = p2.rig()
p2.setup_render()
for act, fr in poses:
    p2.pose_at(r, act, fr)
    p2.render(f"{prefix}_{act}{fr}.png")
