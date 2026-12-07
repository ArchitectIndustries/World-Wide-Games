"""Pass 3: export pass3\\<key>_pass3.glb from the part-split blend (rig + Body/Hair/Weapon/Armor/Cloth parts,
23 actions, face morph targets on the Body), same settings as pass 2 (FIGHTER=<key>)."""
import bpy, sys
sys.path.insert(0, r"D:\TRELLIS2\tools\pass2")
import p2

OUT3 = r"D:\TRELLIS2\outputs\game\pass3"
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
out = OUT3 + rf"\{p2.KEY}_pass3.glb"
bpy.ops.export_scene.gltf(
    filepath=out, export_format='GLB', use_selection=True, use_active_scene=True,
    export_animations=True, export_animation_mode='ACTIONS',
    export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True,
    export_skins=True, export_all_influences=False, export_def_bones=False,
    export_yup=True, export_apply=False, export_materials='EXPORT', export_extras=True,
    export_morph=True, export_morph_animation=True, export_morph_normal=False,
    export_image_format='WEBP', export_image_quality=82,
    export_lights=False, export_cameras=False)
print("[s8] exported", out, [o.name for o in objs])
