"""Modelling helpers for the parts of the line.

Axes are those of CONTRACT.md: x to the left, y up, z ahead (toward Nakatsugawa), metres. y = 0 is rail level for parts of
the track and the foot of the part for everything that stands on its own. Exported with export_yup=False, so glTF gets the
same numbers.
"""
import math
import os

import bpy  # noqa: I001  (bmesh exists only after bpy)
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))

# name: (base colour linear RGB, metallic, roughness)
# In sets (lib/sets.py) only four finishes are left, chosen from these numbers, and the colour goes to the corners.
MATS = {
    'concrete': ((0.40, 0.385, 0.355), 0.0, 0.88),
    'concrete_dark': ((0.20, 0.19, 0.175), 0.0, 0.9),
    'wood': ((0.075, 0.058, 0.046), 0.0, 0.92),
    'resin': ((0.20, 0.165, 0.115), 0.0, 0.8),              # synthetic sleepers
    'rust': ((0.115, 0.060, 0.036), 0.15, 0.82),
    'rust_light': ((0.22, 0.125, 0.075), 0.15, 0.8),
    'steel_bright': ((0.52, 0.53, 0.54), 0.95, 0.26),
    'galvanized': ((0.42, 0.44, 0.45), 0.55, 0.52),
    'paint_grey': ((0.36, 0.38, 0.38), 0.1, 0.55),
    'paint_black': ((0.012, 0.012, 0.013), 0.0, 0.5),
    'paint_white': ((0.80, 0.80, 0.78), 0.0, 0.45),
    'paint_yellow': ((0.85, 0.52, 0.02), 0.0, 0.45),
    'rubber': ((0.02, 0.02, 0.02), 0.0, 0.75),
    'stone': ((0.33, 0.315, 0.29), 0.0, 0.95),
    'asphalt': ((0.105, 0.103, 0.10), 0.0, 0.93),
    'coping': ((0.46, 0.45, 0.42), 0.0, 0.85),
    'tactile': ((0.62, 0.40, 0.035), 0.0, 0.7),
    'brick': ((0.21, 0.075, 0.045), 0.0, 0.9),
    'rail_green': ((0.050, 0.098, 0.082), 0.1, 0.6),       # painted girders and railings
    'mesh_green': ((0.045, 0.19, 0.13), 0.1, 0.55),
    'steel_white': ((0.66, 0.67, 0.66), 0.1, 0.5),
    'steel_cream': ((0.60, 0.55, 0.42), 0.1, 0.55),
    'roof_sheet': ((0.42, 0.44, 0.45), 0.25, 0.5),
    'stainless': ((0.50, 0.51, 0.52), 0.9, 0.34),
    'aluminium': ((0.55, 0.56, 0.57), 0.7, 0.42),
    'plastic_blue': ((0.03, 0.12, 0.42), 0.0, 0.4),
    'plastic_orange': ((0.80, 0.22, 0.02), 0.0, 0.4),
    'plastic_red': ((0.55, 0.02, 0.02), 0.0, 0.4),
    'concrete_pole': ((0.205, 0.175, 0.145), 0.0, 0.88),
    'pole_grey': ((0.36, 0.37, 0.38), 0.1, 0.6),
    'mast_zinc': ((0.40, 0.42, 0.45), 0.45, 0.5),
    'steel_rusty': ((0.27, 0.19, 0.145), 0.25, 0.7),
    'insulator': ((0.74, 0.73, 0.70), 0.0, 0.22),
    'insulator_grey': ((0.33, 0.33, 0.32), 0.0, 0.25),
    'copper_old': ((0.19, 0.17, 0.145), 0.4, 0.6),
    'grass': ((0.085, 0.125, 0.032), 0.0, 0.95),            # banks and strips beside the line
    'weed': ((0.13, 0.20, 0.045), 0.0, 0.9),
    'soil': ((0.17, 0.14, 0.10), 0.0, 0.95),
    'ballast_old': ((0.19, 0.125, 0.090), 0.0, 0.96),
    'wall_old': ((0.125, 0.115, 0.098), 0.0, 0.93),         # blackened retaining walls of the cutting
    'paving_red': ((0.24, 0.125, 0.095), 0.0, 0.9),
    'paving_beige': ((0.44, 0.38, 0.30), 0.0, 0.9),
    'paving_green': ((0.17, 0.33, 0.25), 0.0, 0.88),
    'lens_dark': ((0.035, 0.037, 0.040), 0.0, 0.22),         # lamps of signals that are not lit
    'sign_yellow': ((0.80, 0.42, 0.012), 0.0, 0.45),        # stopping marks, speed on curves
    'slate_wall': ((0.40, 0.365, 0.285), 0.0, 0.85),        # weathered corrugated walls of the depot
    'roof_white': ((0.74, 0.75, 0.74), 0.0, 0.6),
    'office_blue': ((0.60, 0.67, 0.70), 0.0, 0.85),
    'fascia_grey': ((0.30, 0.335, 0.355), 0.0, 0.7),
    'floor_green': ((0.055, 0.19, 0.12), 0.0, 0.6),
    'room_dark': ((0.030, 0.034, 0.036), 0.0, 0.6),
    'tile_grey': ((0.105, 0.11, 0.115), 0.0, 0.8),
    'roof_blue': ((0.23, 0.42, 0.50), 0.1, 0.6),
    'roof_mint': ((0.46, 0.60, 0.54), 0.1, 0.6),
    'roof_lime': ((0.36, 0.38, 0.09), 0.0, 0.8),
    'leaf': ((0.040, 0.092, 0.018), 0.0, 0.85),
    'steel_beige': ((0.62, 0.575, 0.48), 0.1, 0.55),        # canopy of Kasugai
    'steel_pale': ((0.50, 0.505, 0.49), 0.1, 0.55),         # canopies of Jinryo and Kozoji
    'panel_white': ((0.68, 0.70, 0.71), 0.1, 0.5),          # metal panels of the stations over the tracks
    'panel_grey': ((0.42, 0.445, 0.46), 0.1, 0.5),
    'steel_brown': ((0.030, 0.021, 0.018), 0.1, 0.5),       # frames of name boards and timetables
    'membrane': ((0.80, 0.81, 0.79), 0.0, 0.8),
    'wall_tint': ((0.80, 0.80, 0.80), 0.0, 0.9),            # takes the colour of the wall it stands on
    'paint_tint': ((0.80, 0.80, 0.80), 0.1, 0.28),          # takes the colour of the car
    'leaf_card': ((1.0, 1.0, 1.0), 0.0, 0.8),               # wears public/parts/leaves.webp
    'tree_card': ((1.0, 1.0, 1.0), 0.0, 0.8),               # wears public/parts/trees.webp
    'bark': ((0.105, 0.080, 0.058), 0.0, 0.95),
    'car_glass': ((0.018, 0.022, 0.024), 0.0, 0.06),
    'tyre': ((0.022, 0.022, 0.022), 0.0, 0.85),
    'wheel': ((0.42, 0.43, 0.44), 0.7, 0.35),
    'lamp_clear': ((0.62, 0.64, 0.65), 0.2, 0.12),
    'lamp_red': ((0.30, 0.008, 0.008), 0.0, 0.15),
    'plate_white': ((0.72, 0.73, 0.71), 0.0, 0.5),
    'plate_yellow': ((0.72, 0.50, 0.03), 0.0, 0.5),
    'sash_silver': ((0.47, 0.48, 0.48), 0.5, 0.45),
    'sash_dark': ((0.040, 0.033, 0.028), 0.2, 0.5),
    'sash_white': ((0.72, 0.72, 0.70), 0.0, 0.5),
    'curtain': ((0.60, 0.575, 0.52), 0.0, 0.9),
    'curtain_warm': ((0.42, 0.33, 0.22), 0.0, 0.9),
    'curtain_cool': ((0.30, 0.36, 0.38), 0.0, 0.9),
    'curtain_green': ((0.24, 0.30, 0.20), 0.0, 0.9),
    'door_brown': ((0.105, 0.052, 0.028), 0.0, 0.55),
    'door_dark': ((0.035, 0.030, 0.028), 0.1, 0.5),
    'door_steel': ((0.40, 0.41, 0.37), 0.1, 0.6),
    'door_blue': ((0.16, 0.24, 0.27), 0.1, 0.6),
    'appliance': ((0.68, 0.665, 0.61), 0.0, 0.5),           # air conditioners, meters
    'appliance_dark': ((0.10, 0.10, 0.095), 0.0, 0.7),
    'pipe_beige': ((0.55, 0.50, 0.41), 0.0, 0.6),
    'gas_grey': ((0.45, 0.47, 0.46), 0.1, 0.5),
    'gutter': ((0.30, 0.29, 0.27), 0.0, 0.5),
    'solar': ((0.012, 0.018, 0.045), 0.3, 0.18),
    'awning_red': ((0.42, 0.035, 0.030), 0.0, 0.8),
    'awning_green': ((0.030, 0.15, 0.075), 0.0, 0.8),
    'awning_blue': ((0.035, 0.085, 0.24), 0.0, 0.8),
    'cloth_white': ((0.76, 0.76, 0.74), 0.0, 0.9),
    'cloth_blue': ((0.13, 0.22, 0.38), 0.0, 0.9),
    'cloth_pink': ((0.52, 0.26, 0.26), 0.0, 0.9),
    'glass': ((0.10, 0.13, 0.14), 0.0, 0.05),
    'glow_white': ((1.0, 0.98, 0.93), 0.0, 0.5),
    'glow_green': ((0.05, 1.0, 0.45), 0.0, 0.5),
    'glow_red': ((1.0, 0.05, 0.03), 0.0, 0.5),
    'glow_orange': ((1.0, 0.42, 0.05), 0.0, 0.5),
    'expressway_green': ((0.040, 0.48, 0.33), 0.1, 0.55),
    'tile_pale': ((0.52, 0.53, 0.525), 0.0, 0.6),           # large pale tiles round the ways down
    'tile_pit': ((0.62, 0.47, 0.33), 0.0, 0.7),             # grey tiles as lamps light them, below the platforms
    'tile_brick': ((0.30, 0.105, 0.062), 0.0, 0.75),        # red brown tiles of Chikusa and Ozone
    'frosted': ((0.44, 0.56, 0.51), 0.0, 0.5),
    'slate_under': ((0.27, 0.235, 0.185), 0.0, 0.92),       # old corrugated slates seen from below
    'slate_roof': ((0.22, 0.205, 0.18), 0.0, 0.92),
    'plate_orange': ((0.85, 0.25, 0.03), 0.0, 0.5),
    'steel_taupe': ((0.37, 0.305, 0.225), 0.1, 0.6),        # posts and beams of Chikusa
    'steel_rust': ((0.24, 0.065, 0.032), 0.1, 0.8),
    'wall_cream': ((0.56, 0.52, 0.42), 0.0, 0.8),
    'plate_navy': ((0.02, 0.035, 0.09), 0.1, 0.5),
    'portal_blue': ((0.215, 0.262, 0.355), 0.35, 0.5),      # zinc of Kachigawa
    'louvre': ((0.60, 0.605, 0.60), 0.15, 0.55),
    'girder_red': ((0.30, 0.165, 0.125), 0.1, 0.6),         # old red paint of the girders at Ozone, faded
    'panel_cream': ((0.62, 0.575, 0.465), 0.0, 0.75),        # painted concrete beams
    'tower_red': ((0.46, 0.075, 0.03), 0.0, 0.5),              # aviation red of tall towers
    'bridge_green': ((0.065, 0.20, 0.13), 0.1, 0.55),        # girders of the expressway at Kachigawa
    'net_green': ((0.05, 0.30, 0.17), 0.0, 0.55),
    'line_white': ((0.60, 0.59, 0.56), 0.0, 0.85),          # lines on the platform
    'seat_brown': ((0.17, 0.088, 0.055), 0.0, 0.5),
    'roof_dark': ((0.16, 0.165, 0.17), 0.2, 0.55),
    'floor': ((1.0, 1.0, 1.0), 0.0, 0.9),                   # drawn by the page: platforms, tactile blocks, walls
    'picture': ((1.0, 1.0, 1.0), 0.0, 0.45),                # wears the image of the set
    'picture_cut': ((1.0, 1.0, 1.0), 0.0, 0.8),             # the same with holes
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    rgb, metal, rough = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    c = m.node_tree.nodes.new('ShaderNodeVertexColor')
    c.layer_name = 'Color'
    mix = m.node_tree.nodes.new('ShaderNodeMix')
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    mix.inputs[0].default_value = 1
    mix.inputs[6].default_value = (*rgb, 1)
    m.node_tree.links.new(c.outputs['Color'], mix.inputs[7])
    m.node_tree.links.new(mix.outputs[2], b.inputs['Base Color'])
    return m


class Part:
    """Collects solids into one mesh with a material per solid and a shade per corner."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.shade = self.bm.verts.layers.float_color.new('Color')
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.slots = []

    def _take(self, piece, mat, shade=None, matrix=None):
        if matrix is not None:
            bmesh.ops.transform(piece, matrix=matrix, verts=piece.verts)
        if mat not in self.slots:
            self.slots.append(mat)
        k = self.slots.index(mat)
        new = {}
        for v in piece.verts:
            w = self.bm.verts.new(v.co)
            s = shade(v.co) if callable(shade) else (shade or 1.0)
            w[self.shade] = (s, s, s, 1) if isinstance(s, (int, float)) else (*s, 1)
            new[v] = w
        for f in piece.faces:
            g = self.bm.faces.new([new[v] for v in f.verts])
            g.material_index = k
            g.smooth = True
        piece.free()

    def box(self, centre, size, mat, bevel=0.0, segments=1, shade=None, matrix=None, taper=None):
        """taper: (x, z) factors for the top."""
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            top = v.co.y > 0
            v.co = Vector((v.co.x * size[0] * (taper[0] if taper and top else 1), v.co.y * size[1], v.co.z * size[2] * (taper[1] if taper and top else 1)))
        if bevel:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=segments, affect='EDGES', profile=0.5)
        bmesh.ops.translate(b, verts=b.verts, vec=Vector(centre))
        self._take(b, mat, shade, matrix)
        return self

    def loft(self, rings, mat, shade=None, matrix=None, caps=True, closed=True):
        """rings: lists of points with equal counts, joined one after another."""
        b = bmesh.new()
        vs = [[b.verts.new(p) for p in r] for r in rings]
        n = len(rings[0])
        for a, c in zip(vs, vs[1:]):
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                b.faces.new((a[i], a[j], c[j], c[i]))
        if caps and closed:
            b.faces.new(list(reversed(vs[0])))
            b.faces.new(vs[-1])
        if closed:
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
        self._take(b, mat, shade, matrix)
        return self

    def prism(self, outline, z0, z1, mat, shade=None, matrix=None):
        """outline in (x, y), drawn out along z."""
        return self.loft([[(x, y, z) for x, y in outline] for z in (z0, z1)], mat, shade, matrix)

    def rod(self, a, b, r, mat, sides=12, r2=None, shade=None, caps=True):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = lambda c, q: [c + (u * math.cos(t) + w * math.sin(t)) * q for t in (2 * math.pi * i / sides for i in range(sides))]
        return self.loft([ring(a, r), ring(b, r if r2 is None else r2)], mat, shade, caps=caps)

    def tube(self, points, r, mat, sides=8, shade=None):
        """A bent bar through the points."""
        P = [Vector(p) for p in points]
        rings, u = [], None
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            u = d.orthogonal().normalized() if u is None else (u - d * u.dot(d)).normalized()
            w = d.cross(u)
            rings.append([p + (u * math.cos(t) + w * math.sin(t)) * r for t in (2 * math.pi * k / sides for k in range(sides))])
        return self.loft(rings, mat, shade)

    def lathe(self, profile, centre, axis, mat, sides=20, shade=None):
        """profile: (radius, distance along axis)."""
        c, d = Vector(centre), Vector(axis).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        rings = [[c + d * h + (u * math.cos(t) + w * math.sin(t)) * max(r, 1e-5) for t in (2 * math.pi * k / sides for k in range(sides))] for r, h in profile]
        return self.loft(rings, mat, shade)

    def sheet(self, corners, mat, rect=(0, 0, 1, 1), shade=None, both=False):
        """Flat piece with a picture. corners: lower left, lower right, upper right, upper left as the reader sees it. rect: from Atlas.rects."""
        if mat not in self.slots:
            self.slots.append(mat)
        u0, v0, u1, v1 = rect
        s = shade or 1.0
        for back in ((0, 1) if both else (0,)):
            vs = [self.bm.verts.new(Vector(c)) for c in corners]
            for v in vs:
                v[self.shade] = (s, s, s, 1)
            f = self.bm.faces.new(list(reversed(vs)) if back else vs)
            f.material_index = self.slots.index(mat)
            f.smooth = False
            place = dict(zip(vs, [(u0, 1 - v1), (u1, 1 - v1), (u1, 1 - v0), (u0, 1 - v0)]))
            for l in f.loops:
                l[self.uv].uv = place[l.vert]
        return self

    def drawn(self, corners, code):
        """Piece whose surface the page draws by itself (src/line/floor.js). corners: [(point, (u, v))] counter-clockwise, u and v in metres; code: four numbers for the drawing."""
        if 'floor' not in self.slots:
            self.slots.append('floor')
        vs = [self.bm.verts.new(Vector(c)) for c, _ in corners]
        for v in vs:
            v[self.shade] = (code[0], code[1], code[2], code[3] * 0.5 + 0.25)
        f = self.bm.faces.new(vs)
        f.material_index, f.smooth = self.slots.index('floor'), False
        for l, (_, uv) in zip(f.loops, corners):
            l[self.uv].uv = (uv[0], 1 - uv[1])
        return self

    def copy(self, other, matrix):
        """Adds a finished Part again, moved by a matrix."""
        remap = [self.slots.index(m) if m in self.slots else (self.slots.append(m) or len(self.slots) - 1) for m in other.slots]
        new = {}
        for v in other.bm.verts:
            w = self.bm.verts.new(matrix @ v.co)
            w[self.shade] = v[other.shade]
            new[v] = w
        flip = matrix.determinant() < 0
        for f in other.bm.faces:
            vs = [new[v] for v in f.verts]
            g = self.bm.faces.new(reversed(vs) if flip else vs)
            g.material_index, g.smooth = remap[f.material_index], f.smooth
            for a, l in zip(reversed(f.loops) if flip else f.loops, g.loops):
                l[self.uv].uv = a[other.uv].uv
        return self

    def finish(self, sharp=32, parent=None):
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 4])
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        for s in self.slots:
            me.materials.append(material(s))
        me.set_sharp_from_angle(angle=math.radians(sharp))
        me.color_attributes.active_color = me.color_attributes['Color']
        o = bpy.data.objects.new(self.name, me)
        o.parent = parent
        bpy.context.scene.collection.objects.link(o)
        return o


def turn(x=0, y=0, z=0, at=(0, 0, 0)):
    """Rotations in degrees about x, y, z, then a move."""
    return Matrix.Translation(at) @ Matrix.Rotation(math.radians(z), 4, 'Z') @ Matrix.Rotation(math.radians(y), 4, 'Y') @ Matrix.Rotation(math.radians(x), 4, 'X')


def triangles(objects):
    return sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons)


def export(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=False, export_apply=True, export_extras=True, export_animations=False,
        export_vertex_color='NAME', export_vertex_color_name='Color', export_all_vertex_colors=False, export_tangents=False, export_texcoords=True,
    )
    print(f'{os.path.basename(path)}: {len(objects)} parts, {triangles(objects)} triangles, {os.path.getsize(path) / 1024:.0f} KB')
