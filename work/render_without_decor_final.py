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
if Path(bpy.data.filepath) != root/'sheep-studio-no-decor.blend':
    raise RuntimeError(f'Expected the undecorated scene, found {bpy.data.filepath!r}')
for name in ('03  ·  Лента', '04  ·  Украшения'):
    assert scene.collection.children[name].hide_render
    assert all(layer.layer_collection.children[name].exclude for layer in scene.view_layers)
assert abs(scene.objects['Голова · STL'].location.z-(.190-.071009364-.028)) < .00001
scene.cycles.adaptive_threshold = .036
batch(root/'final-no-decor', sorted(cams), hero_size=1600, other_size=1600, samples=52)
