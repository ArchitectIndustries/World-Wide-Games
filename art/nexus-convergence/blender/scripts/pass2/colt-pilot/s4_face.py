"""Face shape keys on ColtVesper (JawOpen, Snarl), keyed into Idle/Hit/Victory/KO via a KEY slot on the same actions.
Blink is skipped: the hat brim covers the eyes, and the nose and mouth sit under the bandana (see face_front.jpg)."""
import bpy, sys, math
sys.path.insert(0, r"D:\TRELLIS2\tools\colt")
from common import *
from mathutils import Vector, Matrix

rig = bpy.data.objects[RIG]; body = bpy.data.objects[BODY]
sc = scene()


def ss(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


hb = rig.data.bones["head"]
hx = (rig.matrix_world @ hb.head_local).x
mw, mwi = body.matrix_world, body.matrix_world.inverted()
me = body.data
if me.shape_keys is None:
    body.shape_key_add(name="Basis", from_mix=False)
for nm in ("JawOpen", "Snarl"):
    if nm in me.shape_keys.key_blocks:
        body.shape_key_remove(me.shape_keys.key_blocks[nm])
jaw = body.shape_key_add(name="JawOpen", from_mix=False)
snl = body.shape_key_add(name="Snarl", from_mix=False)

pivot = Vector((hx, -0.02, 1.705))
R = Matrix.Rotation(math.radians(11), 3, "X")
nj = ns = 0
maxj = maxs = 0.0
for v in me.vertices:
    p = mw @ v.co
    dx = abs(p.x - hx)
    lat = 1 - ss(.055, .09, dx)
    front = ss(-.0, -.06, p.y)  # 0 at y>=0 (back of head), 1 at y<=-.06
    # jaw: lower face / bandana over the chin, rotated about a jaw pivot below the ears
    wj = lat * front * (1 - ss(1.665, 1.70, p.z)) * ss(1.565, 1.61, p.z)
    if wj > 0:
        q = pivot + R @ (p - pivot)
        np_ = p.lerp(q, wj)
        jaw.data[v.index].co = mwi @ np_
        nj += 1; maxj = max(maxj, (np_ - p).length)
    # snarl: cheeks/upper lip bunch up and forward, pulled slightly outward
    ws = (1 - ss(.05, .085, dx)) * ss(-.04, -.08, p.y) * ss(1.635, 1.675, p.z) * (1 - ss(1.70, 1.735, p.z))
    if ws > 0:
        side = 1 if p.x >= hx else -1
        off = Vector((side * .004 * ss(.0, .04, dx), -.006, .011)) * ws
        snl.data[v.index].co = mwi @ (p + off)
        ns += 1; maxs = max(maxs, off.length)
print(f"[s4] JawOpen moves {nj} verts (max {maxj*100:.1f} cm); Snarl moves {ns} verts (max {maxs*100:.1f} cm)")

key = me.shape_keys
key.animation_data_create()
# drop any earlier face tracks
for t in list(key.animation_data.nla_tracks):
    key.animation_data.nla_tracks.remove(t)

# (frame as fraction of action length, jaw, snarl)
PLAN = {
    "Idle":    [(0, .04, .12), (.5, .10, .18), (1, .04, .12)],
    "Hit":     [(0, 0, 0), (.12, .75, .85), (.45, .45, .6), (1, .05, .1)],
    "Victory": [(0, .05, .2), (.25, .55, 1.0), (.6, .35, .9), (1, .1, .7)],
    "KO":      [(0, .2, .6), (.25, .6, .3), (.7, .45, 0), (1, .45, 0)],
}
for an, keys in PLAN.items():
    act = bpy.data.actions[an]
    f0, f1 = act.frame_range
    slot = next((s for s in act.slots if s.target_id_type == "KEY"), None) or act.slots.new(id_type="KEY", name="ColtVesperFace")
    strip = act.layers[0].strips[0]
    bag = strip.channelbag(slot, ensure=True)
    for fc in list(bag.fcurves):
        bag.fcurves.remove(fc)
    for kname, idx in (("JawOpen", 1), ("Snarl", 2)):
        fc = bag.fcurves.new(f'key_blocks["{kname}"].value')
        for t, *vals in keys:
            k = fc.keyframe_points.insert(f0 + t * (f1 - f0), vals[idx - 1])
            k.interpolation = "BEZIER"
    tr = key.animation_data.nla_tracks.new(); tr.name = an
    st = tr.strips.new(an, int(f0), act)
    if hasattr(st, "action_slot"):
        st.action_slot = slot
    tr.mute = True
    print(f"[s4] {an}: frames {f0:.0f}-{f1:.0f}, KEY slot '{slot.identifier}', jaw/snarl keys {len(keys)}")
key.animation_data.action = None
print("[s4] actions", len(bpy.data.actions), sorted(a.name for a in bpy.data.actions))
bpy.ops.wm.save_mainfile()

# close-up check renders: neutral, jaw, snarl
setup_render((600, 600))
cam = sc.camera
set_action(rig, "Idle"); sc.frame_set(0)
hp = rig.matrix_world @ rig.pose.bones["head"].head
tgt = hp + Vector((0, 0, .02))
a = math.radians(-25)
cam.location = tgt + Vector((1.0 * math.sin(a), -1.0 * math.cos(a), -.12))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
for nm, jv, sv in (("neutral", 0, 0), ("jaw", 1, 0), ("snarl", 0, 1)):
    jaw.value, snl.value = jv, sv
    key.animation_data.action = None
    render(rf"D:\TRELLIS2\outputs\game\pass2_work\face_{nm}.png")
jaw.value = snl.value = 0

