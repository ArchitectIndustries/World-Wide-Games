"""Pass 3: exploded view of the separated parts (rest pose, laid out side by side) + a Run frame (FIGHTER=<key>).

Writes work/<key>_exploded.png (1000x900) and work/<key>_run5.png (600x900)."""
import bpy, sys, math
from mathutils import Vector, Matrix
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

OUT3 = r"D:\TRELLIS2\outputs\game\pass3"
KEY = p2.KEY
rig = p2.rig()
name = p2.CFG["body"]
parts = {o.name.split("_")[-1]: o for o in p2.scene().objects if o.type == "MESH" and o.parent == rig and o.name.startswith(name + "_") and not o.name.endswith(("_Ascendant", "_Artifacts"))}
print("[s7] parts", sorted(parts))
p2.CFG["body"] = parts["Body"].name   # framing uses the body part
sc = p2.scene()
cam = p2.setup_render((1000, 900))
for o in sc.objects:     # setup_render hides meshes that are not exported; parts are exported
    if o in parts.values():
        o.hide_render = False
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()

A = math.radians(-20)                       # mild three-quarter, character faces -Y
right = Vector((math.cos(A), math.sin(A), 0))
fwd = Vector((-math.sin(A), math.cos(A), 0))  # camera looks along this


def world_pts(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    m = ev.to_mesh()
    pts = [o.matrix_world @ v.co for v in m.vertices]
    ev.to_mesh_clear()
    return pts


ROW = ["Body", "Cloth", "Armor"]          # big parts side by side
COL = ["Hair", "Weapon"]                  # small parts stacked in a column on the right
GAP = .18
orig = {nm: o.matrix_world.copy() for nm, o in parts.items()}
cursor = None
lo = Vector((1e9, 1e9, 1e9)); hi = -lo
top = None


def place(o, pts, sx, sz):
    global lo, hi
    d = right * sx + Vector((0, 0, sz))
    o.matrix_world = Matrix.Translation(d) @ o.matrix_world
    for p in pts:
        q = p + d
        u = Vector((q.dot(right), q.dot(fwd), q.z))
        lo = Vector(map(min, lo, u)); hi = Vector(map(max, hi, u))


for nm in [n for n in ROW if n in parts]:
    o = parts[nm]
    pts = world_pts(o)
    pr = [p.dot(right) for p in pts]
    shift = 0.0 if cursor is None else cursor + GAP - min(pr)
    place(o, pts, shift, 0.0)
    cursor = max(pr) + shift
    top = max(p.z for p in pts) if top is None else top
col = [n for n in COL if n in parts]
if col:
    data = {nm: world_pts(parts[nm]) for nm in col}
    for nm in col:
        pts = data[nm]
        pr = [p.dot(right) for p in pts]
        zs = [p.z for p in pts]
        place(parts[nm], pts, cursor + GAP * 1.5 - min(pr), top - max(zs))
        top -= (max(zs) - min(zs)) + GAP
bpy.context.view_layer.update()

cw, ch = hi.x - lo.x, hi.z - lo.z
mid = right * ((lo.x + hi.x) / 2) + fwd * ((lo.y + hi.y) / 2) + Vector((0, 0, (lo.z + hi.z) / 2))
cam.data.type = "ORTHO"
aspect = 1000 / 900
cam.data.ortho_scale = max(cw, ch * aspect) * 1.08
cam.location = mid - fwd * 10 + Vector((0, 0, .6))
cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.clip_end = 100
p2.render(OUT3 + rf"\work\{KEY}_exploded.png")

for nm, o in parts.items():
    o.matrix_world = orig[nm]
bpy.context.view_layer.update()
cam = p2.setup_render((600, 900))
cam.data.type = "PERSP"
for o in sc.objects:
    if o in parts.values():
        o.hide_render = False
p2.pose_at(rig, "Run", 5)
p2.render(OUT3 + rf"\work\{KEY}_run5.png")
rig.animation_data.action = None
print("[s7] done")
