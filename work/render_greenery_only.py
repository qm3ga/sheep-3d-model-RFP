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
expected_scene = root/'sheep-studio.blend'
if Path(bpy.data.filepath) != expected_scene:
    raise RuntimeError(f'Expected the original sheep scene, found {bpy.data.filepath!r}')

decor_name = '04  ·  Украшения'
decor = scene.collection.children.get(decor_name)
if decor is None:
    raise RuntimeError('Ornament and berry collection is missing')
expected_prefixes = ('Ёлочный шар', 'Металлическая шапочка', 'Подвес', 'Зимние ягоды',
                     'Шиповник', 'Чашечка шиповника', 'Веточки ягод')
for obj in decor.all_objects:
    if not obj.name.startswith(expected_prefixes):
        raise RuntimeError(f'Unexpected object in decoration collection: {obj.name!r}')
if len(decor.all_objects) < 60:
    raise RuntimeError('Decoration collection does not contain the expected objects')
decor.hide_render = True
for view_layer in scene.view_layers:
    view_layer.layer_collection.children[decor_name].exclude = True
assert all(collection in scene.collection.children for collection in ('01  ·  Геометрия STL', '02  ·  Хвойный корпус', '03  ·  Лента'))
scene.cycles.adaptive_threshold = .036
scene.render.resolution_x = 1600
scene.render.resolution_y = 1600
scene.cycles.samples = 52
scene.render.filepath = '//'
set_view('01-3-4')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'sheep-studio-greenery.blend'))
print('Hidden decorations:', len(decor.all_objects))
batch(root/'final-greenery',sorted(cams),hero_size=1600,other_size=1600,samples=52)
