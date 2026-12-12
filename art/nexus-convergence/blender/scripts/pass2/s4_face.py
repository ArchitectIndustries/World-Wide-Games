"""Step 4: face shape keys (JawOpen, Snarl, Blink where eyes are visible) keyed into Idle/Hit/Victory/KO via a KEY
slot on those same actions (FIGHTER=<key>). Landmarks were read off front orthographic head renders
(work\\<key>_face_ortho.png: 0.5 m square, 800 px); only the front skin layer (within a few cm of the
frontmost surface) moves, so hair, helmets and the back of the head stay put."""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

# cx: face centre x; mouth/chin: z; hw: face half width; eyes: [(x, z)] (blink) or None; depth: jaw pivot behind
# the face front; skin: front-layer thickness
FACE = {
    "hex-volt":    dict(cx=-.006, mouth=1.559, chin=1.530, hw=.062, eyes=None, er=0, snarl=True, jaw=15, depth=.09, skin=.03),
    "arcanon":     dict(cx=.084, mouth=1.741, chin=1.700, hw=.066, eyes=[(.0525, 1.799), (.115, 1.799)], er=.016, snarl=True, jaw=15, depth=.09, skin=.03),
    "raijin-kade": dict(cx=-.027, mouth=1.590, chin=1.565, hw=.069, eyes=None, er=0, snarl=True, jaw=14, depth=.09, skin=.03),
    "xylar-voss":  dict(cx=-.105, mouth=1.550, chin=1.512, hw=.087, eyes=None, er=0, snarl=True, jaw=15, depth=.10, skin=.035),
    "embermaw":    dict(cx=-.0975, mouth=1.894, chin=1.775, hw=.056, eyes=None, er=0, snarl=False, jaw=22, depth=.16, skin=.06),
}
c = FACE[p2.KEY]
sc = p2.scene(); rig = p2.rig(); body = p2.body()
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()


def ss(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


mw, mwi = body.matrix_world, body.matrix_world.inverted()
me = body.data
P = [mw @ v.co for v in me.vertices]
# frontmost surface per 1 cm (x, z) cell
front = {}
for p in P:
    k = (round(p.x * 100), round(p.z * 100))
    front[k] = min(front.get(k, 9), p.y)


def front_y(x, z):
    ys = [front.get((round(x * 100) + i, round(z * 100) + j), 9) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return min(ys)


def skin(p):
    return 1 - ss(c["skin"] * .6, c["skin"], p.y - front_y(p.x, p.z))


if me.shape_keys is None:
    body.shape_key_add(name="Basis", from_mix=False)
for nm in ("JawOpen", "Snarl", "Blink"):
    if nm in me.shape_keys.key_blocks:
        body.shape_key_remove(me.shape_keys.key_blocks[nm])
keys = {"JawOpen": body.shape_key_add(name="JawOpen", from_mix=False)}
if c["snarl"]:
    keys["Snarl"] = body.shape_key_add(name="Snarl", from_mix=False)
if c["eyes"]:
    keys["Blink"] = body.shape_key_add(name="Blink", from_mix=False)

fy = front_y(c["cx"], c["mouth"])
pivot = Vector((c["cx"], fy + c["depth"], c["mouth"] + .015))
R = Matrix.Rotation(math.radians(c["jaw"]), 3, "X")
stats = {k: [0, 0.0] for k in keys}
for v, p in zip(me.vertices, P):
    dx = abs(p.x - c["cx"])
    sk = None
    # jaw: everything between the mouth line and just under the chin, rotated about a pivot behind the face
    wj = (1 - ss(c["hw"] * .8, c["hw"] * 1.25, dx)) * (1 - ss(c["mouth"] - .004, c["mouth"] + .010, p.z)) * ss(c["chin"] - .035, c["chin"] - .005, p.z)
    if wj > 0 and p.y < pivot.y - .02:
        sk = skin(p)
        w = wj * sk
        if w > 0:
            q = p.lerp(pivot + R @ (p - pivot), w)
            keys["JawOpen"].data[v.index].co = mwi @ q
            stats["JawOpen"][0] += 1; stats["JawOpen"][1] = max(stats["JawOpen"][1], (q - p).length)
    if c["snarl"]:
        ws = (1 - ss(c["hw"] * .7, c["hw"] * 1.1, dx)) * ss(c["mouth"] - .003, c["mouth"] + .006, p.z) * (1 - ss(c["mouth"] + .025, c["mouth"] + .040, p.z))
        if ws > 0:
            sk = skin(p) if sk is None else sk
            w = ws * sk
            if w > 0:
                side = 1 if p.x >= c["cx"] else -1
                off = Vector((side * .005 * ss(0, c["hw"] * .5, dx), -.006, .012)) * w
                keys["Snarl"].data[v.index].co = mwi @ (p + off)
                stats["Snarl"][0] += 1; stats["Snarl"][1] = max(stats["Snarl"][1], off.length)
    if c["eyes"]:
        for ex, ez in c["eyes"]:
            dd = math.hypot(p.x - ex, (p.z - ez) * 1.3)
            if dd < c["er"] * 1.4:
                sk = skin(p) if sk is None else sk
                w = (1 - ss(c["er"] * .7, c["er"] * 1.4, dd)) * sk
                if w > 0:
                    tz = ez - .002
                    nz = p.z + (tz - p.z) * w * (1.0 if p.z > tz else .35)
                    q = Vector((p.x, p.y, nz))
                    keys["Blink"].data[v.index].co = mwi @ q
                    stats["Blink"][0] += 1; stats["Blink"][1] = max(stats["Blink"][1], abs(nz - p.z))
for k, (n, m) in stats.items():
    print(f"[s4] {k}: {n} verts, max move {m * 100:.1f} cm")

key = me.shape_keys
key.animation_data_create()
for t in list(key.animation_data.nla_tracks):
    key.animation_data.nla_tracks.remove(t)

# (fraction of clip, jaw, snarl)
PLAN = {
    "Idle":    [(0, .04, .10), (.5, .10, .16), (1, .04, .10)],
    "Hit":     [(0, 0, 0), (.12, .75, .85), (.45, .45, .6), (1, .05, .1)],
    "Victory": [(0, .05, .2), (.25, .65, 1.0), (.6, .4, .9), (1, .1, .6)],
    "KO":      [(0, .2, .6), (.25, .6, .3), (.7, .45, 0), (1, .45, 0)],
}
if p2.KEY == "embermaw":  # dragon: wider roar, snarl n/a
    PLAN["Victory"] = [(0, .1, 0), (.25, 1.0, 0), (.6, .8, 0), (1, .2, 0)]


def blink_keys(an, L):
    if an == "Idle":
        cs = [round(L * .3), round(L * .77)]
    elif an == "Victory":
        cs = [round(L * .7)]
    else:
        cs = []
    out = [(0, 0.0)]
    for cc in cs:
        out += [(cc - 2, 0.0), (cc, 1.0), (cc + 2, 0.0)]
    if an == "Hit":
        out = [(0, 0.0), (1, 1.0), (round(L * .6), .8), (L, 0.0)]
    if an == "KO":
        out = [(0, .3), (round(L * .4), .9), (round(L * .7), 1.0), (L, 1.0)]
    if out[-1][0] != L:
        out.append((L, 0.0 if an in ("Idle", "Victory") else out[-1][1]))
    return out


for an, plan in PLAN.items():
    act = bpy.data.actions[an]
    f0, f1 = act.frame_range
    L = int(f1 - f0)
    slot = next((s for s in act.slots if s.target_id_type == "KEY"), None) or act.slots.new(id_type="KEY", name="Face")
    bag = act.layers[0].strips[0].channelbag(slot, ensure=True)
    for fc in list(bag.fcurves):
        bag.fcurves.remove(fc)
    for kname, col in (("JawOpen", 1), ("Snarl", 2)):
        if kname not in keys:
            continue
        fc = bag.fcurves.new(f'key_blocks["{kname}"].value')
        for row in plan:
            fc.keyframe_points.insert(f0 + row[0] * L, row[col]).interpolation = "BEZIER"
    if "Blink" in keys:
        fc = bag.fcurves.new('key_blocks["Blink"].value')
        for fr, val in blink_keys(an, L):
            fc.keyframe_points.insert(f0 + fr, val).interpolation = "BEZIER"
    tr = key.animation_data.nla_tracks.new(); tr.name = an
    st = tr.strips.new(an, int(f0), act)
    st.action_slot = slot
    tr.mute = True
    print(f"[s4] {an}: keyed {sorted(keys)} on KEY slot {slot.identifier}")
key.animation_data.action = None
print("[s4] actions", len(bpy.data.actions))
bpy.ops.wm.save_mainfile()

# close-up check renders, front 3/4 perspective at the head
p2.setup_render((500, 500))
cam = sc.camera
tgt = Vector((c["cx"], fy, (c["mouth"] + (c["eyes"][0][1] if c["eyes"] else c["mouth"] + .06)) / 2))
a = math.radians(-25)
dist = .9 if p2.KEY != "embermaw" else 1.3
cam.location = tgt + Vector((dist * math.sin(a), -dist * math.cos(a), .05))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
for kb in keys.values():
    kb.value = 0
p2.render(p2.WORK + rf"\{p2.KEY}_face_neutral.png")
for nm, kb in keys.items():
    kb.value = 1
    p2.render(p2.WORK + rf"\{p2.KEY}_face_{nm}.png")
    kb.value = 0
print("[s4] done")

