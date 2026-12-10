import ast
import random
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path('/Users/qm3ga/Documents/Codex/2026-12-10/cl/work')
scene = bpy.context.scene
assert Path(bpy.data.filepath) in (ROOT/'sheep-studio-table.blend', ROOT/'sheep-studio-shells.blend'), bpy.data.filepath
V = Vector

# Clear any partial objects from an interrupted run of this authoring script.
for prefix in ('Хвоя у основания шеи','Стебли у основания шеи'):
    for obj in [item for item in scene.objects if item.name.startswith(prefix)]:
        bpy.data.objects.remove(obj,do_unlink=True)
for name in ('Оболочка · яблоки','Оболочка · цветы','Оболочка · хлопок'):
    collection = bpy.data.collections.get(name)
    if collection is not None:
        for obj in list(collection.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(collection)

# Use the surface and mesh conventions of the already approved body.
source = (ROOT/'build_sheep.py').read_text()
needed = {'MeshBuffer','surface','make_sprig','material','noise_bump','srgb'}
for node in ast.parse(source).body:
    if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in needed:
        exec(ast.get_source_segment(source,node))
center = V((0,.103,1.235))
radii = V((.758,1.191,.675))


def basis(axis):
    reference = V((0,0,1)) if abs(axis.z)<.87 else V((0,1,0))
    x = reference.cross(axis).normalized()
    return x,axis.cross(x).normalized()


def rounded(buffer, form, shade, rings=18, sides=28):
    pole = len(buffer.verts)
    buffer.verts.append(form(0,0))
    for i in range(1,rings):
        phi = pi*i/rings
        buffer.verts.extend(form(phi,tau*j/sides) for j in range(sides))
    end = len(buffer.verts)
    buffer.verts.append(form(pi,0))
    last_ring = end-sides
    for j in range(sides):
        k = (j+1)%sides
        buffer.face((pole,pole+1+j,pole+1+k),shade)
        for i in range(rings-2):
            at = pole+1+i*sides
            buffer.face((at+j,at+j+sides,at+k+sides,at+k),shade)
        buffer.face((last_ring+j,end,last_ring+k),shade)


def strip(buffer, func, shade, rows=11, columns=8):
    offset = len(buffer.verts)
    for row in range(rows):
        for col in range(columns):
            buffer.verts.append(func(row/(rows-1),2*col/(columns-1)-1))
    for row in range(rows-1):
        for col in range(columns-1):
            p = offset+row*columns+col
            buffer.face((p,p+columns,p+columns+1,p+1),shade)


def twig(buffer, points, widths):
    sides = 7
    start = len(buffer.verts)
    for i,(p,width) in enumerate(zip(points,widths)):
        before = points[max(0,i-1)]
        after = points[min(len(points)-1,i+1)]
        x,y = basis((after-before).normalized())
        buffer.verts.extend(p+width*(x*cos(a)+y*sin(a)) for a in (tau*j/sides for j in range(sides)))
    for i in range(len(points)-1):
        for j in range(sides):
            k = (j+1)%sides
            off = start+i*sides
            buffer.face((off+j,off+k,off+sides+k,off+sides+j))
    buffer.face(tuple(range(start+(len(points)-1)*sides,start+len(points)*sides)))


def attach(rng, normal, lean):
    x,y = basis(normal)
    return (normal + x*rng.uniform(-lean,lean)+y*rng.uniform(-lean,lean)).normalized()


# Keep the centers evenly spaced in world space, where the body is longest along Y.
# The front three positions seat the ceramic neck inside each shell.
neck_mounts = [(-.28,-.933,.23),(.25,-.942,.217),(-.012,-.988,.158)]


def anchors(n, seed):
    rng = random.Random(seed)
    fixed = np.asarray(neck_mounts,dtype=float)
    fixed /= np.linalg.norm(fixed,axis=1,keepdims=True)
    pts = []
    for i in range(n):
        z = 1-2*(i+.5)/n
        angle = i*2.39996323+rng.uniform(-.037,.037)+.17*seed
        h = sqrt(1-z*z)
        current = np.array((h*cos(angle),h*sin(angle),z))
        if np.min(np.linalg.norm((fixed-current)*np.array(radii),axis=1)) > .22:
            pts.append(current)
    units = np.vstack((pts,fixed))
    count_fixed = len(fixed)
    scale = np.array(radii)
    distance_goal = sqrt(9.25/(len(units)*.866))
    for i in range(120):
        positions = units*scale
        difference = positions[:,None,:]-positions[None,:,:]
        distance = np.maximum(1e-8,np.linalg.norm(difference,axis=2))
        push = np.maximum(0,(distance_goal*1.14-distance)/distance)
        force = (difference*push[:,:,None]).sum(axis=1)
        normal = units/scale
        normal /= np.linalg.norm(normal,axis=1,keepdims=True)
        force -= (force*normal).sum(axis=1,keepdims=True)*normal
        units += .16*force/scale
        units /= np.linalg.norm(units,axis=1,keepdims=True)
        units[-count_fixed:] = fixed
    for i,coords in enumerate(units):
        u = V(coords)
        p,n = surface(u)
        near = np.linalg.norm((units-coords)*scale,axis=1)
        nearest = float(np.partition(near,5)[1:5].mean())
        yield p,n,nearest,i>=len(units)-count_fixed


def gap_plants(occupied, count, seed, min_radius, max_radius, factor, r_bias):
    # Rank candidate locations against the actual sizes of their neighbors.
    candidates = []
    normals = []
    rng = random.Random(seed)
    for i in range(2600):
        z = 1-2*(i+.5)/2600
        h = sqrt(1-z*z)
        angle = i*2.39996323+rng.uniform(-.027,.027)
        pos,normal = surface(V((h*cos(angle),h*sin(angle),z)))
        candidates.append(tuple(pos))
        normals.append(normal)
    candidate_xyz = np.array(candidates)
    used_xyz = np.array([tuple(pos) for pos,radius in occupied])
    radii_used = np.array([radius for pos,radius in occupied])
    clearance = (np.linalg.norm(candidate_xyz[:,None,:]-used_xyz,axis=2)-factor*radii_used).min(axis=1)
    for _ in range(count):
        i = int(clearance.argmax())
        radius = min(max_radius,max(min_radius,float(clearance[i])*.82+r_bias))
        p = V(candidates[i])
        next_clearance = np.linalg.norm(candidate_xyz-candidate_xyz[i],axis=1)-factor*radius
        clearance = np.minimum(clearance,next_clearance)
        yield p,normals[i],radius


fir_collection = scene.collection.children['02  ·  Хвойный корпус']
core = fir_collection.objects['Подложка хвойного корпуса']


def new_shell(name, backing_hex):
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    backing = core.copy()
    backing.name = f'{name} · подложка'
    collection.objects.link(backing)
    backing_mat = material(f'{name} · глубина',backing_hex,.80)
    noise_bump(backing_mat,83,.28,.018)
    backing.material_slots[0].link = 'OBJECT'
    backing.material_slots[0].material = backing_mat
    return collection


# Slightly lift the head; leave the feet, torso and all cameras in their established poses.
head = scene.objects['Голова · STL']
head.location.z = .190-.071009364-.028+.080

# Continue a few natural sprigs around the deeper front face of the neck joint.
rng = random.Random(541)
fir,wood = MeshBuffer(),MeshBuffer()
for i in range(38):
    x = rng.uniform(-.38,.38)
    z = rng.uniform(.10,.31)
    y = -sqrt(max(.02,1-x*x-z*z))
    p,n = surface(V((x,y,z)))
    ref = V((rng.uniform(-1,1),rng.uniform(-.30,.30),rng.uniform(-.33,.75)))
    d = (ref - n*ref.dot(n) + n*.41).normalized()
    make_sprig(p-n*.03-d*.045,d,n,rng.uniform(.058,.096),rng.uniform(.155,.225),rng.randint(9,12),rng.choice((1,2,3,4)))
original_fir = fir_collection.objects['Хвойные веточки · иголки']
original_wood = fir_collection.objects['Хвойные веточки · стебли']
fir.object('Хвоя у основания шеи',fir_collection,list(original_fir.data.materials))
wood.object('Стебли у основания шеи',fir_collection,list(original_wood.data.materials))


# Rounded, lobed crabapples with sunken crowns, curved stems and softly mottled skins.
apple_collection = new_shell('Оболочка · яблоки','321F1F')
fruit_colors = [('A4263B','750E20'),('BC3847','94192B'),('A11D34','640E18'),
                ('C4414D','9D1E2C'),('913046','671426'),('C44B51','98232A')]
fruit_mats = []
for i,(light,dark) in enumerate(fruit_colors):
    mat = material(f'Кожица яблока {i+1}',light,.32,Coat_Weight=.31,Coat_Roughness=.19,Subsurface_Weight=.058)
    tex = noise_bump(mat,190,.19,.003,2.4)
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    mottle = nodes.new('ShaderNodeTexNoise')
    mottle.inputs['Scale'].default_value = 18.5
    mottle.inputs['Detail'].default_value = 3.2
    coordinates = nodes.new('ShaderNodeTexCoord')
    link(coordinates.outputs['Object'],mottle.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .19
    ramp.color_ramp.elements[0].color = srgb(dark)
    ramp.color_ramp.elements[1].position = .80
    ramp.color_ramp.elements[1].color = srgb(light)
    link(mottle.outputs['Fac'],ramp.inputs[0])
    link(ramp.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    fruit_mats.append(mat)
stem_material = material('Плодоножки · древесина','553326',.63)
noise_bump(stem_material,97,.26,.006)
apples,stems = MeshBuffer(),MeshBuffer()
rng = random.Random(211)
apple_sites = []


def add_apple(p,n,spacing,fixed,i,spare_radius=None):
    if spare_radius is not None and p.y<-.73 and abs(p.x)<.34 and p.z>1.455:
        p.z -= .089
    r = min(.182,max(.105,spacing*rng.uniform(.455,.609))) if spare_radius is None else spare_radius
    if fixed:
        r = .145 if i%2 else .156
        if abs(p.x)<.05:
            p.z += .064
            p.y -= .014
    axis = attach(rng,n,.63)
    x,y = basis(axis)
    base = (p-n*(.019+rng.uniform(-.018,.034)) if spare_radius is None
            else p+n*rng.uniform(.053,.081))
    phase = rng.uniform(0,tau)
    aspect = rng.uniform(.86,1.075)
    def apple(a,b):
        w = cos(a)
        r_h = r*sin(a)*(1+.12*w)*(1+(.029+.048*abs(w)**3)*cos(5*b+phase)+.018*sin(3*b+phase))
        z_h = r*aspect*(.97*w-.229*exp(-(a/.32)**2)+.113*exp(-((pi-a)/.33)**2))
        return base+(x*cos(b)+y*sin(b))*r_h+axis*z_h
    rounded(apples,apple,rng.randrange(len(fruit_mats)),24,36)
    stem = apple(0,0)-axis*r*.023
    sideways = (x*cos(phase)+y*sin(phase))*r*rng.uniform(.14,.46)
    height = r*rng.uniform(.32,.54)
    twig(stems,[stem,stem+axis*height*.38+sideways*.09,stem+axis*height*.73+sideways*.45,
                stem+axis*height+sideways], [r*.049,r*.042,r*.036,r*.029])
    apple_sites.append((p,r))


for i,(p,n,spacing,fixed) in enumerate(anchors(147,19)):
    add_apple(p,n,spacing,fixed,i)
for i,(p,n,radius) in enumerate(gap_plants(apple_sites,72,820,.066,.102,.89,.042)):
    add_apple(p,n,0,False,i,radius)
print('Apple count:',len(apple_sites))
apples.object('Яблоки · плоды',apple_collection,fruit_mats)
stems.object('Яблоки · плодоножки',apple_collection,[stem_material])
print('Apples:',len(apples.faces),'surface faces')


# Full dahlia-style heads, with individually cupped petals and staggered inner whorls.
flower_collection = new_shell('Оболочка · цветы','66635E')
palette = [
    ('BF8698','A3667D','D3A0AE'),('AA7087','8C546C','C38C9F'),
    ('E3CABF','C2A79C','EFDECE'),('CEA1AD','A8798A','DEB6BE'),
    ('DCC6BB','B89D97','E8D0CB'),('C595A7','A7748B','DCACBD')]
petal_mats = []
for group,colors in enumerate(palette):
    for shade,hex_color in enumerate(colors):
        mat = material(f'Георгин {group+1} · лепесток {shade+1}',hex_color,.55,
                       Subsurface_Weight=.095,Sheen_Weight=.22,Sheen_Roughness=.55,
                       Coat_Weight=.03,Specular_IOR_Level=.25)
        noise_bump(mat,146,.115,.0022,2.)
        petal_mats.append(mat)
leaf = material('Чашелистик цветка','575745',.72,Subsurface_Weight=.065)
noise_bump(leaf,136,.21,.003)
petals,green = MeshBuffer(),MeshBuffer()
rng = random.Random(153)
flower_sites = []


def add_flower(p,n,spacing,fixed,spare_radius=None):
    radius = min(.412,max(.246,spacing*rng.uniform(.70,.94))) if spare_radius is None else spare_radius
    if fixed:
        radius = .256
    axis = attach(rng,n,.29)
    x,y = basis(axis)
    root = p-n*.010+axis*rng.uniform(-.016,.028)
    if spare_radius is not None:
        root += n*.043
    spin = rng.uniform(0,tau)
    tone = 3*rng.choices(range(len(palette)),weights=(30,15,17,15,11,12))[0]
    for tier,(count,length,start,width,height,sweep) in enumerate((
         (14,.94,.055,.245,.041,.16),(14,.86,.036,.210,.095,.21),(13,.72,.034,.169,.169,.24),
         (11,.58,.024,.131,.246,.30),(10,.43,.018,.104,.301,.32),(8,.306,.010,.082,.364,.35),
         (6,.195,.006,.064,.425,.28),(5,.105,.004,.046,.461,.23))):
        for i in range(count):
            ang = spin + i*tau/count + tier*.328 + rng.uniform(-.105,.105)
            forward = x*cos(ang)+y*sin(ang)
            across = axis.cross(forward)
            l = length*rng.uniform(.86,1.12)
            w = width*rng.uniform(.83,1.19)
            curl = rng.uniform(.65,1.25)*sweep
            skew = rng.uniform(-.16,.16)*l
            ruffle = rng.uniform(1,8)
            def petal(t,v):
                taper = max(0.,sin(pi*(t*.876+.018)))**.66
                s = max(.025,taper) * (.77+.35*t)
                latch = t*(1-.15*t**5) if tier>=4 else t
                stride = start+l*latch + sin(pi*t)*.033 - .167*l*(abs(v)**2)*t**3
                stride += .020*l*sin(ruffle+6.6*v)*t**5
                lift = height + curl*t**.74 + .029*sin(pi*t)
                lift += (.100*v*v+.024*cos(5.5*v))*s*(.92-.30*t)
                lift += .028*sin(7*v+ruffle)*t**4
                lift -= (0.062 if tier<3 else .026)*t**7
                return root+radius*(forward*stride + across*(v*s*w+skew*t*t) + axis*lift)
            color = tone+rng.choices((0,1,2),weights=(66,22,12) if tier<6 else (47,42,11))[0]
            strip(petals,petal,color,14 if tier<4 else 11,9)
    for i in range(5):
        ang = spin+tau*i/5. + rng.uniform(-.16,.16)
        r = x*cos(ang)+y*sin(ang)
        w = axis.cross(r)
        def sepal(t,v):
            return root+radius*(r*(.11+.77*t)+w*v*.116*sin(pi*t)+axis*(.12-.094*t+.077*v*v*t))
        strip(green,sepal,0,9,6)
    flower_sites.append((p,radius))


for p,n,spacing,fixed in anchors(61,31):
    add_flower(p,n,spacing,fixed)
for p,n,radius in gap_plants(flower_sites,64,277,.130,.206,.82,.122):
    add_flower(p,n,0,False,radius)
print('Flower head count:',len(flower_sites))
petals.object('Цветы · махровые лепестки',flower_collection,petal_mats)
green.object('Цветы · чашелистики',flower_collection,[leaf])
print('Flowers:',len(petals.faces),'petal faces')


# Tufted cotton split into four or five lobes with small dried bracts along the seams.
cotton_collection = new_shell('Оболочка · хлопок','AEA69B')
cotton_mats = []
for i,c in enumerate(('ECE8E0','E2DED6','F2EFE8','DEDAD2','EAE4DA','F2EDE3')):
    mt = material(f'Хлопок · волокна {i+1}',c,.82,Subsurface_Weight=.115,
                  Sheen_Weight=.50,Sheen_Roughness=.71,Specular_IOR_Level=.22)
    noise_bump(mt,158,.29,.008,3.8)
    cotton_mats.append(mt)
husk_mat = [material('Хлопок · сухие створки','5D4631',.81), material('Хлопок · кромка створок','8A6B4E',.75)]
for mt in husk_mat:
    noise_bump(mt,117,.37,.012,3.4)
bolts,husk,fluff = MeshBuffer(),MeshBuffer(),MeshBuffer()
rng = random.Random(932)
cotton_sites = []


def add_cotton(p,n,spacing,fixed,spare_radius=None):
    r = min(.208,max(.144,spacing*rng.uniform(.61,.71))) if spare_radius is None else spare_radius
    if fixed:
        r = .174
    axis = attach(rng,n,.37)
    x,y = basis(axis)
    root = p-n*(.069 if spare_radius is None else .031)
    count = rng.choices((3,4,5),weights=(15,68,17))[0]
    spin = rng.uniform(0,tau)
    for j in range(count):
        angle = spin + tau*j/count + rng.uniform(-.13,.13)
        out = x*cos(angle)+y*sin(angle)
        lobe_axis = (axis+out*rng.uniform(.21,.41)).normalized()
        lu,lv = basis(lobe_axis)
        lobe_root = root+out*r*rng.uniform(.40,.47)+axis*r*rng.uniform(.52,.67)
        depth = r*rng.uniform(.58,.75)
        width = r*rng.uniform(.63,.73)*(1.08 if count==3 else .97 if count==5 else 1.)
        phase = rng.uniform(0,tau)
        hue = rng.randrange(len(cotton_mats))
        def lobe(a,b):
            z = cos(a)
            h = sin(a)
            puff = 1 + .095*sin(4*b+phase)*h*h + .057*sin(5*a+3*b+phase)*h + .041*sin(13*a+5*b)
            return lobe_root + (lu*cos(b)+lv*sin(b)*.92)*(width*h*puff*(1+.11*z)) + lobe_axis*(depth*z*puff)
        rounded(bolts,lobe,hue,16,24)
        for k in range(22):
            a = rng.uniform(.10,1.98)
            b = rng.uniform(0,tau)
            at = lobe(a,b)
            f = (at-lobe_root).normalized()
            along = (f*.89+(lu*cos(b)+lv*sin(b))*rng.uniform(.08,.50)).normalized()
            fluff.needle(at-f*.0008,along*rng.uniform(.005,.017),rng.uniform(.0005,.0011),lobe_axis, hue)
    for j in range(count):
        if rng.random()<.30 and not fixed:
            continue
        angle = spin+tau*(j+.50)/count
        u = x*cos(angle)+y*sin(angle)
        v = axis.cross(u)
        tip = rng.uniform(.67,1.02)
        twist = rng.uniform(-.32,.32)
        def bract(t,w):
            w_curve = max(.009,sin(pi*(t*.96+.013)))**.79
            stem = .63*sin(t*pi/2)+.40*t
            if t>.7:
                stem += .13*((t-.7)/.3)**2
            z = -.033+tip*t**1.25+.134*sin(pi*t)
            return root+r*(u*(stem-.105*w*w*w_curve)+v*(w*w_curve*.167+twist*t*t)+axis*z)
        strip(husk,bract,rng.randrange(len(husk_mat)),11,7)
    cotton_sites.append((p,r))


for p,n,spacing,fixed in anchors(139,48):
    add_cotton(p,n,spacing,fixed)
for p,n,radius in gap_plants(cotton_sites,43,861,.082,.130,1.02,.089):
    add_cotton(p,n,0,False,radius)
print('Cotton boll count:',len(cotton_sites))
bolts.object('Хлопок · коробочки',cotton_collection,cotton_mats)
husk.object('Хлопок · сухие створки',cotton_collection,husk_mat)
fluff.object('Хлопок · выступающие волокна',cotton_collection,cotton_mats)
print('Cotton:',len(bolts.faces),'boll faces')


SHELLS = {'fir':fir_collection,'flowers':flower_collection,'apples':apple_collection,'cotton':cotton_collection}


def set_shell(key):
    for name,collection in SHELLS.items():
        hide = name != key
        collection.hide_render = hide
        for layer in scene.view_layers:
            layer.layer_collection.children[collection.name].exclude = hide


set_shell('fir')
scene.camera = scene.objects['01-3-4 · 3/4']
scene.render.filepath = '//'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'sheep-studio-shells.blend'))
print('Head Z:',round(head.location.z,5),'shells:',list(SHELLS))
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
run(root/'shell-preview',740,22,{'flowers':('01-overall','04-top'),'apples':('01-overall','02-front')})
