"""Takes the pictures of the windows and doors of blender/parts/fronts.py for the distance.

public/parts/fronts_colour.webp   what covers the wall
public/parts/fronts_mask.webp     red: how much of the wall is covered, green: glass, blue: light left on the bare wall
public/parts/fronts.json          size of the grid; name, metres and joining of every picture
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image

from lib import kit
from parts import fronts

SIZE, ACROSS = 256, 8
OUT = os.path.join(kit.ROOT, 'public', 'parts')
TMP = os.path.join(kit.ROOT, 'build', 'fronts')
os.makedirs(TMP, exist_ok=True)

kit.reset()
objects = fronts.build()
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.view_settings.view_transform = 'Raw'
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_mode = 'RGBA'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type = 'ORTHO'
scene.collection.objects.link(cam)
scene.camera = cam

# an overcast sky: bright above, half as bright below
world = bpy.data.worlds.new('sky')
scene.world = world
world.use_nodes = True
n, l = world.node_tree.nodes, world.node_tree.links
geo, sep, ramp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange')
ramp.inputs['From Min'].default_value, ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = -1, 0.45, 1.75
l.new(geo.outputs['Generated'], sep.inputs[0])
l.new(sep.outputs['Y'], ramp.inputs['Value'])
back = next(q for q in n if q.type == 'BACKGROUND')
back.inputs['Color'].default_value = (1, 1, 1, 1)
l.new(ramp.outputs[0], back.inputs['Strength'])


def plain(name, kind, value=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial')
    s = t.nodes.new({'white': 'ShaderNodeBsdfDiffuse', 'clear': 'ShaderNodeBsdfTransparent', 'none': 'ShaderNodeHoldout', 'light': 'ShaderNodeEmission'}[kind])
    if kind == 'white':
        s.inputs[0].default_value = (value, value, value, 1)
    t.links.new(s.outputs[0], out.inputs[0])
    return m


white, clear, none, light = (plain(k, k) for k in ('white', 'clear', 'none', 'light'))
wall = bpy.data.meshes.new('wall')
wall.from_pydata([(-6, -4, 0), (6, -4, 0), (6, 8, 0), (-6, 8, 0)], [], [(0, 1, 2, 3)])
wall.materials.append(white)
wall = bpy.data.objects.new('wall', wall)
scene.collection.objects.link(wall)


def shoot(name):
    f = os.path.join(TMP, name + '.exr')
    scene.render.filepath = f
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f)
    a = np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4)[::-1]
    bpy.data.images.remove(im)
    return a


curve = lambda v: np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0.0031308) ** (1 / 2.4) - 0.055)


def blur(v, r):
    """Mean over a square of 2 r + 1 pixels."""
    for axis in (0, 1):
        v = np.moveaxis(v, axis, 0)
        q = np.cumsum(np.pad(v, ((r + 1, r), (0, 0), (0, 0))), 0)
        v = np.moveaxis((q[2 * r + 1:] - q[:-2 * r - 1]) / (2 * r + 1), 0, axis)
    return v


rows = -(-len(objects) // ACROSS)
colour, mask = np.zeros((rows * SIZE, ACROSS * SIZE, 3), np.float32), np.zeros((rows * SIZE, ACROSS * SIZE, 3), np.float32)
table = []
only = None
for i, (o, (name, span, joins, _)) in enumerate(zip(objects, fronts.FRONTS)):
    for q in objects:
        q.hide_render = q is not o
    cam.data.ortho_scale = span
    cam.location = (0, span / 2, 12)
    own = list(o.data.materials)
    swap = lambda pick: [o.data.materials.__setitem__(k, pick(m)) for k, m in enumerate(own)]
    is_ = lambda m, *names: any(m.name.split('.')[0].endswith(x) for x in names)
    wall.hide_render = True
    swap(lambda m: clear if is_(m, 'glass') else none if is_(m, 'wall_tint') else m)
    a = shoot('a')
    swap(lambda m: light if is_(m, 'glass') else none)
    g = shoot('g')
    wall.hide_render = False
    swap(lambda m: clear if is_(m, 'glass') else white)
    w = shoot('w')
    swap(lambda m: m)
    cover = np.clip(a[..., 3], 0, 1)
    c = a[..., :3] / np.maximum(cover, 1e-3)[..., None]
    # colour of the nearest covered place runs on under the bare wall, so that small copies stay clean
    solid = (cover > 0.5).astype(np.float32)[..., None]
    fill = c * solid
    for r in (2, 6, 20, 60):
        near, share = blur(c * (cover > 0.5)[..., None], r), blur((cover > 0.5).astype(np.float32)[..., None], r)
        new = (solid < 0.5) & (share > 0.002)
        fill = np.where(new, near / np.maximum(share, 0.002), fill)
        solid = np.where(new, 1, solid)
    c = fill
    y, x = i // ACROSS * SIZE, i % ACROSS * SIZE
    colour[y:y + SIZE, x:x + SIZE] = curve(np.clip(c, 0, 1))
    mask[y:y + SIZE, x:x + SIZE] = np.stack([cover, np.clip(g[..., 0], 0, 1), np.clip(w[..., 0] / (0.8 * 1.1), 0, 1)], -1)
    table.append({'name': name, 'span': span, 'joins': joins})
for name, a in (('colour', colour), ('mask', mask)):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, f'fronts_{name}.webp'), quality=88, method=6)
json.dump({'size': SIZE, 'across': ACROSS, 'fronts': table}, open(os.path.join(OUT, 'fronts.json'), 'w'), separators=(',', ':'))
