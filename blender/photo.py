"""A photo out of what tools/photo.mjs has taken from the viewer: the same world, lit by Cycles.

usage: python blender/photo.py <folder> <out.png> [--samples=96] [--save] [--develop] [--exposure=0]     (called by tools/photo.mjs)

Rays from the camera take colour, normal, roughness and gaps from the dots that the viewer has worked out (two or more for every
dot of the photo), so the walls, soils and leaves look as they do there. Light, shadows and mirror images are followed through the
real shapes; for those rays every corner carries its own plain colour.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix

flags = dict((a[2:].split('=', 1) + [True])[:2] for a in sys.argv[1:] if a.startswith('--'))
folder, out = [a for a in sys.argv[1:] if not a.startswith('--')]
T0, INFO = time.time(), json.load(open(os.path.join(folder, 'photo.json')))
W, H, WIDE, HIGH = (INFO[k] for k in ('W', 'H', 'width', 'height'))
WIDE, HIGH = WIDE // int(flags.get('small', 1)), HIGH // int(flags.get('small', 1))  # --small=3: a quick look
VIEW = np.array(INFO['matrix'], dtype=np.float64).reshape(4, 4).T[:3, :3]          # camera to world, three.js axes
UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=np.float64)                # three.js (y up) to Blender (z up)
TURN = UP @ VIEW                                                                   # the camera stands at the origin
SUN = UP @ np.array(INFO['sun'])
SKY = {'zenith': (0.135, 0.27, 0.56), 'horizon': (0.72, 0.81, 0.9)}                # src/viewer/sky.js
LIGHT = {'zenith': (0.31, 0.38, 0.5), 'horizon': (0.76, 0.8, 0.84), 'ground': (0.3, 0.29, 0.25)}
RAY, POWER = (1, 0.945, 0.86), 4.6


def say(*a):
    held = int(open('/proc/self/statm').read().split()[1]) * 4096 / 1e9 if os.path.exists('/proc/self/statm') else 0
    print(f'  blender {time.time() - T0:.0f}s {held:.1f} GB', *a, flush=True)


# --- the sky of the viewer ------------------------------------------------------------------------------------------

def fract(x):
    return x - np.floor(x)


def noise(x, y):
    def dice(a, b):
        a, b = fract(a * 123.34), fract(b * 456.21)
        d = a * (a + 45.32) + b * (b + 45.32)
        return fract((a + d) * (b + d))
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    a, b = dice(i, j), dice(i + 1, j)
    return (a + (b - a) * f) * (1 - g) + (dice(i, j + 1) * (1 - f) + dice(i + 1, j + 1) * f) * g


def cloud(x, y):
    v, a = 0, 0.5
    for _ in range(6):
        v, x, y, a = v + a * noise(x, y), x * 2.07 + 17.3, y * 2.07 + 17.3, a * 0.5
    return v


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sky(d, sets, disc):
    """Radiance of the sky toward d (..., 3), three.js axes."""
    sun, h = np.array(INFO['sun']), np.clip(d[..., 1], 0, 1)
    mix = lambda a, b, t: a + (b - a) * t[..., None]
    c = mix(np.array(sets['horizon']), np.array(sets['zenith']), 1 - (1 - h) ** 3.2)
    s = np.maximum(d @ sun, 0)
    c = c + np.array(RAY) * (0.10 * s ** 8 + 0.5 * s ** 180)[..., None]
    if disc:
        c = c + np.array(RAY) * 30 * smooth(0.99995, 0.99998, s)[..., None]
    k = 1 / (np.maximum(d[..., 1], 0.015) + 0.09) * 1.15
    x, y = d[..., 0] * k + 3.7, d[..., 2] * k + 3.7
    n = cloud(x, y)
    cover = smooth(0.53, 0.78, n) * smooth(0.015, 0.14, d[..., 1])
    lit = np.clip(0.5 + (n - cloud(x + sun[0] * 0.09, y + sun[2] * 0.09)) * 5, 0, 1)
    c = mix(c, mix(np.array((0.62, 0.68, 0.76)), np.array((1.08, 1.06, 1.02)), lit), cover * 0.86 * (d[..., 1] > 0.015))
    return mix(c, np.array(sets.get('ground', sets['horizon'])), smooth(0, -0.08, d[..., 1]) if False else np.clip(-d[..., 1] / 0.08, 0, 1))


def toward(w, h):
    """Directions of the dots of a picture of the camera, first row at the bottom."""
    x = ((np.arange(w) + 0.5) / w * 2 - 1 + INFO['p8']) / INFO['p00']
    y = ((np.arange(h) + 0.5) / h * 2 - 1 + INFO['p9']) / INFO['p11']
    d = np.stack([np.broadcast_to(x, (h, w)), np.broadcast_to(y[:, None], (h, w)), np.full((h, w), -1.0)], -1)
    return (d / np.linalg.norm(d, axis=-1, keepdims=True)) @ VIEW.T


def picture(name, a, space='Non-Color'):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1), a.dtype)], -1)
    m = bpy.data.images.new(name, w, h, alpha=True, float_buffer=space != 'sRGB')
    m.colorspace_settings.name = space                                                  # before the dots: it empties the picture
    m.alpha_mode = 'CHANNEL_PACKED'
    m.pixels.foreach_set(np.ascontiguousarray(a, dtype=np.float32).ravel())
    m.update()
    return m


def dots(name):
    return np.fromfile(os.path.join(folder, f'{name}.f32'), dtype=np.float32).reshape(H, W, 4)


# --- the shapes ----------------------------------------------------------------------------------------------------

PLAIN = {'earth': (0.27, 0.25, 0.2), 'platform': (0.27, 0.27, 0.26)}              # where the colours of the corners mean something else


def corners(s, f):
    n, k = s['points'], s['stride']
    a = np.frombuffer(f[s['at']:s['at'] + n * k * 4], dtype=np.float32).reshape(n, k)
    at, c = {}, 0
    for name, size in s['names']:
        at[name] = a[:, c:c + size]
        c += size
    tint = np.ones((n, 3), np.float32)
    v = at.get('vPaint', at.get('vColor'))
    if v is not None and s['way'] not in PLAIN:
        tint[:] = np.clip(v[:, :3], 0, 1)
    return at, v, tint * np.array(s['tint'], np.float32)


def measured(f, colour, deep):
    """What the pictures of a material do to the colour of its corners, for light that is thrown back: from those that are in sight."""
    sums = {}
    for s in INFO['shapes']:
        if s['sticker'] or s['clear'] or not s['index']:
            continue
        at, _, tint = corners(s, f)
        q = at['gl_Position'][::max(1, s['points'] // 4000)]
        tint, far = tint[::max(1, s['points'] // 4000)], np.maximum(q[:, 3], 1e-3)
        x, y = ((q[:, 0] / far * 0.5 + 0.5) * W).astype(int), ((q[:, 1] / far * 0.5 + 0.5) * H).astype(int)
        k = np.flatnonzero((q[:, 3] > 0.1) & (x >= 0) & (x < W) & (y >= 0) & (y < H))
        k = k[np.abs(deep[y[k], x[k]] - far[k]) < 0.02 + 0.01 * far[k]]
        a = sums.setdefault(alike(s), np.zeros(7))
        a[:3] += colour[y[k], x[k], :3].sum(0)
        a[3:6] += tint[k].sum(0)
        a[6] += len(k)
    return {key: np.clip(a[:3] / np.maximum(a[3:6], 1e-6), 0.05, 3) for key, a in sums.items() if a[6] > 50}


def alike(s):
    return s['way'], s['name'], s['map'], tuple(s['tint']) if not s['name'] else None, tuple(n for n, _ in s['names'])


def shapes(colour, deep):
    """Everything in a few heaps: {(kind, picture): arrays}."""
    heaps, f = {}, np.memmap(os.path.join(folder, 'shapes.bin'), dtype=np.uint8, mode='r')
    known = measured(f, colour, deep)
    for s in INFO['shapes']:
        if s['sticker'] or not s['index']:
            continue
        n, k = s['points'], s['stride']
        t = np.frombuffer(f[s['at'] + n * k * 4:s['at'] + n * k * 4 + s['index'] * 4], dtype=np.uint32).reshape(-1, 3)
        at, v, own = corners(s, f)
        q = at['gl_Position']
        eye = np.stack([(q[:, 0] + INFO['p8'] * -q[:, 3] * -1 * 0) / INFO['p00'], q[:, 1] / INFO['p11'], -q[:, 3]], -1).astype(np.float64)
        p = (eye @ TURN.T).astype(np.float32)
        e1, e2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
        t = t[np.einsum('ij,ij->i', *(2 * (np.cross(e1, e2),))) > 1e-16]            # what is switched off has no size
        # the same face twice (front and back of thin things) would stand in its own sun; sums of three are exact, whatever their order
        q = p.astype(np.float64)
        m = (q[t[:, 0]] + q[t[:, 1]] + q[t[:, 2]]).view(np.uint64)
        t = t[np.unique(m[:, 0] * np.uint64(0x9E3779B97F4A7C15) ^ m[:, 1] * np.uint64(0xC2B2AE3D27D4EB4F) ^ (m[:, 2] * np.uint64(0x165667B19E3779F9) >> np.uint64(7)), return_index=True)[1]]
        if not len(t):
            continue
        used = np.zeros(n, bool)
        used[t] = True
        new = np.cumsum(used) - 1
        tint = np.ones((n, 4), np.float32)
        tint[:, :3] = np.clip(own * known.get(alike(s), PLAIN.get(s['way'], 1)), 0, 0.9)
        if s['clear']:
            tint[:, 3] = s['opacity'] * (v[:, 3] if v is not None and v.shape[1] == 4 else 1)
        more = np.empty((n, 3), np.float32)
        more[:] = s['rough'], s['metal'], s['both']
        if 'vFinish' in at:                                                            # src/train/stock.js puts the metal first
            more[:, :2] = at['vFinish'][:, (1, 0) if at['vFinish'].shape[1] == 4 else (0, 1)]
        uv = at['vMapUv'] if s['map'] else np.zeros((n, 2), np.float32)
        kind = 'glass' if s['clear'] else 'leaf' if s['map'] and 'vColor' in at and s['both'] else 'cut' if s['map'] else 'solid'
        heaps.setdefault((kind, s['map'] or ''), []).append((p[used], new[t].astype(np.int32), tint[used], more[used], uv[used]))
    return heaps


def body(name, parts, material):
    base, tris = 0, []
    for p in parts:
        tris.append(p[1] + base)
        base += len(p[0])
    p, tint, more, uv = (np.concatenate([q[i] for q in parts]) for i in (0, 2, 3, 4))
    t = np.concatenate(tris)
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(p)); m.vertices.foreach_set('co', p.ravel())
    m.loops.add(t.size); m.loops.foreach_set('vertex_index', t.ravel())
    m.polygons.add(len(t)); m.polygons.foreach_set('loop_start', np.arange(0, t.size, 3, dtype=np.int32))
    m.update(calc_edges=False)
    for key, kind, field, a in (('tint', 'BYTE_COLOR', 'color', tint), ('more', 'FLOAT_VECTOR', 'vector', more), ('place', 'FLOAT2', 'vector', uv)):
        if key == 'place' and name.startswith(('solid', 'glass')):
            continue
        m.attributes.new(key, kind, 'POINT').data.foreach_set(field, a.ravel())
    m.materials.append(material)
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    say(name, f'{len(t) / 1e6:.2f} M triangles, {len(p) / 1e6:.2f} M corners')


# --- materials -----------------------------------------------------------------------------------------------------

class Nodes:
    """A short way to write node trees: n('ShaderNodeMath', operation='ADD')(a, b) gives the first output."""
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def __call__(self, kind, out=0, **set_):
        n = self.t.nodes.new(kind)
        for k, v in set_.items():
            setattr(n, k, v)

        def link(*values, **named):
            for key, v in [*enumerate(values), *named.items()]:
                i = n.inputs[key.replace('_', ' ') if isinstance(key, str) else key]
                if isinstance(v, bpy.types.NodeSocket):
                    self.t.links.new(v, i)
                elif v is not None:
                    i.default_value = v
            return n.outputs[out] if n.outputs else n
        return link

    def maths(self, op, *a):
        return self('ShaderNodeMath', operation=op)(*a)

    def mix(self, t, a, b, kind='RGBA'):
        n = self.t.nodes.new('ShaderNodeMix')
        n.data_type = kind
        ends = [s for s in n.inputs if s.enabled]
        for s, v in zip(ends, (t, a, b)):
            self.t.links.new(v, s) if isinstance(v, bpy.types.NodeSocket) else setattr(s, 'default_value', v)
        return next(s for s in n.outputs if s.enabled)


def surface(name, plates, kind, cut=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    tint, more = n('ShaderNodeAttribute', attribute_name='tint')(), n('ShaderNodeAttribute', 1, attribute_name='more')()
    part = lambda v, i: n('ShaderNodeSeparateXYZ', i)(v)
    camera, run = n('ShaderNodeLightPath')(), n('ShaderNodeLightPath', 'Ray Length')()
    window = n('ShaderNodeTexCoord', 5)()

    def plate(key, out=0):
        return n('ShaderNodeTexImage', out, image=plates[key], interpolation='Closest', extension='EXTEND')(window)
    there, far = plate('normal', 1), n('ShaderNodeCameraData', 1)()
    face = n.maths('ABSOLUTE', n('ShaderNodeVectorMath', 1, operation='DOT_PRODUCT')(n('ShaderNodeNewGeometry', 3)(), n('ShaderNodeNewGeometry', 4)()))
    slack = n.maths('ADD', n.maths('DIVIDE', n.maths('MULTIPLY', there, 3.0 / (INFO['p11'] * H)), n.maths('MAXIMUM', face, 0.004)), n.maths('ADD', 0.02, n.maths('MULTIPLY', there, 0.0004)))
    gap = n.maths('SUBTRACT', far, there)
    hole = n.maths('MULTIPLY', camera, n.maths('LESS_THAN', n.maths('ADD', gap, slack), 0.0))                # the viewer sees past it
    same = n.maths('MULTIPLY', camera, n.maths('LESS_THAN', n.maths('ABSOLUTE', gap), slack))
    colour = n.mix(same, tint, plate('colour'))
    normal = n.mix(same, n('ShaderNodeNewGeometry', 1)(), plate('normal'), 'VECTOR')
    packed = plate('glow', 1)
    rough = n.mix(same, part(more, 0), n.maths('DIVIDE', n.maths('FLOOR', packed), 255.0), 'FLOAT')
    metal = n.mix(same, part(more, 1), n.maths('MINIMUM', n.maths('DIVIDE', n.maths('FRACT', packed), 0.9), 1.0), 'FLOAT')
    glow = n.mix(same, (0, 0, 0, 1), plate('glow'))
    look = n('ShaderNodeBsdfPrincipled')(Base_Color=colour, Roughness=n.maths('MAXIMUM', rough, 0.04), Metallic=metal, IOR=1.5, Normal=normal, Emission_Color=glow, Emission_Strength=1.0)
    blank = n('ShaderNodeBsdfTransparent')((1, 1, 1, 1))
    if kind == 'leaf':                                                                                         # the sun shines through
        through = n('ShaderNodeBsdfTranslucent')(Color=n.mix(1.0, colour, (1.0, 1.0, 0.42, 1)) if False else n('ShaderNodeVectorMath', operation='MULTIPLY')(colour, (1.25, 1.2, 0.5)), Normal=normal)
        look = n('ShaderNodeMixShader')(0.38, look, through)
    # sheets that are only seen from one side can lie a little in front of what is seen from the other (src/line draws them so)
    behind = n.maths('MULTIPLY', n('ShaderNodeNewGeometry', 'Backfacing')(), n.maths('LESS_THAN', part(more, 2), 0.5))
    hole = n.maths('MAXIMUM', hole, n.maths('MULTIPLY', behind, n.maths('LESS_THAN', run, 0.07)))
    if cut:
        place = n('ShaderNodeAttribute', 1, attribute_name='place')()
        solid = n.maths('MAXIMUM', n.maths('GREATER_THAN', n('ShaderNodeTexImage', 1, image=cut, extension='REPEAT')(place), 0.45), n.maths('LESS_THAN', part(place, 0), 0.0))
        hole = n.maths('MAXIMUM', hole, n.maths('MULTIPLY', n.maths('SUBTRACT', 1.0, camera), n.maths('SUBTRACT', 1.0, solid)))
    n('ShaderNodeOutputMaterial', is_active_output=True)(n('ShaderNodeMixShader')(hole, look, blank))
    m.cycles.emission_sampling = 'NONE'                                                # or every triangle is kept as a lamp, which takes gigabytes
    return m


def glass():
    m = bpy.data.materials.new('glass')
    m.use_nodes = True
    n = Nodes(m.node_tree)
    tint, much = n('ShaderNodeAttribute', attribute_name='tint')(), n('ShaderNodeAttribute', 3, attribute_name='tint')()
    pane = n('ShaderNodeMixShader')(much, n('ShaderNodeBsdfTransparent')((0.97, 0.98, 0.97, 1)), n('ShaderNodeBsdfDiffuse')(tint))
    mirror = n('ShaderNodeBsdfGlossy')((1, 1, 1, 1), 0.02)
    n('ShaderNodeOutputMaterial', is_active_output=True)(n('ShaderNodeMixShader')(n('ShaderNodeFresnel')(1.5), pane, mirror))
    return m


def world(seen):
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    n = Nodes(w.node_tree)
    u, v = (np.arange(1024) + 0.5) / 1024 * 2 * math.pi - math.pi, (np.arange(512) + 0.5) / 512 * math.pi - math.pi / 2
    d = np.stack([np.cos(v)[:, None] * np.cos(u), np.cos(v)[:, None] * np.sin(u), np.broadcast_to(np.sin(v)[:, None], (512, 1024))], -1) @ UP     # Blender axes, then back to three.js
    ball = lambda name, sets: n('ShaderNodeTexEnvironment', image=picture(name, sky(d, sets, False)))(n('ShaderNodeVectorMath', operation='MULTIPLY')(n('ShaderNodeTexCoord')(), (1, 1, 1)))
    path = n('ShaderNodeLightPath')
    camera, glossy = path(), n('ShaderNodeLightPath', 3)()
    c = n.mix(glossy, ball('light', LIGHT), ball('sky', {**SKY, 'ground': LIGHT['ground']}))
    c = n.mix(camera, c, n('ShaderNodeTexImage', image=seen, extension='EXTEND')(n('ShaderNodeTexCoord', 5)()))
    n('ShaderNodeOutputWorld', is_active_output=True)(n('ShaderNodeBackground')(c, 1.0))
    w.cycles.sampling_method = 'AUTOMATIC'


# --- the photo -----------------------------------------------------------------------------------------------------

def down(a):
    """A picture of the dots at the size of the photo."""
    k, j = W // WIDE, H // HIGH
    if W == k * WIDE and H == j * HIGH:
        return a.reshape(HIGH, j, WIDE, k, -1).mean((1, 3))
    return a[((np.arange(HIGH) + 0.5) * H / HIGH).astype(int)][:, ((np.arange(WIDE) + 0.5) * W / WIDE).astype(int)]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    if flags.get('develop'):                                                           # only the last step once more
        return finish(s)
    normal = dots('normal').copy()
    deep = normal[..., 3].copy()
    n = normal[..., :3].astype(np.float64) @ TURN.T
    normal[..., :3] = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    normal[..., 3] = np.where(deep > 0, deep, 1e9)                                     # the sky
    colour = np.clip(dots('colour'), 0, 0.95)
    plates = {'colour': picture('colour', colour), 'normal': picture('normal', normal), 'glow': picture('glow', dots('glow'))}
    del n
    say('dots')
    cuts = {}
    for name in INFO['pictures']:
        f = next((q for q in os.listdir(folder) if q.startswith(f'{name}-')), None)
        if f:
            w, h = map(int, f[len(name) + 1:-5].split('x'))
            cuts[name] = picture(name, np.fromfile(os.path.join(folder, f), dtype=np.uint8).reshape(h, w, 4) / np.float32(255), 'sRGB')
    heaps = shapes(colour, deep)
    say('shapes')
    while heaps:                                                                       # each heap is given back once it is a body
        (kind, name), parts = heaps.popitem()
        body(f'{kind} {name}'.strip(), parts, glass() if kind == 'glass' else surface(f'{kind} {name}', plates, kind, cuts.get(name)))
    del parts, normal, deep, colour
    world(picture('seen', sky(toward(WIDE, HIGH), SKY, True)))
    lamp = bpy.data.lights.new('sun', 'SUN')
    lamp.energy, lamp.color, lamp.angle = POWER, RAY, math.radians(0.53)
    o = bpy.data.objects.new('sun', lamp)
    from mathutils import Vector
    o.rotation_euler = Vector(SUN).to_track_quat('Z', 'Y').to_euler()
    s.collection.objects.link(o)
    eye = bpy.data.cameras.new('eye')
    eye.sensor_fit, eye.sensor_width, eye.lens, eye.clip_start, eye.clip_end = 'HORIZONTAL', 36, 18 * INFO['p00'], 0.05, 60000
    o = bpy.data.objects.new('eye', eye)
    o.matrix_world = Matrix(TURN.tolist()).to_4x4()
    s.collection.objects.link(o)
    s.camera = o
    s.render.engine = 'CYCLES'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = WIDE, HIGH, 100
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'CPU', int(flags.get('samples', 96)), True, 0.015
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL'
    c.debug_use_compact_bvh = True                                                     # millions of shapes have to fit in the memory
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 6, 3, 3, 4, 96
    c.sample_clamp_direct, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 2.5, 6, False, False   # thin bright edges would break up into dots
    s.render.image_settings.file_format, s.render.image_settings.color_depth = 'OPEN_EXR', '32'
    s.render.filepath = os.path.join(folder, 'light.exr')
    if flags.get('save'):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, 'photo.blend'))
    say('to the light')
    bpy.ops.render.render(write_still=True)
    say('lit')
    finish(s)


def finish(s):
    deep = dots('normal')[..., 3]
    m = bpy.data.images.load(os.path.join(folder, 'light.exr'))
    a = np.empty(WIDE * HIGH * 4, np.float32)
    m.pixels.foreach_get(a)
    a = a.reshape(HIGH, WIDE, 4)[..., :3]
    # the haze of the day, then wires and lamps, as the viewer draws them
    clear = np.exp(-(deep * INFO['fog']) ** 2)
    clear[deep <= 0] = 1
    clear = down(clear[..., None])
    a = a * clear + np.array(INFO['haze'], np.float32) * (1 - clear)
    over = down(dots('over'))
    a = a * (1 - np.clip(over[..., 3:], 0, 1)) + over[..., :3]
    develop(s, a)


def blur(a, r):
    """Mean over a square of 2 r + 1 dots."""
    for axis in (0, 1):
        n = a.shape[axis]
        c = np.concatenate([np.zeros_like(np.take(a, [0], axis)), np.cumsum(a, axis)], axis)
        lo, hi = np.clip(np.arange(n) - r, 0, n), np.clip(np.arange(n) + r + 1, 0, n)
        a = (np.take(c, hi, axis) - np.take(c, lo, axis)) / (hi - lo).reshape(-1, *([1] * (a.ndim - 1 - axis)))
    return a


def exposure(a):
    """As a camera does: the middle of the picture to a middle grey, dark parts lifted and bright parts held back a little."""
    light = np.log2(np.maximum(a @ np.array((0.2126, 0.7152, 0.0722)), 1e-3)).astype(np.float64)
    y, x = np.mgrid[-1:1:HIGH * 1j, -1:1:WIDE * 1j]
    weigh = np.exp(-(x * x + y * y) * 0.9)
    mean = (light * weigh).sum() / weigh.sum()
    bright = np.percentile(light[::4, ::4], 88)                                          # what lies in the sun keeps its marks, even from inside a dark cab
    gain = float(flags.get('exposure', 0)) + min(np.clip((math.log2(0.3) - mean) * 0.75, -0.6, 2.6), max(math.log2(0.78) - bright, -0.6) + 0.5)
    r = WIDE // 14                                                                     # large parts, kept apart at their edges
    m, v = blur(light, r), blur(light * light, r)
    v = np.maximum(v - m * m, 0)
    k = v / (v + 0.35)
    part = blur(k, r) * light + blur((1 - k) * m, r)
    say(f'exposure {gain:+.2f}')
    return a * np.exp2(gain + np.clip((mean - part) * 0.3, -0.75, 1.0))[..., None]


def develop(s, a):
    a = exposure(a)
    cast = np.exp(np.log(np.maximum(a, 1e-3)).mean((0, 1)))                             # the white balance goes half of the way to grey
    a = a * ((cast @ np.array((0.2126, 0.7152, 0.0722))) / cast) ** 0.55
    grey = (a @ np.array((0.2126, 0.7152, 0.0722)))[..., None]
    a = np.maximum(grey + (a - grey) * 1.06, 0)
    m = picture('photo', a.astype(np.float32), 'Linear Rec.709')
    v = s.view_settings
    v.view_transform, v.look, v.exposure, v.gamma = flags.get('film', 'Khronos PBR Neutral'), 'None', 0, 1
    if flags.get('look'):
        v.look = flags['look']
    s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.color_depth = 'PNG', 'RGB', '8'
    m.save_render(out, scene=s)
    say('photo')


if __name__ == '__main__':
    main()
