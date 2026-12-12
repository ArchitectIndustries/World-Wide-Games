"""Step 5: export pass2\\<key>_pass2.glb (rig + its meshes, 23 actions, morph targets) and render 'after' poses."""
import bpy, sys
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

sc = p2.scene()
objs = p2.export_objs()
for o in sc.objects:
    o.select_set(False)
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
objs[0].animation_data.action = None
for o in objs:
    if o.type == "MESH" and o.data.shape_keys and o.data.shape_keys.animation_data:
        o.data.shape_keys.animation_data.action = None
out = p2.OUT + rf"\{p2.KEY}_pass2.glb"
bpy.ops.export_scene.gltf(
    filepath=out, export_format='GLB', use_selection=True, use_active_scene=True,
    export_animations=True, export_animation_mode='ACTIONS',
    export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True,
    export_skins=True, export_all_influences=False, export_def_bones=False,
    export_yup=True, export_apply=False, export_materials='EXPORT', export_extras=True,
    export_morph=True, export_morph_animation=True, export_morph_normal=False,
    export_image_format='WEBP', export_image_quality=82,
    export_lights=False, export_cameras=False)
print("[s5] exported", out, [o.name for o in objs])
p2.snap_poses(p2.WORK + rf"\{p2.KEY}_after")
print("[s5] done")
