"""Shared helpers for the Colt Vesper pass-2 scripts (run inside Blender 5.3, headless)."""
import bpy, math, sys
from mathutils import Vector

PIPE = r"D:\TRELLIS2\nexus_pipeline"
GAME = r"D:\TRELLIS2\outputs\game"
if PIPE not in sys.path:
    sys.path.insert(0, PIPE)

RIG, BODY = "ColtVesper_Rig", "ColtVesper"


def scene():
    return bpy.data.scenes["NX_colt-vesper"]


def fcurves(act):
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def set_action(rig, name):
    rig.animation_data_create()
    act = bpy.data.actions[name]
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and len(act.slots):
        rig.animation_data.action_slot = act.slots[0]
    return act


def pose_at(rig, name, frame):
    set_action(rig, name)
    sc = scene()
    sc.frame_set(int(frame), subframe=frame - int(frame))
    bpy.context.view_layer.update()


def setup_render(res=(640, 800)):
    sc = scene()
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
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
        if nm not in bpy.data.objects:
            l = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN")); l.data.energy = en
            l.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(l)
    sc.camera = cam
    cam.data.lens = 50
    # character faces -Y, left = +X: front three-quarter from the character's right-front
    a = math.radians(-35)
    tgt = Vector((0, 0, 0.98))
    d = 4.6
    cam.location = tgt + Vector((d * math.sin(a), -d * math.cos(a), 0.35))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    for o in sc.objects:
        if o.name.endswith("_HD") or o.name.endswith("_Ascendant") or o.name.startswith("pass2_proxy") or o.name.startswith("pass2_col"):
            o.hide_render = True
    return cam


def render(path):
    sc = scene()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)


def snap_poses(prefix):
    rig = bpy.data.objects[RIG]
    setup_render()
    for act, fr in (("Run", 5), ("Heavy", 15)):
        pose_at(rig, act, fr)
        render(f"{prefix}_{act}.png")
