"""Render a TRELLIS GLB as generated, from 3 sides (-- <in.glb> <out.png>)."""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2; r = (hi - lo).length
print("[raw] extents", tuple(round(t, 3) for t in hi - lo), "meshes", len(ms), "verts", len(pts))
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1200, 400
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .5, .55, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = r * 1.1
# three copies side by side is simpler as three renders stitched; use one camera and rotate the meshes instead
import os
outs = []
for i, ang in enumerate((0, 90, 200)):
    for o in ms:
        o.rotation_mode = "XYZ"
    root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
    for o in ms:
        o.parent = root
    root.location = -c
    root.rotation_euler = (0, 0, math.radians(ang))
    cam.location = Vector((0, -r * 3, r * 1.2)); cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x = 400
    f = a[1].replace(".png", f"_{i}.png"); sc.render.filepath = f
    bpy.ops.render.render(write_still=True); outs.append(f)
    for o in ms:
        o.parent = None
    bpy.data.objects.remove(root)
