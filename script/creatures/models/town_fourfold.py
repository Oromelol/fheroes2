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

"""Town of the Fourfold: a green valley where stone, water, fire and wind have built houses of their own."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

import studio
from studio import Model, frame, rotate, translate
from town import (
    HEIGHT, WIDTH, arch, banner, bones, box, brazier, canopy, chimney, flames, foliage, gable, ground, merlons, mountain, noise, over_sky, ramp, smoke, spike, standing, tent, tower, window,
)

SKY = [77, 75, 74, 73, 72, 71, 70, 69, 68, 67, 66, 65, 64, 63, 63, 152, 12, 11, 10]
STORM_SKY = [35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17]

# Earth, water, fire and air.
ELEMENTS = ("gold", "blue flame", "flame", "foam")


def sky():
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(float)
    points = np.stack([x / 120, y / 40], axis=-1)
    warp = noise(points * 0.7, 25)
    clouds = noise(points + warp[..., None] * 0.8, 26, 5)
    value = 0.2 + 0.42 * np.clip(y / 110, 0, 1) + np.clip(clouds - 0.02, 0, 1) * 1.15
    calm = ramp(np.clip(value, 0, 1), SKY)
    # A storm hangs over the right corner.
    value = 0.36 + 0.9 * clouds + 0.35 * np.clip(y / 100, 0, 1)
    storm = ramp(np.clip(value, 0, 1), STORM_SKY)
    edge = (x - 505) / 60 - y / 70 + 1.6 * warp + np.random.default_rng(3).uniform(-0.22, 0.22, x.shape)
    return np.where(edge > 0, storm, calm)


def river(y):
    """The middle of the river, for every distance from the front edge."""
    return -205 + 34 * np.sin(y / 62 + 0.8) + 0.08 * y


def path(y):
    """The middle of the path from the gate of the castle to the front."""
    return 150 - 62 * np.sin((270 - y) / 118) * np.clip((285 - y) / 60, 0, 1)


def landscape():
    m = Model()
    rows, columns = np.linspace(-14, 420, 260), np.linspace(-345, 345, 420)
    y, x = np.meshgrid(rows, columns, indexing="ij")
    points = np.stack([x, y], axis=-1)
    height = 8 * noise(points / 85 + 9, 41, 5) + 0.9 * noise(points / 7, 42, 2)
    width = 11 + 4 * noise(points / 40, 43, 2) + 8 * np.clip((70 - y) / 70, 0, 1)
    distance = np.abs(x - river(y))
    height -= 12 * np.clip(1.3 - distance / width, 0, 1) ** 0.6
    height += np.clip((y - 320) / 70, 0, 1) * 16 * (1 + noise(points / 34, 44))
    m.grid(np.stack([x, y, height], axis=-1), "meadow", closed_u=False, sharp=60)
    ripples = 0.8 * np.sin(y / 3.1 + 0.9 * np.sin(x / 5)) + 0.6 * noise(points / 5, 45, 2)
    m.grid(np.stack([x, y, -5.5 + ripples], axis=-1), "sea", closed_u=False, sharp=180)

    generator = np.random.default_rng(46)
    # Flat stones of the path.
    for i in range(210):
        py = generator.uniform(4, 268)
        px = path(py) + generator.normal(0, 6.5)
        size = generator.uniform(2.6, 4.6)
        level = 8 * float(noise(np.array([[px, py]]) / 85 + 9, 41, 5)[0])
        m.rock(translate(px, py, level - 0.4), (size * 1.25, size * 1.25, 1.5), "trail", seed=500 + i, detail=8)
    # Stones, bushes and flowers.
    for i in range(420):
        px, py = generator.uniform(-330, 330), generator.uniform(0, 360)
        if abs(px - river(py)) < 24 or abs(px - path(py)) < 15:
            continue
        level = 8 * float(noise(np.array([[px, py]]) / 85 + 9, 41, 5)[0])
        size = generator.uniform(1.0, 2.6)
        if i % 6 == 0:
            m.rock(translate(px, py, level), (size * 1.6, size * 1.3, size * 1.2), "menhir", seed=i, detail=8)
        elif i % 6 < 3:
            m.blob(translate(px, py, level), (size * 1.7, size * 1.3, size * 1.1), "leaves", detail=8)
        else:
            m.blob(translate(px, py, level + 0.7), (0.9, 0.9, 0.9), ("foam", "gold", "coral")[i % 3], detail=6)
    # Rows of trees in front of the mountains.
    for i in range(90):
        px, py = generator.uniform(-335, 335), generator.uniform(318, 395)
        size = generator.uniform(7, 12)
        level = 8 + np.clip((py - 320) / 70, 0, 1) * 14
        if i % 3:
            m.lathe(translate(px, py, level), [(size * 0.62, 0), (size * 0.3, size * 1.1), (0.2, size * 2.3)], "far tree", detail=9)
        else:
            m.blob(translate(px, py, level + size * 0.7), (size, size, size * 0.9), "far tree", detail=10)

    for i, (px, h, w) in enumerate(((-330, 66, 74), (-196, 78, 72), (-118, 50, 62), (-50, 60, 64), (28, 74, 74), (112, 48, 62), (180, 70, 70), (254, 54, 62), (325, 84, 78))):
        mountain(m, translate(px, 425, -4), w, h, i + 40, material="blue rock", cap="snow")
    waterfall(m, translate(-262, 398, 0))

    camp = translate(*ground(478, 136))
    tent(m, camp, (38, 34, 25), "canvas")
    flames(m, camp @ translate(33, -8, 0), 5, 0.2, 5, seed=2)
    bones(m, camp @ translate(-30, -12, 0), 6, 3, seed=5)
    return m


def waterfall(m, place):
    """Water jumps from a cliff at the source of the river."""
    for i, (x, z, r) in enumerate(((-34, 0, 26), (32, 0, 25), (0, -4, 30), (-54, -6, 22), (54, -8, 20))):
        m.rock(place @ translate(x, 8, z), (r, 18, 52 - 0.3 * abs(x)), "blue rock", seed=520 + i, rough=0.14, detail=16)
    rows = [[(x + 1.6 * math.sin(z / 5 + x), -12 - 7 * math.cos(z / 46 * 1.5) + 1.3 * math.sin(x * 1.9), z) for x in np.linspace(-9, 9, 26)] for z in np.linspace(0, 47, 14)]
    m.sheet(m.place(place, np.array(rows)), "foam")
    for i in range(12):
        a = math.pi * i / 11
        m.blob(place @ translate(16 * math.cos(a), -20 - 6 * math.sin(a), 2), (6, 5, 4.4), "foam", detail=9)


def background():
    return over_sky(sky(), landscape())


# ---------------------------------------------------------------- Buildings


def swing(phase, turns=1, start=0.0):
    """A value from -1 to 1 which returns to its start at the end of the cycle."""
    return math.sin(2 * math.pi * ((0 if phase is None else phase) * turns + start))


def crystal(m, place, size, material):
    m.lathe(place, [(size * 0.3, 0), (size * 0.52, size * 0.55), (0.1, size * 1.7)], material, sharp=12, detail=6)


def stream(m, place, width, height, phase, reach=5):
    """Falling water in XZ plane of the frame, with foam where it lands."""
    move = 0 if phase is None else phase
    rows = [
        [(x, -reach * (1 - (z / height) ** 2) + 0.8 * math.sin(2.1 * x + 2 * math.pi * (z / 11 + move)), z) for x in np.linspace(-width / 2, width / 2, 14)]
        for z in np.linspace(0, height, 12)
    ]
    m.sheet(m.place(place, np.array(rows)), "falls")
    if phase is None:
        return
    for i in range(6):
        x = (i / 5 - 0.5) * width * 1.4
        r = width * (0.2 + 0.08 * swing(phase, 1, i * 0.3))
        m.blob(place @ translate(x, -reach - 1, 1), (r, r, r * 0.8), "foam", detail=8)


def ribbed_dome(m, place, radius, height, material="slate", ribs=8):
    profile = [(radius * math.cos(a), height * math.sin(a)) for a in np.linspace(0, math.pi / 2 * 0.97, 9)]
    m.lathe(place, profile, material, detail=24)
    for i in range(ribs):
        turn = place @ rotate(0, 0, 360 * (i + 0.5) / ribs)
        m.tube([turn @ Vector((r * 1.01, 0, z * 1.01)) for r, z in profile], [1.5] * 9, "gold", sharp=180, detail=6)
    m.ring(place, [(radius * 0.98, -2), (radius * 1.09, -2), (radius * 1.09, 2), (radius * 0.98, 2)], "pale", detail=24)


def castle(m, phase=0.0):
    """A white-gold hall under a blue dome. Its four towers belong to the four elements, two streams fall to the moat."""
    keep = translate(0, 46, 0)
    box(m, keep, (104, 46, 50), "pale", taper=0.95)
    for i in range(6):
        window(m, keep @ translate(-42.5 + 17 * i, -23, 22), 7, 19, "pane")
    box(m, keep @ translate(0, 0, 50), (106, 48, 4), "menhir")
    m.lathe(keep @ translate(0, 0, 54), [(35, 0), (35, 14)], "pale", squash=0.7, detail=24, sharp=30)
    for i in range(5):
        a = -90 + 34 * (i - 2)
        window(m, keep @ translate(0, 0, 55) @ frame(36 * math.cos(math.radians(a)), 25.2 * math.sin(math.radians(a)), 0, rz=a + 90), 5, 11, "pane")
    ribbed_dome(m, keep @ translate(0, 0, 68), 34, 32)
    m.lathe(keep @ translate(0, 0, 99), [(5, 0), (4, 5), (6, 7)], "gold", detail=12)
    if phase is not None:
        size = 6.6 + 0.5 * swing(phase)
        m.blob(keep @ translate(0, 0, 111), (size, size, size), "white fire", detail=16)
    # Towers: earth, water, fire, air.
    for i, (x, y, h) in enumerate(((-57, -14, 76), (57, -14, 76), (-38, 24, 84), (38, 24, 84))):
        top = keep @ translate(x, y, h)
        tower(m, keep @ translate(x, y, 0), 11.5, h, "pale", band="gold")
        window(m, keep @ translate(x, y - 11.4, h * 0.7), 4.5, 12, "pane")
        if i == 0:
            m.rock(top @ translate(0, 0, 2), (11, 11, 14), "sandstone", seed=530, detail=14)
            foliage(m, top @ translate(0, 0, 17), (9, 8, 6), "leaves", seed=531, count=12)
        elif i == 1:
            m.lathe(top, [(8, 0), (12, 6), (12.6, 9)], "blue", detail=16)
            m.lathe(top @ translate(0, 0, 8), [(11.4, 0), (11.4, 0.6)], "water", detail=16)
            if phase is not None:
                for k in range(7):
                    a = 2 * math.pi * k / 7
                    reach = 7 + swing(phase, 1, k / 7)
                    m.tube([top @ Vector((0, 0, 8)), top @ Vector((reach * 0.45 * math.cos(a), reach * 0.45 * math.sin(a), 21)), top @ Vector((reach * math.cos(a), reach * math.sin(a), 11))], [1.8, 1.4, 0.9], "foam", sharp=180, detail=6)
        elif i == 2:
            brazier(m, top, 9.5, phase, seed=540)
        else:
            m.lathe(top, [(10, 0), (3, 8), (1.2, 26)], "slate", detail=12)
            m.limb(top @ Vector((0, 0, 20)), top @ Vector((0, 0, 34)), 0.8, 0.6, "gold")
            if phase is not None:
                m.sheet([[(k * 3.4, 1.6 * swing(phase, 1, -k * 0.16), 33 - r * 1.2 - k * 0.35) for k in range(8)] for r in range(6)], "foam")
    # The wall and its gate.
    wall = translate(0, -8, 0)
    for side in (-1, 1):
        box(m, wall @ translate(side * 71, 0, 0), (94, 13, 28), "pale")
        merlons(m, wall @ translate(side * 71, 0, 0), (94, 13, 28), "pale", step=8)
        for k in range(4):
            arch(m, wall @ translate(side * (40 + 22 * k), -6.8, 3), 13, 17, "menhir")
        for k in (0.5, 2.5):
            banner(m, wall @ translate(side * (40 + 22 * k), -7.4, 27), 8, 18, "blue")
        stream(m, wall @ translate(side * 32, -7, 0), 9, 27, phase)
        tower(m, wall @ translate(side * 21, -4, 0), 8.5, 40, "pale", band="gold")
    box(m, wall, (38, 16, 36), "pale")
    arch(m, wall @ translate(0, -8.2, 0), 26, 29, "menhir", "wood")
    for i in range(4):
        m.blob(wall @ translate(-12 + 8 * i, -8.8, 33), (2.6, 1.6, 2.6), ELEMENTS[i], detail=10)


def turret(m, phase=0.0):
    """A carved standing stone with a ring of light around it."""
    m.lathe(translate(0, 0, 0), [(17, 0), (14, 6), (12.5, 40), (13.5, 58), (16, 62), (16, 66)], "pale", sharp=25, detail=9)
    for k, z in enumerate((14, 30, 46)):
        m.ring(translate(0, 0, z), [(12.6, -1.3), (14.6, -1), (14.6, 1), (12.6, 1.3)], "gold" if k == 1 else "menhir", detail=18)
    window(m, translate(0, -13.4, 32), 5, 12, "pane")
    for i in range(6):
        a = 2 * math.pi * i / 6
        crystal(m, translate(11 * math.cos(a), 11 * math.sin(a), 65), 7, "slate")
    if phase is not None:
        lift = 1.5 * swing(phase)
        crystal(m, translate(0, 0, 70 + lift), 14, "blue flame")


def mage_guild(m, level=1, phase=0.0):
    """Every level adds a round floor which floats above the lower one."""
    m.lathe(translate(0, 0, 0), [(33, 0), (32, 5), (27, 5), (26, 9), (22, 9)], "pale", detail=24, sharp=20)
    m.lathe(translate(0, 0, 9), [(20, 0), (19, 15), (23, 17), (23, 19)], "pale", detail=22, sharp=25)
    arch(m, translate(0, -20.4, 9), 10, 14, "gold", "pane")
    z = 28.0
    for i in range(1, level):
        radius = 20 - 1.9 * i
        z += 5
        for k in range(5):
            a = 2 * math.pi * (k + 0.4 * i) / 5
            crystal(m, translate(radius * 0.55 * math.cos(a), radius * 0.55 * math.sin(a), z - 6), 4, ELEMENTS[(i - 1) % 4])
        m.lathe(translate(0, 0, z), [(radius * 0.45, -3), (radius, 1), (radius * 0.96, 12), (radius * 1.15, 14), (radius * 1.15, 16)], "pale", detail=22, sharp=25)
        m.ring(translate(0, 0, z + 14), [(radius * 1.12, -1), (radius * 1.24, -0.8), (radius * 1.24, 0.8), (radius * 1.12, 1)], "gold", detail=22)
        for k in (-1, 0, 1):
            window(m, rotate(0, 0, 42 * k) @ translate(0, -radius - 0.4, z + 3), 4.5, 9, "pane")
        z += 16
    ribbed_dome(m, translate(0, 0, z), 17 - 1.2 * level, 12, ribs=6)
    if phase is not None:
        for k in range(4):
            a = 2 * math.pi * (phase / 4 + k / 4)
            r = 13 - 0.6 * level
            m.blob(translate(r * math.cos(a), r * 0.8 * math.sin(a), z + 19), (3.5, 3.5, 3.5), ("gold", "blue flame", "fire", "foam")[k], detail=10)
    m.lathe(translate(0, 0, z + 11), [(3, 0), (1.4, 5), (0.3, 16)], "gold", detail=9)


def elder_hollow(m, upgraded=False, phase=0.0):
    """A hollow tree as old as the valley. Each part of its crown has the color of one season and one element."""
    for i in range(9):
        a = math.radians(i * 40 + 12)
        c, s = math.cos(a), math.sin(a)
        m.tube([Vector((c * 74, s * 44, -3)), Vector((c * 48, s * 30, 8)), Vector((c * 28, s * 20, 22)), Vector((c * 20, s * 14, 46))], [3, 8, 11, 12], "bark", sharp=30, detail=10)
    m.tube([Vector((0, 0, 0)), Vector((0, 0, 34)), Vector((2, 0, 62)), Vector((0, 0, 84))], [34, 29, 24, 20], "bark", sharp=20, detail=13)
    limbs = ((-62, 6, 112), (-24, 16, 132), (26, 16, 134), (64, 4, 110), (-30, -14, 104), (34, -12, 102))
    for x, y, z in limbs:
        m.tube([Vector((x * 0.12, 0, 66)), Vector((x * 0.45, y * 0.5, 86)), Vector((x * 0.95, y, z - 6))], [14, 9.5, 4], "bark", sharp=30, detail=9)
    colors = ("leaves", "blossom", "teal leaves", "autumn", "leaves", "autumn")
    for i, ((x, y, z), color) in enumerate(zip(limbs, colors)):
        foliage(m, translate(x, y, z), (34 if i < 4 else 23, 24, 22 if i < 4 else 14), color, seed=550 + i, count=80 if i < 4 else 45)
    # The hollow and stairs to it.
    glow = "white fire" if upgraded else "pane"
    m.blob(translate(0, -27, 24), (13, 5, 23), "dark", detail=18)
    m.blob(translate(0, -29.4, 21), (9.6, 4, 18.5), glow, detail=18)
    for i in range(6):
        box(m, translate(0, -34 - 5 * i, 0), (27 + 3 * i, 7, 9 - 1.4 * i), "menhir")
    for i in range(4):
        x, y = (-52, -26, 26, 52)[i], (-30, -44, -44, -30)[i]
        m.tube([Vector((x, y, -2)), Vector((x, y, 14)), Vector((x * 0.97, y, 27 + 4 * (i in (1, 2)))) ], [8, 7, 4.5], "menhir", sharp=15, detail=7)
        m.blob(translate(x, y - 7.4, 15), (2.8, 1.8, 4), ELEMENTS[i], detail=10)
        if upgraded:
            m.ring(translate(x, y, 22), [(6.5, -1.4), (8.2, -1), (8.2, 1), (6.5, 1.4)], "gold", detail=12)
    if upgraded:
        # Lights hang from the branches and a crown floats in front of the trunk.
        for x, y, z, k in ((-66, -20, 84, 0), (-40, -28, 92, 3), (40, -26, 88, 2), (68, -18, 80, 1), (-84, -14, 96, 0), (86, -12, 92, 1), (4, -30, 100, 3)):
            m.limb(Vector((x, y, z + 5)), Vector((x, y, z + 16)), 0.6, 0.6, "gold")
            m.blob(translate(x, y, z), (5, 5, 6), ("holy", "blue flame", "fire", "white fire")[k], detail=12)
            m.ring(translate(x, y, z), [(4.8, -1), (6, -0.6), (6, 0.6), (4.8, 1)], "gold", detail=12)
        crown = translate(0, -32, 60)
        m.ring(crown, [(13, -2.4), (14.6, -2), (14.6, 2), (13, 2.4)], "gold", squash=0.6, detail=20)
        for i in range(9):
            a = 2 * math.pi * i / 9
            base = crown @ Vector((14 * math.cos(a), 8.4 * math.sin(a), 1))
            spike(m, base, base + Vector((1.5 * math.cos(a), math.sin(a), 11)), 2.2, "gold")
    if phase is None:
        return
    for i in range(12 if upgraded else 6):
        t = (phase + i * 0.29) % 1
        x = 44 * math.sin(i * 2.4)
        size = (2.6 if upgraded else 2.0) * math.sin(math.pi * t)
        m.blob(translate(x + 5 * math.sin(6 * t + i), -42, 12 + 62 * t), (size, size, size), ("holy", "white fire", "fire", "foam")[i % 4], detail=8)


def tidepool(m, upgraded=False, phase=0.0):
    """A pool between shells and corals. The upgraded one has a spout in the middle."""
    move = 0 if phase is None else phase
    rows, columns = np.linspace(0.02, 1, 16), np.linspace(0, 2 * math.pi, 60, endpoint=False)
    r, a = np.meshgrid(rows, columns, indexing="ij")
    waves = 1.0 * np.sin(r * 17 - 2 * math.pi * move) * (1.2 - r)
    m.grid(np.stack([39 * r * np.cos(a), 25 * r * np.sin(a), 3 + waves], axis=-1), "sea", sharp=180)
    for i in range(24):
        a = 2 * math.pi * i / 24
        size = 5 + 2 * math.sin(i * 2.3)
        m.rock(translate(40 * math.cos(a), 26 * math.sin(a), 0), (size * 1.4, size, size * 1.1), ("menhir", "pale")[i % 3 == 0], seed=570 + i, detail=9)
    for i, (x, y, k) in enumerate(((-36, 12, 1.0), (33, 16, 1.2), (41, -9, 0.8), (-43, -8, 0.8))):
        for b in range(5):
            lean = (b - 2) * 5 * k
            m.tube([Vector((x, y, 0)), Vector((x + lean * 0.5, y, 10 * k)), Vector((x + lean * 1.4, y - 1, (22 - abs(b - 2) * 3) * k))], [3 * k, 2.4 * k, 1.4 * k], ("coral", "violet")[i % 2], sharp=180, detail=7)
    # A shell which is as large as a door.
    place = frame(-4, 24, 2, rx=-12)
    for i in range(9):
        a = math.radians(-64 + 16 * i)
        m.tube([place @ Vector((0, 0, 0)), place @ Vector((13 * math.sin(a), 0, 15 * math.cos(a) + 2)), place @ Vector((21 * math.sin(a), -2, 25 * math.cos(a) + 3))], [2, 3.2, 3.4], "feather" if i % 2 else "bone", sharp=180, detail=8)
    if upgraded:
        m.blob(translate(-4, 19, 9), (4.6, 4.6, 4.6), "white", detail=14)
        for side in (-1, 1):
            m.lathe(translate(side * 24, 20, 2), [(4, 0), (3.4, 22), (5, 25), (5, 27)], "pale", detail=10)
            m.blob(translate(side * 24, 20, 32), (4, 4, 5), "blue flame", detail=12)
    if phase is None:
        return
    height = (27 if upgraded else 9) * (1 + 0.1 * swing(phase))
    for k in range(9):
        a = 2 * math.pi * k / 9
        reach = (13 if upgraded else 8) + 1.5 * swing(phase, 1, k / 3)
        c, s = math.cos(a), math.sin(a) * 0.7
        m.tube([Vector((4, -4, 2)), Vector((4 + reach * 0.4 * c, -4 + reach * 0.4 * s, height)), Vector((4 + reach * 0.85 * c, -4 + reach * 0.85 * s, height * 0.72)), Vector((4 + reach * c, -4 + reach * s, 3))], [2.2, 1.9, 1.5, 1], "falls", sharp=180, detail=6)


def wind_roost(m, phase=0.0):
    """An arch of rock with wind wheels, where the Galewings land."""
    m.tube([Vector(p) for p in ((-40, 0, -4), (-37, 0, 24), (-26, 0, 50), (0, 0, 62), (24, 0, 55), (34, 0, 30), (37, 0, -4))], [17, 12, 11, 9.5, 10, 11, 16], "pale", sharp=12, detail=9)
    m.tube([Vector(p) for p in ((-28, 0, 50), (-32, 0, 72), (-26, 0, 94))], [9, 7, 2], "pale", sharp=12, detail=8)
    m.tube([Vector(p) for p in ((24, 0, 54), (31, 0, 68), (29, 0, 80))], [8, 6, 1.6], "pale", sharp=12, detail=8)
    for i, (x, y, r) in enumerate(((-14, -4, 9), (6, -3, 8), (20, -4, 6))):
        foliage(m, translate(x, y, 68 - abs(x) * 0.2), (r, r * 0.8, 3.5), "leaves", seed=600 + i, count=8)
    # A nest.
    for i in range(16):
        a = 2 * math.pi * i / 16
        m.limb(Vector((13 * math.cos(a) - 2, 8 * math.sin(a), 70)), Vector((13 * math.cos(a + 0.7) - 2, 8 * math.sin(a + 0.7), 74 + (i % 3))), 1.6, 1.0, "wood")
    for i, (x, z, size) in enumerate(((-2, 40, 14), (-34, 24, 10), (31, 33, 10))):
        y = -4 if i == 0 else -15
        if i == 0:
            m.limb(Vector((x, 0, 56)), Vector((x, -3, z)), 1.2, 1.2, "wood")
        m.lathe(frame(x, y, z, rx=90), [(2.4, -1), (2.4, 2), (0.4, 4)], "gold", detail=9)
        if phase is not None:
            for k in range(6):
                blade = frame(x, y - 1.5, z, ry=60 * k + 60 * phase * (1 if i % 2 else -1))
                m.plate(blade, [(0, 0), (size * 0.42, size * 0.45), (size * 0.3, size), (-size * 0.05, size * 0.92)], 1, ("foam", "blue")[k % 2])


def beacon(m, upgraded=False, phase=0.0):
    """A round tower with stairs around it and a great fire on the top."""
    m.lathe(translate(0, 0, 0), [(25, 0), (20, 6), (15, 46), (14, 58), (21, 63), (21, 67)], "pale", detail=16, sharp=25)
    for i in range(20):
        a = math.radians(-168 + 17 * i)
        z = 3 + 2.8 * i
        radius = 21.5 - 0.105 * z
        box(m, frame(math.cos(a) * radius, math.sin(a) * radius, z - 3, rz=math.degrees(a)), (8.5, 6.5, 4), "menhir")
    arch(m, translate(-3, -21.5, 0), 10, 15, "menhir", "wood")
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        box(m, frame(math.cos(a) * 18.5, math.sin(a) * 18.5, 66, rz=math.degrees(a)), (3, 6, 5), "pale")
    trim = "gold" if upgraded else "iron"
    m.lathe(translate(0, 0, 66), [(7, 0), (5, 6), (14, 13), (15.4, 19)], trim, detail=14)
    for i in range(6):
        a = 2 * math.pi * i / 6
        base = Vector((14 * math.cos(a), 14 * math.sin(a), 82))
        spike(m, base, base + Vector((3 * math.cos(a), 3 * math.sin(a), 11 if upgraded else 7)), 1.8, trim)
    if upgraded:
        for z in (24, 42):
            m.ring(translate(0, 0, z), [(17 - z * 0.05, -1.5), (20 - z * 0.05, -1), (20 - z * 0.05, 1), (17 - z * 0.05, 1.5)], "gold", detail=18)
    if phase is None:
        return
    flames(m, translate(0, 0, 82), 12.5 if upgraded else 10, phase, 12, seed=610)
    if upgraded:
        for i in range(5):
            a = 2 * math.pi * i / 5
            z = 12 + 3 * swing(phase, 1, i / 5)
            m.tube([Vector((3 * math.cos(a), 3 * math.sin(a), 82)), Vector((5 * math.cos(a), 5 * math.sin(a) - 7, 82 + z * 0.5)), Vector((2 * math.cos(a), -7, 82 + z))], [3.4, 3.6, 0.3], "white fire", sharp=180, detail=8)


def thunder_spire(m, phase=0.0):
    """A needle of metal rings which pulls lightning out of a dark cloud."""
    for i in range(10):
        a = 2 * math.pi * i / 10
        standing(m, translate(20 * math.cos(a), 14 * math.sin(a), 0), (9, 8), 14 + 5 * math.sin(3 * a), "basalt", seed=620 + i, rough=0.18, square=(0.8, 0.8), detail=9)
    m.lathe(translate(0, 0, 0), [(17, 0), (13, 22), (8, 50), (4.5, 82), (0.6, 112)], "basalt", detail=8, sharp=20)
    for k, z in enumerate((26, 42, 57, 71, 84)):
        r = 15 - 2.1 * k
        m.ring(translate(0, 0, z), [(r, -1.8), (r + 3, -1), (r + 3, 1), (r, 1.8)], "gold", detail=18)
        for side in (-1, 1):
            m.limb(Vector((0, 0, z)), Vector((side * (r + 1), 0, z)), 1, 1, "gold")
    window(m, translate(0, -15.4, 2), 9, 14, "blue flame")
    generator = np.random.default_rng(630)
    for i in range(44):
        a, r = generator.uniform(0, 2 * math.pi), generator.uniform(0.1, 1) ** 0.6
        size = generator.uniform(7, 11) * (1.15 - 0.5 * r)
        m.blob(translate(39 * r * math.cos(a), 16 * r * math.sin(a), 119 + generator.uniform(-3, 5) + 5 * (1 - r)), (size * 1.2, size, size * 0.85), "storm", detail=11)
    if phase is None:
        return
    bolt = np.random.default_rng(640 + int(round(phase * 5)))
    for side in (-1, 1):
        points = [Vector((side * 22, -8, 113))]
        for k in range(5):
            t = (k + 1) / 5
            points.append(Vector((side * (24 - 17 * t) + (4.5 if k % 2 else -4.5) * side * (k < 4) + bolt.uniform(-2, 2), -9, 113 - 58 * t)))
        m.tube(points, [2.0, 1.9, 1.7, 1.6, 1.3, 1.0], "lightning", sharp=10, detail=6)


def cairn(m, phase=0.0):
    """Houses of the Pebblings: heaps of flat stones with round doors."""
    del phase
    for x, y, k, seed in ((-3, 4, 1.0, 650), (-29, -6, 0.62, 670), (27, -7, 0.7, 690)):
        for i in range(8):
            r = 22 * k * (1 - 0.108 * i)
            m.rock(frame(x + 1.4 * math.sin(i * 2.2 + seed) * k, y, 5.6 * i * k, rz=40 * i), (r, r * 0.8, 4.6 * k), ("menhir", "sandstone", "granite")[(i + seed) % 3], seed=seed + i, detail=12)
        m.blob(translate(x, y - 17.5 * k, 7 * k), (6.6 * k, 3, 8 * k), "dark", detail=14)
        for e in (-1, 1):
            m.blob(translate(x + e * 2.4 * k, y - 20 * k, 8.4 * k), (1.1, 1, 1.4), "pane", detail=8)
        foliage(m, translate(x, y, 44 * k), (7 * k, 6 * k, 3 * k), "leaves", seed=seed, count=6)


def scree_slope(m, phase=0.0):
    """Broken rock slides down from a cliff."""
    del phase
    standing(m, translate(8, 14, 0), (32, 15), 40, "menhir", seed=700, rough=0.2, square=(0.8, 0.8), detail=16)
    standing(m, translate(-17, 11, 0), (19, 12), 26, "menhir", seed=701, rough=0.2, square=(0.8, 0.8), detail=14)
    generator = np.random.default_rng(702)
    for i in range(85):
        t = generator.uniform(0, 1)
        x = generator.normal(2, 9 + 17 * t)
        size = generator.uniform(1.8, 4.6) * (0.7 + 0.6 * t)
        m.rock(translate(x, 2 - 24 * t, 19 * (1 - t) ** 1.4 * max(0, 1 - abs(x) / 44)), (size * 1.3, size, size), ("menhir", "sandstone", "granite")[i % 3], seed=710 + i, detail=8)
    for e in (-1, 1):
        m.blob(translate(9 + e * 3.4, -26, 6), (1.0, 0.9, 1.3), "pane", detail=8)
    standing(m, translate(9, -21, 0), (8, 6), 12, "sandstone", seed=703, detail=11)
    foliage(m, translate(12, 14, 35), (15, 8, 4), "leaves", seed=704, count=12)


def stone_circle(m, phase=0.0):
    """Four gates of stone around a fire which has a different color every time."""
    m.lathe(translate(0, 0, 0), [(43, 0), (42, 2)], "pale", squash=0.62, detail=28)
    m.lathe(translate(0, 0, 2), [(30, 0), (29, 0.8)], "menhir", squash=0.62, detail=28)
    for i, a in enumerate((140, 40, 215, 325)):
        a = math.radians(a)
        c = Vector((40 * math.cos(a), 25 * math.sin(a), 0))
        place = translate(*c) @ rotate(0, 0, (28, -28, -28, 28)[i])
        for side in (-1, 1):
            standing(m, place @ translate(side * 7, 0, 0), (4.4, 4), 25, "menhir", seed=730 + 2 * i + (side > 0))
        m.rock(place @ translate(0, 0, 26.5), (13.5, 4.6, 4.4), "menhir", seed=740 + i, rough=0.1, square=(0.4, 0.5), detail=12)
        m.blob(place @ translate(0, -4.6, 27), (2.3, 1.6, 2.3), ELEMENTS[i], detail=10)
    m.lathe(translate(0, 0, 2), [(8, 0), (6, 6), (10, 9), (10, 11)], "pale", detail=14)
    if phase is None:
        return
    color = ("holy", "blue flame", "fire", "white fire", "falls")[int(round(phase * 5)) % 5]
    for i in range(6):
        a = 2 * math.pi * i / 6
        z = 15 + 4 * swing(phase, 1, i / 4)
        m.tube([Vector((4 * math.cos(a), 4 * math.sin(a), 12)), Vector((5 * math.cos(a), 5 * math.sin(a), 12 + z * 0.4)), Vector((2 * swing(phase, 1, i / 6), 0, 12 + z))], [3.2, 3.4, 0.3], color, sharp=180, detail=8)


def moat(m, phase=0.0):
    """Clear water in front of the wall, and a bridge of stone."""
    move = 2 * math.pi * (0 if phase is None else phase)
    columns, rows = np.linspace(-134, 134, 170), np.linspace(-1, 1, 16)
    v, u = np.meshgrid(rows, columns, indexing="ij")
    edge = 9.5 + 2.0 * noise(np.stack([u / 16, np.zeros_like(u)], axis=-1), 61, 3)
    waves = 0.8 * np.sin(u / 4 + 2 * np.sin(v * 3) + move) + 0.6 * np.sin(u / 9 - v * 4 - move)
    m.grid(np.stack([u, v * edge, 0.9 + waves], axis=-1), "sea", closed_u=False, sharp=180)
    generator = np.random.default_rng(63)
    for side in (-1, 1):
        for i in range(44):
            x = -134 + 268 * (i + generator.uniform(0, 0.6)) / 44
            size = generator.uniform(2.2, 4.0)
            m.rock(translate(x, side * 11.5, 0), (size * 1.5, size * 1.1, size), ("menhir", "pale")[i % 3 == 0], seed=760 + i, detail=8)
    rows = [[(x, y, 1 + 6 * math.cos(math.pi * y / 36)) for x in (-12, 12)] for y in np.linspace(-17, 15, 10)]
    m.sheet(rows, "pale")
    for side in (-1, 1):
        for y in (-15, -5, 5, 14):
            z = 6 * math.cos(math.pi * y / 36)
            box(m, translate(side * 12, y, z - 3), (3, 3.4, 11), "menhir")
        m.tube([Vector((side * 12, y, 6.6 + 6 * math.cos(math.pi * y / 36))) for y in np.linspace(-16, 15, 8)], [1.4] * 8, "pale", sharp=180, detail=6)


def captain(m, phase=0.0):
    box(m, translate(0, 0, 0), (36, 24, 21), "pale")
    gable(m, translate(0, 0, 21), (42, 30, 17), "slate")
    arch(m, translate(-6, -12.4, 0), 9, 14, "menhir", "wood")
    window(m, translate(7, -12.4, 7), 6, 9, "pane")
    tower(m, translate(18, 4, 0), 8.5, 44, "pale", teeth=7, band="gold")
    m.lathe(translate(18, 4, 45), [(11, 0), (4, 11), (0.4, 27)], "slate", detail=12)
    window(m, translate(18, -4.6, 29), 4, 9, "pane")
    if phase is not None:
        m.sheet([[(18 + k * 2.6, 4 + 1.2 * swing(phase, 1, -k * 0.17), 81 - r * 1.5) for k in range(7)] for r in range(6)], "blue")
    m.limb(Vector((18, 4, 68)), Vector((18, 4, 83)), 0.8, 0.6, "gold")


def hill(m, place, radius, height):
    """A small hill of grass."""
    m.lathe(place, [(radius * math.cos(a), height * math.sin(a)) for a in np.linspace(0, math.pi / 2 * 0.99, 10)], "turf", squash=0.55, detail=28)


def tavern(m, phase=0.0):
    """A house under a hill of grass. Only its round door and windows are visible."""
    hill(m, translate(0, 6, 0), 38, 31)
    box(m, translate(0, -7, 0), (50, 12, 17), "brown")
    for x in (-24, -9, 9, 24):
        box(m, translate(x, -13.4, 0), (2.4, 1.2, 17), "wood")
    rows = [[(x, y, 31 - 8 * (x / 32) ** 2 - 0.5 * (4 - y)) for x in np.linspace(-32, 32, 15)] for y in np.linspace(4, -18, 5)]
    m.sheet(rows, "turf")
    m.lathe(frame(0, -12.4, 8, rx=90), [(7.6, 0), (7.6, 2), (6.2, 2.6)], "gold", detail=18)
    m.lathe(frame(0, -14, 8, rx=90), [(6.4, 0), (6.4, 1.6)], "wood", detail=18)
    for x in (-16.5, 16.5):
        m.lathe(frame(x, -12.8, 9, rx=90), [(5, 0), (5, 1.6)], "wood", detail=14)
        m.lathe(frame(x, -13.8, 9, rx=90), [(3.8, 0), (3.8, 1.4)], "pane", detail=14)
    chimney(m, translate(-15, 8, 22), 4.2, 17, "menhir")
    smoke(m, translate(-15, 8, 40), 3.6, 20, phase, 14, seed=69)
    foliage(m, translate(13, 5, 30), (9, 6, 4), "leaves", seed=770, count=8)
    box(m, translate(34, -16, 0), (2.2, 2.2, 23), "wood")
    box(m, translate(39, -16, 21), (12, 2, 2), "wood")
    m.lathe(translate(41, -16, 10), [(4, 0), (4.4, 1), (3.8, 8), (4.2, 9)], "gold", detail=10)
    m.blob(translate(41, -16, 19.6), (4, 4, 1.8), "white", detail=10)


def market(m, phase=0.0):
    del phase
    canopy(m, translate(-26, 3, 0), (24, 16, 20), ("blue", "bone"))
    canopy(m, translate(4, -3, 0), (26, 17, 21), ("leaves", "bone"))
    canopy(m, translate(33, 4, 0), (22, 16, 19), ("gold", "coral"))
    for x, y, top in ((-26, -2, "coral"), (4, -8, "gold"), (33, -1, "blue")):
        box(m, translate(x, y, 0), (19, 7, 8), "wood")
        for k in range(5):
            m.blob(translate(x - 7 + 3.5 * k, y - 0.6, 9), (1.8, 2.2, 1.7), top, detail=8)
    for x, y in ((-10, -12), (-14, -9), (20, -13)):
        m.lathe(translate(x, y, 0), [(2.8, 0), (3.6, 4), (2.8, 8)], "wood", detail=9)


def thieves_guild(m, phase=0.0):
    """An old boat turned over: nobody asks who lives below it."""
    del phase
    ribs = []
    for i in range(15):
        t = i / 14
        half = 15 * math.sin(math.pi * min(0.1 + 0.85 * t, 1)) ** 0.6
        ribs.append([(-32 + 64 * t, half * math.cos(a), 12 + (half * 0.95 + 4 * abs(2 * t - 1) ** 3) * math.sin(a)) for a in np.linspace(0, math.pi, 13)])
    m.sheet(ribs, "wood")
    for i in range(1, 14, 3):
        m.tube([Vector(p) * 1.0 + Vector((0, 0, 0.8)) for p in ribs[i]], [0.9] * 13, "brown", sharp=180, detail=5)
    m.tube([Vector(r[6]) + Vector((0, 0, 0.6)) for r in ribs], [1.6] * 15, "brown", sharp=180, detail=6)
    box(m, translate(0, 0, 0), (50, 22, 13), "menhir")
    window(m, translate(-10, -11.4, 0), 9, 13, "dark")
    for x in (5, 16):
        window(m, translate(x, -11.4, 3), 5.5, 7, "holy", pointed=False)
    m.limb(Vector((-20, -13, 0)), Vector((-20, -13, 17)), 0.9, 0.9, "wood")
    m.blob(translate(-20, -13, 19), (2.4, 2.4, 3), "blue flame", detail=10)
    m.lathe(translate(29, -10, 0), [(4, 0), (5, 5), (4, 10)], "brown", detail=10)


def well(m, phase=0.0):
    del phase
    m.ring(translate(0, 0, 0), [(8.5, 0), (13, 0), (12.4, 10), (8.5, 10)], "menhir", detail=12, sharp=20)
    m.lathe(translate(0, 0, 0), [(8.6, 0), (8.6, 7)], "sea", detail=12)
    for side in (-1, 1):
        box(m, translate(side * 11, 0, 8), (2.4, 2.4, 20), "wood")
    gable(m, translate(0, 0, 26), (31, 20, 11), "slate", rows=3)
    m.limb(Vector((-11, 0, 23)), Vector((11, 0, 23)), 1.1, 1.1, "wood")
    m.limb(Vector((0, 0, 23)), Vector((0, 0, 15)), 0.6, 0.6, "bone")
    m.lathe(translate(0, 0, 10), [(2.8, 0), (3.6, 5)], "wood", detail=9)


def statue(m, phase=0.0):
    """Four hands of stone carry a ball of gold."""
    del phase
    box(m, translate(0, 0, 0), (32, 23, 5), "menhir")
    m.lathe(translate(0, 0, 5), [(13, 0), (10, 3), (9, 9), (11, 11)], "pale", detail=14, sharp=25)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        m.tube([Vector((c * 5, s * 5, 15)), Vector((c * 11, s * 11, 23)), Vector((c * 12, s * 12, 32)), Vector((c * 7, s * 7, 38))], [3.4, 3, 2.7, 2.2], ("sandstone", "blue", "coral", "white")[i], sharp=180, detail=9)
        for k in (-1, 0, 1):
            base = Vector((c * 7 - s * 2.4 * k, s * 7 + c * 2.4 * k, 38))
            m.limb(base, base + Vector((-c * 2.5, -s * 2.5, 4)), 1.1, 0.7, ("sandstone", "blue", "coral", "white")[i])
    m.blob(translate(0, 0, 42), (8.4, 8.4, 8.4), "gold", detail=20)


# ---------------------------------------------------------------- Harbour


def bay(m, phase=0.0):
    """The river meets the sea in the left corner of the picture."""
    move = 2 * math.pi * (0 if phase is None else phase)
    rows, columns = np.linspace(0, 1, 40), np.linspace(0, 1, 120)
    v, u = np.meshgrid(rows, columns, indexing="ij")
    right = 92 - 58 * v ** 1.6 + 8 * noise(np.stack([v * 5, v * 0], axis=-1), 81, 2)
    x, y = -95 + (right + 95) * u, -14 + 84 * v
    waves = 1.0 * np.sin(y / 3.4 + 0.6 * np.sin(x / 13) + move) + 0.7 * np.sin(x / 9 + y / 6 - move)
    m.grid(np.stack([x, y, 0.6 + waves], axis=-1), "sea", closed_u=False, sharp=180)
    generator = np.random.default_rng(82)
    for i in range(50):
        k = int(generator.uniform(0, 1) * 39)
        size = generator.uniform(2.2, 4.8)
        spot = (right[k, 0], y[k, 0]) if i % 3 else (generator.uniform(-95, right[-1, 0]), 71)
        m.rock(translate(spot[0] + 1, spot[1] + generator.uniform(-1, 2), 0), (size * 1.5, size, size * 0.9), ("pale", "menhir")[i % 2], seed=800 + i, detail=8)


def shipyard(m, phase=0.0):
    del phase
    box(m, translate(-32, 32, 0), (44, 24, 18), "brown")
    gable(m, translate(-32, 32, 18), (50, 32, 15), "slate")
    window(m, translate(-32, 19.6, 0), 19, 14, "dark", pointed=False)
    window(m, translate(-15, 19.6, 6), 5, 7, "pane")
    for x in range(-60, 3, 9):
        for y in (0, 14):
            m.limb(Vector((x, y, -2)), Vector((x, y, 8)), 1.5, 1.5, "wood")
    for y in range(-1, 17, 4):
        box(m, translate(-30, y, 6), (66, 3.4, 2), "brown")
    m.limb(Vector((2, 14, 6)), Vector((2, 14, 40)), 1.9, 1.5, "wood")
    m.limb(Vector((2, 14, 38)), Vector((20, 2, 45)), 1.5, 1.1, "wood")
    m.limb(Vector((20, 2, 45)), Vector((20, 2, 24)), 0.6, 0.6, "bone")
    box(m, translate(20, 2, 17), (8, 7, 7), "pale")


def boat(m, phase=0.0):
    rows = []
    for i in range(13):
        t = i / 12
        half = 8.5 * math.sin(math.pi * min(0.12 + 0.8 * t, 1)) ** 0.7
        top = 8 + 9 * abs(2 * t - 1) ** 2.2
        rows.append([(-27 + 54 * t, y * half * k, z) for y, z, k in ((1, top, 1), (1, 3, 0.8), (0, 0, 0), (-1, 3, 0.8), (-1, top, 1))])
    m.sheet(rows, "brown")
    deck = [[(-23 + 46 * i / 8, side * 7.5 * math.sin(math.pi * (0.14 + 0.74 * i / 8)) ** 0.7, 7.5) for side in (-1, 1)] for i in range(9)]
    m.sheet(deck, "wood")
    m.limb(Vector((1, 0, 5)), Vector((1, 0, 52)), 1.4, 0.9, "wood")
    m.limb(Vector((1, -13, 42)), Vector((1, 13, 42)), 0.9, 0.9, "wood")
    if phase is not None:
        wind = 7 * (1 + 0.16 * swing(phase))
        m.sheet([[(3 + wind * math.sin(math.pi * r / 8) + 4 * c, -5.2 * c, 42 - 3.2 * r) for c in np.linspace(-2.4, 2.4, 9)] for r in range(9)], "blue")
    m.tube([Vector((24, 0, 15)), Vector((31, 0, 21)), Vector((36, 0, 20))], [2.4, 2.2, 1.2], "gold", sharp=180, detail=7)


# Everything is drawn in this order. Name: model, position of the middle of its bottom, whether it has moving parts, options.
BUILDINGS = {
    "dwelling3": (wind_roost, (268, 122), True, {}),
    "castle": (castle, (466, 140), True, {}),
    "captain": (captain, (318, 140), True, {}),
    "left_turret": (turret, (357, 147), True, {}),
    "right_turret": (turret, (575, 147), True, {}),
    "moat": (moat, (466, 153), True, {}),
    "tavern": (tavern, (308, 173), True, {}),
    "dwelling6": (elder_hollow, (92, 176), True, {}),
    "upgrade6": (elder_hollow, (92, 176), True, {"upgraded": True}),
    **{f"mage_guild{i}": (mage_guild, (218, 178), True, {"level": i}) for i in range(1, 6)},
    "wel2": (scree_slope, (540, 194), False, {}),
    "marketplace": (market, (392, 190), False, {}),
    "dwelling5": (thunder_spire, (603, 207), True, {}),
    "thieves_guild": (thieves_guild, (263, 207), False, {}),
    "dwelling1": (cairn, (420, 226), False, {}),
    "dwelling4": (beacon, (360, 224), True, {}),
    "upgrade4": (beacon, (360, 224), True, {"upgraded": True}),
    "special": (stone_circle, (532, 234), True, {}),
    "dwelling2": (tidepool, (226, 236), True, {}),
    "upgrade2": (tidepool, (226, 236), True, {"upgraded": True}),
    "bay": (bay, (74, 247), True, {}),
    "shipyard": (shipyard, (74, 247), False, {}),
    "boat": (boat, (116, 247), True, {}),
    "well": (well, (464, 246), False, {}),
    "statue": (statue, (296, 250), False, {}),
}

# Images of these buildings in the list of buildings have the same numbers as in the original towns.
ICONS = {
    0: "mage_guild3", 1: "thieves_guild", 2: "tavern", 3: "shipyard", 4: "well", 6: "castle", 7: "statue", 8: "left_turret", 9: "right_turret", 10: "marketplace",
    11: "wel2", 12: "moat", 13: "special", 15: "captain", 19: "dwelling1", 20: "dwelling2", 21: "dwelling3", 22: "dwelling4", 23: "dwelling5", 24: "dwelling6",
    25: "upgrade2", 27: "upgrade4", 29: "upgrade6",
}

# A part of the background without tents and mountains which is used for the images in the list of buildings.
# How much middle tones of buildings are darkened.
TONE = 1.9
ICON_SCENERY = (330, 190)


# ---------------------------------------------------------------- Adventure Map


def map_town(m, phase=None):
    """Two houses under grass and a heap of stones behind a low wall."""
    del phase
    for x, y, k in ((-42, 48, 1.0), (44, 52, 0.95)):
        hill(m, translate(x, y, 0), 30 * k, 30 * k)
        box(m, translate(x, y - 12, 0), (36 * k, 12, 17), "brown")
        m.lathe(frame(x, y - 18.4, 8.5, rx=90), [(7.4, 0), (7.4, 2)], "gold", detail=16)
        m.lathe(frame(x, y - 20, 8.5, rx=90), [(5.6, 0), (5.6, 1.6)], "wood", detail=16)
        m.lathe(frame(x + 13 * k, y - 18.4, 9, rx=90), [(4, 0), (4, 1.6)], "pane", detail=12)
    chimney(m, translate(-52, 50, 24), 4.5, 17, "menhir")
    for i in range(7):
        r = 19 * (1 - 0.12 * i)
        m.rock(translate(1.4 * math.sin(i * 2.2), 66, 8 * i), (r, r * 0.8, 6.2), ("menhir", "sandstone", "granite")[i % 3], seed=900 + i, detail=12)
    m.blob(translate(0, 52, 12), (7, 4, 10), "dark", detail=14)
    crystal(m, translate(0, 66, 53), 9, "blue flame")
    for i in range(26):
        x = -74 + 5.9 * i
        if abs(x) < 18:
            continue
        standing(m, translate(x, 6, 0), (4.6, 4), 15 + 3 * math.sin(i * 1.7), ("menhir", "pale")[i % 3 == 0], seed=920 + i, detail=9)
    for side in (-1, 1):
        standing(m, translate(side * 17, 4, 0), (5.6, 5), 25, "menhir", seed=950 + side)
        m.blob(translate(side * 17, -1.8, 14), (2.4, 1.6, 3), ("gold", "blue flame")[side > 0], detail=10)
    foliage(m, translate(64, 30, 11), (9, 8, 10), "leaves", seed=960, count=10)


def map_castle(m, phase=None):
    """The hall with its blue dome: simpler and with larger details than in the town."""
    del phase
    keep = translate(0, 46, 0)
    box(m, keep, (78, 34, 44), "pale", taper=0.95)
    for i in range(4):
        window(m, keep @ translate(-27 + 18 * i, -17.2, 24), 7.5, 15, "pane")
    box(m, keep @ translate(0, 0, 44), (81, 37, 4), "menhir")
    ribbed_dome(m, keep @ translate(0, 0, 50), 27, 27, ribs=8)
    m.blob(keep @ translate(0, 0, 82), (6, 6, 6), "white fire", detail=14)
    for i, side in enumerate((-1, 1)):
        tower(m, translate(side * 64, 12, 0), 12, 44, "pale", teeth=8, band="gold")
        window(m, translate(side * 64, -0.2, 20), 6.5, 13, "pane")
        if i == 0:
            brazier(m, translate(side * 64, 12, 46), 9, 0.1, seed=970)
        else:
            m.lathe(translate(side * 64, 12, 45), [(14, 0), (5, 12), (0.5, 30)], "slate", detail=12)
        box(m, translate(side * 38, 10, 0), (46, 12, 22), "pale")
        merlons(m, translate(side * 38, 10, 0), (46, 12, 22), "pale", step=10, height=5)
        banner(m, translate(side * 45, 3.6, 20), 9, 15, "blue")
        stream(m, translate(side * 27, 3.4, 0), 8, 21, None, reach=3)
        box(m, translate(side * 16, 7, 0), (9, 15, 33), "pale", taper=0.92)
        crystal(m, translate(side * 16, 7, 33), 7, "slate")
    box(m, translate(0, 8, 0), (28, 13, 29), "pale")
    arch(m, translate(0, 0.8, 0), 20, 23, "menhir", "wood")
