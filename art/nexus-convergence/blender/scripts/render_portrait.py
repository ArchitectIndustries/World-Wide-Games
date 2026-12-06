"""Render a fighter select portrait (Cycles, CPU). blender -b f.blend --python render_portrait.py -- out.png [yaw] [Action] [frame]"""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
out, yaw = a[0], math.radians(float(a[1]) if len(a) > 1 else 20)
act, frame = (a[2] if len(a) > 2 else 'Idle'), int(a[3]) if len(a) > 3 else 0
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 640, 800
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .03, .12, 1)
rig = [o for o in sc.objects if o.type == 'ARMATURE'][0]
rig.animation_data.action = bpy.data.actions[act]
for t in rig.animation_data.nla_tracks: t.mute = True
sc.frame_set(frame)
for o in sc.objects:
    if o.get('nexus_role') == 'ascendant': o.hide_render = True
def light(n, loc, e, col, size=2):
    d = bpy.data.lights.new(n, 'AREA'); d.energy = e; d.color = col; d.size = size
    o = bpy.data.objects.new(n, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', (2.0, -3.0, 2.8), 520, (1, .93, .85)); light('rim', (-2.5, 2.2, 2.6), 900, tuple(float(x) for x in os.environ.get('NX_RIM', '.6 .4 1').split()))
light('fill', (-2.6, -1.8, .8), 140, (.6, .7, 1), 3)
cd = bpy.data.cameras.new('c'); cd.lens = 58; c = bpy.data.objects.new('c', cd); sc.collection.objects.link(c); sc.camera = c
tgt = Vector((0, 0, 1.05)); d = 4.6
c.location = tgt + Vector((math.sin(yaw) * d, -math.cos(yaw) * d, .25))
c.rotation_euler = (tgt - c.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
