import bpy, sys
sys.path.insert(0, r"D:\TRELLIS2\tools\colt")
import common as C
argv = sys.argv[sys.argv.index("--") + 1:]
prefix = argv[0]
rig = bpy.data.objects[C.RIG]
C.setup_render()
for spec in argv[1:]:
    act, fr = spec.split(":")
    C.pose_at(rig, act, float(fr))
    C.render(f"{prefix}_{act}{fr}.png")
