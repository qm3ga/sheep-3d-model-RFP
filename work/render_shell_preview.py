import time
from pathlib import Path

import bpy
from mathutils import Vector

root = Path('/Users/qm3ga/Documents/Codex/2026-12-10/cl/work')
scene = bpy.context.scene
assert Path(bpy.data.filepath) == root/'sheep-studio-shells.blend', bpy.data.filepath
shells = {
    'fir':'02  ·  Хвойный корпус','flowers':'Оболочка · цветы',
    'apples':'Оболочка · яблоки','cotton':'Оболочка · хлопок',
}
source = {obj.name.split(' · ')[0]: obj for obj in scene.objects if obj.type=='CAMERA'}
views = {'01-overall':source['01-3-4'],'02-front':source['05-front'],'03-rear':source['06-back'],
         '04-top':source['02-top'],'05-left':source['03-side'],'06-right':source['07-right']}
for key,direction in {'02-front':(0,1,0),'03-rear':(0,-1,0),'04-top':(0,0,-1),
                      '05-left':(-1,0,0),'06-right':(1,0,0)}.items():
    axis = views[key].rotation_euler.to_quaternion() @ Vector((0,0,-1))
    assert (axis-Vector(direction)).length < 1e-5 and views[key].data.type == 'ORTHO',key
for name in ('Пьедестал · известняк','Пол студии · главный ракурс','Пол студии · ортогональные виды'):
    assert scene.objects[name].hide_render,name
for name in ('03  ·  Лента','04  ·  Украшения'):
    assert scene.collection.children[name].hide_render,name
assert abs(scene.objects['Голова · STL'].location.z-(.190-.071009364-.028+.080))<1e-5

prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'
for device in prefs.get_devices_for_type('METAL'):
    device.use = device.type == 'METAL'
scene.cycles.device = 'GPU'
scene.render.use_persistent_data = True
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.cycles.adaptive_threshold = .037


def set_shell(key):
    for variant, name in shells.items():
        hidden = key!=variant
        scene.collection.children[name].hide_render = hidden
        for layer in scene.view_layers:
            layer.layer_collection.children[name].exclude = hidden


def run(location,resolution,samples,variants=None):
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.cycles.samples = samples
    if variants is None:
        variants = dict.fromkeys(shells,tuple(views))
    for shell, angles in variants.items():
        set_shell(shell)
        folder = location/shell
        folder.mkdir(parents=True,exist_ok=True)
        for view in angles:
            start = time.monotonic()
            scene.camera = views[view]
            scene.render.filepath = str(folder/f'{view}.png')
            bpy.ops.render.render(write_still=True)
            (folder/f'{view}.done').write_text(f'{time.monotonic()-start:.1f} seconds\n')
    set_shell('fir')
    scene.camera = views['01-overall']
    scene.render.filepath = '//'
run(root/'shell-preview',740,20)
