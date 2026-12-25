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

"""Town of the Cinder Court: black forges between rivers of lava."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from studio import Model, frame, rotate, translate
from town import (
    HEIGHT, WIDTH, banner, bones, box, brazier, canopy, chimney, flames, gable, ground, merlons, mountain, noise, over_sky, ramp, smoke, spike, tent, tower, window,
)

SKY = [35, 62, 197, 197, 196, 195, 194, 193, 212, 211, 210, 209, 208, 207, 206, 205, 204]


def sky():
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(float)
    points = np.stack([x / 150, y / 48], axis=-1)
    warp = noise(points * 0.7, 5)
    clouds = noise(points + warp[..., None] * 0.8, 6, 5)
    glow = np.exp(-(((x - 400) / 300) ** 2)) * 0.5
    value = 0.08 + 0.62 * np.clip(y / 95, 0, 1) ** 1.5 + glow * np.clip(y / 80, 0, 1) - np.clip(clouds + 0.05, 0, 1) * (0.75 - 0.25 * y / 95)
    return ramp(np.clip(value, 0, 1), SKY)


def river(y):
    """The middle of the river of lava, for every distance from the front edge."""
    return 118 + 58 * np.sin(y / 74 + 0.4) - 0.16 * y


def landscape():
    m = Model()
    rows, columns = np.linspace(-14, 420, 260), np.linspace(-345, 345, 420)
    y, x = np.meshgrid(rows, columns, indexing="ij")
    points = np.stack([x, y], axis=-1)
    height = 9 * noise(points / 70 + 9, 1, 6) + 2.2 * np.abs(noise(points / 16 + 4, 2, 3))
    # Rivers cut into the ground.
    width = 13 + 5 * noise(points / 40, 3, 2)
    distance = np.abs(x - river(y))
    height -= 13 * np.clip(1.25 - distance / width, 0, 1) ** 0.6
    # Cracks with lava inside.
    cracks = np.abs(noise(points / 75 + 3, 8, 3))
    height -= 7 * np.clip(1 - cracks / 0.022, 0, 1)
    height += np.clip((y - 330) / 60, 0, 1) * 14 * (1 + noise(points / 30, 4))
    m.grid(np.stack([x, y, height], axis=-1), "scorched", closed_u=False, sharp=25)
    # Lava is hotter in the middle of the river and has darker crusts.
    ripples = noise(np.stack([(x - river(y)) / 9, y / 26], axis=-1), 15, 4)
    heat = np.clip(1.35 - 0.45 * np.clip(distance / 14, 0, 1.4) + 1.1 * ripples, 0.35, 1.7)
    faces = [(i * 420 + j, i * 420 + j + 1, i * 420 + j + 421, i * 420 + j + 420) for i in range(259) for j in range(419)]
    m.add(np.stack([x, y, np.full_like(x, -6.5)], axis=-1).reshape(-1, 3), faces, "lava", sharp=180, heat=heat.ravel())

    # Stones.
    generator = np.random.default_rng(12)
    for i in range(150):
        px, py = generator.uniform(-330, 330), generator.uniform(0, 330)
        if abs(px - river(py)) < 26:
            continue
        size = generator.uniform(1.2, 4.2)
        m.rock(translate(px, py, 1), (size * 1.3, size, size), ("cliff", "red rock")[i % 3 > 0], seed=i, detail=8)

    # Mountains.
    for i, (px, h, w) in enumerate(((-335, 60, 62), (-262, 44, 55), (-205, 66, 60), (-140, 42, 52), (-88, 52, 50), (-20, 34, 50), (192, 46, 56), (250, 70, 66), (318, 50, 62))):
        mountain(m, translate(px, 425, -4), w, h, i)
    volcano(m, translate(78, 432, -4))

    # Builders live in a tent until there is a castle, which covers it.
    camp = translate(*ground(140, 130))
    tent(m, camp, (38, 34, 25), "canvas")
    flames(m, camp @ translate(33, -8, 0), 5, 0.2, 5, seed=2)
    bones(m, camp @ translate(-30, -12, 0), 6, 4, seed=5)
    return m


def volcano(m, place):
    mountain(m, place, 128, 62, 21, top=0.17)
    m.lathe(place @ translate(0, 0, 58), [(19, 0), (19, 3)], "lava", detail=16)
    for i, (angle, reach) in enumerate(((-100, 0.9), (-62, 0.6), (-128, 0.65), (-84, 0.4))):
        points = []
        for k in range(8):
            t = 1 - reach * k / 7
            r = 128 * (0.17 + 0.83 * (1 - t) ** 1.25) * 1.0
            a = math.radians(angle + 9 * math.sin(k * 1.3 + i))
            points.append(place @ Vector((r * math.cos(a), r * math.sin(a) * 0.7, 62 * t)))
        m.tube(points, [2.2, 2.6, 2.4, 2.4, 2.2, 2.0, 1.6, 0.6], "lava", sharp=180, detail=6, heat=(1.6, 1.4, 1.2, 1.1, 1.0, 0.9, 0.7, 0.6))
    smoke(m, place @ translate(0, 0, 62), 17, 60, 0.0, 60, seed=4, material="smoke", drift=1.7)


def background():
    return over_sky(sky(), landscape())


# ---------------------------------------------------------------- Buildings


def shifted(phase, amount):
    return None if phase is None else phase + amount


def castle(m, phase=0.0):
    """A long black wall with a gate like a mouth, and a stepped keep with horns behind it."""
    keep = translate(8, 46, 0)
    box(m, keep, (92, 46, 58), "wall", taper=0.92)
    merlons(m, keep, (86, 42, 58), "wall", step=9)
    box(m, keep @ translate(0, 0, 58), (58, 32, 26), "obsidian", taper=0.9)
    merlons(m, keep @ translate(0, 0, 58), (53, 28, 26), "wall", step=8)
    box(m, keep @ translate(0, 0, 84), (30, 20, 16), "obsidian", taper=0.85)
    brazier(m, keep @ translate(0, 0, 99), 9, phase, seed=2)
    for side in (-1, 1):
        base = keep @ Vector((side * 26, 0, 84))
        m.tube([base, base + Vector((side * 12, 0, 8)), base + Vector((side * 17, 0, 22)), base + Vector((side * 10, 0, 38))], [6, 5, 3.4, 0.4], "bone", sharp=180, detail=9)
        for k in (0.33, 0.8):
            window(m, keep @ translate(side * 38 * k, -23.4 + 1.2 * k, 30), 6, 16)
        window(m, keep @ translate(side * 12, -15.6, 66), 5, 12)
        tower(m, keep @ translate(side * 48, -14, 0), 11, 66, "wall")
        spike(m, keep @ Vector((side * 48, -14, 66)), keep @ Vector((side * 48, -14, 92)), 9, "roof", 9)
    wall = translate(0, -8, 0)
    for side in (-1, 1):
        box(m, wall @ translate(side * 71, 0, 0), (94, 13, 30), "wall")
        merlons(m, wall @ translate(side * 71, 0, 0), (94, 13, 30), "wall", step=8)
        for k in range(4):
            box(m, wall @ translate(side * (36 + 24 * k), -7, 0), (5, 4, 25), "obsidian", taper=0.6)
        for k in (0.5, 2.5):
            banner(m, wall @ translate(side * (36 + 24 * k), -7.4, 26), 9, 19)
        tower(m, wall @ translate(side * 25, -4, 0), 9, 42, "wall")
    # The gate.
    box(m, wall @ translate(0, 0, 0), (46, 16, 40), "obsidian")
    merlons(m, wall, (46, 16, 40), "wall", step=8)
    window(m, wall @ translate(0, -8.6, 0), 24, 28, "lava")
    for i in range(5):
        x = (i - 2) * 5
        spike(m, wall @ Vector((x, -10, 27 - abs(x) * 0.6)), wall @ Vector((x, -10, 13 - abs(x) * 0.1)), 2.2, "bone", 6)
    for side in (-1, 1):
        m.blob(wall @ translate(side * 9, -8.4, 34), (4, 1.6, 2.2), "fire", detail=10)


def turret(m, phase=0.0):
    tower(m, translate(0, 0, 0), 14, 74, "wall", teeth=9)
    for a in (-60, -100):
        window(m, rotate(0, 0, a + 90) @ translate(0, -13.6, 44), 4.5, 13)
    brazier(m, translate(0, 0, 75), 9, phase, seed=5)


def mage_guild(m, level=1, phase=0.0):
    """Every level adds a floor to a twisted tower with a ball of fire above it."""
    m.lathe(translate(0, 0, 0), [(34, 0), (33, 4), (27, 5), (27, 8), (22, 9)], "wall", detail=10, sharp=20)
    z = 8.0
    for i in range(level):
        size = 21 - 2.1 * i
        box(m, frame(0, 0, z, rz=14 + 18 * i), (size * 1.55, size * 1.55, 18), "obsidian", taper=0.86)
        box(m, frame(0, 0, z + 18, rz=14 + 18 * i), (size * 1.62, size * 1.62, 3), "gold")
        for turn in (0, 90):
            place = rotate(0, 0, 14 + 18 * i - turn) @ translate(0, -size * 0.76, z + 3)
            if (place.to_3x3() @ Vector((0, -1, 0))).y < -0.15:
                window(m, place, size * 0.42, 12, "lava")
        z += 21
    for i in range(4):
        a = math.radians(45 + 90 * i)
        r = 13 - level
        base = Vector((r * math.cos(a), r * math.sin(a), z))
        m.tube([base, base + Vector((math.cos(a) * 6, math.sin(a) * 6, 8)), base + Vector((-math.cos(a) * 2, -math.sin(a) * 2, 20))], [3, 2.4, 0.3], "bone", sharp=180, detail=7)
    size = 5 + 0.9 * level
    if phase is not None:
        m.blob(translate(0, 0, z + 9 + 1.6 * math.sin(2 * math.pi * phase)), (size, size, size), "fire", detail=16)


def throne(m, upgraded=False, phase=0.0):
    """A palace of the Tyrants on a black rock. Its back is as high as a tower."""
    for i, (x, y, r, h) in enumerate(((0, 10, 78, 40), (-44, -8, 40, 24), (46, -4, 42, 27), (4, -26, 50, 14))):
        m.rock(translate(x, y, 0), (r, r * 0.62, h), "red rock", seed=70 + i, rough=0.12, detail=18)
    top = translate(4, 6, 36)
    box(m, top, (92, 44, 16), "wall", taper=0.94)
    box(m, top @ translate(0, 4, 16), (74, 34, 12), "obsidian", taper=0.94)
    # Seat, arms and the high back with spikes.
    box(m, top @ translate(0, 2, 28), (50, 28, 18), "obsidian")
    box(m, top @ translate(0, 14, 28), (50, 9, 76), "obsidian", taper=0.86)
    trim = "gold" if upgraded else "iron"
    for side in (-1, 1):
        box(m, top @ translate(side * 29, 1, 28), (11, 32, 32), "wall", taper=0.9)
        box(m, top @ translate(side * 29, 1, 59), (13, 34, 4), trim)
        brazier(m, top @ translate(side * 29, -10, 63), 7.5, shifted(phase, 0.3 * side), seed=8 + side)
        for k in range(3):
            x = side * (6 + 8 * k)
            spike(m, top @ Vector((x, 14, 102 - 2 * k)), top @ Vector((x * 1.25, 14, 134 - 9 * k)), 4.2, trim if k else "bone", 7)
        box(m, top @ translate(side * 22.5, 10.4, 30), (3, 2.4, 72), trim)
    m.lathe(top @ frame(0, 9, 82, rx=90), [(12.5, 0), (12.5, 2), (10, 2.6)], trim, detail=18)
    m.lathe(top @ frame(0, 8, 82, rx=90), [(9.4, 0), (9.4, 2.2)], "lava", detail=18)
    window(m, top @ translate(0, -12.6, 29), 18, 14, "lava", pointed=False)
    # The gate and stairs.
    window(m, top @ translate(0, -22, 0), 15, 15, "lava")
    for i in range(9):
        box(m, translate(4, -20 - 4.6 * i, 34 - 4 * i - 4), (26 + 1.4 * i, 6, 5), "wall")
    for side in (-1, 1):
        for k in range(3):
            brazier(m, translate(4 + side * (19 + 1.8 * k * 2), -24 - 14 * k, 26 - 11 * k), 4.2, shifted(phase, k * 0.2), seed=30 + k)
    if upgraded:
        for side in (-1, 1):
            tower(m, top @ translate(side * 48, 4, -8), 9, 62, "wall", band="gold")
            m.lathe(top @ translate(side * 48, 4, 54), [(11.5, 0), (8, 9), (3, 18), (0.3, 30)], "gold", detail=10)


def chain_forge(m, upgraded=False, phase=0.0):
    """A smithy with chains in front of it."""
    box(m, translate(0, 0, 0), (52, 30, 20), "brick")
    gable(m, translate(0, 0, 20), (58, 36, 17), "roof")
    window(m, translate(-10, -15.4, 0), 17, 16, "lava", pointed=False)
    box(m, translate(-10, -16, 16), (22, 4, 3), "iron")
    window(m, translate(14, -15.4, 6), 7, 8)
    chimney(m, translate(17, 6, 14), 6.5, 40 if upgraded else 32)
    smoke(m, translate(17, 6, 54 if upgraded else 46), 4.5, 20, phase, 14, seed=12, material="smoke")
    if upgraded:
        chimney(m, translate(31, 4, 0), 5.5, 48)
        smoke(m, translate(31, 4, 48), 4, 20, shifted(phase, 0.4), 14, seed=13, material="smoke")
        # A second workshop with a golden roof on the left.
        box(m, translate(-34, -3, 0), (22, 24, 26), "brick")
        gable(m, translate(-34, -3, 26), (28, 31, 15), "gold")
        window(m, translate(-34, -15.6, 0), 12, 17)
        box(m, translate(0, 0, 36), (58, 4, 4), "gold")
        for x in (-16, 0, 16):
            spike(m, Vector((x, 0, 39)), Vector((x, 0, 49)), 2.4, "gold")
    # An anvil and chains between posts.
    box(m, translate(-20, -27, 0), (5, 4, 5), "wood")
    box(m, translate(-20, -27, 5), (11, 5, 3.4), "steel", taper=1.2)
    for x in (4, 20, 36):
        box(m, translate(x, -27, 0), (3, 3, 14), "iron")
    m.chain([Vector(p) for p in ((4, -28, 13), (12, -28, 7), (20, -28, 13))], 1.7, "steel")
    m.chain([Vector(p) for p in ((20, -28, 13), (28, -28, 7), (36, -28, 13))], 1.7, "steel")


def vent(m, phase=0.0):
    """Yellow crust around a hole with fumes."""
    for level, (radius, height) in enumerate(((36, 5), (28, 9), (20, 14), (13, 19))):
        count = 13 - 2 * level
        for i in range(count):
            a = 2 * math.pi * (i + 0.5 * level) / count
            m.rock(translate(radius * 0.8 * math.cos(a), radius * 0.62 * math.sin(a), 0), (radius * 0.36, radius * 0.32, height * (1 + 0.16 * math.sin(3 * a + level))), "sulfur", seed=90 + 20 * level + i, rough=0.2, detail=9)
    m.lathe(translate(0, 0, 0), [(8.4, 12), (8.4, 16.5)], "lava", detail=12)
    smoke(m, translate(0, 0, 18), 7.5, 36, phase, 28, seed=3)


def magma_nest(m, phase=0.0):
    """Eggs of scorpions in a bowl of hot stones under a black claw."""
    for i in range(13):
        a = 2 * math.pi * i / 13 + 0.2
        m.rock(translate(44 * math.cos(a), 26 * math.sin(a), 0), (13, 11, 12 + 6 * math.sin(a * 2 + 1)), "coal", seed=120 + i, detail=10)
    m.lathe(translate(0, 0, 0), [(40, 0), (40, 4)], "lava", squash=0.62, detail=20)
    for i, (x, y, r) in enumerate(((-15, 2, 8), (2, 7, 9), (17, 0, 8), (-2, -8, 7.5), (9, -12, 6))):
        m.blob(frame(x, y, 8, rx=12 - 6 * i, ry=10 - 5 * i), (r * 0.82, r * 0.82, r * 1.25), "bone", detail=14)
    for side in (-1, 1):
        base = Vector((side * 42, 14, 6))
        m.tube([base, base + Vector((side * 10, 0, 20)), base + Vector((side * 2, 0, 40)), base + Vector((-side * 16, -4, 50))], [8, 6.5, 4.5, 0.4], "obsidian", sharp=180, detail=9)


def captain(m, phase=0.0):
    """A square house with a tower and a banner."""
    box(m, translate(0, 0, 0), (36, 24, 24), "wall")
    merlons(m, translate(0, 0, 0), (36, 24, 24), "wall", step=7)
    window(m, translate(-7, -12.4, 0), 9, 14)
    window(m, translate(8, -12.4, 9), 5, 8)
    tower(m, translate(17, 5, 0), 9, 44, "wall", teeth=7)
    spike(m, Vector((17, 5, 44)), Vector((17, 5, 70)), 9, "roof", 9)
    window(m, translate(17, -4, 28), 4, 9)
    if phase is None:
        return
    sway = 2 * math.pi * phase
    rows = [[(-12 + 1.3 * math.sin(sway + z * 0.3) * z / 12 + x, -13.6, 23 - z) for x in (0, 8)] for z in range(0, 15, 2)]
    m.sheet(np.array(rows, float) + (3.5, 0, 0), "crimson")


def moat(m, phase=0.0):
    """A ditch with lava in front of the wall and a bridge to the gate."""
    columns, rows = np.linspace(-134, 134, 130), np.linspace(-1, 1, 12)
    v, u = np.meshgrid(rows, columns, indexing="ij")
    edge = 9.5 + 2.2 * noise(np.stack([u / 16, np.zeros_like(u)], axis=-1), 31, 3)
    move = 0 if phase is None else phase
    ripples = noise(np.stack([u / 11, v * 1.3 + 3 * math.cos(2 * math.pi * move)], axis=-1), 32, 3)
    heat = np.clip(1.25 - 0.55 * v * v + 1.0 * ripples, 0.35, 1.7)
    faces = [(i * 130 + j, i * 130 + j + 1, i * 130 + j + 131, i * 130 + j + 130) for i in range(11) for j in range(129)]
    m.add(np.stack([u, v * edge, np.full_like(u, 0.4)], axis=-1).reshape(-1, 3), faces, "lava", sharp=180, heat=heat.ravel())
    generator = np.random.default_rng(33)
    for side in (-1, 1):
        for i in range(40):
            x = -134 + 268 * (i + generator.uniform(0, 0.6)) / 40
            size = generator.uniform(2.4, 4.4)
            m.rock(translate(x, side * 11.5, 0), (size * 1.5, size * 1.1, size), "cliff", seed=200 + i, detail=8)
    box(m, translate(0, 0, 0), (24, 30, 4), "wood")
    for side in (-1, 1):
        m.chain([Vector((side * 12, -14, 5)), Vector((side * 12, 0, 13)), Vector((side * 12, 15, 26))], 1.8, "steel")


def cinder_pit(m, phase=0.0):
    """A round hole full of embers, with a ladder and claw marks on its edge."""
    for i in range(15):
        a = 2 * math.pi * i / 15
        m.rock(translate(30 * math.cos(a), 21 * math.sin(a), 0), (8, 6.5, 6.5 + 2 * math.sin(3 * a)), "coal", seed=140 + i, detail=9)
    m.lathe(translate(0, 0, 0), [(29, 0), (28, 2)], "lava", squash=0.7, detail=20)
    for i, (x, y) in enumerate(((-13, 4), (3, 8), (14, -1), (-3, -7))):
        flames(m, translate(x, y, 2), 6 - i % 2, shifted(phase, 0.27 * i), 4, seed=40 + i)
    for side in (-1, 1):
        m.limb(Vector((18 + side * 3, -13, 0)), Vector((27 + side * 3, -26, 15)), 1.0, 1.0, "wood")
    for k in range(4):
        t = 0.15 + 0.22 * k
        m.limb(Vector((15 + 9 * t, -13 - 13 * t, 15 * t)), Vector((21 + 9 * t, -13 - 13 * t, 15 * t)), 0.9, 0.9, "wood")
    bones(m, translate(-30, -20, 0), 7, 4, seed=3)


def smoke_roost(m, phase=0.0):
    """A crooked needle of rock with holes where bats sleep."""
    path = [Vector(p) for p in ((0, 0, -4), (4, 0, 16), (-1, 0, 38), (6, 0, 60), (1, 0, 80))]
    m.tube(path, [25, 17, 14.5, 10.5, 3], "cliff", sharp=12, detail=9)
    m.tube([Vector(p) for p in ((22, 2, -3), (24, 2, 16), (19, 2, 34))], [13, 9, 2], "cliff", sharp=12, detail=8)
    m.tube([Vector(p) for p in ((-22, -2, -3), (-22, -2, 10), (-26, -2, 23))], [12, 8, 1.5], "cliff", sharp=12, detail=8)
    for x, y, z, r in ((3, -16.5, 13, 6), (-1.5, -14, 34, 5), (6.5, -10.5, 54, 4), (24, -7, 13, 4), (-22, -10, 6, 3.6)):
        m.blob(translate(x, y, z), (r, 2.4, r * 1.15), "lava", detail=14)
        m.ring(frame(x, y, z, rx=90), [(r * 0.95, -1.5), (r * 1.4, 0), (r * 0.95, 2.2)], "cliff", squash=1.15, detail=10)
    # Bats fly around the top.
    for i in range(3):
        turn = 2 * math.pi * ((0 if phase is None else phase) + i / 3)
        if phase is None:
            break
        c = Vector((3 + 24 * math.cos(turn), 14 * math.sin(turn), 66 + 9 * i))
        flap = 3.5 * math.sin(4 * math.pi * phase + i)
        for side in (-1, 1):
            m.tube([c, c + Vector((side * 4, 0, flap)), c + Vector((side * 9, 0, flap * 0.3 - 1))], [1.5, 1.7, 0.3], "crimson", sharp=180, detail=6)
        m.blob(translate(*c), (1.7, 1.7, 2.2), "coal", detail=8)


def furnace_yard(m, upgraded=False, phase=0.0):
    """Two brick furnaces shaped like bottles, and a heap of coal."""
    trim = "gold" if upgraded else "iron"
    for i, (x, y, k) in enumerate(((-20, 6, 1.0), (16, 0, 1.12))):
        place = translate(x, y, 0)
        r = 17 * k
        m.lathe(place, [(r * 1.08, 0), (r, 4), (r * 1.02, 15 * k), (r * 0.8, 26 * k), (r * 0.42, 38 * k), (r * 0.36, 50 * k), (r * 0.46, 52 * k)], "brick", detail=14, sharp=25)
        m.lathe(place @ translate(0, 0, 52 * k), [(r * 0.38, -0.4), (r * 0.38, 0.3)], "lava", detail=10)
        for row, w in enumerate((1.02, 1.03, 1.03, 0.9, 0.76, 0.59, 0.44, 0.4, 0.38)):
            m.ring(place @ translate(0, 0, (4.5 + 5.2 * row) * k), [(r * w - 0.5, -0.5), (r * w + 0.35, -0.4), (r * w + 0.35, 0.4), (r * w - 0.5, 0.5)], "rust", detail=14)
        for z, w in ((7, 1.03), (18 * k, 1.0)):
            m.ring(place @ translate(0, 0, z), [(r * w, -1.4), (r * w + 1.4, -1), (r * w + 1.4, 1), (r * w, 1.4)], trim, detail=14)
        window(m, place @ rotate(0, 0, 8 - 16 * i) @ translate(0, -r - 0.4, 1), 12, 13)
        for e in (-1, 1):
            m.blob(place @ rotate(0, 0, 8 - 16 * i) @ translate(e * 5, -r * 0.93, 20 * k), (2.4, 1.6, 1.8), "fire", detail=8)
        if upgraded:
            for e in (-1, 1):
                base = place @ Vector((e * r * 0.7, 0, 27 * k))
                m.tube([base, base + Vector((e * 8, 0, 5)), base + Vector((e * 9, 0, 16))], [3.4, 2.6, 0.3], "bone", sharp=180, detail=7)
        flames(m, place @ translate(0, 0, 52 * k), 5.5 if upgraded else 4, shifted(phase, 0.4 * i), 5, seed=60 + i)
    for i, (x, y, r) in enumerate(((42, -12, 9), (35, -17, 7), (48, -18, 6), (41, -14, 7))):
        m.rock(translate(x, y, 0 if i < 3 else 6), (r, r, r * 0.8), "coal", seed=160 + i, detail=9)
    box(m, translate(-44, -8, 0), (12, 14, 8), "wood")
    box(m, translate(-44, -8, 8), (10, 12, 1), "coal")


def slag_heap(m, phase=0.0):
    """Cooling waste of the furnaces, and a cart on rails."""
    del phase
    generator = np.random.default_rng(77)
    for i in range(60):
        a, r = generator.uniform(0, 2 * math.pi), generator.uniform(0, 1) ** 0.7
        size = generator.uniform(3.5, 7)
        m.rock(translate(26 * r * math.cos(a), 17 * r * math.sin(a), 21 * (1 - r) ** 0.85), (size, size, size * 0.8), "lava" if i % 9 == 0 else ("coal", "cliff")[i % 2], seed=300 + i, detail=8)
    for side in (-1, 1):
        m.limb(Vector((8, -18 + side * 3 - 6, 1)), Vector((44, -18 + side * 3 - 6, 1)), 0.9, 0.9, "iron")
    box(m, translate(33, -24, 4), (15, 10, 8), "rust", taper=1.2)
    box(m, translate(33, -24, 11), (14, 9, 2.4), "coal")
    for x in (28, 38):
        m.lathe(frame(x, -29, 3.4, rx=90), [(3.2, 0), (3.2, 1.6)], "iron", detail=10)


def market(m, phase=0.0):
    del phase
    canopy(m, translate(-26, 3, 0), (24, 16, 20), ("crimson", "bone"))
    canopy(m, translate(4, -3, 0), (26, 17, 21), ("gold", "coal"))
    canopy(m, translate(33, 4, 0), (22, 16, 19), ("crimson", "coal"))
    for x, y, top in ((-26, -2, "gold"), (4, -8, "bone"), (33, -1, "steel")):
        box(m, translate(x, y, 0), (19, 7, 8), "wood")
        for k in range(5):
            m.blob(translate(x - 7 + 3.5 * k, y - 0.6, 9), (1.8, 2.2, 1.7), top, detail=8)
    for x, y in ((-10, -12), (-14, -9), (20, -13)):
        m.lathe(translate(x, y, 0), [(2.8, 0), (3.6, 4), (2.8, 8)], "wood", detail=9)


def thieves_guild(m, phase=0.0):
    """A narrow crooked house with a purple light."""
    del phase
    lean = rotate(0, 4, 0)
    box(m, lean, (27, 22, 24), "wall", taper=0.95)
    box(m, lean @ translate(1, 0, 24), (32, 26, 16), "wood")
    gable(m, lean @ translate(1, 0, 40), (37, 31, 19), "coal")
    for x in (-13, -4.5, 4, 12.5):
        box(m, lean @ translate(1 + x, -13.4, 24), (2, 1.2, 16), "coal")
    window(m, lean @ translate(-2.5, -13.6, 27), 5, 9, "holy", pointed=False)
    window(m, lean @ translate(9, -13.6, 27), 5, 9, "holy", pointed=False)
    window(m, lean @ translate(-4, -11.4, 0), 9, 15, "dark")
    box(m, lean @ translate(12, -15, 21), (1.6, 9, 1.6), "iron")
    m.blob(lean @ translate(12, -19, 16), (2.6, 2.6, 3.4), "fire", detail=10)
    chimney(m, lean @ translate(11, 6, 44), 3.6, 17, "wall")


def tavern(m, phase=0.0):
    """A long house of dark beams with a mug on its sign."""
    box(m, translate(0, 0, 0), (54, 26, 17), "brown")
    for x in (-26, -13, 0, 13, 26):
        box(m, translate(x, -13.2, 0), (2.4, 1.2, 17), "coal")
    gable(m, translate(0, 0, 17), (62, 34, 18), "roof")
    window(m, translate(-6.5, -13.6, 0), 9, 13)
    for x in (-19.5, 6.5, 19.5):
        window(m, translate(x, -13.6, 5), 6.5, 7, "lava", pointed=False)
    chimney(m, translate(-20, 6, 20), 4.6, 24)
    smoke(m, translate(-20, 6, 45), 4, 22, phase, 14, seed=9)
    box(m, translate(33, -14, 0), (2.4, 2.4, 25), "wood")
    box(m, translate(38, -14, 23), (13, 2, 2), "wood")
    m.lathe(translate(40, -14, 11), [(4.2, 0), (4.6, 1), (4.0, 9), (4.4, 10)], "gold", detail=10)
    m.ring(frame(45, -14, 16, rx=90), [(2, -0.8), (3.4, -0.8), (3.4, 0.8), (2, 0.8)], "gold", detail=10)
    m.blob(translate(40, -14, 21.6), (4.2, 4.2, 2), "white", detail=10)


def well(m, phase=0.0):
    """A ring of stones under a claw which holds a chain."""
    del phase
    m.ring(translate(0, 0, 0), [(8.5, 0), (13, 0), (12.4, 10), (8.5, 10)], "wall", detail=12, sharp=20)
    m.lathe(translate(0, 0, 0), [(8.6, 0), (8.6, 7)], "lava", detail=12)
    for side in (-1, 1):
        base = Vector((side * 13, 2, 0))
        m.tube([base, base + Vector((side * 3, 0, 14)), base + Vector((-side * 3, 0, 28)), base + Vector((-side * 13, 0, 32))], [3, 2.6, 2.2, 1.2], "bone", sharp=180, detail=8)
    m.chain([Vector((0, 2, 32)), Vector((0, 2, 18))], 1.5, "steel")
    m.lathe(translate(0, 2, 10), [(3, 0), (4, 6)], "iron", detail=9)


def statue(m, phase=0.0):
    """A golden Tyrant who leans on his hammer."""
    del phase
    box(m, translate(0, 0, 0), (30, 22, 6), "wall")
    box(m, translate(0, 0, 6), (23, 16, 9), "obsidian", taper=0.92)
    base = translate(0, 0, 15)
    for side in (-1, 1):
        m.limb(base @ Vector((side * 5, 0, 1)), base @ Vector((side * 3.4, 0, 14)), 3.0, 3.6, "gold")
        m.limb(base @ Vector((side * 9, 0, 26)), base @ Vector((side * 9, -5, 18)), 2.8, 2.4, "gold")
        m.limb(base @ Vector((side * 9, -5, 18)), base @ Vector((side * 1, -8, 17)), 2.4, 2.0, "gold")
        m.blob(base @ translate(side * 8.6, 0, 27), (4, 4, 3.4), "gold", detail=12)
        horn = base @ Vector((side * 2.6, -0.5, 36))
        m.tube([horn, horn + Vector((side * 5, 0, 1)), horn + Vector((side * 6.5, 0, 7))], [1.8, 1.4, 0.2], "gold", sharp=180, detail=7)
    m.blob(base @ translate(0, 0, 21), (7.6, 5.4, 9), "gold", detail=16)
    m.blob(base @ translate(0, -0.8, 34), (3.8, 3.8, 4.6), "gold", detail=14)
    m.limb(base @ Vector((0, -8.5, 3)), base @ Vector((0, -8.5, 20)), 1.1, 1.1, "gold")
    box(m, base @ translate(0, -8.5, 0), (12, 6, 6), "gold")


# ---------------------------------------------------------------- Harbour


def bay(m, phase=0.0):
    """Dark water in the corner of the picture, where lava turns into steam."""
    move = 2 * math.pi * (0 if phase is None else phase)
    rows, columns = np.linspace(0, 1, 40), np.linspace(0, 1, 110)
    v, u = np.meshgrid(rows, columns, indexing="ij")
    left = -78 + 60 * v ** 1.6 + 8 * noise(np.stack([v * 5, v * 0], axis=-1), 51, 2)
    x, y = left + (95 - left) * u, -14 + 88 * v
    waves = 1.0 * np.sin(y / 3.4 + 0.6 * np.sin(x / 13) + move) + 0.7 * np.sin(x / 9 + y / 6 - move)
    m.grid(np.stack([x, y, 0.6 + waves], axis=-1), "sea", closed_u=False, sharp=180)
    generator = np.random.default_rng(52)
    for i in range(46):
        t = generator.uniform(0, 1)
        k = int(t * 39)
        size = generator.uniform(2.5, 5.5)
        spot = (left[k, 0], y[k, 0]) if i % 3 else (generator.uniform(left[-1, 0], 95), 74)
        m.rock(translate(spot[0] - 1, spot[1] + generator.uniform(-1, 2), 0), (size * 1.4, size, size), "cliff", seed=400 + i, detail=8)


def shipyard(m, phase=0.0):
    """A dock with a crane and a half-built ship."""
    del phase
    box(m, translate(28, 32, 0), (46, 26, 19), "wood")
    gable(m, translate(28, 32, 19), (52, 33, 15), "roof")
    window(m, translate(28, 18.6, 0), 20, 15, "dark", pointed=False)
    window(m, translate(11, 18.6, 7), 5, 7)
    for x in range(-2, 60, 9):
        for y in (0, 14):
            m.limb(Vector((x, y, -2)), Vector((x, y, 8)), 1.5, 1.5, "wood")
    for y in range(-1, 17, 4):
        box(m, translate(28, y, 6), (64, 3.4, 2), "brown")
    m.limb(Vector((-2, 14, 6)), Vector((-2, 14, 40)), 1.9, 1.5, "coal")
    m.limb(Vector((-2, 14, 38)), Vector((-20, 2, 45)), 1.5, 1.1, "coal")
    m.chain([Vector((-20, 2, 45)), Vector((-20, 2, 24))], 1.4, "steel")
    box(m, translate(-20, 2, 17), (8, 7, 7), "wood")


def boat(m, phase=0.0):
    """The ship which waits in the harbour."""
    rows = []
    for i in range(13):
        t = i / 12
        half = 8.5 * math.sin(math.pi * min(0.12 + 0.8 * t, 1)) ** 0.7
        top = 8 + 9 * abs(2 * t - 1) ** 2.2
        rows.append([(-27 + 54 * t, y * half * k, z) for y, z, k in ((1, top, 1), (1, 3, 0.8), (0, 0, 0), (-1, 3, 0.8), (-1, top, 1))])
    m.sheet(rows, "coal")
    deck = [[(-23 + 46 * i / 8, side * 7.5 * math.sin(math.pi * (0.14 + 0.74 * i / 8)) ** 0.7, 7.5) for side in (-1, 1)] for i in range(9)]
    m.sheet(deck, "wood")
    m.limb(Vector((1, 0, 5)), Vector((1, 0, 52)), 1.4, 0.9, "wood")
    m.limb(Vector((1, -13, 42)), Vector((1, 13, 42)), 0.9, 0.9, "wood")
    if phase is not None:
        wind = 7 * (1 + 0.16 * math.sin(2 * math.pi * phase))
        m.sheet([[(3 + wind * math.sin(math.pi * r / 8) + 4 * c, -5.2 * c, 42 - 3.2 * r) for c in np.linspace(-2.4, 2.4, 9)] for r in range(9)], "crimson")
    m.tube([Vector((24, 0, 15)), Vector((33, 0, 20)), Vector((35, 0, 28))], [2.4, 1.8, 0.2], "bone", sharp=180, detail=7)


# Everything is drawn in this order. Name: model, position of the middle of its bottom, whether it has moving parts, options.
BUILDINGS = {
    "wel2": (slag_heap, (238, 218), False, {}),
    "castle": (castle, (128, 134), True, {}),
    "captain": (captain, (284, 134), True, {}),
    "left_turret": (turret, (18, 143), True, {}),
    "right_turret": (turret, (238, 143), True, {}),
    "moat": (moat, (128, 149), True, {}),
    "dwelling3": (smoke_roost, (398, 121), True, {}),
    "tavern": (tavern, (440, 155), True, {}),
    **{f"mage_guild{i}": (mage_guild, (338, 170), True, {"level": i}) for i in range(1, 6)},
    "thieves_guild": (thieves_guild, (24, 189), False, {}),
    "marketplace": (market, (212, 184), False, {}),
    "dwelling6": (throne, (556, 176), True, {}),
    "upgrade6": (throne, (556, 176), True, {"upgraded": True}),
    "dwelling2": (chain_forge, (90, 198), True, {}),
    "upgrade2": (chain_forge, (90, 198), True, {"upgraded": True}),
    "special": (vent, (416, 217), True, {}),
    "dwelling1": (cinder_pit, (166, 226), True, {}),
    "dwelling4": (furnace_yard, (318, 220), True, {}),
    "upgrade4": (furnace_yard, (318, 220), True, {"upgraded": True}),
    "dwelling5": (magma_nest, (56, 245), False, {}),
    "well": (well, (376, 248), False, {}),
    "bay": (bay, (566, 247), True, {}),
    "shipyard": (shipyard, (566, 247), False, {}),
    "boat": (boat, (532, 247), True, {}),
    "statue": (statue, (266, 251), False, {}),
}

# Images of these buildings in the list of buildings have the same numbers as in the original towns.
ICONS = {
    0: "mage_guild3", 1: "thieves_guild", 2: "tavern", 3: "shipyard", 4: "well", 6: "castle", 7: "statue", 8: "left_turret", 9: "right_turret", 10: "marketplace",
    11: "wel2", 12: "moat", 13: "special", 15: "captain", 19: "dwelling1", 20: "dwelling2", 21: "dwelling3", 22: "dwelling4", 23: "dwelling5", 24: "dwelling6",
    25: "upgrade2", 27: "upgrade4", 29: "upgrade6",
}

# The part of the background which is behind buildings in the list: x and y.
# How much middle tones of buildings are darkened.
TONE = 1.5
ICON_SCENERY = (440, 62)


# ---------------------------------------------------------------- Adventure Map


def map_town(m, phase=None):
    """Forges behind a fence of black stakes. The gate is in the middle of the lower edge."""
    del phase
    for x, y, k in ((-44, 52, 1.0), (47, 46, 0.9)):
        place = translate(x, y, 0)
        m.lathe(place, [(17 * k, 0), (16.6 * k, 12 * k), (13 * k, 22 * k), (7 * k, 32 * k), (6 * k, 42 * k), (7.6 * k, 44 * k)], "brick", detail=14, sharp=25)
        for z, r in ((6, 17), (17, 15.6)):
            m.ring(place @ translate(0, 0, z * k), [(r * k, -1.4), (r * k + 1.4, -1), (r * k + 1.4, 1), (r * k, 1.4)], "iron", detail=14)
        window(m, place @ translate(0, -17 * k, 1), 12, 13)
        flames(m, place @ translate(0, 0, 43 * k), 5.5, 0.15, 5, seed=61)
    box(m, translate(0, 58, 0), (52, 30, 24), "wall")
    gable(m, translate(0, 58, 24), (58, 36, 19), "roof")
    for x in (-15, 15):
        window(m, translate(x, 42.6, 6), 8, 12)
    chimney(m, translate(-16, 66, 28), 5, 30)
    generator = np.random.default_rng(17)
    for i in range(22):
        x = -73.5 + 7 * i
        if abs(x) < 17:
            continue
        height = generator.uniform(17, 23)
        m.tube([Vector((x, 6, -1)), Vector((x, 6, height * 0.75)), Vector((x + generator.uniform(-1, 1), 6, height))], [3.2, 2.9, 0.3], "coal", sharp=180, detail=7)
    box(m, translate(-45, 6, 8), (62, 2, 2.6), "iron")
    box(m, translate(45, 6, 8), (62, 2, 2.6), "iron")
    for side in (-1, 1):
        box(m, translate(side * 17, 4, 0), (10, 10, 25), "obsidian", taper=0.85)
        brazier(m, translate(side * 17, 4, 24), 5.6, 0.3, seed=18 + side)


def map_castle(m, phase=None):
    """The black fortress with horns: simpler and with larger details than in the town."""
    del phase
    keep = translate(0, 46, 0)
    box(m, keep, (74, 34, 46), "wall", taper=0.92)
    merlons(m, keep, (69, 31, 46), "wall", step=11, height=5)
    box(m, keep @ translate(0, 0, 46), (30, 24, 24), "obsidian", taper=0.9)
    merlons(m, keep @ translate(0, 0, 46), (27, 22, 24), "wall", step=9, height=4)
    brazier(m, keep @ translate(0, 0, 69), 7.5, 0.1, seed=2)
    window(m, keep @ translate(0, -11.8, 52), 8, 13)
    for side in (-1, 1):
        base = keep @ Vector((side * 31, -4, 44))
        m.tube([base, base + Vector((side * 11, 0, 6)), base + Vector((side * 15, 0, 17)), base + Vector((side * 8, 0, 29))], [6, 5.2, 3.8, 0.4], "bone", sharp=180, detail=9)
        window(m, keep @ translate(side * 21, -16.4, 25), 8, 14)
        tower(m, translate(side * 65, 12, 0), 12.5, 41, "wall", teeth=8)
        window(m, translate(side * 65, -0.2, 19), 6.5, 13)
        spike(m, Vector((side * 65, 12, 41)), Vector((side * 65, 12, 66)), 11.5, "roof", 10)
        box(m, translate(side * 38, 10, 0), (46, 12, 22), "wall")
        merlons(m, translate(side * 38, 10, 0), (46, 12, 22), "wall", step=10, height=5)
        banner(m, translate(side * 36, 3.6, 19), 10, 15)
        box(m, translate(side * 16, 7, 0), (10, 15, 33), "wall", taper=0.9)
        spike(m, Vector((side * 16, 7, 33)), Vector((side * 16, 7, 44)), 5, "bone")
    box(m, translate(0, 8, 0), (28, 13, 29), "obsidian")
    window(m, translate(0, 1, 0), 20, 23, "lava")
    for i in range(3):
        spike(m, Vector(((i - 1) * 5.6, -0.6, 21 - abs(i - 1) * 3)), Vector(((i - 1) * 5.6, -0.6, 11)), 2.6, "bone", 6)
