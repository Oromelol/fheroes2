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

"""Castles on the battlefield: walls, towers, a drawbridge, a moat and a keep.

Everything is placed by positions on the battlefield, which has a size of 640x443 pixels. The walls go from the top to the gate in the left
and back to the bottom. Every state of every part is a separate image. The numbers of images are the same as for castles of the original
game, except for the ground, the moat and the closed gate, which have numbers unused there. Only Knights can fortify their walls.
"""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

import palette
import studio
from studio import Model, frame, rotate, translate
from town import arch, box, brazier, flames, foliage, merlons, noise, spike, standing, tower, window
from town_duskmarch import horse_heads, lamp, thatched
from town_fourfold import crystal, ribbed_dome

WIDTH, HEIGHT = 640, 443
ELEVATION = math.radians(35)
SAMPLES = 20

# The ground must be calm: creatures stand on it.
palette.MATERIALS.update({
    "burnt slab": palette.material([35, 34, 62, 62, 61, 61, 60, 60, 59, 59, 58, 57, 56], palette.EMBER[:7], roughness=1.0, shine=0.0, gain=0.72, contrast=1.1, outline=0.9),
    "pale slab": palette.material([28, 27, 26, 25, 24, 23, 22, 21, 52, 51, 50, 49, 48, 47, 46], None, roughness=1.0, shine=0.0, gain=0.85, contrast=1.0, outline=0.9),
    "bog": palette.material([35, 35, 35, 84, 84, 83, 83, 82, 82, 81, 80, 79, 77, 74, 70], None, roughness=0.12, shine=1.0, gain=0.6, contrast=1.3, outline=1.0),
    "old slab": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23], None, roughness=1.0, shine=0.0, gain=0.72, contrast=1.1, outline=0.9),
})


def at(x, y, z=0.0):
    """A point of the ground which is seen at the given position of the battlefield."""
    return Vector((x - WIDTH / 2, (HEIGHT - y) / math.sin(ELEVATION), z))


def between(start, end):
    """A frame at the first point with X axis pointing to the second one. For walls of a castle its -Y axis looks outside."""
    way = end - start
    return Matrix.Translation(start) @ rotate(0, 0, math.degrees(math.atan2(way.y, way.x))), way.length


# Places of towers and of the ends of walls.
CORNER, TOP_TOWER, TOP_GATE, BOTTOM_GATE, BOTTOM_TOWER, END = (485, 73), (443, 153), (399, 237), (399, 321), (443, 405), (487, 489)
WALLS = ((CORNER, TOP_TOWER), (TOP_TOWER, TOP_GATE), (BOTTOM_GATE, BOTTOM_TOWER), (BOTTOM_TOWER, END))

THICKNESS = 13
GATE_HEIGHT = 58


def border(y):
    """Position of the wall at the given height of the picture."""
    if y < TOP_GATE[1]:
        return TOP_GATE[0] + (TOP_GATE[1] - y) * 44 / 84
    return BOTTOM_GATE[0] + max(y - BOTTOM_GATE[1], 0) * 44 / 84


# ---------------------------------------------------------------- Parts which are common for all castles

INTACT, BROKEN, DESTROYED = range(3)


def profile(state, seed):
    """The height of a wall along its length, relative to the height of an intact wall."""
    generator = np.random.default_rng(seed)
    middle = generator.uniform(0.42, 0.58)

    def height(t):
        rough = 0.06 * math.sin(23 * t + seed) + 0.05 * math.sin(41 * t + 2 * seed)
        if state == INTACT:
            return 1.0
        if state == BROKEN:
            return 1.0 - 0.72 * max(0, 1 - ((t - middle) / 0.40) ** 2) + rough * (abs(t - middle) < 0.4)
        return 0.05 + 0.5 * max(0, abs(t - 0.5) - 0.26) / 0.24 + rough

    return height


def stonework(m, place, length, height, shape, material, seed, course=9.0, stone=21.0):  # pylint: disable=too-many-locals
    """Rows of large stones. 'shape' is the relative height at every place."""
    generator = np.random.default_rng(seed)
    rows, count = round(height / course), max(round(length / stone), 2)
    course, stone = height / rows, length / count
    for row in range(rows):
        for i in range(count + row % 2):
            left = max((i - 0.5 * (row % 2)) * stone, 0)
            right = min((i + 1 - 0.5 * (row % 2)) * stone, length)
            top = shape((left + right) / 2 / length) * height
            size = min(top - row * course, course)
            if size < course * 0.35:
                continue
            crooked = 0.0 if size == course else 7.0
            offset = generator.uniform(-0.6, 0.6)
            box(m, place @ frame((left + right) / 2, offset, row * course, ry=generator.uniform(-crooked, crooked), rz=generator.uniform(-1, 1) * (1 + crooked)),
                (right - left - 0.5, THICKNESS + generator.uniform(-0.8, 0.8), size - 0.35), material)


def rubble(m, place, length, amount, material, seed, spread=15.0):
    generator = np.random.default_rng(seed)
    for i in range(amount):
        size = generator.uniform(2.6, 6.2)
        x, y = length * np.clip(generator.normal(0.5, 0.2), 0.03, 0.97), generator.normal(0, spread)
        m.rock(place @ frame(x, y, size * 0.25, rz=generator.uniform(0, 180)), (size * 1.25, size, size * 0.8), material, seed=seed + i, rough=0.1, square=(0.5, 0.5), detail=8)


def wall(m, number, state, style):
    """One of four walls."""
    place, length = between(at(*WALLS[number][0]), at(*WALLS[number][1]))
    height = style.height
    shape = profile(state, 10 + number)
    stonework(m, place, length, height, shape, style.stone, 20 + number)
    if state != INTACT:
        rubble(m, place, length, (0, 14, 24)[state], style.stone, 30 + number, spread=(0, 14, 12)[state])
    if state != DESTROYED:
        style.crown(m, place, length, height, shape)


def back_wall(m, style):
    """The wall behind the castle is seen from the inside. It can not be damaged."""
    place, length = between(at(*CORNER), at(664, CORNER[1]))
    height = style.height
    stonework(m, place, length, height, lambda t: 1.0, style.stone, 25)
    style.crown(m, place, length, height, lambda t: 1.0)
    style.inside(m, place, length, height)
    style.tower(m, Matrix.Translation(at(*CORNER)), False)


def ruin(m, radius, height, style, seed):
    """What is left of a round tower."""
    generator = np.random.default_rng(seed)
    count = 11
    for i in range(count):
        a = 2 * math.pi * i / count
        for row in range(6):
            top = height * (0.55 + 0.45 * math.sin(a + 2.4)) * generator.uniform(0.8, 1.1)
            if row * height / 6 > top:
                continue
            box(m, frame(radius * math.cos(a + 0.28 * (row % 2)), radius * math.sin(a + 0.28 * (row % 2)), row * height / 6, rz=math.degrees(a + 0.28 * (row % 2)) + generator.uniform(-4, 4)),
                (6, 2 * math.pi * radius / count - 0.4, height / 6 - 0.3), style.stone)
    rubble(m, translate(-radius * 1.5, 0, 0), radius * 3, 14, style.stone, seed, spread=radius * 0.8)


def bridge(m, angle, style):
    """The hinge is at the gate, the bridge goes to the left. Chains hold its far end."""
    length = 66
    place = Matrix.Translation(at(378, 256, 2)) @ rotate(0, angle, 0)
    half = 17 / math.sin(ELEVATION)
    for i in range(9):
        box(m, place @ translate(-(i + 0.5) * length / 9, 0, 0), (length / 9 - 0.5, 2 * half, 3), style.plank)
    for side in (-1, 1):
        box(m, place @ translate(-length / 2, side * (half - 3), 2.6), (length, 4, 2), style.plank_frame)
        corner = place @ Vector((-length + 4, side * (half - 3), 4))
        top = at(389, 256, GATE_HEIGHT - 4) + Vector((0, side * half, 0))
        sag = Vector((0, 0, -5 if angle < 45 else -1))
        m.chain([corner, corner.lerp(top, 0.5) + sag, top], 2.0, style.chain)


def broken_bridge(m, style):
    generator = np.random.default_rng(40)
    half = 17 / math.sin(ELEVATION)
    for i in range(8):
        y = (i + 0.5) / 8 * 2 * half - half
        near, far = generator.uniform(8, 22), generator.uniform(3, 14)
        box(m, Matrix.Translation(at(378, 256, 1)) @ frame(-near / 2, y, 0, ry=generator.uniform(-4, 9)), (near, 2 * half / 8 - 0.6, 3), style.plank)
        if i % 3:
            box(m, Matrix.Translation(at(312, 256, 1)) @ frame(far / 2, y, 0, ry=generator.uniform(-9, 4)), (far, 2 * half / 8 - 0.6, 3), style.plank)
    for x, y, turn in ((338, 246, 35), (350, 266, -20), (328, 270, 70)):
        box(m, Matrix.Translation(at(x, y, 1)) @ rotate(6, 4, turn), (24, 5, 2.6), style.plank)
    rubble(m, Matrix.Translation(at(376, 256)), 30, 16, style.stone, 41, spread=30)


def gate(m, style, closed):
    """A passage on the top of the gate connects two towers. Creatures walk below it."""
    place, length = between(at(*TOP_GATE), at(*BOTTOM_GATE))
    box(m, place @ translate(length / 2, 0, GATE_HEIGHT), (length, 25, 12), style.stone)
    for i in range(7):
        for side in (-1, 1):
            box(m, place @ translate((i + 0.5) / 7 * length, side * 11, GATE_HEIGHT + 12), (length / 7 * 0.55, 3.4, 7), style.stone)
    for k in (0, 1):
        box(m, place @ translate(length * k, 0, 0), (34, 25, GATE_HEIGHT), style.stone)
    style.gate(m, place @ translate(length / 2, 0, GATE_HEIGHT), length)
    if closed:
        bridge(m, 62, style)


def yard(m, style):
    """The ground behind the walls."""
    generator = np.random.default_rng(50)
    rows = []
    for y in np.linspace(66, 470, 60):
        left = border(y) + 3 * math.sin(y * 0.31)
        rows.append([at(left + (670 - left) * t, y, 0.3 + 0.5 * generator.uniform()) for t in np.linspace(0, 1, 40)])
    m.sheet(rows, style.soil)
    y, row = 72.0, 0
    while y < 460:
        depth = generator.uniform(13, 17)
        x = border(y) - 4 + 17 * (row % 2)
        while x < 660:
            width = generator.uniform(24, 36)
            if generator.uniform() > style.holes:
                box(m, Matrix.Translation(at(x + width / 2, y + depth / 2, 0)) @ rotate(0, 0, generator.uniform(-1.6, 1.6)),
                    (width - 1.2, depth / math.sin(ELEVATION) - 2.2, 1.8 + generator.uniform(0, 0.5)), style.slab, taper=0.96)
            x += width
        y += depth
        row += 1


def moat(m, style):
    """It bends around the gate at the same distance from the walls."""
    columns = np.linspace(-1, 1, 20)
    rows, heats = [], []

    def middle(y):
        return 331 + abs(y - 256) * 22 / 42

    for y in np.linspace(40, 480, 200):
        half = 17 + 2.5 * noise(np.array([[y / 17, 3.0]]), 51, 3)[0]
        rows.append([at(middle(y) + half * v, y, 0.6 + style.waves * (math.sin(y / 5 + 2.4 * math.sin(v * 3)) + 0.7 * math.sin(y / 11 - 4 * v))) for v in columns])
        heats.append([0.92 - 0.45 * v * v + 1.1 * noise(np.array([[y / 9, v * 1.4]]), 52, 3)[0] for v in columns])
    points = np.array([[tuple(p) for p in row] for row in rows])
    if style.water == "lava":
        count = len(columns)
        faces = [(i * count + j, (i + 1) * count + j, (i + 1) * count + j + 1, i * count + j + 1) for i in range(len(rows) - 1) for j in range(count - 1)]
        m.add(points.reshape(-1, 3), faces, "lava", sharp=180, heat=np.clip(heats, 0.25, 1.5).ravel())
    else:
        m.grid(points, style.water, closed_u=False, sharp=180)
    generator = np.random.default_rng(53)
    for side in (-1, 1):
        for i in range(64):
            y = 42 + 430 * (i + generator.uniform(0, 0.6)) / 64
            size = generator.uniform(2.6, 5.0)
            m.rock(Matrix.Translation(at(middle(y) + side * 19.5 + generator.uniform(-2, 2), y)), (size * 1.2, size * 1.5, size * 0.8), style.bank[i % len(style.bank)], seed=54 + i, detail=8)
            if style.reed and i % 2 and abs(y - 256) > 26:
                for _ in range(3):
                    foot = at(middle(y) + side * 17 + generator.uniform(-2, 2), y + generator.uniform(-2, 2))
                    m.limb(foot, foot + Vector((generator.uniform(-3, 3), 0, generator.uniform(9, 17))), 0.8, 0.3, style.reed)


# ---------------------------------------------------------------- Differences between castles


def teeth(length, step):
    count = max(round(length / step), 2)
    return [((i + 0.5) / count, length / count) for i in range(count)]


class CinderCourt:
    """Black walls with tusks and with fire inside."""

    stone, plank, plank_frame, chain = "wall", "wood", "obsidian", "steel"
    height = 63
    soil, slab, holes = "scorched", "burnt slab", 0.05
    water, waves, bank, reed = "lava", 0.3, ("cliff",), None

    @staticmethod
    def crown(m, place, length, height, shape):
        for i, (t, step) in enumerate(teeth(length, 23)):
            if shape(t) < 0.99:
                continue
            base = place @ translate(t * length, 0, height)
            box(m, base, (step * 0.56, THICKNESS + 2, 8), "obsidian")
            if i % 2:
                m.tube([base @ Vector((0, 0, 6)), base @ Vector((0, -5, 15)), base @ Vector((0, -4, 27))], [4.2, 3.2, 0.3], "bone", sharp=180, detail=8)
            for side in (-1, 1):
                window(m, place @ translate(t * length, side * 7.4, height * 0.42) @ rotate(0, 0, 0 if side < 0 else 180), 11, 19)
        if shape(0.5) > 0.99:
            for side in (-1, 1):
                box(m, place @ translate(length / 2, side * 7, height - 5), (length, 2.6, 4), "gold")

    @staticmethod
    def inside(m, place, length, height):
        for t in (0.35, 0.62, 0.89):
            box(m, place @ translate(t * length, -8, 0), (9, 7, height * 0.9), "obsidian", taper=0.6)
        for t in (0.485, 0.755):
            window(m, place @ translate(t * length, -8, 4), 13, 20)

    @staticmethod
    def tower(m, place, turret):
        tower(m, place, 16.5, 84, "wall", teeth=9)
        for a in (-55, -120):
            window(m, place @ rotate(0, 0, a + 90) @ translate(0, -16.4, 46), 6, 15)
        if not turret:
            return
        top = place @ translate(0, 0, 84)
        m.lathe(top, [(12.5, 0), (12, 25), (16, 28)], "obsidian", detail=10, sharp=20)
        for a in range(-170, 40, 42):
            window(m, top @ rotate(0, 0, a + 90) @ translate(0, -12.4, 6), 6, 15)
        spike(m, top @ Vector((0, 0, 27)), top @ Vector((0, 0, 60)), 16.5, "roof", 10)
        for a in (-150, -90, -30, 30):
            base = top @ rotate(0, 0, a)
            m.tube([base @ Vector((14, 0, 26)), base @ Vector((20, 0, 29)), base @ Vector((20, 0, 41))], [3, 2.4, 0.3], "bone", sharp=180, detail=7)

    @staticmethod
    def gate(m, place, length):
        for i in range(6):
            x = (i - 2.5) * length / 8
            spike(m, place @ Vector((x, -10, 1)), place @ Vector((x, -10, -15)), 3, "bone", 7)
        for side in (-1, 1):
            m.tube([place @ Vector((side * 34, -6, 14)), place @ Vector((side * 30, -18, 24)), place @ Vector((side * 22, -20, 40))], [6, 4.6, 0.4], "bone", sharp=180, detail=9)

    @staticmethod
    def keep(m):
        merlon = {"step": 11, "height": 6}
        box(m, translate(0, 0, 0), (66, 60, 62), "wall", taper=0.93)
        merlons(m, translate(0, 0, 0), (61, 55, 62), "wall", **merlon)
        box(m, translate(0, 0, 62), (44, 40, 34), "obsidian", taper=0.92)
        merlons(m, translate(0, 0, 62), (40, 36, 34), "wall", **merlon)
        box(m, translate(0, 0, 96), (25, 23, 17), "obsidian", taper=0.88)
        brazier(m, translate(0, 0, 112), 11, 0.1, seed=2)
        for turn in (0, -90):
            for x in (-17, 17):
                window(m, rotate(0, 0, turn) @ translate(x, -31 if turn == 0 else -34, 28), 9, 21)
            window(m, rotate(0, 0, turn) @ translate(0, -20.4 if turn == 0 else -22.4, 70), 9, 18)
        for side in (-1, 1):
            base = Vector((side * 19, 0, 92))
            m.tube([base, base + Vector((side * 13, 0, 8)), base + Vector((side * 19, 0, 24)), base + Vector((side * 11, 0, 42))], [6.6, 5.6, 4, 0.4], "bone", sharp=180, detail=9)

    @staticmethod
    def wreck(m):
        for x, y, size in ((-12, -8, 9), (14, -14, 7)):
            flames(m, translate(x, y, 10), size, 0.3, seed=int(size))


class Fourfold:
    """White-gold walls with blue domes. All four elements live there."""

    stone, plank, plank_frame, chain = "pale", "wood", "gold", "gold"
    height = 62
    soil, slab, holes = "meadow", "pale slab", 0.13
    water, waves, bank, reed = "sea", 0.7, ("menhir", "pale", "menhir"), None

    @staticmethod
    def crown(m, place, length, height, shape):
        for i, (t, step) in enumerate(teeth(length, 23)):
            if shape(t) < 0.99:
                continue
            base = place @ translate(t * length, 0, height)
            box(m, base @ translate(0, 0, -3), (step, THICKNESS + 4, 4), "slate")
            if i % 2:
                crystal(m, base @ translate(0, 0, 0), 13, ("fire", "blue flame", "foam")[i // 2 % 3])
            else:
                box(m, base, (step * 0.6, THICKNESS + 1, 8), "pale")
            for side in (-1, 1):
                arch(m, place @ translate(t * length, side * 7, height * 0.2) @ rotate(0, 0, 0 if side < 0 else 180), 15, 29, "gold", "slate")

    @staticmethod
    def inside(m, place, length, height):
        del height
        for i, t in enumerate((0.3, 0.6, 0.93)):
            foliage(m, place @ translate(t * length, -13, 5), (12, 7, 8), ("leaves", "teal leaves", "leaves")[i], seed=60 + i, count=12)

    @staticmethod
    def tower(m, place, turret):
        tower(m, place, 16, 82, "pale", teeth=9, band="gold")
        for a in (-55, -120):
            window(m, place @ rotate(0, 0, a + 90) @ translate(0, -15.8, 50), 6, 16, "pane")
        top = place @ translate(0, 0, 82)
        if not turret:
            foliage(m, top @ translate(0, 0, 3), (14, 14, 6), "leaves", seed=64, count=16)
            return
        for i in range(7):
            a = 2 * math.pi * (i + 0.5) / 7
            foot = Vector((13 * math.cos(a), 13 * math.sin(a), 0))
            m.limb(top @ foot, top @ (foot + Vector((0, 0, 25))), 2.1, 2.1, "pale")
        m.blob(top @ translate(0, 0, 12), (7.5, 7.5, 9), "blue flame", detail=14)
        m.lathe(top @ translate(0, 0, 24), [(17, 0), (17.5, 4)], "pale", detail=18, sharp=25)
        ribbed_dome(m, top @ translate(0, 0, 28), 16, 17, ribs=7)
        spike(m, top @ Vector((0, 0, 44)), top @ Vector((0, 0, 60)), 2.4, "gold")

    @staticmethod
    def gate(m, place, length):
        for i in range(4):
            crystal(m, place @ translate((i - 1.5) * length / 5, 0, 12), 13, ("fire", "leaves", "blue flame", "foam")[i])
        box(m, place @ translate(0, -13, 3), (length * 0.8, 2, 6), "slate")

    @staticmethod
    def keep(m):
        m.lathe(translate(0, 0, 0), [(39, 0), (37, 10), (35, 58), (39, 62), (39, 66)], "pale", detail=10, sharp=20)
        m.ring(translate(0, 0, 56), [(35, -2), (37.4, -1.6), (37.4, 1.6), (35, 2)], "gold", detail=20)
        for a in range(-162, 20, 36):
            arch(m, rotate(0, 0, a + 90) @ translate(0, -35, 18), 13, 30, "gold", "pane")
        m.lathe(translate(0, 0, 66), [(28, 0), (28, 20), (30, 22)], "pale", detail=22, sharp=25)
        for a in range(-160, 20, 26):
            window(m, rotate(0, 0, a + 90) @ translate(0, -28.2, 3), 6, 14, "pane")
        ribbed_dome(m, translate(0, 0, 88), 28, 29, ribs=9)
        m.lathe(translate(0, 0, 116), [(5, 0), (4, 6), (6, 8)], "gold", detail=12)
        m.blob(translate(0, 0, 130), (8, 8, 8), "white fire", detail=16)

    @staticmethod
    def wreck(m):
        for i in range(5):
            m.rock(frame(-14 + 9 * i, -24 + 5 * (i % 2), 8, ry=20 * i, rz=31 * i), (9, 7, 2.6), "slate", seed=70 + i, detail=9)
        m.blob(translate(4, -12, 14), (8, 8, 8), "white fire", detail=14)


class Duskmarch:
    """Old broken walls repaired with wood and thatch."""

    stone, plank, plank_frame, chain = "old wall", "wood", "bark", "iron"
    height = 58
    soil, slab, holes = "moor", "old slab", 0.24
    water, waves, bank, reed = "bog", 0.6, ("old wall", "granite", "old wall"), "turf"

    @staticmethod
    def crown(m, place, length, height, shape):
        generator = np.random.default_rng(66)
        for t, step in teeth(length, 23):
            if shape(t) > 0.99:
                box(m, place @ translate(t * length, 0, height), (step * 0.56, THICKNESS, generator.uniform(4, 9)), "old wall")
        # Stakes stand along the outer side, a platform for archers is behind them.
        for t, step in teeth(length, 8.5):
            if shape(t) < 0.99:
                continue
            foot = place @ translate(t * length, -THICKNESS / 2 - 2, height - 12)
            m.tube([foot @ Vector((0, 0, 0)), foot @ Vector((0, 0, 21)), foot @ Vector((0, 0, 29 + generator.uniform(-2, 2)))], [step * 0.46, step * 0.44, 0.4], "wood", sharp=180, detail=7)
        for t, step in teeth(length, 23):
            if shape(t) > 0.99:
                box(m, place @ translate(t * length, THICKNESS / 2 + 2, height - 5), (step, 9, 3), "wood")
                m.limb(place @ Vector((t * length, 7, height - 20)), place @ Vector((t * length, 13, height - 5)), 1.6, 1.6, "bark")

    @staticmethod
    def inside(m, place, length, height):
        for i, t in enumerate((0.38, 0.66, 0.94)):
            standing(m, place @ translate(t * length, -14, 0), (8, 5), (44, 52, 38)[i], "menhir", seed=67 + i)
        for t in (0.52, 0.8):
            lamp(m, place @ translate(t * length, -10, height * 0.45), 6, None)

    @staticmethod
    def tower(m, place, turret):
        generator = np.random.default_rng(68)
        m.lathe(place, [(20, 0), (17, 12), (15.6, 72), (18, 76)], "old wall", sharp=25, detail=12)
        for i in range(10):
            a = 2 * math.pi * i / 10
            box(m, place @ frame(math.cos(a) * 15.4, math.sin(a) * 15.4, 75, rz=math.degrees(a)), (5, 9.4, 3 + generator.uniform(0, 11 if not turret else 4)), "old wall", taper=0.9)
        for a, z in ((-70, 44), (-125, 24)):
            window(m, place @ rotate(0, 0, a + 90) @ translate(0, -16.8, z), 6, 16, "dark")
        if not turret:
            return
        top = place @ translate(0, 0, 78)
        box(m, top, (27, 25, 9), "wood")
        for x in (-11, 11):
            for y in (-10, 10):
                m.limb(top @ Vector((x, y, 0)), top @ Vector((x, y, 29)), 1.8, 1.8, "wood")
        lamp(m, top @ translate(0, -2, 9), 8, None)
        m.lathe(top @ translate(0, 0, 27), [(23, 0), (11, 12), (0.8, 29)], "thatch", detail=13)

    @staticmethod
    def gate(m, place, length):
        for i in range(9):
            x = (i - 4) * length / 13
            m.limb(place @ Vector((x, -9, 0)), place @ Vector((x, -9, -14)), 1.3, 1.0, "iron")
        for side in (-1, 1):
            lamp(m, place @ translate(side * length * 0.3, 0, 12), 8, None)

    @staticmethod
    def keep(m):
        m.lathe(translate(-4, 6, 0), [(37, 0), (34, 10), (32, 56), (35, 60)], "old wall", detail=10, sharp=20)
        for a in range(-150, 10, 40):
            window(m, translate(-4, 6, 0) @ rotate(0, 0, a + 90) @ translate(0, -32.4, 26), 8, 20, "pane")
        for i in range(12):
            a = 2 * math.pi * i / 12
            box(m, translate(-4, 6, 0) @ frame(math.cos(a) * 32, math.sin(a) * 32, 59, rz=math.degrees(a)), (5, 13, 5 + 4 * math.sin(i * 2.3)), "old wall")
        box(m, translate(-4, 6, 58), (54, 34, 26), "wood")
        for i in range(6):
            box(m, translate(-28 + 9.6 * i, -11.6, 58), (2.6, 1.8, 26), "bark")
        for x in (-18, 1):
            window(m, translate(x + 5, -11.8, 67), 7, 13, "pane")
        thatched(m, translate(-4, 6, 83), (64, 50, 36), seed=69)
        horse_heads(m, translate(-4, 6, 83), 64, 37, "gold")

    @staticmethod
    def wreck(m):
        for i in range(6):
            box(m, frame(-20 + 8 * i, -20 + 6 * (i % 3), 5, ry=30 - 17 * i, rz=40 * i), (30, 4, 4), "wood")
        m.lathe(frame(4, -4, 18, rx=28, ry=-16), [(25, 0), (12, 9), (2, 15)], "thatch", detail=12)


# ---------------------------------------------------------------- Images


def keep_model(m, style, destroyed):
    if destroyed:
        ruin(m, 31, 58, style, 71)
        style.wreck(m)
    else:
        style.keep(m)
    turn = style.turn if hasattr(style, "turn") else -22
    m.transformed(Matrix.Translation(at(601, 303 - 14)) @ rotate(0, 0, turn))


def small_tower(m, style, kind):
    """Its images are placed by the engine: they are relative to the middle of the bottom."""
    if kind == "ruin":
        ruin(m, 16, 48, style, 72)
    else:
        style.tower(m, translate(0, 0, 0), kind == "turret")


def parts():
    """All images: number -> function, arguments, and whether the image has its place on the battlefield."""
    result = {0: (moat, (), True), 1: (yard, (), True), 2: (back_wall, (), True), 4: (gate, (False,), True), 25: (gate, (True,), True)}
    for number in range(4):
        for i, state in enumerate((INTACT, BROKEN, DESTROYED)):
            result[5 + 4 * i + number] = (wall, (number, state), True)
    result.update({17: (small_tower, ("",), False), 18: (small_tower, ("turret",), False), 19: (small_tower, ("ruin",), False)})
    result.update({20: (keep_model, (False,), True), 26: (keep_model, (True,), True)})
    result.update({21: (bridge, (0,), True), 22: (bridge, (31,), True), 23: (bridge, (62,), True), 24: (broken_bridge, (), True)})
    return result


STYLES = {"cinder_court": CinderCourt, "fourfold": Fourfold, "duskmarch": Duskmarch}

COUNT = 27

# Middle tones are made darker, see studio.render(). Parts which continue other parts have no outlines, or lines would be seen between them.
TONES = {"cinder_court": 1.4, "fourfold": 1.8, "duskmarch": 1.4}
OUTLINED = (17, 18, 19, 20, 26)


def image(name, number):
    if number not in parts():
        return studio.Sprite(np.zeros((1, 1), np.uint8), np.full((1, 1), studio.TRANSFORM_SKIP), 0, 0)
    make, arguments, is_placed = parts()[number]
    m = Model()
    if make in (wall, bridge, keep_model, small_tower):
        style_first = {wall: 2, bridge: 1, keep_model: 0, small_tower: 0}[make]
        arguments = (*arguments[:style_first], STYLES[name], *arguments[style_first:])
    else:
        arguments = (STYLES[name], *arguments)
    make(m, *arguments)
    sprite = studio.render(m, elevation=ELEVATION, samples=SAMPLES, shadow=number not in (0, 1), tone=TONES[name], outlined=number in OUTLINED)
    if not is_placed:
        return sprite
    # Everything outside of the battlefield is not needed.
    left, top = max(-WIDTH // 2 - sprite.x, 0), max(-HEIGHT - sprite.y, 0)
    right, bottom = WIDTH // 2 - sprite.x, -sprite.y
    pixels, transform = sprite.pixels[top:bottom, left:right], sprite.transform[top:bottom, left:right]
    return studio.Sprite(pixels, transform, sprite.x + left + WIDTH // 2, sprite.y + top + HEIGHT).cropped()
