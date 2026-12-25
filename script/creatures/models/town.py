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

"""Helpers for towns modelled by script: architecture, ground, sky and placing of buildings on the screen of a town.

A town is one picture of 640 x 256 pixels, and every building is a separate image which is drawn over it. All of them are rendered by the
same camera. It looks from above more than the camera of the battlefield does, so there is enough ground to put all buildings on.
"""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

import palette
import studio
from studio import Model, frame, translate

WIDTH, HEIGHT = 640, 256
ELEVATION = math.radians(24)

# Materials which only towns need. The ground must be darker and calmer than buildings and creatures.
palette.MATERIALS.update({
    "scorched": palette.material([35, 62, 62, 61, 61, 60, 60, 59, 59, 58, 57, 56, 55, 54, 53, 52, 51], palette.EMBER[:9], roughness=1.0, shine=0.0, gain=0.7, contrast=1.7, outline=0.8),
    "far rock": palette.material([35, 62, 197, 197, 196, 196, 195, 195, 194, 194, 193, 212], [195, 193, 191, 211, 210, 209, 208], roughness=1.0, shine=0.0, gain=0.85, contrast=1.3, outline=0.9),
    "red rock": palette.material([35, 35, 62, 62, 61, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50], palette.EMBER[:9], roughness=1.0, shine=0.0, gain=0.9, contrast=1.45, outline=0.7),
    "cliff": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24], palette.EMBER[:9], roughness=1.0, shine=0.0, gain=0.75, contrast=1.2, outline=0.8),
    "obsidian": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 25, 23, 20, 16, 12], palette.EMBER[:10], roughness=0.25, shine=1.0, gain=0.8, contrast=1.3, outline=0.6),
    "wall": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20], palette.EMBER[:11], roughness=0.9, shine=0.1, gain=0.85, contrast=1.25),
    "roof": palette.material([197, 196, 195, 194, 193, 192, 191, 190, 189, 188, 187], palette.EMBER, roughness=0.7, shine=0.2, gain=0.68, contrast=1.35),
    "wood": palette.material([62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49], palette.EMBER, roughness=0.9, shine=0.05, gain=0.85, contrast=1.2),
    "sulfur": palette.material([130, 128, 126, 124, 122, 120, 118, 116, 114, 113, 112, 111, 110], None, roughness=1.0, shine=0.0, gain=0.8, contrast=1.45),
    "canvas": palette.material([61, 58, 55, 52, 50, 48, 46, 45, 44, 43, 42, 41, 40, 39], palette.EMBER, roughness=1.0, shine=0.0, gain=0.85, contrast=1.3),
    "sea": palette.material([35, 174, 173, 172, 171, 170, 169, 168, 167, 166, 165, 163, 161], None, roughness=0.15, shine=1.0, gain=0.7, contrast=1.3, outline=1.0),
    # A green valley.
    "meadow": palette.material([107, 106, 105, 104, 103, 102, 101, 100, 99, 98, 97, 96, 95, 94, 93], None, roughness=1.0, shine=0.0, gain=0.72, contrast=1.7, outline=0.8),
    "turf": palette.material([107, 105, 103, 101, 100, 99, 98, 97, 96, 95, 94, 93, 92, 91, 90], None, roughness=1.0, shine=0.0, gain=0.85, contrast=1.4),
    "leaves": palette.material([107, 106, 104, 102, 100, 98, 96, 95, 94, 92, 91, 90, 89, 88], None, roughness=1.0, shine=0.0, gain=0.95, contrast=1.4, outline=0.6),
    "far tree": palette.material([35, 107, 107, 106, 106, 105, 105, 104, 104, 103, 102, 101, 100], None, roughness=1.0, shine=0.0, gain=0.8, contrast=1.3, outline=0.8),
    "autumn": palette.material([62, 213, 212, 211, 210, 209, 208, 207, 206, 205, 204, 203, 202, 201], None, roughness=1.0, shine=0.0, gain=0.85, contrast=1.4, outline=0.6),
    "blossom": palette.material([22, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10], None, roughness=1.0, shine=0.0, gain=0.95, contrast=1.4, outline=0.6),
    "teal leaves": palette.material([174, 173, 172, 171, 170, 169, 168, 167, 166, 165, 164, 163, 162, 161, 160], None, roughness=1.0, shine=0.0, gain=0.95, contrast=1.4, outline=0.6),
    "bark": palette.material([35, 62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49, 48, 47], None, roughness=1.0, shine=0.0, gain=0.95, contrast=1.4),
    "blue rock": palette.material([82, 80, 79, 78, 77, 76, 75, 74, 73, 72, 71, 70, 69, 68], None, roughness=1.0, shine=0.0, gain=0.85, contrast=1.3, outline=0.9),
    "snow": palette.material([71, 69, 67, 65, 64, 63, 13, 12, 11, 10, 10], None, roughness=1.0, shine=0.0, gain=1.0, contrast=1.2, outline=0.95),
    "slate": palette.material([84, 83, 82, 81, 80, 79, 78, 77, 76, 75, 74, 73, 72, 71, 70, 69, 68, 67], palette.EMBER, roughness=0.5, shine=0.5, gain=0.85, contrast=1.3),
    "pale": palette.material([60, 58, 56, 54, 52, 50, 48, 47, 46, 45, 44, 43, 42, 41, 40, 39, 38, 37], palette.EMBER, roughness=0.9, shine=0.05, gain=0.88, contrast=1.3),
    "trail": palette.material([60, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49, 48, 47], None, roughness=1.0, shine=0.0, gain=0.8, contrast=1.2),
    "falls": palette.material([166, 163, 160, 157, 155, 154, 153, 152, 12, 11, 10, 10], None, roughness=0.5, shine=0.5, gain=1.0, contrast=1.3, outline=0.8),
    # A moor at dusk.
    "moor": palette.material([35, 35, 107, 107, 106, 106, 105, 105, 104, 104, 103, 102, 101], None, roughness=1.0, shine=0.0, gain=0.72, contrast=1.6, outline=0.8),
    "heather": palette.material([151, 151, 150, 150, 149, 148, 147, 146, 145, 144, 143, 142], None, roughness=1.0, shine=0.0, gain=0.68, contrast=1.6, outline=0.8),
    "dry grass": palette.material([62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51], None, roughness=1.0, shine=0.0, gain=0.72, contrast=1.6, outline=0.8),
    "marsh": palette.material([35, 35, 84, 83, 82, 81, 80, 79, 78, 77, 76, 75, 73, 71, 69, 66], None, roughness=0.12, shine=1.0, gain=0.75, contrast=1.3, outline=1.0),
    "dusk hill": palette.material([35, 151, 151, 150, 150, 149, 149, 148, 148, 147, 147, 146], None, roughness=1.0, shine=0.0, gain=0.85, contrast=1.3, outline=0.9),
    "dark tree": palette.material([35, 35, 34, 34, 107, 107, 107, 106, 106, 105, 105], None, roughness=1.0, shine=0.0, gain=0.8, contrast=1.3, outline=0.8),
    "old wall": palette.material([35, 33, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17], palette.EMBER, roughness=1.0, shine=0.0, gain=0.88, contrast=1.3),
    "thatch": palette.material([62, 60, 59, 57, 56, 54, 53, 51, 50, 49, 48, 47, 46, 45, 44, 43], palette.EMBER, roughness=1.0, shine=0.0, gain=0.88, contrast=1.45),
    "smoke": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21], palette.EMBER[:8], roughness=1.0, shine=0.0, gain=0.75, contrast=1.1, outline=0.9),
})


def ground(x, y):
    """A point of the ground which is seen at the given position of the picture."""
    return Vector((x - WIDTH / 2, (HEIGHT - y) / math.sin(ELEVATION), 0))


def noise(points, seed=0, octaves=4):
    """Smooth noise from -1 to 1 for an array of points [..., 2]."""
    generator = np.random.default_rng(seed)
    total, size, scale = 0, 1.0, 0
    for _ in range(octaves):
        table = generator.uniform(-1, 1, (64, 64))
        cell = np.floor(points * (1 / size)).astype(int)
        part = points * (1 / size) - cell
        part = part * part * (3 - 2 * part)
        x, y = cell[..., 0], cell[..., 1]
        corners = [table[(y + j) % 64, (x + i) % 64] for j in (0, 1) for i in (0, 1)]
        top = corners[0] + (corners[1] - corners[0]) * part[..., 0]
        low = corners[2] + (corners[3] - corners[2]) * part[..., 0]
        total = total + (top + (low - top) * part[..., 1]) * size
        scale += size
        size *= 0.5
    return total / scale


# ---------------------------------------------------------------- Architecture. The frame is in the middle of the bottom.


def box(m, place, size, material, taper=1.0):
    """'taper' is the size of the top relative to the bottom."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    points = [(sx * x * k, sy * y * k, h) for h, k in ((0, 1.0), (z, taper)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), *((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4))]
    m.add(m.place(place, np.array(points)), faces, material, sharp=20)


def gable(m, place, size, material, rows=5):
    """A roof with its ridge along X. Rows of tiles overlap each other, their edges are not quite straight."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    m.add(m.place(place, np.array([(-x + 2, -y + 2, 0), (x - 2, -y + 2, 0), (x - 2, y - 2, 0), (-x + 2, y - 2, 0), (-x + 2, 0, z - 1), (x - 2, 0, z - 1)])),
          [(3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], "wood", sharp=20)
    count = max(int(size[0] / 5), 3)
    generator = np.random.default_rng(int(size[0] * 7 + size[2]))
    slope = math.degrees(math.atan2(z, y))
    length = math.hypot(y, z) / rows
    for side in (-1, 1):
        for row in range(rows):
            t = (row + 0.5) / rows
            for i in range(count):
                tile = place @ frame((i + 0.5) / count * 2 * x - x, side * y * (1 - t), z * t + 0.7, rx=-side * (slope - 9))
                box(m, tile @ translate(0, 0, generator.uniform(-0.5, 0.5)), (2 * x / count - 0.25, length * 1.25, 1.5), material)
    box(m, place @ translate(0, 0, z - 0.6), (2 * x + 1, 3, 2.6), material)


def thatched(m, place, size, material="thatch", seed=0):
    """A thick roof of reed with its ridge along X, and crossed poles at both ends."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    generator = np.random.default_rng(seed)
    columns = max(int(size[0] / 1.6), 8)
    for side in (-1, 1):
        rows = []
        for i in range(9):
            t = i / 8
            rows.append([(-x + 2 * x * j / columns, side * y * (1 - t) * (1 + 0.02 * generator.normal()), z * t ** 0.9 + 1.3 + 0.55 * generator.normal() * (t < 0.95)) for j in range(columns + 1)])
        m.sheet(m.place(place, np.array(rows)), material)
    points = [(-x + 1.5, -y + 2, -0.5), (x - 1.5, -y + 2, -0.5), (x - 1.5, y - 2, -0.5), (-x + 1.5, y - 2, -0.5), (-x + 1.5, 0, z - 1), (x - 1.5, 0, z - 1)]
    m.add(m.place(place, np.array(points)), [(3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], "wood", sharp=20)
    m.limb(place @ Vector((-x, 0, z + 1)), place @ Vector((x, 0, z + 1)), 1.7, 1.7, material)
    for side in (-1, 1):
        for turn in (-1, 1):
            m.limb(place @ Vector((side * x, turn * y * 1.05, -1)), place @ Vector((side * x, -turn * y * 0.24, z * 1.22)), 1.0, 0.9, "wood")


def spike(m, start, end, radius, material, detail=7):
    start, end = Vector(start), Vector(end)
    m.tube([start, start.lerp(end, 0.5), end], [radius, radius * 0.6, 0.1], material, sharp=180, detail=detail)


def merlons(m, place, size, material, step=7.0, height=4.0):
    """Teeth of a wall along the front side and the back side of a box."""
    count = max(int(size[0] / step), 2)
    for i in range(count):
        for side in (-1, 1):
            x = (i + 0.5) / count * size[0] - size[0] / 2
            box(m, place @ translate(x, side * (size[1] / 2 - 1), size[2]), (step * 0.55, 2.4, height), material)


def standing(m, place, radii, height, material, seed=0, rough=0.1, square=(0.4, 0.5), detail=12):
    """A large stone which stands on the ground."""
    m.rock(place @ translate(0, 0, height * 0.46), (radii[0], radii[1], height * 0.54), material, seed=seed, rough=rough, square=square, detail=detail)


def tower(m, place, radius, height, material, teeth=8, band="iron"):
    m.lathe(place, [(radius * 1.18, 0), (radius, height * 0.18), (radius * 0.94, height - 5), (radius * 1.2, height - 2), (radius * 1.2, height + 1)], material, sharp=30, detail=12)
    if band:
        m.ring(place @ translate(0, 0, height * 0.55), [(radius * 0.99, -1.2), (radius * 1.08, -1), (radius * 1.08, 1), (radius * 0.99, 1.2)], band, detail=12)
    for i in range(teeth):
        a = 2 * math.pi * (i + 0.5) / teeth
        box(m, place @ frame(math.cos(a) * radius * 1.06, math.sin(a) * radius * 1.06, height, rz=math.degrees(a)), (2.6, radius * 0.42, 4), material)


def flames(m, place, size, phase=0.0, count=6, seed=0):
    """A fire. 'phase' is a part of its cycle from 0 to 1, None is for the picture without moving parts."""
    if phase is None:
        return
    generator = np.random.default_rng(seed)
    for i in range(count):
        a, r = generator.uniform(0, 2 * math.pi), generator.uniform(0, 0.5) * size
        height = size * generator.uniform(1.0, 2.1) * (1 + 0.28 * math.sin(2 * math.pi * (phase + i * 0.37)))
        sway = size * 0.3 * math.sin(2 * math.pi * (phase + i * 0.23))
        x, y = r * math.cos(a), r * math.sin(a)
        path = [place @ Vector(p) for p in ((x, y, 0), (x * 1.1, y, height * 0.35), (x * 0.6 + sway * 0.6, y * 0.6, height * 0.7), (x * 0.3 + sway, y * 0.3, height))]
        m.tube(path, [size * 0.28, size * 0.38, size * 0.22, 0.1], "fire", sharp=180, detail=8, heat=(1.0, 0.95, 0.75, 0.5))


def brazier(m, place, size, phase=0.0, seed=0):
    m.lathe(place, [(size * 0.35, 0), (size * 0.25, size * 0.5), (size * 0.8, size * 0.9), (size * 0.9, size * 1.2)], "iron", detail=9)
    flames(m, place @ translate(0, 0, size), size, phase, seed=seed)


def window(m, place, width, height, material="lava", pointed=True):
    """A bright opening in XZ plane of the frame, it looks along -Y."""
    outline = [(-width / 2, 0), (width / 2, 0), (width / 2, height * 0.65), (0, height) if pointed else (width / 2, height), (-width / 2, height * (0.65 if pointed else 1))]
    m.plate(place, outline, 1.2, material)


def canopy(m, place, size, colors, stripes=6):
    """A roof of striped cloth which hangs between posts and falls to the front."""
    width, depth, height = size
    for side in (-1, 1):
        for y, h in ((-depth / 2, height * 0.8), (depth / 2, height)):
            box(m, place @ translate(side * width / 2, y, 0), (1.8, 1.8, h), "wood")
    for i in range(stripes):
        left, right = ((i + k) / stripes * (width + 5) - (width + 5) / 2 for k in (0, 1))
        rows = [(depth / 2 + 2, height + 1), (0, height * 0.88 + 1), (-depth / 2 - 2, height * 0.8 + 1), (-depth / 2 - 2.4, height * 0.8 - 3)]
        m.sheet(m.place(place, np.array([[(x, y, z) for x in (left, right)] for y, z in rows])), colors[i % len(colors)])


def tent(m, place, size, material):
    """Cloth over a ridge along Y, open at the front."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    points = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (0, -y - 2, z), (0, y, z)]
    m.add(m.place(place, np.array(points)), [(3, 0, 4, 5), (1, 2, 5, 4), (2, 3, 5), (0, 1, 4)], material, sharp=20)
    opening = [(-x * 0.42, -y - 0.6, 0), (x * 0.42, -y - 0.6, 0), (0, -y - 2.0, z * 0.78)]
    m.add(m.place(place, np.array(opening)), [(0, 1, 2)], "dark")
    m.limb(place @ Vector((0, -y - 2.4, 0)), place @ Vector((0, -y - 2.4, z + 4)), 0.9, 0.9, "wood")
    for side in (-1, 1):
        m.limb(place @ Vector((0, -y - 2, z)), place @ Vector((side * x * 1.4, -y - 9, 0)), 0.45, 0.45, "bone")


def banner(m, place, width, height, material="crimson"):
    """A long flag on a wall. The frame is in the middle of its top edge, it looks along -Y."""
    box(m, place @ translate(0, -0.6, -0.8), (width + 3, 1.6, 1.6), "gold")
    outline = [(-width / 2, 0), (width / 2, 0), (width / 2, -height), (0, -height * 0.82), (-width / 2, -height)]
    m.plate(place, outline[::-1], 0.8, material)
    m.blob(place @ translate(0, -0.8, -height * 0.4), (width * 0.24, 0.7, width * 0.34), "fire", detail=8)


def bones(m, place, size, count=5, seed=0):
    generator = np.random.default_rng(seed)
    for _ in range(count):
        x, y = generator.uniform(-size, size), generator.uniform(-size, size) * 0.6
        a = generator.uniform(0, math.pi)
        d = Vector((math.cos(a), math.sin(a), 0)) * 3
        m.limb(place @ (Vector((x, y, 1)) - d), place @ (Vector((x, y, 1)) + d), 1.1, 1.1, "bone")


def arch(m, place, width, height, material, inside="dark"):
    """A round arch on a wall in XZ plane of the frame, it looks along -Y."""
    r = width / 2
    curve = [(-r, 0), *((r * math.cos(a), height - r + r * math.sin(a)) for a in np.linspace(math.pi, 0, 9)), (r, 0)]
    m.plate(place, curve[::-1], 1.0, inside)
    m.tube([place @ Vector((x, -0.6, z)) for x, z in curve], [1.5] * len(curve), material, sharp=180, detail=6)


def foliage(m, place, radii, material, seed=0, count=20):
    """Leaves of a tree or a bush."""
    generator = np.random.default_rng(seed)
    x, y, z = radii
    size = (x * y * z) ** (1 / 3) * 1.5 / count ** 0.33
    for _ in range(count):
        d = generator.normal(size=3)
        d *= generator.uniform(0.55, 0.95) / np.linalg.norm(d)
        r = size * generator.uniform(0.7, 1.2)
        m.blob(place @ translate(d[0] * x, d[1] * y, d[2] * z), (r * 1.1, r, r * 0.85), material, detail=9)


def mountain(m, place, width, height, seed, top=0.03, material="far rock", cap=None):
    """A steep mountain with ridges and gorges."""
    rows, columns = np.linspace(0, 1, 26), np.linspace(0, 2 * math.pi, 84, endpoint=False)
    t, a = np.meshgrid(rows, columns, indexing="ij")
    around = np.stack([2.6 * np.cos(a) + 11 * seed, 2.6 * np.sin(a) + 0.9 * t], axis=-1)
    ridges = 1.12 - 0.62 * np.abs(noise(around, seed, 5)) ** 0.8 * (1 - 0.35 * t)
    radius = width * (top + (1 - top) * (1 - t) ** 1.25) * ridges
    peak = height * t * (1 + 0.16 * noise(around * 0.8, seed + 9))
    m.grid(m.place(place, np.stack([radius * np.cos(a), radius * np.sin(a) * 0.7, peak], axis=-1)), material, sharp=10)
    if cap:
        # Snow lies on everything above an uneven line.
        points = np.stack([radius * np.cos(a) * 1.02, radius * np.sin(a) * 0.72 - 0.6, peak + 0.7], axis=-1)
        faces = []
        for i in range(25):
            for j in range(84):
                k = (j + 1) % 84
                if t[i, j] > 0.58 + 0.3 * noise(np.array([[j * 0.31 + seed, i * 0.2]]), seed + 3, 3)[0]:
                    faces.append((i * 84 + j, i * 84 + k, i * 84 + 84 + k, i * 84 + 84 + j))
        m.add(m.place(place, points).reshape(-1, 3), faces, cap, sharp=10)


def chimney(m, place, radius, height, material="brick"):
    m.lathe(place, [(radius * 1.15, 0), (radius, height * 0.5), (radius * 0.85, height - 3), (radius * 1.1, height - 2.4), (radius * 1.1, height)], material, sharp=30, detail=10)
    m.lathe(place @ translate(0, 0, height), [(radius * 0.8, -0.5), (radius * 0.8, 0.3)], "lava", detail=10)


def smoke(m, place, size, height, phase=0.0, count=34, seed=0, material="cloud", drift=0.35):
    """Puffs of smoke rise and get larger, and shrink again at the end."""
    if phase is None:
        return
    generator = np.random.default_rng(seed)
    for i in range(count):
        t = ((i + generator.uniform(0, 0.8)) / count + phase) % 1.0
        spread = size * (0.25 + 1.1 * t)
        a, r = generator.uniform(0, 2 * math.pi), spread * generator.uniform(0.2, 1.0) ** 0.5
        radius = size * (0.34 + 0.42 * t) * min(1, 6 * (1.01 - t)) * generator.uniform(0.75, 1.2)
        m.blob(place @ translate(height * drift * t * t + r * math.cos(a), r * math.sin(a) * 0.6, height * t), (radius * 1.1, radius, radius * 0.95), material, detail=10)


def insert(m, other, place, material=None):
    """Put another model, such as an animal, into this one. 'material' replaces all its materials."""
    other.transformed(place)
    m.parts.extend((v, f, material or old, s, h) for v, f, old, s, h in other.parts)
    for key, items in other.soft.items():
        m.soft[(f"{key[0]} {len(m.soft)}", *key[1:])] = [(v, f, material or old) for v, f, old in items]


def outline(m):
    """All points of a model."""
    return np.concatenate([np.asarray(part[0], float) for part in (*m.parts, *(item for items in m.soft.values() for item in items))])


# ---------------------------------------------------------------- Images


# Large walls next to a fire need more samples than creatures, or there are dots of other colors on them.
SAMPLES = 20

# Middle tones are darker than the light suggests, as in the original towns, see studio.render(). Towns have their own values for buildings.
# Buildings have no outlines, but images on the Adventure Map do.
LANDSCAPE_TONE = 1.25

FRAMES = 5  # moving parts of a building have this number of images


def extent(m):
    """The area of the picture which is taken by a model and its shadow."""
    points = outline(m)
    light = np.array(studio.KEY_LIGHT)
    flat = points - np.maximum(points[:, 2:3], 0) * (light / light[2]) * 0.62
    flat[:, 2] = 0
    points = np.concatenate([points, flat])
    x, y = points[:, 0], -points[:, 1] * math.sin(ELEVATION) - points[:, 2] * math.cos(ELEVATION)
    return math.floor(x.min()) - 2, math.floor(y.min()) - 2, math.ceil(x.max()) + 2, math.ceil(y.max()) + 2


def building(make, position, tone, animated=False, **options):
    """Render a building. 'position' is a point of the picture where the middle of its bottom is.

    The result is a list of sprites placed on the picture: the building without moving parts, and then moving parts to be drawn over it.
    """
    models = []
    for phase in [None, *(i / FRAMES for i in range(FRAMES))] if animated else [None]:
        m = Model()
        make(m, phase=phase, **options)
        models.append(m.transformed(translate(*ground(*position))))
    areas = np.array([extent(m) for m in models])
    area = (*(int(v) for v in areas[:, :2].min(axis=0)), *(int(v) for v in areas[:, 2:].max(axis=0)))
    # Only the visible part of the picture is needed.
    area = (max(area[0], -WIDTH // 2), max(area[1], -HEIGHT), min(area[2], WIDTH // 2), min(area[3], 0))

    canvases = []
    for m in models:
        sprite = studio.render(m, elevation=ELEVATION, area=area, samples=SAMPLES, tone=tone, outlined=False)
        pixels, transform = np.zeros((HEIGHT, WIDTH), np.uint8), np.full((HEIGHT, WIDTH), studio.TRANSFORM_SKIP)
        height, width = sprite.pixels.shape
        place = np.s_[sprite.y + HEIGHT : sprite.y + HEIGHT + height, sprite.x + WIDTH // 2 : sprite.x + WIDTH // 2 + width]
        pixels[place], transform[place] = sprite.pixels, sprite.transform
        canvases.append((pixels, transform))

    base, base_transform = canvases[0]
    result = [studio.Sprite(base, base_transform, 0, 0).cropped()]
    for pixels, transform in canvases[1:]:
        changed = (transform == studio.TRANSFORM_OPAQUE) & ((base_transform != studio.TRANSFORM_OPAQUE) | (pixels != base))
        if not changed.any():
            changed[HEIGHT - 1, 0] = True
        result.append(studio.Sprite(np.where(changed, pixels, 0), np.where(changed, studio.TRANSFORM_OPAQUE, studio.TRANSFORM_SKIP), 0, 0).cropped())
    return result


ICON_WIDTH, ICON_HEIGHT = 135, 57


def darker(pixels):
    """Colors of a shadow on the ground, only for colors which are used by the ground."""
    result = pixels.copy()
    for first, last in ((37, 62), (175, 197), (10, 35)):
        mask = (pixels >= first) & (pixels <= last)
        result[mask] = np.minimum(pixels[mask].astype(int) + 4, last)
    return result


def icon(make, scenery, tone, **options):
    """A small image of a building for the list of buildings. 'scenery' is a part of the background."""
    m = Model()
    make(m, phase=0.1, **options)
    points = outline(m)
    x, y = points[:, 0], -points[:, 1] * math.sin(ELEVATION) - points[:, 2] * math.cos(ELEVATION)
    zoom = min((ICON_WIDTH - 6) / (x.max() - x.min()), (ICON_HEIGHT - 5) / (y.max() - y.min()), 1.0)
    sprite = studio.render(m, zoom=zoom, elevation=ELEVATION, samples=SAMPLES, tone=tone)
    left = round(ICON_WIDTH / 2 - (x.max() + x.min()) / 2 * zoom) + sprite.x
    # Large buildings stand on the lower edge, small ones are a bit higher.
    bottom = ICON_HEIGHT - 2 - max(0, (ICON_HEIGHT - 5 - (y.max() - y.min()) * zoom) * 0.35)
    top = round(bottom - y.max() * zoom) + sprite.y
    picture = np.pad(scenery.copy(), 200)
    height, width = sprite.pixels.shape
    part = picture[200 + top : 200 + top + height, 200 + left : 200 + left + width]
    part[:] = np.where(sprite.transform == studio.TRANSFORM_OPAQUE, sprite.pixels, np.where(sprite.transform == studio.TRANSFORM_SHADOW, darker(part), part))
    return studio.Sprite(picture[200:-200, 200:-200], np.zeros((ICON_HEIGHT, ICON_WIDTH), int), 0, 0)


def clipped(sprite):
    """Remove everything outside of the picture."""
    left, top = max(-sprite.x, 0), max(-sprite.y, 0)
    height, width = sprite.pixels.shape
    right, bottom = min(width, WIDTH - sprite.x), min(height, HEIGHT - sprite.y)
    return studio.Sprite(sprite.pixels[top:bottom, left:right], sprite.transform[top:bottom, left:right], sprite.x + left, sprite.y + top)


def over_sky(picture, model):
    """Render a landscape over the picture of the sky."""
    sprite = studio.render(model, elevation=ELEVATION, shadow=False, tone=LANDSCAPE_TONE, outlined=False)
    sprite.x += WIDTH // 2
    sprite.y += HEIGHT
    sprite = clipped(sprite)
    height, width = sprite.pixels.shape
    area = np.s_[sprite.y : sprite.y + height, sprite.x : sprite.x + width]
    picture[area] = np.where(sprite.transform == 0, sprite.pixels, picture[area])
    return studio.Sprite(picture, np.zeros_like(picture), 0, 0)


def ramp(values, colors, seed=0):
    """Turn values from 0 to 1 into colors. Steps between colors are hidden by a pattern of dots."""
    pattern = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    height, width = values.shape
    dots = np.tile(pattern, (height // 4 + 1, width // 4 + 1))[:height, :width]
    dots = dots * 0.75 + np.random.default_rng(seed).uniform(-0.12, 0.12, values.shape)
    index = np.clip(np.round(values * (len(colors) - 1) + dots), 0, len(colors) - 1).astype(int)
    return np.array(colors, np.uint8)[index]


# ---------------------------------------------------------------- Adventure Map

# Tiles of a town and of its shadow relative to its entrance, in the order used by the game.
MAP_TILES = [(0, -3), *((x, y) for y in (-2, -1, 0) for x in range(-2, 3))]
MAP_SHADOW_TILES = [*((x, -2) for x in range(-4, 0)), *((x, -1) for x in range(-5, 0)), *((x, 0) for x in range(-4, 0)), *((x, 1) for x in range(-3, 0))]
TILE = 32


def map_images(make, tone):
    """An image of a town on the Adventure Map cut into tiles, and its shadow. The entrance is at the origin of the model."""
    m = Model()
    make(m)
    sprite = studio.render(m, elevation=ELEVATION, samples=SAMPLES, tone=tone)
    # The origin is in the middle of the tile with the entrance, a bit above its lower edge.
    size = 12 * TILE
    pixels, transform = np.zeros((size, size), np.uint8), np.full((size, size), studio.TRANSFORM_SKIP)
    height, width = sprite.pixels.shape
    left, top = 6 * TILE + TILE // 2 + sprite.x, 6 * TILE + TILE - 5 + sprite.y
    pixels[top : top + height, left : left + width], transform[top : top + height, left : left + width] = sprite.pixels, sprite.transform

    def cut(tiles, kind):
        result = []
        for x, y in tiles:
            area = np.s_[(y + 6) * TILE : (y + 7) * TILE, (x + 6) * TILE : (x + 7) * TILE]
            mask = transform[area] == kind
            result.append(studio.Sprite(np.where(mask, pixels[area], 0), np.where(mask, kind, studio.TRANSFORM_SKIP), 0, 0))
            transform[area] = np.where(mask, studio.TRANSFORM_SKIP, transform[area])
        return result

    tiles, shadow = cut(MAP_TILES, studio.TRANSFORM_OPAQUE), cut(MAP_SHADOW_TILES, studio.TRANSFORM_SHADOW)
    lost = int((transform == studio.TRANSFORM_OPAQUE).sum())
    if lost:
        print(f"{make.__name__}: {lost} pixels are outside of the tiles")
    return tiles, shadow
