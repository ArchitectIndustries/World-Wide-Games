"""Render validation previews of a fighter .blend: several actions from several angles.

blender -b <file.blend> --python render_preview.py -- <out_prefix> <Action:frame:yawdeg,...> [ascendant]
Renders with Cycles on CPU (headless container has no GPU); one PNG per spec.
"""
import bpy, sys, math, os
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
prefix, specs = args[0], args[1].split(',')
show_asc = len(args) > 2 and args[2] == 'asc'
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get('NX_SAMPLES', 24))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(os.environ.get('NX_W', 520))
scene.render.resolution_y = int(os.environ.get('NX_H', 640))
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'
world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.015, .012, .03, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1
rig = [o for o in scene.objects if o.type == 'ARMATURE'][0]
for o in scene.objects:
    if o.type == 'MESH' and o.get('nexus_role') == 'ascendant':
        o.hide_render = not show_asc


def light(name, kind, loc, energy, color=(1, 1, 1), size=1.0):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    if kind == 'AREA':
        d.size = size
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


light('key', 'AREA', (2.2, -2.8, 3.0), 500, (1, .93, .85), 2)
light('rim', 'AREA', (-2.4, 2.4, 2.6), 650, (.55, .45, 1), 2)
light('fill', 'AREA', (-2.5, -2.0, 1.0), 120, (.6, .7, 1), 3)
floor = bpy.data.meshes.new('floor')
import bmesh
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, radius=3, segments=48)
bm.to_mesh(floor)
fo = bpy.data.objects.new('floor', floor)
scene.collection.objects.link(fo)
fm = bpy.data.materials.new('floor')
fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.03, .03, .05, 1)
fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .25
floor.materials.append(fm)
cam_d = bpy.data.cameras.new('cam')
cam_d.lens = 50
cam = bpy.data.objects.new('cam', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
for spec in specs:
    name, frame, yaw = spec.split(':')
    act = bpy.data.actions.get(name)
    rig.animation_data.action = act
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True
    scene.frame_set(int(frame))
    y = math.radians(float(yaw))
    dist = float(os.environ.get('NX_DIST', 5.2))
    target = Vector((0, 0, float(os.environ.get('NX_TZ', 1.05))))
    cam.location = target + Vector((math.sin(y) * dist, -math.cos(y) * dist, .45))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = f'{prefix}_{name}_{frame}_{yaw}.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)
