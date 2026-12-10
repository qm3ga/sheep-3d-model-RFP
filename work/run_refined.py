import bpy
from mathutils import Vector
from math import sin, cos, pi, sqrt, tau
import numpy as np
from pathlib import Path
import random

ROOT = Path('/Users/qm3ga/Documents/Codex/2026-12-10/cl/work')
previous = bpy.context.scene
scene = bpy.data.scenes.new('Новая сцена · овечка')
bpy.context.window.scene = scene
if previous.name == 'Овечка — студийная съёмка':
    for obj in list(previous.objects):
        if list(obj.users_scene) == [previous]:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.scenes.remove(previous)
    bpy.data.orphans_purge(do_recursive=True)
scene.name = 'Овечка — студийная съёмка'
for name in ('Cube', 'Camera', 'Light'):
    obj = bpy.data.objects.get(name)
    if obj and all(s.name == 'Scene' for s in obj.users_scene):
        bpy.data.objects.remove(obj, do_unlink=True)
old_scene = bpy.data.scenes.get('Scene')
if old_scene is not None and not old_scene.objects:
    bpy.data.scenes.remove(old_scene)

rng = random.Random(3184)
V = Vector


def simple_collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


porcelain_col = simple_collection('01  ·  Геометрия STL')
fir_col = simple_collection('02  ·  Хвойный корпус')
ribbon_col = simple_collection('03  ·  Лента')
decor_col = simple_collection('04  ·  Украшения')
studio_col = simple_collection('05  ·  Студия')


def move_to(obj, collection):
    for previous in list(obj.users_collection):
        previous.objects.unlink(obj)
    collection.objects.link(obj)


def srgb(hex_value):
    values = [int(hex_value[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4) for v in values)+(1.,)


def material(name, color, roughness, **props):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = srgb(color)
    mat.use_nodes = True
    p = mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = mat.diffuse_color
    p.inputs['Roughness'].default_value = roughness
    for key, value in props.items():
        p.inputs[key.replace('_',' ')].default_value = value
    return mat


def noise_bump(mat, scale, strength, distance, detail=2.):
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    tex = nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = detail
    tc = nodes.new('ShaderNodeTexCoord')
    link(tc.outputs['Object'], tex.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = distance
    link(tex.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs['Normal'], nodes.get('Principled BSDF').inputs['Normal'])
    return tex


ivory = material('Ivory · matte ceramic', 'F3EFE4', .49, Subsurface_Weight=.055, Coat_Weight=.09, Coat_Roughness=.36)
noise_bump(ivory, 15, .12, .003)
core_mat = material('Dark laced foliage', '1B3021', .85)
noise_bump(core_mat, 57, .34, .035)
needle_mats = [material(f'Balsam fir {idx+1:02d}', color, rough, Subsurface_Weight=.035,
                        Specular_IOR_Level=.27, Coat_Weight=.10, Coat_Roughness=.33)
               for idx,(color,rough) in enumerate(zip(
    ['23392C','284634','32523F','3B5D46','466951','54745F','63836A','78907B'],
    [.56,.5,.5,.48,.48,.46,.54,.52]))]
stem_mat = material('Fir branches', '4B3A25', .77)
velvet = material('Crimson flocked ornament', '980D25', .67, Sheen_Weight=.49, Sheen_Roughness=.47)
noise_bump(velvet, 265, .25, .011)
gloss = material('Blown lacquer · cherry', 'B90D25', .174, Metallic=.48, Coat_Weight=.63, Coat_Roughness=.11)
satin_ball = material('Brushed scarlet bauble', 'BD1834', .31, Metallic=.44, Coat_Weight=.28)
cranberry = material('Cranberry copper', '803529', .29, Metallic=.55, Coat_Weight=.3)
berry = material('Winterberry · deep scarlet', 'A00B21', .43, Coat_Weight=.24, Subsurface_Weight=.07)
berry_bright = material('Winterberry · scarlet', 'C61D2D', .38, Coat_Weight=.31, Subsurface_Weight=.075)
berry_orange = material('Rose hips · burnt amber', 'CA6027', .32, Coat_Weight=.37, Subsurface_Weight=.08)
berry_tip = material('Rose hip calyx', '4C261C', .65)
cap_mat = material('Antique brass · ornament caps', 'B8874E', .34, Metallic=.78)
ribbon_mat = material('Scarlet woven ribbon', 'A00B21', .54, Sheen_Weight=.28, Sheen_Roughness=.46,
                      Anisotropic=.30, Coat_Weight=.035, Coat_Roughness=.37)
noise_bump(ribbon_mat, 194., .22, .0018)
ribbon_edge = material('Scarlet bound edge', '9B0E23', .55, Sheen_Weight=.24)
stone = material('Chalk limestone', 'E3DDD0', .76)
noise_bump(stone, 51, .43, .047, 3.7)
floor_mat = material('Warm grey backdrop', 'C7C4BD', .79)


def ceramic_stl(path, name, offset):
    bpy.ops.wm.stl_import(filepath=path, global_scale=.01, forward_axis='Y', up_axis='Z', use_mesh_validate=True)
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.location = offset
    obj.data.materials.append(ivory)
    obj.data.polygons.foreach_set('use_smooth', [True]*len(obj.data.polygons))
    move_to(obj, porcelain_col)
    print(name, len(obj.data.polygons))
    return obj


floor_lift = .071009364
head = ceramic_stl('/Users/qm3ga/Downloads/sheep-head-v2-RFP.stl','Голова · STL', (0,.157,-floor_lift-.028))
leg = ceramic_stl('/Users/qm3ga/Downloads/Telegram Desktop/sheep-leg-v2-RFP.stl','Ножка · передняя правая', (.075,0,-floor_lift))
# Draw only the upper ends into the foliage, keeping the STL hooves and lower shanks intact.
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
    mirrored.location.x *= -1


class MeshBuffer:
    def __init__(self):
        self.verts, self.faces, self.indices = [], [], []

    def face(self, verts, mat=0):
        self.faces.append(verts)
        self.indices.append(mat)

    def object(self, name, collection, materials, smooth=True):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.indices)
        if smooth:
            mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
        mesh.update()
        obj = bpy.data.objects.new(name,mesh)
        collection.objects.link(obj)
        return obj

    def needle(self, start, direction, width, guide, shade):
        lateral = direction.cross(guide).normalized()*width
        if lateral.length < 1e-9:
            lateral = direction.cross(V((0,1,0))).normalized()*width
        h = direction.cross(lateral).normalized()*width*.57
        middle = start + direction*.48 + guide*direction.length*.075
        end = start + direction + guide*direction.length*.035
        base = len(self.verts)
        for p,scale in ((start,.52),(middle,1.)):
            self.verts.extend((p+lateral*scale,p+h*scale,p-lateral*scale,p-h*scale))
        self.verts.append(end)
        for i in range(4):
            j = (i+1)%4
            self.face((base+i,base+j,base+j+4,base+i+4),shade)
            self.face((base+i+4,base+j+4,base+8),shade)


center = V((0,.103,1.235))
radii = V((.758,1.191,.675))


def surface(unit):
    x,y,z = unit
    shape = 1 + .048*cos(4.5*y-.30)*(1-z*z) + .022*sin(7*y + 4*z)
    p = center + V((x*radii.x*shape, y*radii.y, z*radii.z*(1+.045*y)))
    n = V((x/radii.x,y/radii.y,z/radii.z)).normalized()
    return p,n


body = MeshBuffer()
res_t,res_p = 72,40
for j in range(res_p+1):
    a = pi*j/res_p
    for i in range(res_t):
        b = tau*i/res_t
        u = V((sin(a)*cos(b),sin(a)*sin(b),cos(a)))
        p,n = surface(u)
        waviness = .015*sin(13*p.y)*sin(20*p.x+7*p.z)+.005*sin(46*p.z+28*p.y)
        body.verts.append(center+(p-center)*.974+n*waviness)
for j in range(res_p):
    for i in range(res_t):
        a,b = j*res_t+i,j*res_t+(i+1)%res_t
        body.face((a,a+res_t,b+res_t,b))
body.object('Подложка хвойного корпуса',fir_col,[core_mat])

fir = MeshBuffer()
wood = MeshBuffer()


def make_sprig(root, direction, normal, width, length, needle_count, base_shade):
    across = direction.cross(normal).normalized()
    n_up = across.cross(direction).normalized()
    bend = rng.uniform(-.085,.085)
    lift = rng.uniform(.11,.29)*length
    def point(t):
        return root + direction*length*t + across*bend*t*t + n_up*lift*sin(t*pi/2)
    for t0,t1 in ((0,.34),(.34,.7),(.7,1)):
        origin = point(t0)
        wood.needle(origin,point(t1)-origin,.0046*(1-t0*.7),normal,0)
    for i in range(needle_count):
        height = (i+.65)/(needle_count+.3)
        needle_length = width*(.55+.47*sin(pi*height))*(1-.38*height*height)
        for side in (-1,1):
            t = height + rng.uniform(-.019,.019)
            a = side * rng.uniform(.73,1.10)
            along = rng.uniform(.23,.72)+.32*t
            raise_up = rng.uniform(.01,.53) - (.15 if side<0 else 0)
            aim = (across*a + direction*along + n_up*raise_up).normalized()
            shade = max(0,min(7,base_shade+rng.choices([-2,-1,0,1,2,3], weights=[2,18,44,26,8,2])[0]))
            fir.needle(point(t),aim*needle_length*rng.uniform(.78,1.17),rng.uniform(.0034,.0064),n_up,shade)
        if i%2 == 0:
            aim = (direction*.8 + n_up*rng.uniform(.45,.96) + across*rng.uniform(-.28,.28)).normalized()
            fir.needle(point(height),aim*needle_length*.78,rng.uniform(.0035,.0058),n_up,min(7,base_shade+1))
    fir.needle(point(.96),direction*width*.61+n_up*width*.16,.0048,n_up,min(7,base_shade+1))


count = 810
for i in range(count):
    z = 1-2*(i+.5)/count
    phi = (i*2.39996323) % tau
    z = min(.9997,max(-.9997,z+rng.uniform(-.018,.018)))
    phi += rng.uniform(-.125,.125)
    h = sqrt(1-z*z)
    unit = V((h*cos(phi),h*sin(phi),z))
    p,n = surface(unit)
    ref = V((0,1,0))
    a = (ref - n*ref.dot(n)).normalized()
    b = a.cross(n).normalized()
    # Most sprays flow towards the rump, with smaller offshoots changing direction.
    if rng.random() < .71:
        angle = rng.uniform(-1.06,1.06)
    else:
        angle = rng.uniform(-pi,pi)
    tangent = a*cos(angle)+b*sin(angle)
    direction = (tangent+n*rng.uniform(.16,.72)).normalized()
    root = p-n*rng.uniform(.043,.079)-tangent*.076
    length = rng.uniform(.19,.331)
    width = rng.uniform(.066,.118)
    tone = rng.choices([1,2,3,4,5],weights=[10,18,39,26,7])[0]
    make_sprig(root,direction,n,width,length,rng.randint(10,16),tone)
    if rng.random()<.54:
        sign = rng.choice((-1,1))
        off_dir = (direction*.73 + direction.cross(n)*sign*rng.uniform(.47,.80)).normalized()
        make_sprig(root+direction*length*.28,off_dir,n,width*.72,length*.63,rng.randint(7,10),max(0,tone-1))

# Weave shorter, overlapping sprays over the core, including the underside.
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

fir.object('Хвойные веточки · иголки',fir_col,needle_mats)
wood.object('Хвойные веточки · стебли',fir_col,[stem_mat])


def uv(name, loc, scale, mat, collection, segments=48, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    obj.data.polygons.foreach_set('use_smooth',[True]*len(obj.data.polygons))
    move_to(obj,collection)
    return obj


def surface_side(side, y, z):
    u_y = (y-center.y)/radii.y
    u_z = (z-center.z)/radii.z
    u_x = side*sqrt(max(.025,1-u_y*u_y-u_z*u_z))
    return surface(V((u_x,u_y,u_z)).normalized())


def tubes(name, strokes, radius, mat, collection):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 2
    for stroke in strokes:
        s = data.splines.new('POLY')
        s.points.add(len(stroke)-1)
        for slot, p in zip(s.points, stroke):
            slot.co = (*p,1.)
    data.materials.append(mat)
    obj = bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    return obj


def orb(name,p,n,r,mat,with_cap=False):
    s = uv(name,p,(r,r,r*(1+rng.uniform(-.035,.035))),mat,decor_col,40,22)
    if with_cap:
        direction = (V((0,.16,.91))+n*.57+V((rng.uniform(-.49,.49),rng.uniform(-.40,.40),0))).normalized()
        tip = p+direction*r*.97
        bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r*.235,depth=r*.21, location=tip)
        cap = bpy.context.object
        cap.name = 'Металлическая шапочка'
        cap.rotation_euler = direction.to_track_quat('Z','Y').to_euler()
        cap.data.materials.append(cap_mat)
        move_to(cap,decor_col)
        bevel = cap.modifiers.new('Мягкий край','BEVEL')
        bevel.width = r*.045
        bevel.segments = 2
        right = direction.cross(n).normalized()
        loop = [tip+direction*(.12*r+sin(a)*r*.13)+right*cos(a)*r*.13 for a in (i*tau/16 for i in range(17))]
        tubes('Подвес', [loop], r*.024,cap_mat,decor_col)
    return s


main_side = [
    (-.07,1.073,.176,velvet), (.27,1.426,.154,satin_ball),(-.138,1.476,.127,gloss),
    (-.40,1.235,.106,cranberry),(.103,1.274,.068,gloss),(-.48,1.487,.079,cranberry),
    (.432,1.225,.089,satin_ball),(.50,1.40,.070,cranberry),(.39,1.012,.094,cranberry),
    (-.33,.943,.07,cranberry),(.15,.915,.064,cranberry),(.83,1.60,.073,cranberry),
]
far_side = [
    (-.09,1.260,.145,satin_ball),(.32,1.411,.118,velvet),(-.31,1.44,.084,cranberry),
    (.25,1.112,.095,gloss),(.58,1.21,.074,cranberry),(-.24,1.012,.07,cranberry),
    (.76,1.58,.052,satin_ball),(-.58,1.22,.050,gloss),
]
for side, placements in ((1,main_side),(-1,far_side)):
    for i,(y,z,r,mat) in enumerate(placements):
        p,n = surface_side(side,y,z)
        orb(f'Ёлочный шар · {side:+d} / {i+1:02d}',p+n*(.070+r*.42),n,r,mat,True)


def berry_spray(name, normal_hint, footprint, red, count, spread):
    p,n = surface(V(normal_hint).normalized())
    pivot = p+n*.064
    a = n.cross(V((0,0,1))).normalized()
    b = a.cross(n).normalized()
    strokes = []
    base_angle = rng.uniform(-pi,pi)
    for i in range(count):
        angle = base_angle + i*2.39996
        radial = spread*sqrt((i+.45)/count)*rng.uniform(.86,1.09)
        spot = pivot + (a*cos(angle)+b*sin(angle))*radial + n*rng.uniform(.053,.108)
        r = rng.uniform(*footprint)
        mat = rng.choice([berry,berry,berry_bright]) if red else berry_orange
        orb(name,spot,n,r,mat)
        strokes.append([pivot - n*.035, (pivot+spot)*.5-n*.013, spot])
        if not red:
            button = uv('Чашечка шиповника',spot+n*(r*.94),(r*.23,r*.23,r*.10),berry_tip,decor_col,14,8)
            button.rotation_euler = n.to_track_quat('Z','Y').to_euler()
    tubes('Веточки ягод',strokes,.0036,cranberry,decor_col)


for side, y, z, number, span, red in [
    (1,-.28,1.681,8,.192,True),(1,-.44,1.07,5,.133,True),
    (1,.45,1.53,4,.117,True),(1,.58,1.20,3,.115,False),(1,-.38,1.35,3,.117,False),
    (1,.35,1.275,3,.102,False),(1,.97,1.528,2,.079,False),
    (-1,-.29,1.68,6,.157,True),(-1,.37,1.62,5,.13,True),(-1,.46,1.12,3,.10,False),
    (-1,-.35,1.161,4,.108,True),(-1,-.54,1.37,2,.089,False),
]:
    _,n = surface_side(side,y,z)
    unit = V((n.x*radii.x,n.y*radii.y,n.z*radii.z))
    berry_spray('Зимние ягоды',unit, (.036,.062) if red else (.031,.046), red,number,span)

for i,(hint,r,mat) in enumerate([
    ((.26,.59,.78),.106,satin_ball),((-.35,.34,.87),.10,cranberry),((.23,.90,.21),.085,velvet),
    ((-.29,.86,.27),.083,gloss),((.52,.68,.52),.079,cranberry),((.23,-.27,.93),.068,gloss),
]):
    p,n = surface(V(hint).normalized())
    orb(f'Ёлочный шар · спинка {i+1}',p+n*(.043+r*.40),n,r,mat,True)
berry_spray('Зимние ягоды',(-.18,.72,.69),(.036,.054),True,5,.16)
berry_spray('Зимние ягоды',(.16,.96,-.24),(.030,.042),True,4,.115)
berry_spray('Шиповник',(.42,.83,.44),(.031,.040),False,3,.091)


knot_z,knot_y = 1.542,-1.232


def cloth_surface(name, func, steps=56, columns=16, reverse=False):
    mesh = MeshBuffer()
    for i in range(steps+1):
        for j in range(columns+1):
            mesh.verts.append(func(i/steps,2*j/columns-1))
    for i in range(steps):
        for j in range(columns):
            a = i*(columns+1)+j
            face = (a,a+1,a+columns+2,a+columns+1)
            mesh.face(face[::-1] if reverse else face, int(j==0 or j==columns-1))
    obj = mesh.object(name,ribbon_col,[ribbon_mat,ribbon_edge])
    sol = obj.modifiers.new('Толщина ткани','SOLIDIFY')
    sol.thickness = .004
    sol.offset = 0
    return obj


for side in (-1,1):
    def ribbon_loop(t,w):
        s = max(0.,sin(pi*t))
        swell = s**.82
        x = side*(.036+(.395+side*.029)*s + .017*w*s*cos(pi*t))
        depth = -.133*sin(tau*t) + .009*cos(tau*w+pi*t)*(1-swell*.5) + .029*w*w*swell
        y = knot_y+depth
        stripe_half = .048+.119*swell
        z = knot_z+.123*s+.033*sin(tau*t)+stripe_half*w*(1+side*.045) + .012*sin(2*pi*w+t*7)*swell
        z += side*.021*s
        return (x,y,z)
    cloth_surface(f'Бант · петля {side:+d}',ribbon_loop,72,18,side<0)

for side,tail_len in ((-1,1.126),(1,1.287)):
    def ribbon_tail(t,w):
        twist = .39*sin(4.1*t+side*.8)+side*.36*t
        half = (.052+.058*sin(pi*t*.73)+.007*t)
        x = side*(.040 + .19*sin(pi*t*.86) + .060*t*t)+w*half*cos(twist)
        y = knot_y-.069-.09*sin(pi*t*.83)-(.039+side*.018)*t + w*half*sin(twist)
        y += (.019*sin(2.4*pi*w+.7*t))*sin(pi*t*.87)
        z = knot_z-.024-tail_len*t + t**15*(.105*(1-abs(w))+.043*w*side) + .021*w*sin(pi*t)
        return x,y,z
    cloth_surface(f'Бант · лента {side:+d}',ribbon_tail,75,20,side<0)


def knot(t,w):
    a = pi*w
    profile = (max(0.,sin(pi*t)))**.39
    depth = .093 * profile*(1+.09*sin(5*a+2*t)+.06*cos(8*a))
    x = .091*profile*cos(a)*(1+.095*sin(4*a+5*t))+.009*sin(pi*(t-.5))
    y = knot_y-.027+depth*sin(a)
    z = knot_z + (t-.5)*.216 + .012*cos(a)*profile
    return x,y,z

cloth_surface('Бант · узел',knot,36,32)


def neck_band(t,w):
    a = tau*t
    x = .324*sin(a)
    y = -.745-.459*cos(a)
    z = 1.535 + .023*cos(a) + .038*w
    return x,y,z


cloth_surface('Бант · лента вокруг шеи',neck_band,84,8)


def add_cube(name, loc, scale, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    move_to(obj,studio_col)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new('Soft limestone edges','BEVEL')
        mod.width = bevel
        mod.segments = 5
        mod = obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
        mod.keep_sharp = True
    return obj


pedestal = add_cube('Пьедестал · известняк', (0,.020,-.467), (1.91,2.50,.932), stone,.075)
hero_floor = add_cube('Пол студии · главный ракурс', (0,0,-.979), (200,200,.096),floor_mat)
orth_floor = add_cube('Пол студии · ортогональные виды', (0,0,-.0505), (200,200,.096),floor_mat)


def area(name, loc, target, power, color, size, size_y=None):
    l = bpy.data.lights.new(name,'AREA')
    l.energy = power
    l.color = color
    l.shape = 'RECTANGLE' if size_y else 'DISK'
    l.size = size
    if size_y:
        l.size_y = size_y
    obj = bpy.data.objects.new(name,l)
    studio_col.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (V(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


area('Основной · большое окно', (4.1,-4.4,6.6), (0,-.20,1.14), 665, (1,.945,.87), 4.0,5.3)
area('Заполнение · слева',(-4.4,-2.5,3.55),(0,-.45,1.29),272,(.84,.92,1),3.7,4.0)
area('Контровой · верх',(-1.05,3.85,5.7),(0,.22,1.3),715,(1,.96,.90),3.4,3.1)
area('Заполнение · справа',(4.5,3.5,2.7),(0,.17,1.20),170,(.92,.96,1),3.5,4.0)
bottom_key = area('Нижний софтбокс',(2.4,-2.4,-3.7),(0,0,1.),385,(1,.95,.89),4.6)
bottom_fill = area('Нижний отражатель',(-2.2,3.,-3.1),(0,0,.4),234,(.89,.94,1),4.0)
world = bpy.data.worlds.new('Studio ambient')
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (.58,.61,.66,1)
bg.inputs[1].default_value = .37
scene.world = world

cams = {
    '01-3-4': ('3/4', (7.4,-4.75,3.40), (0,-.048,1.13), 3.79),
    '02-top': ('Сверху', (0,-.09,9.), (0,-.09,1.22), 3.68),
    '03-side': ('Сбоку', (8.,-.084,1.241), (0,-.084,1.241), 3.72),
    '04-bottom': ('Снизу', (0,-.086,-7.), (0,-.086,1.22), 3.66),
    '05-front': ('Спереди', (0,-8.,1.24), (0,0,1.24), 3.22),
    '06-back': ('Сзади', (0,8.,1.24), (0,0,1.24), 3.22),
}
for key,(title,loc,target,scale) in cams.items():
    c = bpy.data.cameras.new(title)
    c.type = 'PERSP' if key == '01-3-4' else 'ORTHO'
    c.lens = 82
    c.ortho_scale = scale
    c.clip_end = 210
    obj = bpy.data.objects.new(key+' · '+title,c)
    studio_col.objects.link(obj)
    obj.location = loc
    if key in ['02-top','04-bottom']:
        back = (V(loc)-V(target)).normalized()
        # The sheep's nose points to the top of both plan views.
        from mathutils import Matrix
        up = V((0,-1,0))
        right = up.cross(back)
        obj.rotation_euler = Matrix((right,up,back)).transposed().to_euler()
    else:
        obj.rotation_euler = (V(target)-V(loc)).to_track_quat('-Z','Y').to_euler()

scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
scene.cycles.samples = 32
scene.cycles.preview_samples = 8
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .065
scene.cycles.max_bounces = 7
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 4
scene.render.resolution_x = 1360
scene.render.resolution_y = 1360
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = .20
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .10
scene.camera = bpy.data.objects['01-3-4 · 3/4']
orth_floor.hide_render = True
orth_floor.hide_set(True)
bottom_key.hide_render = True
bottom_fill.hide_render = True
for o in bpy.context.selected_objects:
    o.select_set(False)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'sheep-studio.blend'))
print('Scene built', len(fir.verts),len(fir.faces),len(scene.objects))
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
batch(root/'refined', sorted(cams), hero_size=1020, other_size=750, samples=23)
