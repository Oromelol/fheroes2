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

"""Pictures behind creatures in windows: one for every new town."""

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np

import studio
import town
import town_duskmarch
import town_fourfold
from studio import Model, rotate, translate
from town import mountain, noise, ramp, standing

# The size of these pictures in the original game.
WIDTH, HEIGHT = 82, 93

# The ground ends at this distance, hills are behind it.
END = 58


def ground(m, material, seed, rough=1.0):
    rows, columns = np.linspace(-14, END + 12, 90), np.linspace(-52, 52, 110)
    y, x = np.meshgrid(rows, columns, indexing="ij")
    points = np.stack([x, y], axis=-1)
    height = 3 * noise(points / 30 + 3, seed, 4) + rough * noise(points / 5, seed + 1, 2)
    m.grid(np.stack([x, y, height], axis=-1), material, closed_u=False, sharp=40)


def stones(m, material, seed, count=22, size=2.2):
    generator = np.random.default_rng(seed)
    for i in range(count):
        scale = generator.uniform(0.5, 1.2) * size
        m.rock(translate(generator.uniform(-44, 44), generator.uniform(-4, END), 0.4), (scale * 1.3, scale, scale), material, seed=seed + i, detail=8)


def coordinates():
    return np.mgrid[0:HEIGHT, 0:WIDTH].astype(float)


def cinder_court():
    y, x = coordinates()
    clouds = noise(np.stack([x / 40, y / 13], axis=-1) + 3, 91, 4)
    sky = ramp(np.clip(0.42 + 0.5 * np.clip(y / 58, 0, 1) - 0.55 * np.clip(clouds, 0, 1), 0, 1), [194, 192, 190, 212, 210, 208, 207, 206, 205, 204, 203, 201, 199])
    m = Model()
    ground(m, "scorched", 92, 1.6)
    stones(m, "cliff", 93)
    mountain(m, translate(-34, 84, -10), 36, 46, 94)
    mountain(m, translate(4, 92, -12), 32, 34, 95)
    # A volcano with a river of lava.
    place = translate(27, 86, -12)
    mountain(m, place, 44, 58, 96, top=0.2)
    m.lathe(place @ translate(0, 0, 54), [(10, 0), (10, 2)], "lava", detail=16)
    m.tube([place @ studio.Vector(p) for p in ((-2, -9, 55), (-4, -14, 42), (-1, -22, 28), (-6, -30, 14), (-3, -38, 6))], [2.4, 2.0, 2.2, 2.6, 3.0], "lava", sharp=180, detail=8)
    return sky, m


def fourfold():
    y, x = coordinates()
    clouds = noise(np.stack([x / 34, y / 11], axis=-1) + 8, 101, 5)
    sky = ramp(np.clip(0.30 + 0.35 * np.clip(y / 60, 0, 1) + 0.9 * np.clip(clouds, 0, 1), 0, 1), town_fourfold.SKY)
    m = Model()
    ground(m, "meadow", 102)
    stones(m, "menhir", 103, 14, 1.6)
    mountain(m, translate(-30, 92, -10), 40, 62, 104, material="blue rock", cap="snow")
    mountain(m, translate(30, 96, -10), 44, 46, 105, material="blue rock", cap="snow")
    generator = np.random.default_rng(106)
    for i in range(16):
        size = generator.uniform(4.5, 7.5)
        # The trees of every season stand next to each other.
        color = ("far tree", "far tree", "turf", "autumn tree")[i % 4]
        m.blob(translate(-46 + 6.2 * i, END + generator.uniform(0, 8), 2 + size * 0.6), (size, size * 0.8, size), color if color in studio.palette.MATERIALS else "far tree", detail=12)
    for side, material in ((-1, "blue flame"), (1, "fire")):
        town_fourfold.crystal(m, translate(side * 33, 40, 0) @ rotate(0, side * 9, 0), 11, material)
        town_fourfold.crystal(m, translate(side * 38, 37, 0) @ rotate(0, side * 24, 0), 7, material)
    return sky, m


def duskmarch():
    y, x = coordinates()
    clouds = noise(np.stack([x / 44, y / 9], axis=-1) + 5, 111, 5)
    # The sun has just set.
    sky = ramp(np.clip(0.34 + 0.62 * np.clip(y / 56, 0, 1) - 0.45 * np.clip(clouds, 0, 1), 0, 1), [150, 148, 146, 144, 142, 140, 139, 138, 137, 136, 135, 134, 133, 132])
    m = Model()
    ground(m, "dry grass", 112)
    stones(m, "menhir", 113, 14, 1.7)
    mountain(m, translate(-20, 96, -10), 52, 30, 114, material="dusk hill")
    mountain(m, translate(34, 92, -10), 40, 40, 115, material="dusk hill")
    town_duskmarch.broken_wall(m, translate(-30, 62, 0), 34, 8, 36, seed=116)
    town_duskmarch.dead_tree(m, translate(33, 56, 0), 46, 117)
    for i, (px, py, h) in enumerate(((16, 58, 17), (24, 52, 13), (-38, 36, 11))):
        standing(m, translate(px, py, -1) @ rotate(0, (i - 1) * 6, 20 * i), (3.6, 2.6), h, "menhir", seed=118 + i)
    return sky, m


def scene(name):
    picture, model = {"cinder_court": cinder_court, "fourfold": fourfold, "duskmarch": duskmarch}[name]()
    sprite = studio.render(model, elevation=town.ELEVATION, area=(-WIDTH // 2, -HEIGHT, WIDTH // 2, 0), shadow=False, samples=40, tone=town.LANDSCAPE_TONE, outlined=False)
    rows, columns = sprite.pixels.shape
    part = picture[sprite.y + HEIGHT :, sprite.x + WIDTH // 2 :][:rows, :columns]
    solid = sprite.transform == studio.TRANSFORM_OPAQUE
    part[solid] = sprite.pixels[solid]
    return studio.Sprite(picture, np.full(picture.shape, studio.TRANSFORM_OPAQUE), 0, 0)
