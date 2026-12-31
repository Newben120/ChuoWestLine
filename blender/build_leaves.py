"""Takes the pictures the trees and weeds wear.

public/parts/leaves.webp   sprays of leaves, 4 x 2 squares in the order of LEAVES in blender/parts/yards.py
public/parts/trees.webp    whole trees from the side for the distance, one square for each of TREES
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

from lib import kit
from parts import yards

SIZE = 384
OUT = os.path.join(kit.ROOT, 'public', 'parts')
TMP = os.path.join(kit.ROOT, 'build', 'leaves')
os.makedirs(TMP, exist_ok=True)
rnd = random.Random(5)
curve = lambda v: np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0.0031308) ** (1 / 2.4) - 0.055)


def stage(samples):
    kit.reset()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = samples
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 4
    s.cycles.transparent_max_bounces = 24
    s.render.film_transparent = True
    s.view_settings.view_transform = 'Raw'
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.resolution_x = s.render.resolution_y = SIZE
    w = bpy.data.worlds.new('sky')
    s.world = w
    w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (1, 1, 1, 1)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.type = 'ORTHO'
    s.collection.objects.link(cam)
    s.camera = cam
    return s, cam


def shoot(s, name):
    f = os.path.join(TMP, name + '.exr')
    s.render.filepath = f
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f)
    a = np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4)[::-1]
    bpy.data.images.remove(im)
    c = a[..., :3] / np.maximum(a[..., 3:], 1e-3)
    # leaves' colour runs on under the holes, so that small copies keep it
    solid = a[..., 3:] > 0.5
    mean = (c * solid).sum((0, 1)) / max(1, solid.sum())
    fill = np.where(solid, c, 0)
    share = solid.astype(np.float32)
    for r in (2, 5, 14):
        q, w = blur(fill * (share > 0), r), blur((share > 0).astype(np.float32), r)
        new = (share == 0) & (w > 0.01)
        fill = np.where(new, q / np.maximum(w, 0.01), fill)
        share = np.where(new, 0.5, share)
    fill = np.where(share == 0, mean, fill)
    return np.concatenate([np.clip(curve(fill), 0, 1), a[..., 3:]], -1)


def blur(v, r):
    for axis in (0, 1):
        v = np.moveaxis(v, axis, 0)
        q = np.cumsum(np.pad(v, ((r + 1, r), (0, 0), (0, 0))), 0)
        v = np.moveaxis((q[2 * r + 1:] - q[:-2 * r - 1]) / (2 * r + 1), 0, axis)
    return v


class Heap:
    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def leaf(self, at, turn, length, width, colour, tilt=0.0, bend=0.25, tip=0.35):
        """One blade: a kite folded along its middle."""
        m = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X')
        w, l = width / 2, length
        pts = [(0, 0, 0), (w * 0.8, l * 0.28, bend * w), (w, l * (1 - tip) * 0.7, bend * w), (0, l, -bend * l * 0.3), (-w, l * (1 - tip) * 0.7, bend * w), (-w * 0.8, l * 0.28, bend * w), (0, l * 0.5, 0)]
        b = len(self.v)
        self.v += [m @ Vector(p) for p in pts]
        self.f += [(b, b + 1, b + 2, b + 6), (b + 6, b + 2, b + 3), (b + 6, b + 3, b + 4), (b, b + 6, b + 4, b + 5)]
        self.c += [colour] * 7

    def stalk(self, points, r, colour):
        for p, q in zip(points, points[1:]):
            p, q = Vector(p), Vector(q)
            n = Vector((-(q - p).y, (q - p).x, 0)).normalized() * r
            b = len(self.v)
            self.v += [p - n, p + n, q + n, q - n]
            self.f.append((b, b + 1, b + 2, b + 3))
            self.c += [colour] * 4

    def build(self):
        me = bpy.data.meshes.new('heap')
        me.from_pydata([tuple(v) for v in self.v], [], self.f)
        a = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(self.c):
            a.data[i].color = (*c, 1)
        m = bpy.data.materials.new('leaf')
        m.use_nodes = True
        t = m.node_tree
        col = t.nodes.new('ShaderNodeVertexColor')
        col.layer_name = 'Color'
        b = t.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = 0.6
        t.links.new(col.outputs[0], b.inputs['Base Color'])
        me.materials.append(m)
        o = bpy.data.objects.new('heap', me)
        bpy.context.scene.collection.objects.link(o)
        return o


def tone(rgb, spread=0.25):
    k = rnd.uniform(1 - spread, 1 + spread)
    y = rnd.uniform(-0.12, 0.12)
    return (rgb[0] * k * (1 + y), rgb[1] * k, rgb[2] * k * (1 - y))


def spray(h, leaf, width, colour, twigs, per, reach=0.47, order=0.9):
    """Twigs that spread from the middle, leaves on both sides. The square is one metre wide."""
    for i in range(twigs):
        a = 2 * math.pi * (i + rnd.random() * 0.7) / twigs
        l = reach * rnd.uniform(0.62, 1.0)
        z = rnd.uniform(-0.1, 0.1)
        pts = [(math.cos(a + 0.35 * f) * l * f, math.sin(a + 0.35 * f) * l * f, z + 0.05 * f) for f in (0, 0.33, 0.66, 1)]
        h.stalk(pts, 0.004, (0.05, 0.035, 0.02))
        for k in range(per):
            f = (k + 0.6) / per
            x, y = math.cos(a + 0.35 * f) * l * f, math.sin(a + 0.35 * f) * l * f
            side = 1 if k % 2 else -1
            s = leaf * rnd.uniform(0.7, 1.15)
            h.leaf((x, y, z + 0.05 * f + rnd.uniform(0, 0.05)), a + 0.35 * f - math.pi / 2 + side * order * rnd.uniform(0.5, 1.2), s, s * width, tone((colour[0] * 1.6, colour[1] * 1.35, colour[2] * 1.1) if rnd.random() < 0.12 * f + 0.05 else colour, 0.32), rnd.uniform(-0.7, 0.7))


s, cam = stage(20)
tiles = []
for name in yards.LEAVES:
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        bpy.data.objects.remove(o)
    h = Heap()
    cam.location, cam.data.ortho_scale = (0, 0, 5), 1.0
    if name == 'broad':
        spray(h, 0.078, 0.48, (0.052, 0.112, 0.022), 17, 23)
    elif name == 'fine':
        spray(h, 0.060, 0.42, (0.075, 0.145, 0.028), 19, 28)
    elif name == 'bush':
        spray(h, 0.066, 0.55, (0.060, 0.125, 0.026), 19, 22)
    elif name == 'needle':
        for i in range(15):
            a = math.pi / 2 + rnd.uniform(-1.15, 1.15) + math.pi * (i % 5 == 0)
            l = rnd.uniform(0.3, 0.5)
            pts = [(math.cos(a) * l * f, math.sin(a) * l * f - 0.10 * f * f - 0.05, rnd.uniform(0, 0.02)) for f in (0, 0.5, 1)]
            h.stalk(pts, 0.006, (0.05, 0.04, 0.02))
            for k in range(26):
                f = k / 26
                x, y = math.cos(a) * l * f, math.sin(a) * l * f - 0.10 * f * f - 0.05
                for e in (1, -1):
                    h.leaf((x, y, rnd.uniform(0, 0.03)), a - math.pi / 2 + e * rnd.uniform(0.5, 1.0), 0.075 * rnd.uniform(0.7, 1.2), 0.018, tone((0.028, 0.070, 0.024)), 0, 0.1, 0.2)
    elif name in ('grass', 'reed'):
        n, colour, top = (120, (0.115, 0.185, 0.045), 0.92) if name == 'grass' else (95, (0.105, 0.165, 0.050), 1.0)
        for i in range(n):
            x, lean, l = rnd.uniform(-0.30, 0.30), rnd.gauss(0, 0.30 if name == 'grass' else 0.42), top * rnd.uniform(0.45, 1.0)
            w = rnd.uniform(0.008, 0.017)
            c = tone(colour, 0.35)
            if rnd.random() < 0.10:
                c = (0.30, 0.25, 0.12)
            last, q = Vector((x, -0.5, rnd.uniform(0, 0.2))), 7
            b = len(h.v)
            for k in range(q + 1):
                f = k / q
                px, py = x + lean * l * f * f * 1.1, -0.5 + l * (f - 0.28 * abs(lean) * f * f * 1.8)
                hw = w * (1 - f ** 2.2) + 0.0008
                h.v += [Vector((px - hw, py, last.z + 0.02 * f)), Vector((px + hw, py, last.z + 0.02 * f))]
                shade = 0.45 + 0.65 * f
                h.c += [tuple(v * shade for v in c)] * 2
                if k:
                    h.f.append((b + 2 * k - 2, b + 2 * k - 1, b + 2 * k + 1, b + 2 * k))
    elif name == 'herb':
        for i in range(17):
            x, l, lean = rnd.uniform(-0.36, 0.36), rnd.uniform(0.55, 0.96), rnd.gauss(0, 0.07)
            z = rnd.uniform(0, 0.4)
            h.stalk([(x + lean * l * f, -0.5 + l * f, z) for f in (0, 0.5, 1)], 0.005, (0.09, 0.12, 0.04))
            for k in range(24):
                f = 0.12 + 0.88 * k / 24
                e = 1 if k % 2 else -1
                size = 0.135 * (1.05 - 0.6 * f) * rnd.uniform(0.8, 1.2)
                c = tone((0.080, 0.150, 0.034))
                h.leaf((x + lean * l * f, -0.5 + l * f, z + 0.01), -e * rnd.uniform(0.7, 1.5), size, size * 0.24, tuple(v * (0.5 + 0.6 * f) for v in c), 0.3)
    else:                                                                  # creeper: large leaves that hang over each other
        for i in range(210):
            f = rnd.random()
            x, y = rnd.uniform(-0.47, 0.47), -0.5 + 0.88 * f * (1 - 0.5 * abs(rnd.uniform(-0.6, 0.6)))
            size = rnd.uniform(0.09, 0.16)
            c = tone((0.085, 0.165, 0.032))
            h.leaf((x, y, f * 0.2 + rnd.uniform(0, 0.1)), math.pi + rnd.uniform(-0.9, 0.9), size, size * 0.85, tuple(v * (0.45 + 0.7 * f) for v in c), rnd.uniform(-0.3, 0.3), 0.15, 0.2)
    h.build()
    tiles.append(shoot(s, name))
sheet = np.concatenate([np.concatenate(tiles[i:i + 4], 1) for i in (0, 4)], 0)
Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'leaves.webp'), quality=86, method=6, exact=True)
Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TMP, 'leaves.png'))
SIZE = 256

# ---- whole trees from the side
s, cam = stage(24)
shots = []
for i, (k, t) in enumerate(yards.TREES.items()):
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        bpy.data.objects.remove(o)
    o = yards.tree(k + '_near', t, True, 3 + i).finish()
    for m in o.data.materials:
        if m.name.startswith('leaf_card') and 'leaves' not in m.node_tree.nodes:
            n, l = m.node_tree.nodes, m.node_tree.links
            im = n.new('ShaderNodeTexImage')
            im.name = 'leaves'
            im.image = bpy.data.images.load(os.path.join(TMP, 'leaves.png'), check_existing=True)
            b = n['Principled BSDF']
            mix = next(q for q in n if q.type == 'MIX')
            l.new(im.outputs['Color'], mix.inputs[6])
            l.new(im.outputs['Alpha'], b.inputs['Alpha'])
    side = max(2 * t['r'] * 1.25, t['y'] + t['h'] * 1.2)
    cam.location, cam.data.ortho_scale = (0, side / 2, 30), side
    t['side'] = side
    shots.append(shoot(s, 'tree_' + k))
while len(shots) < 8:
    shots.append(np.zeros((SIZE, SIZE, 4), np.float32))
sheet = np.concatenate([np.concatenate(shots[i:i + 4], 1) for i in (0, 4)], 0)
Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'trees.webp'), quality=86, method=6, exact=True)
back = np.array([0.55, 0.62, 0.7])
both = np.concatenate([np.asarray(Image.open(os.path.join(OUT, f)).convert('RGBA').resize((1024, 512))).astype(float) / 255 for f in ('leaves.webp', 'trees.webp')], 0)
Image.fromarray(((both[..., :3] * both[..., 3:] + back * (1 - both[..., 3:])) * 255).astype(np.uint8)).save(os.path.join(kit.ROOT, 'research', 'lv.png'))
print('sides', {k: round(t['side'], 3) for k, t in yards.TREES.items()})
