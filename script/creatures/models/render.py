#!/usr/bin/env python3

###########################################################################
#   fheroes2: https://github.com/ihhub/fheroes2                           #
#   Copyright (C) 2026                                                    #
#                                                                         #
#   This program is free software; you can redistribute it and/or modify  #
#   it under the terms of the GNU General Public License as published by  #
#   the Free Software Foundation; either version 2 of the License, or     #
#   (at your option) any later version.                                   #
#                                                                         #
#   This program is distributed in the hope that it will be useful,       #
#   but WITHOUT ANY WARRANTY; without even the implied warranty of        #
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the         #
#   GNU General Public License for more details.                          #
#                                                                         #
#   You should have received a copy of the GNU General Public License     #
#   along with this program; if not, write to the                         #
#   Free Software Foundation, Inc.,                                       #
#   59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.             #
###########################################################################

"""Render creatures with Blender into script/creatures/rendered. Usage: render.py [--map] [module ...], all modules by default.

With --map everything except the battlefield is rendered again.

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
    "lamplighter outrider shade moorhorn lancer cairn_king "
    "thorn_beetle"
).split()


def main():
    import animation  # pylint: disable=import-outside-toplevel
    import rendered  # pylint: disable=import-outside-toplevel

    output = os.path.join(os.path.dirname(FOLDER), "rendered")
    os.makedirs(output, exist_ok=True)

    names = sys.argv[1:]
    only_map = "--map" in names
    if only_map:
        names.remove("--map")

    with animation.make_pool() as pool:
        for name in names or MODULES:
            module = importlib.import_module(name)
            for asset, (code, arguments) in module.VARIANTS.items():
                kind = "map" if only_map else None
                images, moves = animation.render_creature(pool, module, arguments, animation.battle_zoom(module, asset), kind)
                if only_map:
                    images = {"battle": rendered.load(os.path.join(output, asset))[0]["battle"], **images}
                timing = moves.timing({**module.TIMING, **arguments.get("timing", {})})
                info = {"code": code, "sequences": moves.sequences, "x_offsets": moves.x_offsets, "timing": timing}
                rendered.save(os.path.join(output, asset), images, info)
                print(f"{asset}: {len(images['battle'])} battlefield frames", flush=True)


if __name__ == "__main__":
    main()
