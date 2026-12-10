import time
from pathlib import Path

import bpy
from mathutils import Vector

root = Path('/Users/qm3ga/Documents/Codex/2026-12-10/cl/work')
scene = bpy.context.scene
# This version of the scene has the higher head, with the bow and ornaments excluded.
assert Path(bpy.data.filepath) in (root/'sheep-studio-no-decor.blend',root/'sheep-studio-table.blend'), bpy.data.filepath
for name in ('03  ·  Лента', '04  ·  Украшения'):
    assert scene.collection.children[name].hide_render
    assert all(layer.layer_collection.children[name].exclude for layer in scene.view_layers)
for name in ('Пьедестал · известняк','Пол студии · главный ракурс','Пол студии · ортогональные виды',
             'Нижний софтбокс','Нижний отражатель'):
    scene.objects[name].hide_render = True

source = {obj.name.split(' · ')[0]: obj for obj in scene.objects if obj.type=='CAMERA'}
overall = source['01-3-4']
overall.rotation_euler = (Vector((.008, -.048, 1.208))-overall.location).to_track_quat('-Z','Y').to_euler()
front = source['05-front']
rear = source['06-back']
top = source['02-top']
top.rotation_euler = (0,0,0)  # With the camera looking down, the nose points toward the bottom.
left = source['03-side']
# The sheep's nose points along -Y, so its anatomical left is +X.
right = source.get('07-right')
if right is None:
    right = left.copy()
    right.data = left.data.copy()
    right.name = '07-right · Справа'
    left.users_collection[0].objects.link(right)
right.location.x = -left.location.x
right.rotation_euler = Vector((1,0,0)).to_track_quat('-Z','Y').to_euler()
views = {'01-overall':overall,'02-front':front,'03-rear':rear,'04-top':top,'05-left':left,'06-right':right}

prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'
for device in prefs.get_devices_for_type('METAL'):
    device.use = device.type == 'METAL'
scene.cycles.device = 'GPU'
scene.render.use_persistent_data = True
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.cycles.adaptive_threshold = .036


def batch(location, resolution, samples):
    location.mkdir(exist_ok=True)
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.cycles.samples = samples
    for key,camera in views.items():
        start = time.monotonic()
        scene.camera = camera
        scene.render.filepath = str(location/f'{key}.png')
        bpy.ops.render.render(write_still=True)
        (location/f'{key}.done').write_text(f'{time.monotonic()-start:.1f} seconds\n')
    scene.camera = overall
    scene.render.filepath = '//'
for key,camera in views.items():
    direction = camera.rotation_euler.to_quaternion() @ Vector((0,0,-1))
    print(key,camera.data.type,tuple(round(axis,6) for axis in direction))
batch(root/'table-final', 1600, 52)
