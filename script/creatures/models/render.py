#!/usr/bin/env python3
"""Render creatures with Blender into script/creatures/rendered. Usage: render.py [module ...], all modules by default.

It needs Python packages: bpy (Blender), numpy, Pillow and OpenEXR. The result is used by build_creatures.py which does not need Blender.
"""

import importlib

import os
import sys

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [FOLDER, os.path.dirname(FOLDER)]

# Every module contains one creature together with its upgraded version.
MODULES = (
    "sentinel dawnwarden "
    "cinderling chainguard ember_bat kiln magma_scorpion tyrant "
    "pebbling tidewalker galewing firebrand thunderhead primordial "
    "lamplighter outrider shade moorhorn lancer cairn_king"
).split()


def main():
    import animation  # pylint: disable=import-outside-toplevel
    import rendered  # pylint: disable=import-outside-toplevel

    output = os.path.join(os.path.dirname(FOLDER), "rendered")
    os.makedirs(output, exist_ok=True)

    with animation.make_pool() as pool:
        for name in sys.argv[1:] or MODULES:
            module = importlib.import_module(name)
            for asset, (code, arguments) in module.VARIANTS.items():
                images, moves = animation.render_creature(pool, module, arguments)
                timing = {**module.TIMING, **arguments.get("timing", {})}
                info = {"code": code, "sequences": moves.sequences, "x_offsets": moves.x_offsets, "timing": timing}
                rendered.save(os.path.join(output, asset), images, info)
                print(f"{asset}: {len(images['battle'])} battlefield frames", flush=True)


if __name__ == "__main__":
    main()
