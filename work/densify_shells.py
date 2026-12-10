from pathlib import Path
p = Path('work/build_shell_variants.py')
s = p.read_text()

def replace(old,new):
    global s
    if s.count(old)!=1:
        raise ValueError(f'Cannot identify source block {old[:120]}')
    s=s.replace(old,new)

replace("fir_collection = scene.collection.children['02  ·  Хвойный корпус']", '''def gap_plants(occupied, count, seed, min_radius, max_radius, factor, r_bias):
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


fir_collection = scene.collection.children['02  ·  Хвойный корпус']''')
replace("rng = random.Random(211)\nfor i,(p,n,spacing,fixed) in enumerate(anchors(147,19)):\n    r = min(.182,max(.105,spacing*rng.uniform(.455,.609)))", """rng = random.Random(211)
apple_sites = []


def add_apple(p,n,spacing,fixed,i,spare_radius=None):
    r = min(.182,max(.105,spacing*rng.uniform(.455,.609))) if spare_radius is None else spare_radius""")
replace('    base = p-n*(.019+rng.uniform(-.018,.034))', '    base = (p-n*(.019+rng.uniform(-.018,.034)) if spare_radius is None\n            else p+n*rng.uniform(.053,.081))')
replace("                stem+axis*height+sideways], [r*.049,r*.042,r*.036,r*.029])\napples.object", """                stem+axis*height+sideways], [r*.049,r*.042,r*.036,r*.029])
    apple_sites.append((p,r))


for i,(p,n,spacing,fixed) in enumerate(anchors(147,19)):
    add_apple(p,n,spacing,fixed,i)
for i,(p,n,radius) in enumerate(gap_plants(apple_sites,72,820,.066,.102,.89,.042)):
    add_apple(p,n,0,False,i,radius)
print('Apple count:',len(apple_sites))
apples.object""")
replace("rng = random.Random(153)\nfor index,(p,n,spacing,fixed) in enumerate(anchors(61,31)):\n    radius = min(.412,max(.246,spacing*rng.uniform(.70,.94)))", """rng = random.Random(153)
flower_sites = []


def add_flower(p,n,spacing,fixed,spare_radius=None):
    radius = min(.412,max(.246,spacing*rng.uniform(.70,.94))) if spare_radius is None else spare_radius""")
replace('    root = p-n*.010+axis*rng.uniform(-.016,.028)', '    root = p-n*.010+axis*rng.uniform(-.016,.028)\n    if spare_radius is not None:\n        root += n*.019')
replace("        strip(green,sepal,0,9,6)\npetals.object", """        strip(green,sepal,0,9,6)
    flower_sites.append((p,radius))


for p,n,spacing,fixed in anchors(61,31):
    add_flower(p,n,spacing,fixed)
for p,n,radius in gap_plants(flower_sites,38,277,.119,.201,.82,.114):
    add_flower(p,n,0,False,radius)
print('Flower head count:',len(flower_sites))
petals.object""")
replace("rng = random.Random(932)\nfor i,(p,n,spacing,fixed) in enumerate(anchors(139,48)):\n    r = min(.208,max(.144,spacing*rng.uniform(.61,.71)))", """rng = random.Random(932)
cotton_sites = []


def add_cotton(p,n,spacing,fixed,spare_radius=None):
    r = min(.208,max(.144,spacing*rng.uniform(.61,.71))) if spare_radius is None else spare_radius""")
replace('    root = p-n*.069', '    root = p-n*(.069 if spare_radius is None else .031)')
replace("        strip(husk,bract,rng.randrange(len(husk_mat)),11,7)\nbolts.object", """        strip(husk,bract,rng.randrange(len(husk_mat)),11,7)
    cotton_sites.append((p,r))


for p,n,spacing,fixed in anchors(139,48):
    add_cotton(p,n,spacing,fixed)
for p,n,radius in gap_plants(cotton_sites,43,861,.082,.130,1.02,.089):
    add_cotton(p,n,0,False,radius)
print('Cotton boll count:',len(cotton_sites))
bolts.object""")
p.write_text(s)
