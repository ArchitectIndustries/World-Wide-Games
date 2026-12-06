"""Render the arena preview card (Cycles, CPU). blender -b arcane-sanctum.blend --python render_arena.py -- out.png"""
import bpy, math
from mathutils import Vector
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=24;sc.cycles.use_denoising=True
import sys;sc.render.resolution_x=960;sc.render.resolution_y=540
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.03,.02,.07,1);w.node_tree.nodes['Background'].inputs[1].default_value=2
for n,l,e in (('k',(10,-14,20),3),('r',(-15,15,12),2)):
    d=bpy.data.lights.new(n,'SUN');d.energy=e;o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);o.rotation_euler=(Vector((0,0,0))-Vector(l)).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('c');cd.lens=28;c=bpy.data.objects.new('c',cd);sc.collection.objects.link(c);sc.camera=c
c.location=(0,-26,17);c.rotation_euler=(Vector((0,-2,0))-c.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=sys.argv[sys.argv.index('--')+1];bpy.ops.render.render(write_still=True)
