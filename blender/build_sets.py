"""Builds sets (stations, bridges ...) into build/sets. Then: node tools/pack_sets.mjs [name ...]

usage: python blender/build_sets.py name ...      names: the modules in blender/sets, each with a function build()
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import kit

for name in sys.argv[1:]:
    kit.reset()
    importlib.import_module(f'sets.{name}').build()
