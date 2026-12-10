from pathlib import Path
p = Path('work/build_sheep.py')
s = p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:
        raise ValueError(f'Could not identify source {old}')
    s=s.replace(old,new)
replace('from math import sin, cos, pi, sqrt, tau', 'from math import sin, cos, pi, sqrt, tau\nimport numpy as np')
replace("scene = bpy.data.scenes.new('Овечка — студийная съёмка')\nbpy.context.window.scene = scene", "previous = bpy.context.scene\nscene = bpy.data.scenes.new('Новая сцена · овечка')\nbpy.context.window.scene = scene\nif previous.name == 'Овечка — студийная съёмка':\n    for obj in list(previous.objects):\n        if list(obj.users_scene) == [previous]:\n            bpy.data.objects.remove(obj, do_unlink=True)\n    bpy.data.scenes.remove(previous)\n    bpy.data.orphans_purge(do_recursive=True)\nscene.name = 'Овечка — студийная съёмка'")
replace("'AD1024', .40, Sheen_Weight=.43, Sheen_Roughness=.42,\n                      Anisotropic=.36, Coat_Weight=.16, Coat_Roughness=.30", "'A00B21', .54, Sheen_Weight=.28, Sheen_Roughness=.46,\n                      Anisotropic=.30, Coat_Weight=.035, Coat_Roughness=.37")
replace("'A8162B', .44, Sheen_Weight=.31", "'9B0E23', .55, Sheen_Weight=.24")
replace("(0,.108,-floor_lift)", "(0,.157,-floor_lift-.028)")
start = s.index("for name, side, rear in [('передняя левая'")
end = s.index('\n\n\nclass MeshBuffer:',start)
s = s[:start]+'''# Draw only the upper ends into the foliage, keeping the STL hooves and lower shanks intact.
rear_leg = leg.copy()
rear_leg.data = leg.data.copy()
rear_leg.name = 'Ножка · задняя правая'
porcelain_col.objects.link(rear_leg)
rear_leg.location.x -= .017
rear_leg.location.y = 1.56
for obj, depth in ((leg,1.),(rear_leg,-.72)):
    obj.shape_key_add(name='Исходная геометрия STL')
    joint = obj.shape_key_add(name='Посадка верхнего стыка в корпус')
    coordinates = np.empty(3*len(obj.data.vertices),dtype=np.float32)
    obj.data.vertices.foreach_get('co',coordinates)
    points = coordinates.reshape(-1,3)
    blend = np.clip((points[:,2]-70)/36.72,0,1)**2.1
    points[:,0] -= 4.1*blend
    points[:,1] += 12.6*depth*blend
    points[:,2] += 10.1*blend
    joint.data.foreach_set('co',coordinates)
    joint.value = 1.
    mirrored = obj.copy()
    mirrored.name = obj.name.replace('правая','левая')
    porcelain_col.objects.link(mirrored)
    mirrored.scale.x *= -1
    mirrored.location.x *= -1''' + s[end:]
replace('root = p-n*rng.uniform(.064,.112)-tangent*.084','root = p-n*rng.uniform(.043,.079)-tangent*.076')
replace('count = 640','count = 810')
replace("fir.object('Хвойные веточки · иголки',fir_col,needle_mats)", '''# Weave shorter, overlapping sprays over the core, including the underside.
for i in range(740):
    z = 1-2*(i+.5)/740
    phi = (i*2.39996323+.73)%tau
    z = min(.9998,max(-.9998,z+rng.uniform(-.015,.015)))
    phi += rng.uniform(-.075,.075)
    h = sqrt(1-z*z)
    unit = V((h*cos(phi),h*sin(phi),z))
    p,n = surface(unit)
    a = (V((0,1,0))-n*n.y).normalized()
    b = a.cross(n).normalized()
    ang = rng.uniform(-1.28,1.28) + (pi if rng.random()<.30 else 0)
    tangent = a*cos(ang)+b*sin(ang)
    direction = (tangent+n*rng.uniform(.29,.64)).normalized()
    make_sprig(p-n*.024-tangent*.082,direction,n,rng.uniform(.063,.099),rng.uniform(.159,.233),
               rng.randint(8,12),rng.choice((1,2,2,3,3,4)))

# Continue the fir sprays into the front neckline and over the four joins.
for i in range(108):
    if i < 38:
        x = rng.uniform(-.46,.46)
        z = rng.uniform(-.12,.36)
        y = -sqrt(max(.01,1-x*x-z*z))
    else:
        y = rng.choice((-1,1))*rng.uniform(.55,.79)
        z = -rng.uniform(.32,.54)
        x = rng.choice((-1,1))*sqrt(max(.025,1-y*y-z*z))
    p,n = surface(V((x,y,z)).normalized())
    ref = V((rng.uniform(-.54,.54),rng.uniform(-.44,.44),-1))
    direction = (ref-n*ref.dot(n)+n*rng.uniform(.30,.70)).normalized()
    root = p-n*rng.uniform(.033,.064)-direction*.076
    make_sprig(root,direction,n,rng.uniform(.074,.124),rng.uniform(.20,.33),
               rng.randint(10,14),rng.choice((1,2,3,3,4)))

fir.object('Хвойные веточки · иголки',fir_col,needle_mats)''')
replace('p+n*(.084+r*.42)','p+n*(.070+r*.42)')
replace('p+n*(.081+r*.48)','p+n*(.043+r*.40)')
replace('knot_z,knot_y = 1.542,-1.34','knot_z,knot_y = 1.542,-1.232')
replace('(.036+.405*s + .017*w*s*cos(pi*t))','(.036+(.395+side*.029)*s + .017*w*s*cos(pi*t))')
replace("cloth_surface('Бант · узел',knot,36,32)", """cloth_surface('Бант · узел',knot,36,32)


def neck_band(t,w):
    a = tau*t
    x = .324*sin(a)
    y = -.745-.459*cos(a)
    z = 1.535 + .023*cos(a) + .038*w
    return x,y,z


cloth_surface('Бант · лента вокруг шеи',neck_band,84,8)""")
replace("(0,-.048,1.13), 3.79", "(0,-.048,1.13), 3.79")
replace("    c.type = 'ORTHO'\n    c.ortho_scale = scale", "    c.type = 'PERSP' if key == '01-3-4' else 'ORTHO'\n    c.lens = 82\n    c.ortho_scale = scale")
replace("(0,-.45,1.29),350", "(0,-.45,1.29),272")
replace("(0,0,1.),315", "(0,0,1.),385")
replace("(0,0,.4),190", "(0,0,.4),234")
replace("    print(name, len(obj.data.polygons), tuple(tuple(round(v,3) for v in t) for t in (obj.bound_box[0],obj.bound_box[6])))", "    print(name, len(obj.data.polygons))")
p.write_text(s)
