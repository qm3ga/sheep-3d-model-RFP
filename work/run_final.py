import bpy
from pathlib import Path
import time

root = Path('/Users/qm3ga/Documents/Codex/2026-12-10/cl/work')
scene = bpy.context.scene
cams = {o.name.split(' · ')[0]:o for o in scene.objects if o.type == 'CAMERA'}
pedestal = bpy.data.objects['Пьедестал · известняк']
hero_floor = bpy.data.objects['Пол студии · главный ракурс']
orth_floor = bpy.data.objects['Пол студии · ортогональные виды']
under_lights = [bpy.data.objects['Нижний софтбокс'], bpy.data.objects['Нижний отражатель']]
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'
for device in prefs.get_devices_for_type('METAL'):
    device.use = device.type == 'METAL'
scene.cycles.device = 'GPU'
scene.render.use_persistent_data = True

def set_view(key):
    scene.camera = cams[key]
    hero = key == '01-3-4'
    bottom = key == '04-bottom'
    pedestal.hide_render = not hero
    hero_floor.hide_render = not hero
    orth_floor.hide_render = True
    for light in under_lights:
        light.hide_render = not bottom
    scene.render.film_transparent = not hero


def render(key, location, size, samples):
    start = time.monotonic()
    set_view(key)
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.cycles.samples = samples
    scene.render.filepath = str(location/f'{key}.png')
    bpy.ops.render.render(write_still=True)
    (location/f'{key}.done').write_text(f'{time.monotonic()-start:.1f} seconds\n')


def batch(location, views, *, hero_size, other_size, samples):
    location.mkdir(exist_ok=True)
    for key in views:
        render(key,location,hero_size if key == '01-3-4' else other_size,samples)
    set_view('01-3-4')
from mathutils import Vector
hero_camera = cams['01-3-4']
hero_camera.data.lens = 84.5
hero_camera.data.clip_end = 500
hero_camera.rotation_euler = (Vector((.008,-.048,1.005))-hero_camera.location).to_track_quat('-Z','Y').to_euler()
pedestal.scale = (1.025,1.04,1.32/.932)
pedestal.location.z = -.66
hero_floor.location.z = -1.367
hero_floor.scale.x = 8
hero_floor.scale.y = 8
floor_bsdf = hero_floor.data.materials[0].node_tree.nodes.get('Principled BSDF')
floor_bsdf.inputs['Emission Color'].default_value = (.31,.305,.296,1)
floor_bsdf.inputs['Emission Strength'].default_value = .105
cams['04-bottom'].data.ortho_scale = cams['02-top'].data.ortho_scale
scene.cycles.adaptive_threshold = .036
scene.render.resolution_x = 1600
scene.render.resolution_y = 1600
scene.cycles.samples = 52
set_view('01-3-4')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'sheep-studio.blend'))
batch(root/'final',sorted(cams),hero_size=1600,other_size=1600,samples=52)
