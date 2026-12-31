"""Ballast as a repeating picture: broken stones are piled in layers over a square and looked at from straight above.

usage: python blender/ballast.py          writes public/parts/ballast.webp (colour) and ballast_normal.webp
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import kit
from parts.track import stone

SIDE = 1.6                      # metres of the square
SIZE = 1024
kit.reset()
rnd = random.Random(21)
scene = bpy.context.scene

shapes = []
for i in range(48):
    me = bpy.data.meshes.new(f'stone{i}')
    b = stone(rnd, 1)
    b.to_mesh(me)
    b.free()
    shapes.append(me)
mat = bpy.data.materials.new('m')
mat.use_nodes = True
for me in shapes:
    me.materials.append(mat)

# layers from the bottom up; every stone near an edge is repeated on the opposite side
for layer, (count, level) in enumerate([(2600, -0.075), (2600, -0.05), (2400, -0.028), (1700, -0.01), (900, 0.0)]):
    for _ in range(count):
        x, z = rnd.uniform(0, SIDE), rnd.uniform(0, SIDE)
        d = rnd.triangular(0.026, 0.068, 0.045)
        turn = kit.turn(rnd.uniform(-40, 40), rnd.uniform(0, 360), rnd.uniform(-40, 40)) @ Matrix.Scale(d, 4)
        y = level + rnd.uniform(-0.012, 0.012)
        me = rnd.choice(shapes)
        tone = rnd.uniform(0.62, 1.25) * (1.25 if rnd.random() < 0.05 else 1)
        warm = rnd.uniform(-0.3, 1)
        colour = (0.335 * tone * (1 + 0.10 * warm), 0.322 * tone, 0.305 * tone * (1 - 0.10 * warm), 1)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                px, pz = x + a * SIDE, z + b * SIDE
                if -0.1 < px < SIDE + 0.1 and -0.1 < pz < SIDE + 0.1:
                    o = bpy.data.objects.new('s', me)
                    o.matrix_world = Matrix.Translation((px, y, pz)) @ turn
                    o.color = colour
                    scene.collection.objects.link(o)

floor = bpy.data.meshes.new('floor')
floor.from_pydata([(-1, -0.09, -1), (3, -0.09, -1), (3, -0.09, 3), (-1, -0.09, 3)], [], [(0, 3, 2, 1)])
floor.materials.append(mat)
ground = bpy.data.objects.new('floor', floor)
ground.color = (0.15, 0.14, 0.13, 1)
scene.collection.objects.link(ground)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type, cam.data.ortho_scale = 'ORTHO', SIDE
# looking down: right of the picture = +x, up in the picture = +z
cam.matrix_world = Matrix(((-1, 0, 0, SIDE / 2), (0, 0, 1, 1), (0, 1, 0, SIDE / 2), (0, 0, 0, 1)))
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.view_settings.view_transform = 'Raw'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_depth = '16'
scene.display_settings.display_device = 'sRGB'

t = mat.node_tree
t.nodes.clear()
out = t.nodes.new('ShaderNodeOutputMaterial')
emit = t.nodes.new('ShaderNodeEmission')
t.links.new(emit.outputs[0], out.inputs[0])
info, ao, geo = t.nodes.new('ShaderNodeObjectInfo'), t.nodes.new('ShaderNodeAmbientOcclusion'), t.nodes.new('ShaderNodeNewGeometry')
ao.inputs['Distance'].default_value, ao.samples = 0.09, 6
noise, coord = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeTexCoord')
noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 5, 6
t.links.new(coord.outputs['Object'], noise.inputs['Vector'])


def shot(name, socket, samples):
    for l in list(emit.inputs[0].links):
        t.links.remove(l)
    t.links.new(socket, emit.inputs[0])
    scene.cycles.samples = samples
    path = os.path.join(kit.ROOT, 'build', f'ballast_{name}.png')
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    a = np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4)[..., :3]      # bottom row first
    return a


def node(op, a, b, kind='VectorMath'):
    n = t.nodes.new(f'ShaderNode{kind}')
    n.operation = op
    t.links.new(a, n.inputs[0])
    if hasattr(b, 'links'):
        t.links.new(b, n.inputs[1])
    else:
        n.inputs[1].default_value = b
    return n.outputs[0]


colour = shot('colour', node('MULTIPLY', info.outputs['Color'], node('ADD', noise.outputs['Fac'], (0.5, 0.5, 0.5))), 16)
shade = shot('ao', ao.outputs['AO'], 16)
half = node('ADD', node('MULTIPLY', geo.outputs['Normal'], (0.5, 0.5, 0.5)), (0.5, 0.5, 0.5))
normal = shot('normal', half, 12)
c = colour * (0.10 + 0.90 * np.clip(shade, 0, 1) ** 1.25)
c /= c.mean() / 0.215
srgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - 0.055)
# the picture is laid with u to the left (+x) and v ahead (+z), so it appears mirrored against the view of the camera: x of the normal changes its sign
n = normal * 2 - 1
flat = np.stack([-n[..., 0], n[..., 2], n[..., 1]], -1)
flat /= np.linalg.norm(flat, axis=-1, keepdims=True) + 1e-6


def save(a, name, quality):
    Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(kit.ROOT, 'public', 'parts', name), quality=quality, method=6)


save(srgb, 'ballast.webp', 82)
save(flat * 0.5 + 0.5, 'ballast_normal.webp', 88)
print('mean', c.mean((0, 1)), 'flat', flat.mean((0, 1)))
