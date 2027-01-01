"""Sets: stations, bridges and other things that stand in one place, built in the axes of the world.

    st = Set('chikusa', 733.8, 997.7)                 name, from, to (metres along the down track)
    p = st.part(0, s)                                  the Part (lib/kit.py) for things at s, shown at close range
    p.box(st.point(s, off, up), (...), 'concrete', matrix=...)
    st.save(atlas)

Coordinates inside a set: metres from st.origin (rail level of the down track in the middle), x east, y up, z south.
st.point(s, off, up) and st.frame(s, off, up) turn "metres along, metres to the left, metres above rail level" into them.

Levels:  0  within about 45 m: everything one can touch or read
         1  within about 250 m: shapes and colours, no screws, no thin parts
         2  farther: silhouette only, a few hundred triangles per cell
A level holds the whole picture for its range; nothing is shared between levels.
Cells of CELL metres along the line are switched one by one, so that only the nearest is shown in full.
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Vector

from . import kit, line

CELL = 50.0
FINISH = ('matte', 'satin', 'metal', 'glass', 'glow', 'picture', 'picture_cut', 'floor')
FOLDER = os.path.join(kit.ROOT, 'build', 'sets')


def finish_of(name):
    if name in ('glass', 'picture', 'picture_cut', 'floor'):
        return name
    if name.startswith('glow'):
        return 'glow'
    _, metal, rough = kit.MATS[name]
    return 'metal' if metal > 0.4 else 'matte' if rough > 0.72 else 'satin'


GRAIN = {'matte': 1.0, 'satin': 0.45, 'metal': 0.3, 'picture': 1.0, 'picture_cut': 1.0}


def course(name):
    """[(s, off)] of a road or a line that leaves the railway, from data/structures.json."""
    with open(os.path.join(kit.ROOT, 'data', 'structures.json')) as f:
        return [tuple(p) for p in json.load(f)['sets'][name]['course']]


class Set:
    def __init__(self, name, s0, s1, tracks=None, cell=CELL):
        self.name, self.s0, self.s1, self.cell = name, s0, s1, cell
        self.tracks = tracks or line.load()
        self.down = self.tracks['down']
        x, y, z = self.down.beside((s0 + s1) / 2)
        self.origin = Vector((round(x, 2), round(y, 2), round(z, 2)))
        self.parts = {}

    # places
    def point(self, s, off=0.0, up=0.0, track='down'):
        return Vector(self.tracks[track].beside(s, off, up)) - self.origin

    def frame(self, s, off=0.0, up=0.0, track='down', turn=0.0):
        """Matrix whose x is left of the track, y up, z ahead (toward Nakatsugawa); `turn` in degrees, to the left."""
        _, (tx, tz) = self.tracks[track].at(s)
        p = self.point(s, off, up, track)
        m = Matrix(((tz, 0, tx, p.x), (0, 1, 0, p.y), (-tx, 0, tz, p.z), (0, 0, 0, 1)))
        return m @ Matrix.Rotation(math.radians(turn), 4, 'Y') if turn else m

    def s_of(self, point, track='down'):
        """Metres along the track of a point of the set."""
        return self.tracks[track].nearest(point[0] + self.origin.x, point[2] + self.origin.z)[0]

    # geometry
    def part(self, level, s):
        k = (level, int((s - self.s0) // self.cell))
        if k not in self.parts:
            self.parts[k] = kit.Part(f'{self.name}_{k[0]}_{k[1]}')
        return self.parts[k]

    def sweep(self, levels, a, b, outline, mat, step=4.0, track='down', shade=None, closed=True, caps=True):
        """Draws an outline out along a track, cut at the cells. outline: [(off, up)] seen looking back along the track
        (left on the left... offsets grow to the left), counter-clockwise when seen looking ahead, or a function of s that gives one."""
        make = outline if callable(outline) else lambda s: outline
        for level in (levels if isinstance(levels, (tuple, list)) else (levels,)):
            pace = step * (1, 1, 3)[level]
            cuts = sorted({a, b, *(c for c in self._borders(track) if a + 0.5 < c < b - 0.5)})
            for u, v in zip(cuts, cuts[1:]):
                n = max(1, round((v - u) / pace))
                rings = [[self.point(s, o, h, track) for o, h in make(s)] for s in (u + (v - u) * i / n for i in range(n + 1))]
                mid = (u + v) / 2
                at = mid if track == 'down' else self.s_of(self.point(mid, 0, 0, track))
                self.part(level, at).loft(rings, mat, shade, closed=closed, caps=caps)

    def _borders(self, track):
        n = math.ceil((self.s1 - self.s0) / self.cell)
        c = [self.s0 + self.cell * i for i in range(-2, n + 3)]
        if track == 'down':
            return c
        return [self.tracks[track].nearest(*self.down.at(s)[0][::2])[0] for s in c]

    # output
    def save(self, atlas=None, ao=0.0, levels=(45, 250, 3000)):
        """ao: metres round each corner that darken it (0 = off). Writes build/sets/<name>.glb and .json; then run tools/pack_sets.mjs."""
        os.makedirs(FOLDER, exist_ok=True)
        objects = []
        for k, p in sorted(self.parts.items()):
            objects.append(p.finish())
        if ao:
            occlusion(objects, ao)
        for o in objects:
            simplify_materials(o)
        kit.export(os.path.join(FOLDER, f'{self.name}.glb'), objects)
        for level in range(3):
            own = [o for o in objects if o.name.split('_')[-2] == str(level)]
            print(f'  level {level}: {len(own)} cells, {kit.triangles(own)} triangles')
        info = {'origin': [round(v, 3) for v in self.origin], 'levels': list(levels), 'picture': bool(atlas)}
        json.dump(info, open(os.path.join(FOLDER, f'{self.name}.json'), 'w'))
        if atlas:
            atlas.save(os.path.join(FOLDER, f'{self.name}.webp'))
        return objects


def simplify_materials(o):
    """Colour of the materials to the corners, then one material per finish."""
    me = o.data
    color = me.color_attributes['Color']
    names = [m.name for m in me.materials]
    finishes = [finish_of(n) for n in names]
    # a corner belongs to one solid, and a solid has one material
    for p in me.polygons:
        n = names[p.material_index]
        rgb = kit.MATS[n][0]
        g = GRAIN.get(finishes[p.material_index], 0.0)
        for v in p.vertices:
            c = color.data[v]
            if c.color[3] == 1.0:
                q = c.color
                c.color = (q[0] * rgb[0], q[1] * rgb[1], q[2] * rgb[2], g * 0.99)
    used = sorted(set(finishes), key=FINISH.index)
    slot = [used.index(f) for f in finishes]
    index = [slot[p.material_index] for p in me.polygons]
    me.materials.clear()
    for f in used:
        m = bpy.data.materials.get(f'={f}') or bpy.data.materials.new(f'={f}')
        me.materials.append(m)
    me.polygons.foreach_set('material_index', index)


def occlusion(objects, reach, samples=24, floor=0.42):
    """Darkens corners and undersides: ambient occlusion by Cycles, written into the shades."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.world = scene.world or bpy.data.worlds.new('w')
    scene.world.light_settings.distance = reach
    scene.render.bake.target = 'VERTEX_COLORS'
    by_level = {}
    for o in objects:
        by_level.setdefault(o.name.split('_')[-2], []).append(o)
    for level, group in by_level.items():
        for o in objects:
            o.hide_render = o not in group
        for o in group:
            a = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
            o.data.color_attributes.active_color = a
        bpy.ops.object.select_all(action='DESELECT')
        for o in group:
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='AO')
        for o in group:
            me = o.data
            a, c = me.color_attributes['AO'], me.color_attributes['Color']
            for i in range(len(me.vertices)):
                k = floor + (1 - floor) * a.data[i].color[0]
                q = c.data[i].color
                if q[3] < 1.0:                                            # a drawn surface: its colour is a code
                    continue
                c.data[i].color = (q[0] * k, q[1] * k, q[2] * k, q[3])
            me.color_attributes.remove(a)
            me.color_attributes.active_color = me.color_attributes['Color']
    for o in objects:
        o.hide_render = False
