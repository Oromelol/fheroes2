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

"""Render towns modelled by script. The result is stored in the folder 'rendered_towns' and packed by build_creatures.py.

render_town.py <name of the town, such as cinder_court> [parts of the town ...]
"""

import importlib
import os
import sys

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [FOLDER, os.path.dirname(FOLDER)]

# pylint: disable=wrong-import-position
import bpy  # noqa: E402  # pylint: disable=unused-import  # must be the first, it makes mathutils available

import battle_castle  # noqa: E402
import battle_heroes  # noqa: E402
import captains  # noqa: E402
import creature_scenes  # noqa: E402
import hero_portraits  # noqa: E402
import rendered  # noqa: E402
import town  # noqa: E402
from animation import make_pool  # noqa: E402

MAPS = ("map_castle", "map_town")
BATTLE = "battle"
CAPTAIN = ("battle_captain", "captain_portrait")
HEROES = "hero_portrait"
PICTURES = ("battle_hero", "creature_scene", "race_picture")
OTHERS = (BATTLE, *CAPTAIN, HEROES, *PICTURES)


def render_part(job):
    name, part = job
    models = importlib.import_module("town_" + name)
    if part == "background":
        return part, [models.background()]
    if part in MAPS:
        return part, town.map_images(getattr(models, part), models.TONE)
    make, position, animated, options = models.BUILDINGS[part]
    return part, town.building(make, position, models.TONE, animated, **options)


def render_icon(job):
    name, part, scenery = job
    models = importlib.import_module("town_" + name)
    make, _, _, options = models.BUILDINGS[part]
    return part, town.icon(make, scenery, models.TONE, **options)


def render_battle(job):
    return battle_castle.image(*job)


def render_hero(job):
    return hero_portraits.portrait(*job)


def render_battle_hero(job):
    return battle_heroes.image(*job)


def render_picture(job):
    function, name = job
    return function(name)


def main():
    name = sys.argv[1]
    models = importlib.import_module("town_" + name)
    output = os.path.join(os.path.dirname(FOLDER), "rendered_towns", name)

    names = ["background", *models.BUILDINGS]
    images = {}
    if os.path.exists(output + ".json"):
        images, _ = rendered.load(output)
    chosen = sys.argv[2:] or [*names, *MAPS, *OTHERS]
    os.makedirs(os.path.dirname(output), exist_ok=True)

    with make_pool() as pool:
        for part, result in pool.imap_unordered(render_part, [(name, part) for part in chosen if part not in OTHERS]):
            if part in MAPS:
                images[part], images[part + "_shadow"] = result
            else:
                images[part] = result
            print(part, flush=True)

        if BATTLE in chosen:
            images[BATTLE] = pool.map(render_battle, [(name, number) for number in range(battle_castle.COUNT)], chunksize=1)
            print(BATTLE, flush=True)

        if CAPTAIN[0] in chosen:
            images[CAPTAIN[0]] = captains.battle_images(name)
            print(CAPTAIN[0], flush=True)
        if CAPTAIN[1] in chosen:
            images[CAPTAIN[1]] = captains.portraits(name, images["background"][0].pixels)
            print(CAPTAIN[1], flush=True)

        if HEROES in chosen:
            background = images["background"][0].pixels
            jobs = [(name, number, scenery) for scenery in (background, None) for number in range(hero_portraits.COUNT)]
            images[HEROES] = pool.map(render_hero, jobs, chunksize=1)
            print(HEROES, flush=True)

        if PICTURES[0] in chosen:
            settings = pool.apply(battle_heroes.settings, [name])
            images[PICTURES[0]] = pool.map(render_battle_hero, [(name, number, settings) for number in range(battle_heroes.COUNT)], chunksize=1)
            print(PICTURES[0], flush=True)
        for part, function in ((PICTURES[1], creature_scenes.scene), (PICTURES[2], hero_portraits.race_picture)):
            if part in chosen:
                images[part] = [pool.apply(render_picture, [(function, name)])]
                print(part, flush=True)

        x, y = models.ICON_SCENERY
        scenery = images["background"][0].pixels[y : y + town.ICON_HEIGHT, x : x + town.ICON_WIDTH]
        jobs = [(name, part, scenery) for part in models.ICONS.values() if part in chosen or "background" in chosen]
        for part, sprite in pool.imap_unordered(render_icon, jobs):
            images["icon_" + part] = [sprite]

    order = [*names, *("icon_" + part for part in models.ICONS.values()), *(part + suffix for part in MAPS for suffix in ("", "_shadow")), *OTHERS]
    rendered.save(output, {part: images[part] for part in order if part in images}, {})


if __name__ == "__main__":
    main()
