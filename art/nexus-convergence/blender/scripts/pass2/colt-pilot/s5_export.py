import bpy, sys
sys.path.insert(0, r"D:\TRELLIS2\tools\colt")
from common import *

sc = scene()
print('[s5] scenes', [s.name for s in bpy.data.scenes])
objs = [bpy.data.objects[n] for n in (RIG, BODY, "ColtVesper_Ascendant")]
for o in sc.objects:
    o.select_set(False)
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
rig = objs[0]
rig.animation_data.action = None
key = bpy.data.objects[BODY].data.shape_keys
if key and key.animation_data:
    key.animation_data.action = None
out = r"D:\TRELLIS2\outputs\game\colt-vesper_pass2.glb"
bpy.ops.export_scene.gltf(
    filepath=out, export_format='GLB', use_selection=True, use_active_scene=True,
    export_animations=True, export_animation_mode='ACTIONS',
    export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True,
    export_skins=True, export_all_influences=False, export_def_bones=False,
    export_yup=True, export_apply=False, export_materials='EXPORT', export_extras=True,
    export_morph=True, export_morph_animation=True, export_morph_normal=False,
    export_image_format='WEBP', export_image_quality=82,
    export_lights=False, export_cameras=False)
print("[s5] exported", out)

