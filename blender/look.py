"""Pictures of the parts for checking.

usage: python blender/look.py <group> <out.png> [names ...]  [--from=x,y,z] [--at=x,y,z] [--fov=35] [--size=960x540]
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import kit

flags = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--'))
group, out, *names = [a for a in sys.argv[1:] if not a.startswith('--')]
kit.reset()
objects = importlib.import_module(f'parts.{group}').build()
shown = [o for o in objects if not names or any(o.name.startswith(n) for n in names)]
x = 0
for o in objects:
    if o not in shown:
        o.hide_render = True
        continue
    if 'together' in flags:
        continue
    w = [v.co.x for v in o.data.vertices]
    o.location.x = x - min(w)
    x += max(w) - min(w) + float(flags.get('gap', 0.4))
box = [o.matrix_basis @ v.co for o in shown for v in o.data.vertices]
lo, hi = (Vector([f(p[i] for p in box) for i in range(3)]) for f in (min, max))
centre = (lo + hi) / 2
at = Vector(map(float, flags['at'].split(','))) if 'at' in flags else centre
eye = Vector(map(float, flags['from'].split(','))) if 'from' in flags else centre + Vector((0.3, 0.55, -1)).normalized() * (hi - lo).length * 1.5
scene = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.angle = math.radians(float(flags.get('fov', 35)))
cam.data.clip_start = 0.01
f = (eye - at).normalized()
r = Vector((0, 1, 0)).cross(f).normalized()
u = f.cross(r)
from mathutils import Matrix
cam.matrix_world = Matrix.Translation(eye) @ Matrix((r, u, f)).transposed().to_4x4()
scene.collection.objects.link(cam)
scene.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.angle = 4, 0.01
sun.rotation_mode = 'QUATERNION'
sun.rotation_quaternion = Vector((0.5, 1, -0.6)).to_track_quat('Z', 'Y')
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new('w')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.68, 0.9, 1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
scene.render.engine = 'CYCLES'
scene.cycles.samples = int(flags.get('samples', 24))
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y = map(int, flags.get('size', '960x540').split('x'))
scene.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
