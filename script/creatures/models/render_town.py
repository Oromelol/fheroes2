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

"""Render towns modelled by script. The result is stored in the folder 'rendered_towns' and packed by build_creatures.py.

render_town.py [parts of the cinder_court ...]
"""

import os
import sys

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [FOLDER, os.path.dirname(FOLDER)]

# pylint: disable=wrong-import-position
import bpy  # noqa: E402  # pylint: disable=unused-import  # must be the first, it makes mathutils available

import rendered  # noqa: E402
import town  # noqa: E402
import town_cinder_court as cinder_court  # noqa: E402
from animation import make_pool  # noqa: E402

OUTPUT = os.path.join(os.path.dirname(FOLDER), "rendered_towns", "cinder_court")


def render_part(name):
    if name == "background":
        return name, [cinder_court.background()]
    make, position, animated, options = cinder_court.BUILDINGS[name]
    return name, town.building(make, position, animated, **options)


def render_icon(job):
    name, scenery = job
    make, _, _, options = cinder_court.BUILDINGS[name]
    return name, town.icon(make, scenery, **options)


MAP_MODELS = {"map_castle": cinder_court.map_castle, "map_town": cinder_court.map_town}


def render_map(name):
    return name, town.map_images(MAP_MODELS[name])


def main():
    names = ["background", *cinder_court.BUILDINGS]
    images = {}
    if os.path.exists(OUTPUT + ".json"):
        images, _ = rendered.load(OUTPUT)
    chosen = sys.argv[1:] or [*names, *MAP_MODELS]
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)

    with make_pool() as pool:
        for name, sprites in pool.imap_unordered(render_part, [name for name in chosen if name not in MAP_MODELS]):
            images[name] = sprites
            print(name, flush=True)

        for name, (tiles, shadow) in pool.imap_unordered(render_map, [name for name in chosen if name in MAP_MODELS]):
            images[name], images[name + "_shadow"] = tiles, shadow
            print(name, flush=True)

        x, y = cinder_court.ICON_SCENERY
        scenery = images["background"][0].pixels[y : y + town.ICON_HEIGHT, x : x + town.ICON_WIDTH]
        jobs = [(name, scenery) for name in cinder_court.ICONS.values() if name in chosen or "background" in chosen]
        for name, sprite in pool.imap_unordered(render_icon, jobs):
            images["icon_" + name] = [sprite]

    order = [*names, *("icon_" + name for name in cinder_court.ICONS.values()), *(name + suffix for name in MAP_MODELS for suffix in ("", "_shadow"))]
    rendered.save(OUTPUT, {name: images[name] for name in order if name in images}, {})


if __name__ == "__main__":
    main()
