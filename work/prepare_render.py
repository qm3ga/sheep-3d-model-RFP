import bpy
from pathlib import Path
ROOT = Path('/Users/qm3ga/Documents/Codex/2026-12-10/cl/work')
scene = bpy.context.scene
for o in scene.objects:
    if o.name.startswith('Ножка · '):
        o.scale.x = -.01 if o.name.endswith('левая') else .01
for previous in list(bpy.data.scenes):
    if previous != scene and not previous.objects:
        bpy.data.scenes.remove(previous)
scene.name = 'Овечка — студийная съёмка'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'sheep-studio.blend'))
