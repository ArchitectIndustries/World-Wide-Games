"""Shared config + helpers for the Nexus fighters pass-2 scripts (Blender 5.3, headless).
Select the fighter with the FIGHTER environment variable (its key, e.g. hex-volt)."""
import bpy, math, os, sys
from mathutils import Vector

PIPE = r"D:\TRELLIS2\nexus_pipeline"
GAME = r"D:\TRELLIS2\outputs\game"
OUT = GAME + r"\pass2"
WORK = OUT + r"\work"
if PIPE not in sys.path:
    sys.path.insert(0, PIPE)

R6 = GAME + r"\roster6_game.blend"
# chain: (bones, kind) â€” kind sets stiffness/width of the cloth ribbon used for the secondary-motion bake
F = {
    "colt-vesper": dict(src=R6, scene="NX_colt-vesper", rig="ColtVesper_Rig", body="ColtVesper", regen=True,
                        props=("weapon", "weapon2"), coat=None, chains=[], face=None),
    "aegis-9": dict(src=R6, scene="NX_aegis-9", rig="Aegis9_Rig", body="Aegis9", regen=True,
                    props=(), coat=None, chains=[], face=None),
    "hex-volt": dict(src=R6, scene="NX_hex-volt", rig="HexVolt_Rig", body="HexVolt", regen=True,
                     props=("artifact1",), coat=("cape1", "cape2", "cape3"),
                     tune={("Run", "cape3"): 30, ("Run", "cape2"): 30, ("Dash", "cape3"): 30, ("Dash", "cape2"): 30},
                     chains=[(("cape1", "cape2", "cape3"), "cape")], face="full"),
    "embermaw": dict(src=R6, scene="NX_embermaw", rig="Embermaw_Rig", body="Embermaw", regen=True,
                     props=(), coat=None,
                     chains=[(("tail1", "tail2", "tail3"), "tail"), (("wing1.L", "wing2.L"), "wing"), (("wing1.R", "wing2.R"), "wing")],
                     tune={("Heavy", "tail3"): 35, ("Heavy", "wing2.L"): 25, ("Heavy", "wing2.R"): 25},
                     face="jaw"),
    "nexis": dict(src=R6, scene="NX_nexis", rig="Nexis_Rig", body="Nexis", regen=True,
                  props=("artifact1", "artifact2", "artifact3"), coat=None, chains=[], face=None),
    "xylar-voss": dict(src=R6, scene="NX_xylar-voss", rig="XylarVoss_Rig", body="XylarVoss", regen=False,
                       props=("artifact1",), coat=None,
                       chains=[(("tail1", "tail2", "tail3"), "tail"), (("hair1", "hair2"), "hair")], face="full",
                       tune={("mean", "tail1"): True}),
    "arcanon": dict(src=GAME + r"\arcanon_game.blend", scene="Nexus_Arcanon", rig="Arcanon_Rig", body="Arcanon", regen=False,
                    props=("weapon",), coat=("cape1", "cape2", "cape3"), coat_front=0.0, coat_back=(.02, .22),
                    chains=[(("cape1", "cape2", "cape3"), "cape")], face="full"),
    "raijin-kade": dict(src=GAME + r"\raijin_game.blend", scene="Nexus_Raijin", rig="RaijinKade_Rig", body="RaijinKade", regen=False,
                        props=("weapon",), coat=None, chains=[(("hair1", "hair2"), "hair")], face="full"),
}
SIM_ACTIONS = ("Idle", "Run", "Dash", "Jump", "Fall", "Land", "Heavy")
FACE_ACTIONS = ("Idle", "Hit", "Victory", "KO")

KEY = os.environ.get("FIGHTER", "")
CFG = F.get(KEY)
BLEND = OUT + rf"\blend\{KEY}_pass2.blend"


def scene():
    return bpy.data.scenes[CFG["scene"]]


def rig():
    return bpy.data.objects[CFG["rig"]]


def body():
    return bpy.data.objects[CFG["body"]]


def export_objs():
    r = rig()
    return [r] + [o for o in scene().objects if o.type == "MESH" and o.parent == r]


def fcurves(act):
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def set_action(r, name):
    r.animation_data_create()
    act = bpy.data.actions[name]
    r.animation_data.action = act
    if r.animation_data.action_slot is None:
        s = next((s for s in act.slots if s.target_id_type == "OBJECT"), None)
        if s:
            r.animation_data.action_slot = s
    return act


def pose_at(r, name, frame):
    set_action(r, name)
    scene().frame_set(int(frame))
    bpy.context.view_layer.update()


def frame_target():
    """camera target and distance from the body's rest bounding box"""
    b = body()
    pts = [b.matrix_world @ v.co for v in b.data.vertices]
    zmin, zmax = min(p.z for p in pts), max(p.z for p in pts)
    w = max(max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts))
    h = zmax - zmin
    return Vector((0, 0, zmin + h * .5)), 4.6 * max(1.0, h / 1.95, w / 1.7)


def setup_render(res=(640, 800)):
    sc = scene()
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("pass2_world")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.045, 0.045, 0.06, 1)
    bg.inputs[1].default_value = 1.0
    cam = bpy.data.objects.get("pass2_cam")
    if cam is None:
        cam = bpy.data.objects.new("pass2_cam", bpy.data.cameras.new("pass2_cam"))
        sc.collection.objects.link(cam)
    for nm, rot, en in (("pass2_key", (55, 0, -35), 3.5), ("pass2_rim", (65, 0, 150), 2.0)):
        l = bpy.data.objects.get(nm)
        if l is None:
            l = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN")); l.data.energy = en
            l.rotation_euler = [math.radians(a) for a in rot]
        if l.name not in sc.collection.objects:
            sc.collection.objects.link(l)
    sc.camera = cam
    cam.data.type = "PERSP"
    cam.data.lens = 50
    tgt, d = frame_target()
    a = math.radians(-35)   # front three-quarter (faces -Y)
    cam.location = tgt + Vector((d * math.sin(a), -d * math.cos(a), 0.35))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    keep = set(o.name for o in export_objs())
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o.name not in keep or o.name.endswith("_Ascendant")
    return cam


def render(path):
    sc = scene()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)


def snap_poses(prefix, poses=(("Run", 5), ("Heavy", 15))):
    r = rig()
    setup_render()
    for act, fr in poses:
        pose_at(r, act, fr)
        render(f"{prefix}_{act}.png")
    r.animation_data.action = None




