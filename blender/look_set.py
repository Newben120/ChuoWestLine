"""Pictures of a built set for checking.

usage: python blender/look_set.py <set> <out.png> --s=870 --off=-4 --up=2.7 --to=s,off,up [--level=0] [--fov=50] [--size=960x540] [--samples=24] [--ground=-0.75]
Eye and target are given along the down track: metres along, metres to the left, metres above rail level.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import kit, line, sets

flags = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
name, out = [a for a in sys.argv[1:] if not a.startswith('--')]
kit.reset()
bpy.ops.import_scene.gltf(filepath=os.path.join(sets.FOLDER, f'{name}.glb'))
turn = Matrix.Rotation(math.radians(-90), 4, 'X')                       # the importer turns the axes; turn them back
for o in list(bpy.context.scene.objects):
    if o.parent is None:
        o.matrix_world = turn @ o.matrix_world
info = json.load(open(os.path.join(sets.FOLDER, f'{name}.json')))
level = flags.get('level', '0')
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        o.hide_render = o.name.split('.')[0].split('_')[-2] != level
picture = os.path.join(sets.FOLDER, f'{name}.webp')
for m in bpy.data.materials:
    if not m.name.startswith('='):
        continue
    f = m.name[1:].split('.')[0]
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    for l in list(b.inputs['Base Color'].links):
        t.links.remove(l)
    c = t.nodes.new('ShaderNodeVertexColor')
    c.layer_name = 'Color'
    b.inputs['Roughness'].default_value = {'matte': 0.9, 'satin': 0.55, 'metal': 0.42, 'glass': 0.05}.get(f, 0.5)
    b.inputs['Metallic'].default_value = 0.75 if f == 'metal' else 0
    if f.startswith('picture') and info['picture']:
        i = t.nodes.new('ShaderNodeTexImage')
        i.image = bpy.data.images.load(picture, check_existing=True)
        t.links.new(i.outputs['Color'], b.inputs['Base Color'])
        if f == 'picture_cut':
            t.links.new(i.outputs['Alpha'], b.inputs['Alpha'])
    else:
        t.links.new(c.outputs['Color'], b.inputs['Base Color'])
    if f == 'glow':
        t.links.new(c.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.6
    if f == 'glass':
        b.inputs['Alpha'].default_value = 0.42
down = line.load()['down']
origin = Vector(info['origin'])
place = lambda q: Vector(down.beside(*q)) - origin
eye = place([float(flags['s']), float(flags.get('off', 0)), float(flags.get('up', 2.7))])
at = place([float(v) for v in flags['to'].split(',')])
scene = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.angle = math.radians(float(flags.get('fov', 60)))
cam.data.clip_start, cam.data.clip_end = 0.05, 5000
f = (eye - at).normalized()
r = Vector((0, 1, 0)).cross(f).normalized()
cam.matrix_world = Matrix.Translation(eye) @ Matrix((r, f.cross(r), f)).transposed().to_4x4()
scene.collection.objects.link(cam)
scene.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.angle = 4, 0.01
a, e = math.radians(222), math.radians(66)                              # as in src/viewer/sky.js
sun.rotation_mode = 'QUATERNION'
sun.rotation_quaternion = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e))).to_track_quat('Z', 'Y')
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new('w')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.68, 0.9, 1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.8
floor = bpy.data.meshes.new('floor')                                    # ground under the track
floor.from_pydata([(x, float(flags.get('ground', -0.75)), z) for x, z in ((-900, -900), (-900, 900), (900, 900), (900, -900))], [], [(0, 1, 2, 3)])
g = bpy.data.materials.new('floor')
g.use_nodes = True
g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.19, 0.16, 1)
floor.materials.append(g)
if flags.get('floor', '1') == '1':
    scene.collection.objects.link(bpy.data.objects.new('floor', floor))
scene.render.engine = 'CYCLES'
scene.cycles.samples = int(flags.get('samples', 24))
scene.cycles.use_denoising = False
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y = map(int, flags.get('size', '960x540').split('x'))
scene.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
