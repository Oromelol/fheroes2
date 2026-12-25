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

"""Town of the Duskmarch: horse lords live between the ruins of their old kingdom. In this town red cloth means an upgrade."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

import moorhorn
import outrider
from horse import HORSE_STAND, horse
from studio import Model, frame, rotate, translate
from town import (
    HEIGHT, WIDTH, arch, bones, box, canopy, chimney, flames, gable, ground, insert, merlons, mountain, noise, over_sky, ramp, smoke, spike, standing, tent, thatched, tower, window,
)

SKY = [35, 151, 150, 149, 148, 147, 146, 145, 144, 143, 142, 141, 140, 139, 138, 137, 136, 135, 134, 133]
MOON = (232, 38, 19)


def sky():
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(float)
    points = np.stack([x / 170, y / 26], axis=-1)
    clouds = noise(points + noise(points * 0.6, 65)[..., None] * 0.7, 66, 5)
    glow = np.exp(-(((x - 420) / 330) ** 2)) * 0.32 * np.clip(y / 90, 0, 1)
    distance = np.hypot(x - MOON[0], y - MOON[1])
    halo = 0.22 * np.exp(-np.clip(distance - MOON[2], 0, None) / 24)
    value = 0.12 + 0.42 * np.clip(y / 105, 0, 1) ** 1.3 + glow + halo - np.clip(clouds, 0, 1) * 0.55
    picture = ramp(np.clip(value, 0, 1), SKY)
    # Stars and the moon.
    generator = np.random.default_rng(67)
    for _ in range(90):
        sx, sy = generator.integers(0, WIDTH), generator.integers(0, 60)
        if clouds[sy, sx] < 0.05 and distance[sy, sx] > MOON[2] + 8:
            picture[sy, sx] = (133, 136, 11)[generator.integers(0, 3)]
    face = 0.74 + 0.5 * noise(np.stack([x / 9, y / 9], axis=-1), 68, 3) - 0.3 * np.clip((x - MOON[0] - 4) / MOON[2], 0, 1)
    moon = ramp(np.clip(face, 0, 1), [19, 17, 16, 15, 14, 13, 12, 11, 10, 10])
    veil = np.clip(clouds, 0, 1) < 0.34
    return np.where((distance < MOON[2]) & veil, moon, picture)


def road(y):
    """The middle of the old road, for every distance from the front edge."""
    return 6 + 40 * np.sin(y / 60) * np.clip((262 - y) / 90, 0, 1)


def level(x, y):
    return 9 * noise(np.stack(np.broadcast_arrays(x, y), axis=-1) / 80 + 13, 71, 5)


def landscape():
    m = Model()
    rows, columns = np.linspace(-14, 420, 260), np.linspace(-345, 345, 420)
    y, x = np.meshgrid(rows, columns, indexing="ij")
    points = np.stack([x, y], axis=-1)
    height = level(x, y) + 1.0 * noise(points / 6, 72, 2)
    height += np.clip((y - 320) / 70, 0, 1) * 20 * (1 + noise(points / 40, 74))
    # Patches of heather and dry grass. Their edges are not smooth.
    plants = noise(points / 60 + 5, 75, 4) + 0.07 * noise(points / 4, 76, 2)
    surface = np.stack([x, y, height], axis=-1).reshape(-1, 3)
    faces = {"moor": [], "heather": [], "dry grass": []}
    for i in range(259):
        for j in range(419):
            value = plants[i, j]
            on_road = abs(x[i, j] - road(y[i, j])) < 9 + 4 * plants[i, j] and y[i, j] < 262
            kind = "dry grass" if on_road or value < -0.42 else "heather" if value > 0.2 else "moor"
            faces[kind].append((i * 420 + j, i * 420 + j + 1, i * 420 + j + 421, i * 420 + j + 420))
    for kind, items in faces.items():
        m.add(surface, items, kind, sharp=60)

    generator = np.random.default_rng(77)
    for i in range(520):
        px, py = generator.uniform(-330, 330), generator.uniform(0, 350)
        near = abs(px - road(py)) < 12
        z = float(level(px, py))
        size = generator.uniform(1.0, 2.8)
        if i % 5 == 0 or near:
            m.rock(translate(px, py, z), (size * 1.5, size * 1.3, size * (0.6 if near else 1.1)), "menhir", seed=i, detail=8)
        elif i % 5 < 3:
            for k in range(4):
                m.limb(Vector((px, py, z - 1)), Vector((px + (k - 1.5) * 1.6, py, z + 3 + size)), 0.5, 0.25, "dry grass")
        else:
            m.blob(translate(px, py, z), (size * 1.6, size * 1.2, size), ("violet", "heather")[i % 2], detail=7)
    # Graves of old kings and the last walls of their houses.
    for i, (px, py, h) in enumerate(((-250, 290, 26), (-232, 300, 34), (-210, 292, 22), (255, 296, 30), (276, 288, 22), (-60, 308, 28), (-40, 314, 20), (128, 310, 24), (312, 210, 18), (-316, 190, 17))):
        standing(m, translate(px, py, float(level(px, py)) - 2) @ rotate(0, (i % 3 - 1) * 7, 20 * i), (5, 4), h, "menhir", seed=i)
    for i in range(70):
        px, py = generator.uniform(-335, 335), generator.uniform(322, 395)
        z = 6 + np.clip((py - 320) / 70, 0, 1) * 18
        size = generator.uniform(6, 11)
        if i % 5 == 0:
            dead_tree(m, translate(px, py, z), size * 2.6, i)
        else:
            m.lathe(translate(px, py, z), [(size * 0.6, 0), (size * 0.32, size * 1.1), (0.2, size * 2.5)], "dark tree", detail=8)
    for i, (px, h, w) in enumerate(((-335, 44, 90), (-230, 34, 96), (-120, 40, 90), (-20, 30, 100), (90, 42, 96), (190, 32, 90), (290, 48, 94))):
        mountain(m, translate(px, 425, -4), w, h, i + 60, top=0.12, material="dusk hill")

    camp = translate(*ground(322, 128))
    tent(m, camp, (38, 34, 25), "canvas")
    flames(m, camp @ translate(33, -8, 0), 5, 0.2, 5, seed=2)
    bones(m, camp @ translate(-30, -12, 0), 6, 3, seed=5)
    return m


def dead_tree(m, place, height, seed=0):
    generator = np.random.default_rng(seed)
    top = Vector((height * 0.12, 0, height * 0.62))
    m.tube([place @ Vector((0, 0, -2)), place @ Vector((-height * 0.04, 0, height * 0.3)), place @ top], [height * 0.09, height * 0.06, height * 0.035], "bark", sharp=60, detail=7)
    for i in range(6):
        side = -1 if i % 2 else 1
        start = Vector((height * 0.02, 0, height * (0.28 + 0.07 * i)))
        middle = start + Vector((side * height * generator.uniform(0.14, 0.24), 0, height * 0.1))
        end = middle + Vector((side * height * generator.uniform(0.02, 0.14), 0, height * generator.uniform(0.12, 0.24)))
        m.tube([place @ start, place @ middle, place @ end], [height * 0.032, height * 0.022, 0.15], "bark", sharp=60, detail=6)


def background():
    return over_sky(sky(), landscape())


# ---------------------------------------------------------------- Parts of buildings


def swing(phase, start=0.0):
    """A value from -1 to 1 which returns to its start at the end of the cycle."""
    return math.sin(2 * math.pi * ((0 if phase is None else phase) + start))


def lamp(m, place, size, phase=0.0, light="pane"):
    """A lantern: a cage with a light inside. The frame is in the middle of its bottom."""
    m.lathe(place, [(size * 0.75, 0), (size * 0.75, size * 0.25)], "iron", detail=8)
    m.lathe(place @ translate(0, 0, size * 1.7), [(size * 0.95, 0), (size * 0.3, size * 0.7), (0.2, size * 1.1)], "iron", detail=8)
    pulse = 1 if phase is None else 1 + 0.07 * swing(phase, size * 0.13)
    m.lathe(place, [(size * 0.55 * pulse, size * 0.25), (size * 0.66 * pulse, size), (size * 0.55 * pulse, size * 1.7)], light, detail=10)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c = Vector((size * 0.74 * math.cos(a), size * 0.74 * math.sin(a), 0))
        m.limb(place @ c, place @ (c + Vector((0, 0, size * 1.8))), size * 0.09, size * 0.09, "iron")


def flag(m, place, width, height, material, phase=0.0, pole=True):
    """A flag on a pole. It blows to the right."""
    if pole:
        m.limb(place @ Vector((0, 0, 0)), place @ Vector((0, 0, height * 2.6)), 0.9, 0.7, "wood")
    if phase is None:
        return
    count = 9
    rows = [[(width * k / (count - 1), 1.7 * swing(phase, -k * 0.13) * k / count, height * (2.55 - r / 5) - 0.12 * k) for k in range(count)] for r in range(6)]
    m.sheet(m.place(place, np.array(rows)), material)


def horse_heads(m, place, length, height, material="wood"):
    """Two carved heads of horses at the ends of a ridge along X."""
    for side in (-1, 1):
        neck = [Vector((side * length / 2, 0, height)), Vector((side * (length / 2 + 5), 0, height + 8)), Vector((side * (length / 2 + 6), 0, height + 14))]
        m.tube([place @ p for p in neck], [3, 2.6, 2.3], material, sharp=60, detail=8)
        m.tube([place @ neck[2], place @ (neck[2] + Vector((side * 5, 0, -0.5))), place @ (neck[2] + Vector((side * 8.5, 0, -3)))], [2.5, 2.1, 1.4], material, sharp=60, detail=8)
        spike(m, place @ (neck[2] + Vector((0, 0, 1))), place @ (neck[2] + Vector((-side * 1, 0, 6))), 1.1, material)


def broken_wall(m, place, width, depth, height, material="old wall", seed=0, drop=0.35):
    """A wall whose top has fallen down."""
    generator = np.random.default_rng(seed)
    count = max(int(width / 6), 2)
    tops = height * (1 - drop * np.abs(generator.uniform(0, 1, count)))
    for i in range(count):
        x = (i + 0.5) / count * width - width / 2
        box(m, place @ translate(x, 0, 0), (width / count + 0.2, depth, tops[i]), material)
        if i % 3 == 0:
            m.rock(place @ translate(x, -depth * 0.7, 0), (3.4, 2.6, 2.4), material, seed=seed + i, detail=8)


# ---------------------------------------------------------------- Buildings


def castle(m, phase=0.0):
    """The hall of the horse lords stands inside the broken walls of the old fortress."""
    keep = translate(0, 46, 0)
    # What is left of the old fortress.
    for side, height in ((-1, 92), (1, 66)):
        base = keep @ translate(side * 62, 10, 0)
        m.lathe(base, [(17, 0), (14, 14), (13, height - 8), (15, height - 4)], "old wall", sharp=25, detail=12)
        for i in range(9):
            a = 2 * math.pi * i / 9
            box(m, base @ frame(math.cos(a) * 12.4, math.sin(a) * 12.4, height - 5, rz=math.degrees(a)), (4, 8.6, 7 + 9 * abs(math.sin(1.7 * i + side))), "old wall", taper=0.9)
        window(m, base @ translate(0, -14, height * 0.55), 5, 13, "dark")
        window(m, base @ translate(0, -14.4, height * 0.25), 5, 12, "pane")
    broken_wall(m, keep @ translate(0, 20, 0), 100, 9, 70, seed=80, drop=0.5)
    # The hall.
    box(m, keep, (88, 38, 34), "wood")
    for i in range(9):
        box(m, keep @ translate(-42 + 10.5 * i, -19.4, 0), (2.6, 1.6, 34), "bark")
    for i in range(4):
        window(m, keep @ translate(-31.5 + 21 * i, -19.8, 16), 7, 13, "pane")
    thatched(m, keep @ translate(0, 0, 33), (98, 52, 38), seed=81)
    horse_heads(m, keep, 98, 72, "gold")
    box(m, keep @ translate(0, -19, 0), (30, 18, 34), "wood")
    gable_front(m, keep @ translate(0, -20, 33), 38, 22, 27)
    m.lathe(keep @ frame(0, -30.6, 42, rx=90), [(6, 0), (6, 1.4)], "gold", detail=18)
    m.lathe(keep @ frame(0, -31.6, 42, rx=90), [(4.4, 0), (4.4, 1.2)], "pane", detail=18)
    smoke(m, keep @ translate(20, 0, 70), 4.5, 24, phase, 14, seed=82, drift=0.8)
    # The wall: old stones, and new stakes where they are missing.
    wall = translate(0, -8, 0)
    for side in (-1, 1):
        box(m, wall @ translate(side * 46, 0, 0), (44, 13, 29), "old wall")
        merlons(m, wall @ translate(side * 46, 0, 0), (44, 13, 29), "old wall", step=8)
        broken_wall(m, wall @ translate(side * 101, 0, 0), 34, 13, 28, seed=84 + side, drop=0.3)
        for i in range(5):
            x = side * (70.5 + 3.8 * i)
            m.tube([wall @ Vector((x, -3, -1)), wall @ Vector((x, -3, 24)), wall @ Vector((x, -3, 31 + (i % 2) * 2))], [2.2, 2.1, 0.2], "wood", sharp=180, detail=7)
        box(m, wall @ translate(side * 78, -5.6, 12), (19, 1.2, 2.4), "bark")
        for k in range(2):
            arch(m, wall @ translate(side * (37 + 19 * k), -6.8, 0), 10, 18, "menhir")
        tower(m, wall @ translate(side * 21, -4, 0), 8.5, 40, "old wall", band=None)
        lamp(m, wall @ translate(side * 21, -4, 40), 5, phase)
    box(m, wall, (36, 16, 34), "old wall")
    arch(m, wall @ translate(0, -8.4, 0), 24, 27, "menhir", "wood")
    for x in (-6, 0, 6):
        m.limb(wall @ Vector((x, -10, 0)), wall @ Vector((x, -10, 24 - abs(x) * 0.5)), 0.8, 0.8, "iron")
    for z in (8, 16):
        m.limb(wall @ Vector((-10, -10, z)), wall @ Vector((10, -10, z)), 0.8, 0.8, "iron")


def gable_front(m, place, width, depth, height, material="thatch"):
    """A roof with its ridge along Y, open at the front."""
    x, y = width / 2, depth / 2
    generator = np.random.default_rng(int(width))
    for side in (-1, 1):
        rows = [[(side * x * (1 - t), -y + depth * j / 8 - (2 if j == 0 else 0), height * t + 1.2 + 0.5 * generator.normal()) for j in range(9)] for t in np.linspace(0, 1, 9)]
        m.sheet(m.place(place, np.array(rows)), material)
        m.limb(place @ Vector((side * x * 1.05, -y - 2, -1)), place @ Vector((-side * x * 0.2, -y - 2, height * 1.22)), 1.1, 1.0, "wood")
    m.add(m.place(place, np.array([(-x + 2, -y, 0), (x - 2, -y, 0), (0, -y, height)])), [(0, 1, 2)], "wood", sharp=20)
    m.limb(place @ Vector((0, -y, height + 1)), place @ Vector((0, y, height + 1)), 1.6, 1.6, material)


def turret(m, phase=0.0):
    """The stump of an old tower with a new watch house of wood on it."""
    m.lathe(translate(0, 0, 0), [(17, 0), (14, 7), (13, 42), (14, 46)], "old wall", sharp=25, detail=11)
    for i in range(9):
        a = 2 * math.pi * i / 9
        box(m, frame(math.cos(a) * 12, math.sin(a) * 12, 45, rz=math.degrees(a)), (4, 8, 4 + 5 * abs(math.sin(2.1 * i))), "old wall")
    window(m, translate(0, -13.6, 22), 5, 13, "dark")
    for x in (-8, 8):
        for y in (-7, 7):
            m.limb(Vector((x, y, 44)), Vector((x, y, 68)), 1.3, 1.3, "wood")
    box(m, translate(0, 0, 50), (22, 19, 5), "wood")
    lamp(m, translate(0, -2, 55), 5, phase)
    m.lathe(translate(0, 0, 67), [(17, 0), (8, 9), (0.6, 21)], "thatch", detail=12)


def mage_guild(m, level=1, phase=0.0):  # pylint: disable=redefined-outer-name
    """Every level is a circle of standing stones on the top of the lower one. A pale light goes through all of them."""
    m.lathe(translate(0, 0, 0), [(36, 0), (34, 4), (29, 4.6), (28, 8)], "granite", detail=13, sharp=20)
    z = 8.0
    for i in range(level):
        radius = 23 - 2.3 * i
        for k in range(7):
            a = 2 * math.pi * (k + 0.5 * (i % 2)) / 7
            standing(m, frame(radius * math.cos(a), radius * 0.92 * math.sin(a), z, rz=math.degrees(a) + 90), (3.9 - 0.2 * i, 2.7), 17, "menhir" if (k + i) % 3 else "basalt", seed=90 + 7 * i + k)
        m.lathe(translate(0, 0, z + 15), [(radius * 1.16, 0), (radius * 1.2, 1.6), (radius * 1.12, 4), (radius * 0.9, 4.4)], "granite", detail=13, sharp=20)
        size = radius * 0.4
        m.lathe(translate(0, 0, z), [(size, 0), (size * 0.8, 8), (size, 15)], "blue flame", detail=12)
        z += 19
    if phase is None:
        return
    for i in range(6):
        a = 2 * math.pi * i / 6
        height = (12 + 1.6 * level) * (1 + 0.2 * swing(phase, i / 3))
        r = 6 - 0.4 * level
        m.tube([Vector((r * math.cos(a), r * math.sin(a), z)), Vector((r * 1.2 * math.cos(a), r * 1.2 * math.sin(a), z + height * 0.4)), Vector((2 * swing(phase, i / 6), 0, z + height))], [3, 3.2, 0.3], "white fire", sharp=180, detail=8)


def royal_cairn(m, upgraded=False, phase=0.0):
    """The grave of the stone kings: a hill with a crown of standing stones."""
    rows, columns = np.linspace(0, 1, 26), np.linspace(0, 2 * math.pi, 90, endpoint=False)
    t, a = np.meshgrid(rows, columns, indexing="ij")
    bumps = noise(np.stack([3 * np.cos(a) + 4, 3 * np.sin(a) + 2 * t], axis=-1), 95, 4)
    radius = (1 - t) * 84 * (1 + 0.1 * bumps)
    height = 62 * np.sin(np.pi / 2 * t ** 0.8) + 3 * bumps
    m.grid(np.stack([radius * np.cos(a), 0.66 * radius * np.sin(a), height], axis=-1), "moor", sharp=60)
    generator = np.random.default_rng(96)
    for i in range(70):
        b, r = generator.uniform(math.pi, 2 * math.pi), generator.uniform(0.2, 0.98)
        z = 62 * math.sin(math.pi / 2 * (1 - r) ** 0.8)
        size = generator.uniform(2, 5)
        m.rock(translate(84 * r * math.cos(b), 55 * r * math.sin(b), z), (size * 1.4, size, size), ("menhir", "heather", "basalt")[i % 3], seed=960 + i, detail=8)
    # A crown of stones.
    for k in range(9):
        b = 2 * math.pi * (k + 0.5) / 9
        c = Vector((27 * math.cos(b), 17 * math.sin(b), 56))
        h = 38 + 10 * math.sin(b) + 5 * (k % 2)
        standing(m, translate(*c) @ rotate(0, 6 * math.cos(b), math.degrees(b) + 90), (6, 4), h, "menhir" if k % 2 else "basalt", seed=970 + k)
        if upgraded:
            m.ring(translate(*c) @ rotate(0, 6 * math.cos(b), 0) @ translate(0, 0, h * 0.7), [(5.6, -1.6), (7, -1.2), (7, 1.2), (5.6, 1.6)], "gold", squash=0.85, detail=12)
    # The door.
    door = translate(0, -52, 0)
    for side in (-1, 1):
        standing(m, door @ translate(side * 15, 0, 0), (6.5, 6), 34, "menhir", seed=980 + side)
        standing(m, door @ translate(side * 29, -2, 0), (5.5, 5), 23, "basalt", seed=985 + side)
        m.lathe(door @ translate(side * 17, -11, 0), [(4, 0), (3, 3), (3, 8), (5.4, 11)], "iron", detail=9)
        flames(m, door @ translate(side * 17, -11, 11), 5.5, None if phase is None else phase + 0.3 * side, 5, seed=99 + side) if upgraded else ghost_fire(m, door @ translate(side * 17, -11, 10), 5, phase, side)
    m.rock(door @ translate(0, -1, 37), (25, 7, 6), "menhir", seed=988, rough=0.08, square=(0.4, 0.5), detail=14)
    box(m, door @ translate(0, 3, 0), (22, 4, 32), "dark")
    window(m, door @ translate(0, -0.5, 0), 16, 29, "white fire" if upgraded else "blue flame", pointed=False)
    for i in range(4):
        box(m, door @ translate(0, -7 - 5.5 * i, -1), (28 + 4 * i, 7, 7 - 1.6 * i), "old wall")
    if upgraded:
        for side in (-1, 1):
            hanging(m, door @ translate(side * 15, -7.4, 33), 8, 24, "crimson")
        for k in range(5):
            spike(m, door @ Vector((-12 + 6 * k, -2, 42)), door @ Vector((-13 + 6.5 * k, -2, 56 - 3 * abs(k - 2))), 2.6, "gold")
        box(m, door @ translate(0, -2, 41), (31, 5, 4), "gold")


def ghost_fire(m, place, size, phase, seed=0):
    if phase is None:
        return
    for i in range(5):
        a = 2 * math.pi * i / 5
        height = size * 2 * (1 + 0.25 * swing(phase, i * 0.37 + seed * 0.2))
        m.tube([place @ Vector((size * 0.3 * math.cos(a), size * 0.3 * math.sin(a), 0)), place @ Vector((size * 0.4 * math.cos(a), size * 0.4 * math.sin(a), height * 0.4)), place @ Vector((size * 0.2 * swing(phase, i / 5), 0, height))], [size * 0.32, size * 0.36, 0.2], "blue flame", sharp=180, detail=7)


def hanging(m, place, width, height, material):
    """Long cloth in folds. The frame is in the middle of its top edge, it looks along -Y."""
    rows = [[(width * (k / 8 - 0.5), -0.9 * math.sin(k * 1.9), -height * r / 6 + (1.4 * abs(k - 4) * 0.5 if r == 6 else 0)) for k in range(9)] for r in range(7)]
    m.sheet(m.place(place, np.array(rows)), material)
    m.limb(place @ Vector((-width / 2 - 1.5, 0, 0)), place @ Vector((width / 2 + 1.5, 0, 0)), 1.1, 1.1, "wood")


def muster_hall(m, upgraded=False, phase=0.0):
    """A long house with shields on its walls, where riders come together."""
    box(m, translate(0, 0, 0), (92, 32, 20), "wood")
    for i in range(11):
        box(m, translate(-45 + 9 * i, -16.4, 0), (2.2, 1.4, 20), "bark")
    thatched(m, translate(0, 0, 19), (106, 46, 32), seed=101)
    horse_heads(m, translate(0, 0, 0), 106, 53, "gold" if upgraded else "wood")
    arch(m, translate(0, -17, 0), 13, 17, "wood", "pane")
    for i, x in enumerate((-36, -22.5, 22.5, 36)):
        place = frame(x, -17.6, 11, rx=90)
        cloth = ("crimson", "gold") if upgraded else ("blue", "bone")
        m.lathe(place, [(5.6, 0), (4.6, 1.8), (0.4, 2.4)], cloth[i % 2], detail=16)
        m.ring(place, [(5, -0.4), (6.3, -0.2), (6.3, 1.2), (5, 1.6)], "steel", detail=16)
        m.blob(place @ translate(0, 0, 2.4), (1.7, 1.7, 1.6), "steel", detail=9)
    smoke(m, translate(-18, 0, 50), 4.4, 24, phase, 14, seed=103, drift=0.8)
    for side in (-1, 1):
        flag(m, translate(side * 14, -26, 0), 14, 12, "crimson" if upgraded else "blue", None if phase is None else phase + 0.3 * side)
    if upgraded:
        for x in (-29, 29):
            box(m, translate(x, -14, 18), (17, 14, 13), "wood")
            gable_front(m, translate(x, -14, 30), 23, 18, 17)
            window(m, translate(x, -21.6, 20), 7, 10, "pane")


def camp(m, upgraded=False, phase=0.0):
    """Round tents of the Outriders around a fire."""
    cloth = "crimson" if upgraded else "canvas"
    trim = "gold" if upgraded else "leather"
    for i, (x, y, r) in enumerate(((-32, 12, 17), (30, 14, 18), (2, 24, 15))):
        place = translate(x, y, 0)
        m.lathe(place, [(r, 0), (r, 13), (r * 0.62, 21), (r * 0.16, 26), (r * 0.16, 28)], cloth if i < 2 or not upgraded else "canvas", detail=18, sharp=30)
        m.ring(place @ translate(0, 0, 13), [(r - 0.6, -1.3), (r + 1.2, -1.1), (r + 1.2, 1.1), (r - 0.6, 1.3)], trim, detail=18)
        for k in range(9):
            a = 2 * math.pi * k / 9
            m.tube([place @ Vector((r * c * math.cos(a), r * c * math.sin(a), z + 0.7)) for c, z in ((1.0, 13), (0.62, 21), (0.16, 26))], 0.7, trim, detail=5)
        door = place @ rotate(0, 0, (24, -24, 0)[i])
        window(m, door @ translate(0, -r - 0.6, 0), 8, 14, "dark")
        for k in (-1, 1, 0):
            m.limb(place @ Vector((0, 0, 26)), place @ Vector((k * 3, -1, 33)), 0.7, 0.6, "wood")
    flames(m, translate(0, -9, 1), 6.5, phase, 7, seed=105)
    for i in range(8):
        a = 2 * math.pi * i / 8
        m.rock(translate(8 * math.cos(a), -9 + 6 * math.sin(a), 0), (2.4, 2, 2), "menhir", seed=1050 + i, detail=8)
    for k in range(3):
        a = 2.1 * k
        m.limb(Vector((6 * math.cos(a), -9 + 5 * math.sin(a), 0)), Vector((0, -9, 13)), 0.8, 0.6, "wood")
    # Weapons in a rack.
    for x in (47, 61):
        m.limb(Vector((x, -10, 0)), Vector((x, -10, 12)), 1, 1, "wood")
    m.limb(Vector((46, -10, 11)), Vector((62, -10, 11)), 0.9, 0.9, "wood")
    for x in (50, 54, 58):
        m.limb(Vector((x - 1, -14, 0)), Vector((x, -9, 24)), 0.7, 0.6, "leather")
        spike(m, Vector((x, -9, 23)), Vector((x + 0.3, -8, 31)), 1.5, "steel")
    flag(m, translate(-55, -2, 0), 16, 12, "crimson" if upgraded else "blue", phase)
    if upgraded:
        flag(m, translate(12, 8, 0), 16, 13, "crimson", None if phase is None else phase + 0.4)


def moor_pen(m, phase=0.0):
    """A strong fence, hay, and a Moorhorn who is not happy with it."""
    del phase
    for i in range(20):
        a = 2 * math.pi * i / 20
        x, y = 49 * math.cos(a), 27 * math.sin(a)
        if i in (14, 15):
            continue
        m.tube([Vector((x, y, -1)), Vector((x, y, 11)), Vector((x * 1.01, y, 15))], [2, 1.9, 0.3], "wood", sharp=180, detail=7)
        if i != 13:
            b = 2 * math.pi * (i + 1) / 20
            for z in (5, 10):
                m.limb(Vector((x, y, z)), Vector((49 * math.cos(b), 27 * math.sin(b), z)), 1.1, 1.1, "wood")
    beast = moorhorn.model({"yaw": 0})
    insert(m, beast, translate(-8, 0, 0) @ Matrix.Scale(0.62, 4) @ rotate(0, 0, -30))
    # Hay.
    m.lathe(translate(30, 8, 0), [(13, 0), (14, 8), (9, 19), (1, 26)], "thatch", detail=12, sharp=30)
    m.limb(Vector((30, 8, 20)), Vector((30, 8, 33)), 0.9, 0.8, "wood")
    # The gate has horns.
    for x in (-15, 1):
        m.limb(Vector((x, -27, 0)), Vector((x, -27, 25)), 1.9, 1.7, "bark")
    m.limb(Vector((-18, -27, 25)), Vector((4, -27, 25)), 1.8, 1.8, "bark")
    for side in (-1, 1):
        base = Vector((-7 + side * 3, -28, 27))
        m.tube([base, base + Vector((side * 8, 0, 1)), base + Vector((side * 12, 0, 8)), base + Vector((side * 8, 0, 15))], [2.6, 2.3, 1.5, 0.2], "horn", sharp=180, detail=8)
    m.blob(translate(-7, -28.6, 27), (3.4, 2.6, 4), "bone", detail=12)


def chapel(m, upgraded=False, phase=0.0):
    """A chapel without a roof where the wraiths pray. A pale light is behind its window."""
    front = translate(0, -8, 0)
    box(m, translate(0, 18, 0), (40, 42, 30), "old wall")
    box(m, translate(0, 18, 30), (34, 36, 0.8), "dark")
    broken_wall(m, translate(0, 39, 0), 40, 5, 46, seed=111, drop=0.4)
    for side in (-1, 1):
        for k in range(3):
            box(m, translate(side * 21.5, 4 + 14 * k, 0), (6, 4, 30), "old wall", taper=0.6)
    if upgraded:
        rows = [[(side * 23, y, 29), (0, y, 53)] for side in (-1,) for y in np.linspace(-9, 40, 5)]
        m.sheet(rows, "slate")
        m.sheet([[(23, y, 29), (0, y, 53)] for y in np.linspace(-9, 40, 5)], "slate")
    # The front wall with a pointed top.
    outline = [(-22, 0), (22, 0), (22, 32), (0, 60), (-22, 32)]
    m.plate(front, outline, 6, "old wall", sharp=20)
    rose = front @ frame(0, -4, 36, rx=90)
    m.lathe(rose, [(8.6, 0), (8.6, 0.8)], "white fire" if upgraded else "blue flame", detail=20)
    m.ring(rose, [(8, -1), (10.6, -0.6), (10.6, 1.4), (8, 1.8)], "gold" if upgraded else "menhir", detail=20)
    for k in range(4):
        m.limb(rose @ Vector((8 * math.cos(k * math.pi / 4), 8 * math.sin(k * math.pi / 4), 1.4)), rose @ Vector((-8 * math.cos(k * math.pi / 4), -8 * math.sin(k * math.pi / 4), 1.4)), 0.6, 0.6, "iron")
    arch(m, front @ translate(0, -3.6, 0), 13, 21, "menhir", "dark")
    for side in (-1, 1):
        height = 58 if upgraded or side < 0 else 41
        box(m, front @ translate(side * 24, 0, 0), (9, 9, height), "old wall", taper=0.85)
        if upgraded or side < 0:
            m.lathe(front @ translate(side * 24, 0, height), [(6.4, 0), (3, 10), (0.3, 27)], "slate", detail=8, sharp=20)
        if upgraded:
            hanging(m, front @ translate(side * 14, -4.4, 27), 7, 24, "crimson")
            m.ring(front @ translate(side * 24, 0, height), [(5, -1.4), (6.8, -1), (6.8, 1), (5, 1.4)], "gold", detail=12)
    for i in range(3):
        standing(m, translate((-44, 41, 53)[i], (-12, -14, -4)[i], 0) @ rotate(0, (-6, 5, -4)[i], 0), (4, 1.8), 13, "menhir", seed=1110 + i)
    if phase is None:
        return
    # Mist and lights which fly around.
    for i in range(6 if upgraded else 4):
        b = 2 * math.pi * (phase + i / (6 if upgraded else 4))
        z = 16 + 14 * math.sin(2 * b + i)
        c = Vector((37 * math.cos(b), -13 + 6 * math.sin(b), z))
        m.tube([c, c + Vector((5 * math.sin(b), 0, 2)), c + Vector((11 * math.sin(b), 0, 5))], [2.7, 1.8, 0.2], "white fire" if upgraded else "blue flame", sharp=180, detail=8)


def lamp_house(m, phase=0.0):
    """A narrow house which carries a lamp as large as a man."""
    box(m, translate(0, 0, 0), (26, 22, 22), "old wall")
    box(m, translate(0, 0, 22), (31, 27, 17), "wood")
    for x in (-15, -5, 5, 15):
        box(m, translate(x, -13.8, 22), (2, 1.2, 17), "bark")
    window(m, translate(-10, -14, 26), 5, 8, "pane", pointed=False)
    window(m, translate(10, -14, 26), 5, 8, "pane", pointed=False)
    arch(m, translate(-3, -11.4, 0), 9, 15, "menhir", "wood")
    m.lathe(translate(0, 0, 39), [(22, 0), (9, 11), (7, 13)], "violet", detail=4, sharp=20)
    lamp(m, translate(0, 0, 52), 10, phase)
    for side in (-1, 1):
        m.limb(Vector((side * 15, -8, 36)), Vector((side * 24, -8, 37)), 0.9, 0.8, "iron")
        m.limb(Vector((side * 23, -8, 37)), Vector((side * 23, -8, 33)), 0.5, 0.5, "iron")
        lamp(m, translate(side * 23, -8, 23), 3.8, phase)
    for x, y, z in ((14, -16, 0), (19, -13, 0)):
        lamp(m, translate(x, y, z), 3, phase)


def lamp_market(m, phase=0.0):
    """Lamps for sale hang on ropes between poles."""
    poles = [Vector((-34, -4, 0)), Vector((-11, 6, 0)), Vector((12, -5, 0)), Vector((35, 5, 0))]
    for p in poles:
        m.limb(p, p + Vector((0, 0, 32)), 1.4, 1.1, "wood")
    for i in range(3):
        start, end = poles[i] + Vector((0, 0, 31)), poles[i + 1] + Vector((0, 0, 31))
        line = [start.lerp(end, t) - Vector((0, 0, 7 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 7)]
        m.tube(line, 0.5, "bone", detail=5)
        for k in (1, 3, 5):
            lamp(m, translate(*(line[k] - Vector((0, 0, 8.6)))), 3.4 if k == 3 else 2.7, phase, ("pane", "blue flame", "lava")[(i + k // 2) % 3])
    for x, y in ((-22, -4), (14, -10)):
        box(m, translate(x, y, 0), (17, 8, 8), "wood")
        hanging(m, translate(x, y - 4.4, 9), 17, 8, "violet")
        for k in range(3):
            lamp(m, translate(x - 5 + 5 * k, y, 8), 2.4, phase, ("lava", "pane", "white fire")[k])


def remount_yard(m, phase=0.0):
    """A stable and fresh horses in front of it."""
    del phase
    box(m, translate(0, 20, 0), (72, 20, 18), "wood")
    for i in range(4):
        window(m, translate(-26 + 17.4 * i, 9.6, 0), 12, 15, "dark", pointed=False)
        box(m, translate(-26 + 17.4 * i, 8.8, 0), (12, 1.4, 6.5), "bark")
    thatched(m, translate(0, 20, 17), (82, 34, 17), seed=121)
    m.ring(frame(0, 2.4, 25, rx=90), [(3.4, -0.9), (5.4, -0.9), (5.4, 0.9), (3.4, 0.9)], "gold", detail=16)
    for i, (x, y, yaw, coat, mane, neck) in enumerate(((-21, -8, -20, "bay", "raven", 46), (19, -10, 196, "horse", "mane", 0))):
        animal = Model()
        horse(animal, {**HORSE_STAND, "neck": neck}, "blue", "gold", coat=coat, mane=mane, blanket=True)
        insert(m, animal, translate(x, y, 0) @ Matrix.Scale(0.52, 4) @ rotate(0, 0, yaw))
        del i
    for x in range(-44, 45, 11):
        m.limb(Vector((x, -22, 0)), Vector((x, -22, 11)), 1.4, 1.2, "wood")
    for z in (4.6, 9):
        m.limb(Vector((-44, -22, z)), Vector((44, -22, z)), 0.9, 0.9, "wood")
    box(m, translate(0, -13, 0), (15, 6, 5), "bark")
    box(m, translate(0, -13, 4.6), (13, 4.4, 0.8), "marsh")


def captain(m, phase=0.0):
    tower(m, translate(0, 0, 0), 14, 34, "old wall", teeth=0, band=None)
    box(m, translate(0, 0, 33), (33, 29, 13), "wood")
    for x in (-15, -5, 5, 15):
        box(m, translate(x, -14.9, 33), (2, 1.2, 13), "bark")
    window(m, translate(-10, -15.2, 36), 5, 7, "pane", pointed=False)
    window(m, translate(10, -15.2, 36), 5, 7, "pane", pointed=False)
    thatched(m, translate(0, 0, 45), (42, 38, 20), seed=131)
    arch(m, translate(0, -15.2, 0), 10, 17, "menhir", "wood")
    flag(m, translate(0, 0, 44), 15, 11, "blue", phase)


def moat(m, phase=0.0):
    """Dark water with reed, and planks to the gate."""
    move = 2 * math.pi * (0 if phase is None else phase)
    columns, rows = np.linspace(-126, 126, 160), np.linspace(-1, 1, 16)
    v, u = np.meshgrid(rows, columns, indexing="ij")
    edge = 9.5 + 2.4 * noise(np.stack([u / 16, np.zeros_like(u)], axis=-1), 141, 3)
    waves = 0.7 * np.sin(u / 4 + 2 * np.sin(v * 3) + move) + 0.5 * np.sin(u / 9 - v * 4 - move)
    m.grid(np.stack([u, v * edge, 0.9 + waves], axis=-1), "marsh", closed_u=False, sharp=180)
    generator = np.random.default_rng(142)
    for side in (-1, 1):
        for i in range(56):
            x = -126 + 252 * (i + generator.uniform(0, 0.8)) / 56
            if i % 3 == 0:
                size = generator.uniform(2.2, 3.8)
                m.rock(translate(x, side * 11, 0), (size * 1.5, size * 1.1, size), "menhir", seed=1420 + i, detail=8)
            elif abs(x) > 16:
                for k in range(3):
                    h = generator.uniform(5, 10)
                    m.limb(Vector((x + k, side * 10.5, 0)), Vector((x + k + generator.uniform(-2, 2), side * 10.5, h)), 0.6, 0.3, "turf")
    for y in range(-15, 17, 4):
        box(m, translate(0, y, 1), (24 - abs(y) * 0.1, 3.5, 2.6), "wood")
    for side in (-1, 1):
        m.chain([Vector((side * 11, -14, 4)), Vector((side * 11, 0, 13)), Vector((side * 11, 14, 25))], 1.7, "steel")


def tavern(m, phase=0.0):
    box(m, translate(0, 0, 0), (52, 26, 17), "old wall")
    gable(m, translate(0, 0, 16), (60, 36, 23), "slate")
    arch(m, translate(-6, -13.4, 0), 9, 14, "wood", "pane")
    for x in (-19, 7, 19):
        window(m, translate(x, -13.6, 5), 6.5, 7, "pane", pointed=False)
    chimney(m, translate(17, 5, 24), 4.4, 19, "old wall")
    smoke(m, translate(17, 5, 44), 4, 22, phase, 14, seed=152, drift=0.8)
    box(m, translate(33, -14, 0), (2.4, 2.4, 25), "wood")
    box(m, translate(38, -14, 23), (13, 2, 2), "wood")
    m.lathe(translate(40, -14, 11), [(4.2, 0), (4.6, 1), (4.0, 9), (4.4, 10)], "gold", detail=10)
    m.blob(translate(40, -14, 21.6), (4.2, 4.2, 2), "white", detail=10)


def market(m, phase=0.0):
    del phase
    canopy(m, translate(-26, 3, 0), (24, 16, 20), ("violet", "bone"))
    canopy(m, translate(4, -3, 0), (26, 17, 21), ("blue", "bone"))
    canopy(m, translate(33, 4, 0), (22, 16, 19), ("ochre", "leather"))
    for x, y, top in ((-26, -2, "gold"), (4, -8, "steel"), (33, -1, "bone")):
        box(m, translate(x, y, 0), (19, 7, 8), "wood")
        for k in range(5):
            m.blob(translate(x - 7 + 3.5 * k, y - 0.6, 9), (1.8, 2.2, 1.7), top, detail=8)
    for x, y in ((-10, -12), (-14, -9), (20, -13)):
        m.lathe(translate(x, y, 0), [(2.8, 0), (3.6, 4), (2.8, 8)], "wood", detail=9)


def thieves_guild(m, phase=0.0):
    """A covered cart under a dead tree. It is never twice at the same place."""
    del phase
    dead_tree(m, translate(-20, 12, 0), 78, 161)
    dead_tree(m, translate(26, 14, 0), 52, 163)
    box(m, translate(0, 0, 8), (40, 18, 9), "wood")
    rows = [[(x, 9.5 * math.cos(a), 17 + 14 * math.sin(a) * (1 - 0.05 * math.cos(x))) for a in np.linspace(0, math.pi, 13)] for x in np.linspace(-21, 21, 9)]
    m.sheet(rows, "violet")
    window(m, translate(-9, -9.6, 11), 8, 7, "dark", pointed=False)
    for x in (-13, 13):
        for y in (-10.5, 10):
            wheel = frame(x, y, 8, rx=90)
            m.ring(wheel, [(6.4, -1), (8, -1), (8, 1), (6.4, 1)], "bark", detail=16)
            for k in range(4):
                a = math.pi * k / 4
                m.limb(wheel @ Vector((7 * math.cos(a), 7 * math.sin(a), 0)), wheel @ Vector((-7 * math.cos(a), -7 * math.sin(a), 0)), 0.7, 0.7, "bark")
    m.limb(Vector((20, -4, 9)), Vector((38, -7, 1)), 1.1, 0.9, "wood")
    m.limb(Vector((21, -7, 26)), Vector((27, -8, 26)), 0.7, 0.6, "wood")
    lamp(m, translate(27, -8, 17), 3.6, None, "blue flame")


def well(m, phase=0.0):
    del phase
    m.ring(translate(0, 0, 0), [(8.5, 0), (13, 0), (12.4, 10), (8.5, 10)], "old wall", detail=12, sharp=20)
    m.lathe(translate(0, 0, 0), [(8.6, 0), (8.6, 7)], "marsh", detail=12)
    m.limb(Vector((15, 2, 0)), Vector((15, 2, 27)), 2, 1.6, "wood")
    m.limb(Vector((25, 3, 20)), Vector((-1, 1, 36)), 1.4, 1.1, "wood")
    m.rock(translate(25, 3, 18), (3.6, 3, 3.4), "menhir", seed=171, detail=8)
    m.limb(Vector((-1, 1, 36)), Vector((-1, 1, 15)), 0.6, 0.6, "bone")
    m.lathe(translate(-1, 1, 10), [(2.8, 0), (3.6, 5)], "wood", detail=9)


def statue(m, phase=0.0):
    """The last king on his horse, made of bronze."""
    del phase
    box(m, translate(0, 0, 0), (36, 21, 5), "menhir")
    box(m, translate(0, 0, 5), (30, 16, 12), "old wall", taper=0.94)
    insert(m, outrider.model({"yaw": 0}), translate(-1, 0, 17) @ Matrix.Scale(0.5, 4) @ rotate(0, 0, -16), "gold")


# ---------------------------------------------------------------- Harbour


def bay(m, phase=0.0):
    move = 2 * math.pi * (0 if phase is None else phase)
    rows, columns = np.linspace(0, 1, 40), np.linspace(0, 1, 110)
    v, u = np.meshgrid(rows, columns, indexing="ij")
    left = -84 + 56 * v ** 1.6 + 8 * noise(np.stack([v * 5, v * 0], axis=-1), 181, 2)
    x, y = left + (95 - left) * u, -14 + 88 * v
    waves = 1.0 * np.sin(y / 3.4 + 0.6 * np.sin(x / 13) + move) + 0.7 * np.sin(x / 9 + y / 6 - move)
    m.grid(np.stack([x, y, 0.6 + waves], axis=-1), "marsh", closed_u=False, sharp=180)
    generator = np.random.default_rng(182)
    for i in range(60):
        k = int(generator.uniform(0, 1) * 39)
        spot = (left[k, 0], y[k, 0]) if i % 3 else (generator.uniform(left[-1, 0], 95), 74)
        if i % 2:
            size = generator.uniform(2.2, 4.8)
            m.rock(translate(spot[0] - 1, spot[1], 0), (size * 1.4, size, size), "menhir", seed=1820 + i, detail=8)
        else:
            for j in range(4):
                h = generator.uniform(7, 14)
                m.limb(Vector((spot[0] + j, spot[1], 0)), Vector((spot[0] + j + generator.uniform(-2, 2), spot[1], h)), 0.7, 0.3, "turf")


def shipyard(m, phase=0.0):
    del phase
    box(m, translate(28, 32, 0), (46, 26, 17), "wood")
    thatched(m, translate(28, 32, 16), (56, 38, 20), seed=191)
    window(m, translate(28, 18.6, 0), 20, 14, "dark", pointed=False)
    window(m, translate(11, 18.6, 6), 5, 7, "pane")
    for x in range(-2, 60, 9):
        for y in (0, 14):
            m.limb(Vector((x, y, -2)), Vector((x, y, 8)), 1.5, 1.5, "wood")
    for y in range(-1, 17, 4):
        box(m, translate(28, y, 6), (64, 3.4, 2), "bark")
    m.limb(Vector((-2, 14, 6)), Vector((-2, 14, 40)), 1.9, 1.5, "wood")
    m.limb(Vector((-2, 14, 38)), Vector((-20, 2, 45)), 1.5, 1.1, "wood")
    m.limb(Vector((-20, 2, 45)), Vector((-20, 2, 24)), 0.6, 0.6, "bone")
    lamp(m, translate(-20, 2, 14), 5, None)


def boat(m, phase=0.0):
    """A long ship with the head of a horse."""
    rows = []
    for i in range(13):
        t = i / 12
        half = 8 * math.sin(math.pi * min(0.08 + 0.86 * t, 1)) ** 0.7
        top = 7 + 12 * abs(2 * t - 1) ** 2.6
        rows.append([(-29 + 58 * t, y * half * k, z) for y, z, k in ((1, top, 1), (1, 3, 0.8), (0, 0, 0), (-1, 3, 0.8), (-1, top, 1))])
    m.sheet(rows, "bark")
    for i in range(6):
        m.lathe(frame(-17 + 6.6 * i, -8.4, 7.4, rx=90), [(2.9, 0), (0.4, 1.4)], ("blue", "bone")[i % 2], detail=12)
    m.limb(Vector((1, 0, 5)), Vector((1, 0, 52)), 1.4, 0.9, "wood")
    m.limb(Vector((1, -13, 44)), Vector((1, 13, 44)), 0.9, 0.9, "wood")
    if phase is not None:
        wind = 7 * (1 + 0.16 * swing(phase))
        m.sheet([[(3 + wind * math.sin(math.pi * r / 8) + 4 * c, -5.2 * c, 44 - 3.2 * r) for c in np.linspace(-2.4, 2.4, 9)] for r in range(9)], "canvas")
    neck = [Vector((28, 0, 15)), Vector((32, 0, 24)), Vector((32, 0, 31))]
    m.tube(neck, [2.8, 2.6, 2.2], "bark", sharp=60, detail=8)
    m.tube([neck[2], neck[2] + Vector((5, 0, 0)), neck[2] + Vector((9, 0, -3))], [2.4, 2.0, 1.3], "bark", sharp=60, detail=8)


# Everything is drawn in this order. Name: model, position of the middle of its bottom, whether it has moving parts, options.
BUILDINGS = {
    "dwelling6": (royal_cairn, (92, 148), True, {}),
    "upgrade6": (royal_cairn, (92, 148), True, {"upgraded": True}),
    "castle": (castle, (316, 134), True, {}),
    "left_turret": (turret, (205, 143), True, {}),
    "right_turret": (turret, (427, 143), True, {}),
    "moat": (moat, (316, 149), True, {}),
    "captain": (captain, (474, 146), True, {}),
    "dwelling4": (chapel, (598, 160), True, {}),
    "upgrade4": (chapel, (598, 160), True, {"upgraded": True}),
    **{f"mage_guild{i}": (mage_guild, (528, 182), True, {"level": i}) for i in range(1, 6)},
    "marketplace": (market, (334, 180), False, {}),
    "tavern": (tavern, (393, 206), True, {}),
    "dwelling1": (lamp_house, (252, 184), True, {}),
    "thieves_guild": (thieves_guild, (456, 196), False, {}),
    "dwelling5": (muster_hall, (182, 208), True, {}),
    "upgrade5": (muster_hall, (182, 208), True, {"upgraded": True}),
    "wel2": (lamp_market, (66, 207), True, {}),
    "special": (remount_yard, (282, 228), False, {}),
    "dwelling3": (moor_pen, (440, 241), False, {}),
    "dwelling2": (camp, (66, 246), True, {}),
    "upgrade2": (camp, (66, 246), True, {"upgraded": True}),
    "bay": (bay, (566, 247), True, {}),
    "shipyard": (shipyard, (566, 247), False, {}),
    "boat": (boat, (532, 247), True, {}),
    "well": (well, (352, 246), False, {}),
    "statue": (statue, (192, 248), False, {}),
}

# Images of these buildings in the list of buildings have the same numbers as in the original towns.
ICONS = {
    0: "mage_guild3", 1: "thieves_guild", 2: "tavern", 3: "shipyard", 4: "well", 6: "castle", 7: "statue", 8: "left_turret", 9: "right_turret", 10: "marketplace",
    11: "wel2", 12: "moat", 13: "special", 15: "captain", 19: "dwelling1", 20: "dwelling2", 21: "dwelling3", 22: "dwelling4", 23: "dwelling5", 24: "dwelling6",
    25: "upgrade2", 27: "upgrade4", 28: "upgrade5", 29: "upgrade6",
}

# The part of the background which is behind buildings in the list: x and y.
# How much middle tones of buildings are darkened.
TONE = 1.7
ICON_SCENERY = (460, 180)


# ---------------------------------------------------------------- Adventure Map


def stakes(m, left, right, y, seed):
    generator = np.random.default_rng(seed)
    count = round((right - left) / 6)
    for i in range(count):
        x = left + (i + 0.5) * (right - left) / count
        height = generator.uniform(14, 18)
        m.tube([Vector((x, y, -1)), Vector((x, y, height * 0.78)), Vector((x + generator.uniform(-1, 1), y, height))], [3, 2.8, 0.3], "wood", sharp=180, detail=7)
    box(m, translate((left + right) / 2, y - 3, 9), (right - left, 1.4, 2.6), "bark")


def map_town(m, phase=None):
    """Two houses with thick roofs, and a lamp which can be seen from far away."""
    del phase
    for x, y, k in ((-42, 54, 0), (42, 58, 1)):
        box(m, translate(x, y, 0), (46, 26, 15), "wood")
        thatched(m, translate(x, y, 14), (56, 40, 26), seed=200 + k)
        window(m, translate(x - 8, y - 13.6, 0), 9, 13)
        window(m, translate(x + 9, y - 13.6, 4), 8, 8, "pane", pointed=False)
    m.lathe(translate(0, 68, 0), [(12, 0), (9, 8), (8, 44), (12, 48)], "old wall", detail=10, sharp=25)
    lamp(m, translate(0, 68, 48), 11, 0.1)
    stakes(m, -76, -20, 6, 203)
    stakes(m, 20, 76, 6, 204)
    for side in (-1, 1):
        box(m, translate(side * 16, 4, 0), (8, 8, 23), "old wall", taper=0.9)
        lamp(m, translate(side * 16, 4, 23), 5, 0.1)


def map_castle(m, phase=None):
    """The hall between two old towers: simpler and with larger details than in the town."""
    del phase
    keep = translate(0, 42, 0)
    box(m, keep, (66, 32, 28), "wood")
    thatched(m, keep @ translate(0, 0, 27), (76, 46, 31), seed=210)
    gable_front(m, keep @ translate(0, -18, 28), 38, 18, 28)
    m.lathe(keep @ frame(0, -27, 38, rx=90), [(7.4, 0), (7.4, 1.4)], "gold", detail=16)
    m.lathe(keep @ frame(0, -28, 38, rx=90), [(5.4, 0), (5.4, 1.4)], "pane", detail=16)
    horse_heads(m, keep, 70, 58, "gold")
    for side, height in ((-1, 60), (1, 46)):
        base = translate(side * 62, 28, 0)
        m.lathe(base, [(15, 0), (12.5, 12), (12, height - 6), (14, height - 2)], "old wall", sharp=25, detail=12)
        for i in range(8):
            a = 2 * math.pi * i / 8
            box(m, base @ frame(math.cos(a) * 11.5, math.sin(a) * 11.5, height - 3, rz=math.degrees(a)), (4, 8, 6 + 7 * abs(math.sin(1.7 * i + side))), "old wall", taper=0.9)
        window(m, base @ translate(0, -13, height * 0.52), 6.5, 13)
        box(m, translate(side * 45, 10, 0), (50, 12, 21), "old wall")
        merlons(m, translate(side * 45, 10, 0), (50, 12, 21), "old wall", step=10, height=5)
        arch(m, translate(side * 34, 3.8, 0), 11, 15, "menhir")
        stakes(m, *sorted((side * 48, side * 72)), 1, 212)
        box(m, translate(side * 16, 7, 0), (10, 15, 30), "old wall", taper=0.92)
        lamp(m, translate(side * 16, 7, 30), 6.5, 0.1)
    box(m, translate(0, 8, 0), (28, 13, 27), "old wall")
    arch(m, translate(0, 1, 0), 20, 22, "menhir", "wood")
