import bpy, sys, math
from mathutils import Vector
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2
part = sys.argv[sys.argv.index("--") + 1]
rig = p2.rig(); name = p2.CFG["body"]
p2.CFG["body"] = name + "_Body"
p2.setup_render((600, 600))
sc = p2.scene(); cam = sc.camera
h = rig.matrix_world @ rig.data.bones["head"].head_local
tgt = h + Vector((0, 0, .1))
cam.location = tgt + Vector((.8, -1.4, .5)); cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
objs = {o.name: o for o in sc.objects if o.type == "MESH"}
for nm, o in objs.items():
    o.hide_render = nm != f"{name}_{part}"
p2.render(p2.WORK.replace("pass2", "pass3") + rf"\{p2.KEY}_solo_{part}.png")
for nm, o in objs.items():
    o.hide_render = nm != f"{name}_Body"
p2.render(p2.WORK.replace("pass2", "pass3") + rf"\{p2.KEY}_solo_Body.png")
