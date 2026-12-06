"""Build the ARCANE SANCTUM arena and its interactable props in Blender.

blender -b --python build_sanctum.py -- <out_dir> <path/to/sanctum-layout.js>
Geometry is generated from the same layout the gameplay simulation uses, so collision
and visuals agree. Stone surfaces get procedural materials baked to images with Cycles.
Original Architect Industries asset.
"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector, Matrix
from nxlib import *

args = sys.argv[sys.argv.index('--') + 1:]
OUT, LAYOUT = os.path.abspath(args[0]), args[1]
src = open(LAYOUT).read()
L = json.loads(src.split('/*LAYOUT-BEGIN*/')[1].split('/*LAYOUT-END*/')[0])
os.makedirs(OUT, exist_ok=True)
reset_scene()
rnd = random.Random(7)


def G(x, y, z):
    """Game (Y-up, camera toward -Z) -> Blender (Z-up)."""
    return V(x, -z, y)


# ------------------------------------------------------------- baked stone textures
def baked_stone(name, base, dark, scale, size=512, glow=None):
    """Procedural stone (voronoi tiles + noise) baked to an image texture with Cycles."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = scale
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale * 4
    noise.inputs['Detail'].default_value = 8
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .02
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = .08
    ramp.color_ramp.elements[1].color = (*base, 1)
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = .45
    nt.links.new(tc.outputs['UV'], vor.inputs['Vector'])
    nt.links.new(tc.outputs['UV'], noise.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['A'])
    nt.links.new(noise.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .7
    img = bpy.data.images.new(name + '_color', size, size)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.nodes.active = tex
    m['bake'] = (tex.name, mix.name)
    if glow:
        bsdf.inputs['Emission Color'].default_value = (*glow, 1)
        bsdf.inputs['Emission Strength'].default_value = 0
    return m, img


def bake_and_swap(obj, m, img):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=4)
    path = os.path.join(OUT, img.name + '.png')
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    nt = m.node_tree
    tex = nt.nodes[m['bake'][0]]
    bsdf = nt.nodes['Principled BSDF']
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    for n in list(nt.nodes):
        if n.type in ('TEX_VORONOI', 'TEX_NOISE', 'VALTORGB', 'MIX', 'TEX_COORD'):
            nt.nodes.remove(n)
    return path


M = dict(
    gold=material('SAN_Gold', (.9, .62, .22), 1, .3),
    trim=material('SAN_Trim_Dark', (.05, .045, .08), .3, .4),
    rune=material('SAN_Rune_Glow', (.6, .35, 1.0), 0, .3, (.62, .38, 1.0), 5),
    cyan=material('SAN_Portal_Cyan', (.3, .75, 1.0), 0, .2, (.35, .8, 1.0), 6),
    portal=material('SAN_Portal_Veil', (.4, .3, 1.0), 0, .1, (.45, .3, 1.0), 3, alpha=.5),
    crystal=material('SAN_Crystal', (.75, .4, 1.0), 0, .1, (.8, .45, 1.0), 4),
    rock=material('SAN_Rock', (.10, .085, .12), 0, .85),
    leaf=material('SAN_Blossom', (.9, .45, .75), 0, .6, (.6, .2, .5), .4),
    wood=material('SAN_Wood', (.25, .13, .07), 0, .6),
)
floor_m, floor_img = baked_stone('SAN_Floor_Stone', (.30, .27, .36), (.06, .05, .09), 16, 1024)
dais_m, dais_img = baked_stone('SAN_Dais_Stone', (.36, .33, .42), (.07, .06, .1), 5, 512)


def obj_from(bm, name, mat, mats=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    return o


def uv_planar(o, scale, off=0.0):
    me = o.data
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        n = poly.normal
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if abs(n.z) > .6:
                uv.data[li].uv = (co.x * scale + off, co.y * scale + off)
            elif abs(n.x) > abs(n.y):
                uv.data[li].uv = (co.y * scale, co.z * scale)
            else:
                uv.data[li].uv = (co.x * scale, co.z * scale)


objs = []
R = L['floorRadius']
# floor disc with rocky floating-island underside
bm = bmesh.new()
rings = [ring((0, 0, 0), R, R, 96)]
rings.append(ring((0, 0, -.6), R, R, 96))
for k, (r, z) in enumerate(((R * .92, -1.6), (R * .75, -3.5), (R * .5, -6), (R * .22, -9))):
    rings.append(ring((0, 0, z), r, r, 96, fn=lambda a, k=k: 1 + .08 * math.sin(a * 7 + k) + .05 * math.sin(a * 17 + 2 * k)))
loft(bm, rings, True, True)
floor = obj_from(bm, 'Sanctum_Floor', floor_m)
floor.data.materials.append(M['rock'])
for p in floor.data.polygons:
    if p.center.z < -.7:
        p.material_index = 1
uv_planar(floor, 1 / (2 * R), .5)
objs.append(floor)

# rune inlays: concentric rings, radial spokes and glyph diamonds on the floor
bm = bmesh.new()
for r in (3.0, 3.3, 9.0, 14.6):
    torus(bm, V(0, 0, .015), r, .05, 96, 4)
for i in range(12):
    a = TAU * i / 12
    d = V(math.cos(a), math.sin(a), 0)
    tube(bm, [d * 3.3 + V(0, 0, .015), d * 9 + V(0, 0, .015)], .04, 4, flat=.4)
    p = d * 6.2 + V(0, 0, .02)
    crystal(bm, p - d * .35, p + d * .35, .18, 4, .5)
runes = obj_from(bm, 'Sanctum_Runes', M['rune'])
objs.append(runes)

# balustrade: posts and a gold rail along the edge, with gaps
bm = bmesh.new()
bmr = bmesh.new()
for i in range(48):
    a = TAU * i / 48
    if i % 12 in (0, 1):
        continue
    p = V(math.cos(a) * (R - .3), math.sin(a) * (R - .3), 0)
    box(bm, p + V(0, 0, .45), V(.28, .28, .9), .03)
    crystal(bmr, p + V(0, 0, .9), p + V(0, 0, 1.25), .1, 4)
for seg in range(4):
    a0 = TAU * (seg * 12 + 2) / 48
    a1 = TAU * (seg * 12 + 11) / 48
    pts = [V(math.cos(a0 + (a1 - a0) * t / 20) * (R - .3), math.sin(a0 + (a1 - a0) * t / 20) * (R - .3), .82) for t in range(21)]
    tube(bmr, pts, .07, 6)
objs.append(obj_from(bm, 'Sanctum_Balustrade', M['trim']))
rail = obj_from(bmr, 'Sanctum_Rail', M['gold'])
objs.append(rail)

# daises, altar step and altar from the gameplay layout
bm = bmesh.new()
bmg = bmesh.new()
bmn = bmesh.new()
for pl in L['platforms']:
    c = G(pl['x'], pl['h'] / 2, pl['z'])
    box(bm, c, V(pl['w'], pl['d'], pl['h']), .06)
    top = G(pl['x'], pl['h'], pl['z'])
    hw, hd = pl['w'] / 2, pl['d'] / 2
    edge = [top + V(-hw, -hd, .02), top + V(hw, -hd, .02), top + V(hw, hd, .02), top + V(-hw, hd, .02), top + V(-hw, -hd, .02)]
    tube(bmg, edge, .06, 5)
    tube(bmn, [p + V(0, 0, -.25) for p in edge], .03, 4)
    if pl['id'] == 'altar':
        # sanctum gate: portal ring with veil and flanking spires
        pc = top + V(0, 1.2, 2.6)
        torus(bmg, pc, 2.2, .16, 64, 8, axis='Y')
        torus(bmn, pc, 1.95, .05, 64, 6, axis='Y')
        disc = bmesh.new()
        bmesh.ops.create_circle(disc, cap_ends=True, radius=1.95, segments=48, matrix=Matrix.Translation(pc) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        veil = obj_from(disc, 'Sanctum_Portal_Veil', M['portal'])
        objs.append(veil)
        for sx in (-1, 1):
            base = top + V(3.3 * sx, 1.0, 0)
            tube(bm, [base, base + V(0, 0, 3.8)], [.45, .3], 8)
            crystal(bmn, base + V(0, 0, 3.8), base + V(0, 0, 5.0), .32, 6)
dais = obj_from(bm, 'Sanctum_Daises', dais_m)
uv_planar(dais, .25)
objs.append(dais)
objs.append(obj_from(bmg, 'Sanctum_Dais_Gold', M['gold']))
objs.append(obj_from(bmn, 'Sanctum_Dais_Runes', M['rune']))

# broken fluted pillars with gold bands and floating fragments of their capitals
bm = bmesh.new()
bmg = bmesh.new()
bmc = bmesh.new()
for pi_, p in enumerate(L['pillars']):
    base = G(p['x'], 0, p['z'])
    rings_ = []
    steps = 10
    for j in range(steps + 1):
        z = p['h'] * j / steps
        jag = (lambda a: 1 + .1 * math.cos(a * 16)) if j < steps else (lambda a: (1 + .1 * math.cos(a * 16)))
        rr = ring(base + V(0, 0, z), p['r'], p['r'], 32, fn=jag)
        if j == steps:
            rr = [v + V(0, 0, -.5 * abs(math.sin(i * 1.7 + pi_))) for i, v in enumerate(rr)]
        rings_.append(rr)
    loft(bm, rings_, True, True)
    box(bm, base + V(0, 0, .2), V(p['r'] * 2.8, p['r'] * 2.8, .4), .05)
    for z in (.5, p['h'] * .55):
        torus(bmg, base + V(0, 0, z), p['r'] * 1.08, .06, 32, 5)
    for k in range(3):
        a = TAU * k / 3 + pi_
        c = base + V(math.cos(a) * .7, math.sin(a) * .7, p['h'] + .8 + .45 * k)
        box(bm, c, V(.5, .35, .3), .04, rot=Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(.4 * k, 3, 'X'))
    crystal(bmc, base + V(0, 0, p['h'] + .2), base + V(0, 0, p['h'] + 1.4), .25, 6)
pil = obj_from(bm, 'Sanctum_Pillars', dais_m)
uv_planar(pil, .3)
objs.append(pil)
objs.append(obj_from(bmg, 'Sanctum_Pillar_Gold', M['gold']))
objs.append(obj_from(bmc, 'Sanctum_Pillar_Crystals', M['crystal']))

# launch pads (Ley Springs)
bm = bmesh.new()
bmg = bmesh.new()
for lp in L['launchPads']:
    c = G(lp['x'], 0, lp['z'])
    tube(bmg, [c, c + V(0, 0, .12)], lp['r'] + .15, 32)
    torus(bm, c + V(0, 0, .13), lp['r'] * .85, .05, 40, 4)
    torus(bm, c + V(0, 0, .13), lp['r'] * .5, .04, 32, 4)
    for i in range(6):
        a = TAU * i / 6
        crystal(bm, c + V(math.cos(a) * .55, math.sin(a) * .55, .13), c + V(math.cos(a) * .8, math.sin(a) * .8, .13), .08, 4)
objs.append(obj_from(bmg, 'Sanctum_Pad_Base', M['trim']))
objs.append(obj_from(bm, 'Sanctum_Pad_Runes', M['cyan']))

# backdrop: floating ruin islands, crystal clusters, blossom trees, distant ring gates
bm = bmesh.new()
bmc = bmesh.new()
bml = bmesh.new()
bmw = bmesh.new()
for i in range(11):
    a = TAU * i / 11 + .3
    d = 30 + rnd.uniform(0, 18)
    c = V(math.cos(a) * d, math.sin(a) * d, rnd.uniform(-6, 7))
    s = rnd.uniform(2.5, 5.5)
    rr = [ring(c + V(0, 0, 0), s, s * .8, 14), ring(c + V(0, 0, -s * .3), s * .9, s * .7, 14, fn=lambda a: 1 + .12 * math.sin(a * 5)),
          ring(c + V(0, 0, -s * .9), s * .5, s * .4, 14, fn=lambda a: 1 + .2 * math.sin(a * 3)), ring(c + V(0, 0, -s * 1.6), s * .12, s * .1, 14)]
    loft(bm, rr, True, True)
    for k in range(rnd.randint(1, 3)):
        p = c + V(rnd.uniform(-s * .5, s * .5), rnd.uniform(-s * .4, s * .4), 0)
        if rnd.random() < .5:
            crystal(bmc, p, p + V(rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), rnd.uniform(1.5, 3.5)), rnd.uniform(.3, .6), 6)
        else:
            tube(bmw, [p, p + V(.2, 0, 1.4), p + V(.5, .2, 2.2)], [.18, .12, .08], 6)
            ellipsoid(bml, p + V(.5, .2, 2.6), (1.1, 1.0, .7), 10, 6, lambda u: 1 + .15 * math.sin(u.x * 9) * math.cos(u.y * 7))
    if i % 4 == 0:
        torus(bmc, c + V(0, 0, s + 3), 2.6, .12, 48, 6, axis='X')
objs.append(obj_from(bm, 'Sanctum_Isles', M['rock']))
objs.append(obj_from(bmc, 'Sanctum_Isle_Crystals', M['crystal']))
objs.append(obj_from(bml, 'Sanctum_Blossoms', M['leaf']))
objs.append(obj_from(bmw, 'Sanctum_Trunks', M['wood']))

print('baking floor ...')
bake_and_swap(floor, floor_m, floor_img)
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5)
bake_plane = obj_from(bm, 'BakePlane', dais_m)
uv_planar(bake_plane, 1.0, .5)
bake_and_swap(bake_plane, dais_m, dais_img)
bpy.data.objects.remove(bake_plane)
for o in objs:
    o['nexus_role'] = 'arena'
print('SANCTUM tris', stats(objs))
for im in (floor_img, dais_img):
    im.pack()  # keep the .blend self-contained; the PNGs stay beside it for editing
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'arcane-sanctum.blend'))
export_glb(os.path.join(OUT, 'arcane-sanctum.glb'), objs, animations=False)

# ------------------------------------------------------------- interactable props (separate file)
reset_scene()
P = dict(
    wood=material('PROP_Rune_Wood', (.30, .17, .09), 0, .65),
    gold=material('PROP_Gold', (.9, .62, .22), 1, .3),
    rune=material('PROP_Rune', (.6, .35, 1.0), 0, .3, (.62, .38, 1.0), 5),
    urn=material('PROP_Urn_Ceramic', (.12, .2, .45), .1, .3),
    core=material('PROP_Urn_Core', (.4, .85, 1.0), 0, .2, (.4, .85, 1.0), 6),
    frag=material('PROP_Nexus_Fragment', (1.0, .45, .9), 0, .05, (1.0, .4, .85), 7),
)
props = []
# Rune crate (0.9 m)
bm = bmesh.new()
box(bm, V(0, 0, .45), V(.9, .9, .9), .04)
o = obj_from(bm, 'Prop_Crate', P['wood'])
props.append(o)
bm = bmesh.new()
for sx in (-1, 1):
    for sy in (-1, 1):
        tube(bm, [V(.45 * sx, .45 * sy, .02), V(.45 * sx, .45 * sy, .88)], .05, 6)
for z in (.05, .85):
    tube(bm, [V(-.46, -.46, z), V(.46, -.46, z), V(.46, .46, z), V(-.46, .46, z), V(-.46, -.46, z)], .035, 5)
gold = obj_from(bm, 'Prop_Crate_Bands', P['gold'])
gold.parent = o
bm = bmesh.new()
for n in (V(1, 0, 0), V(-1, 0, 0), V(0, 1, 0), V(0, -1, 0), V(0, 0, 1)):
    c = V(0, 0, .45) + n * .455
    t = n.cross(V(0, 0, 1)) if abs(n.z) < .5 else V(1, 0, 0)
    crystal(bm, c - V(0, 0, .16) if abs(n.z) < .5 else c - t * .16, c + V(0, 0, .16) if abs(n.z) < .5 else c + t * .16, .09, 4, .5)
glyph = obj_from(bm, 'Prop_Crate_Glyphs', P['rune'])
glyph.parent = o
props += [gold, glyph]
# Arcane urn: lathe profile, glowing core band (explodes when thrown)
bm = bmesh.new()
prof = [(.0, 0), (.22, .02), (.34, .25), (.36, .45), (.28, .7), (.16, .82), (.18, .92), (.12, .95)]
loft(bm, [ring((0, 0, z), r, r, 24) for r, z in prof if r > 0] , True, True)
u = obj_from(bm, 'Prop_Urn', P['urn'])
u.location.x = 2
bm = bmesh.new()
torus(bm, V(0, 0, .45), .365, .04, 32, 5)
torus(bm, V(0, 0, .25), .345, .02, 32, 4)
band = obj_from(bm, 'Prop_Urn_Core', P['core'])
band.parent = u
props += [u, band]
# Nexus Fragment: twin-pointed crystal with orbiting gold rings
bm = bmesh.new()
crystal(bm, V(0, 0, -.32), V(0, 0, .32), .17, 6, .5)
f = obj_from(bm, 'Prop_Fragment', P['frag'])
f.location.x = 4
bm = bmesh.new()
torus(bm, V(0, 0, 0), .3, .015, 40, 5, axis='X')
torus(bm, V(0, 0, 0), .26, .012, 40, 5, axis='Y')
fr = obj_from(bm, 'Prop_Fragment_Rings', P['gold'])
fr.parent = f
props += [f, fr]
for o in props:
    for p in o.data.polygons:
        p.use_smooth = o.name.startswith('Prop_Urn') or 'Bands' in o.name
print('PROPS tris', stats(props))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sanctum-props.blend'))
export_glb(os.path.join(OUT, 'sanctum-props.glb'), props, animations=False)
print('EXPORTED')
