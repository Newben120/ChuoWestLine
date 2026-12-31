"""Builds the parts of the line and writes them to public/parts/.

usage: python blender/build.py [group ...]      groups: the modules in blender/parts
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import kit

GROUPS = ['track']


def main(groups):
    for g in groups or GROUPS:
        kit.reset()
        module = importlib.import_module(f'parts.{g}')
        kit.export(os.path.join(kit.ROOT, 'public', 'parts', f'{g}.glb'), module.build())
    from parts import track
    lines = {k: [[round(a, 5), round(b, 5)] for a, b in track.rail_outline(k)] for k in track.SPEC['rails']}
    lines['far'] = [[round(a, 5), round(b, 5)] for a, b in track.rail_outline('60', False)]
    shelves = {k: [[round(a, 4), round(b, 4)] for a, b in track.ballast_height(k)] for k in track.SPEC['kinds']}
    json.dump({'rails': lines, 'ballast': shelves}, open(os.path.join(kit.ROOT, 'public', 'parts', 'track.json'), 'w'))


main(sys.argv[1:])
