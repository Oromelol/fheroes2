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

"""Portraits of heroes. A face is a surface with depth for every point, so it can be shaped like clay by adding soft bumps and hollows."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

import palette
import studio
import town
from studio import Model, frame, rotate, translate
from town_fourfold import crystal

palette.MATERIALS.update({
    "face": palette.material([59, 57, 56, 54, 53, 51, 50, 48, 47, 46, 45, 44, 43, 42, 41, 40, 39, 38, 37], None, roughness=0.75, shine=0.1, gain=1.02, contrast=1.05, outline=0.8),
    "dark face": palette.material([62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49, 48, 47, 46, 45], None, roughness=0.7, shine=0.2, gain=0.85, contrast=1.2, outline=0.8),
    "ash face": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17], palette.EMBER, roughness=0.75, shine=0.15, gain=0.82, contrast=1.2, outline=0.8),
    "stone face": palette.material([33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16, 15, 14], None, roughness=1.0, shine=0.0, gain=0.9, contrast=1.3, outline=0.8),
    "red face": palette.material([197, 196, 195, 194, 193, 192, 191, 190, 189, 188, 187, 186, 185, 184, 183], palette.EMBER, roughness=0.7, shine=0.2, gain=0.78, contrast=1.15, outline=0.8),
    "water face": palette.material([172, 170, 169, 168, 167, 166, 165, 164, 163, 162, 161, 160, 159, 158, 157, 156, 155, 154], None, roughness=0.5, shine=0.3, gain=0.95, contrast=1.1, outline=0.8),
    "red lips": palette.material([196, 194, 192, 191, 190, 189, 188, 187, 186, 185, 184], None, roughness=0.4, shine=0.4, gain=0.8, contrast=1.0, outline=1.0),
    "dark lips": palette.material([62, 61, 60, 60, 59, 58, 57, 56, 55, 54], None, roughness=0.5, shine=0.3, gain=0.8, contrast=1.1, outline=1.0),
    "ember iris": palette.material([192, 190, 188, 207, 205, 202], None, roughness=0.2, shine=1.0, gain=1.0, contrast=1.1, outline=1.0),
    "fair hair": palette.material([58, 128, 126, 124, 122, 120, 118, 116, 114, 112, 110, 109], None, roughness=0.5, shine=0.5, gain=0.85, contrast=1.3, outline=0.85),
    "lips": palette.material([60, 58, 56, 54, 53, 52, 51, 50, 49, 48, 47, 46], None, roughness=0.5, shine=0.3, gain=0.78, contrast=1.1, outline=1.0),
    "ash lips": palette.material([35, 34, 33, 32, 31, 30, 29, 28, 27, 26], None, roughness=0.6, shine=0.2, gain=0.7, contrast=1.1, outline=1.0),
    "eyeball": palette.material([26, 22, 19, 16, 14, 12, 11, 10], None, roughness=0.3, shine=0.6, gain=0.95, contrast=1.0, outline=1.0),
    "iris": palette.material([84, 80, 77, 74, 71, 68], None, roughness=0.2, shine=1.0, gain=1.0, contrast=1.1, outline=1.0),
    "green iris": palette.material([107, 103, 99, 95, 91, 88], None, roughness=0.2, shine=1.0, gain=1.0, contrast=1.1, outline=1.0),
    "pupil": palette.material([35, 35, 34, 33], None, roughness=0.2, shine=0.4, outline=1.0),
    "gray hair": palette.material([33, 31, 29, 27, 25, 23, 21, 19, 17, 15, 14, 13, 12, 11], None, roughness=0.6, shine=0.4, gain=0.8, contrast=1.3, outline=0.85),
    "brown hair": palette.material([35, 62, 62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 51, 49], None, roughness=0.5, shine=0.5, gain=0.9, contrast=1.3, outline=0.85),
    "red hair": palette.material([62, 213, 212, 211, 210, 209, 208, 207, 206, 204, 202], None, roughness=0.5, shine=0.5, gain=0.8, contrast=1.3, outline=0.85),
})


def bump(y, z, place, size, height):
    """A soft hill of the surface. The same is done for both sides of the face."""
    sides = (place[0],) if place[0] == 0 else (place[0], -place[0])
    return sum(height * np.exp(-(((y - side) / size[0]) ** 2) - ((z - place[1]) / size[1]) ** 2) for side in sides)


# The outline of a head by its height: half of the width, depth of the face, depth of the back of the head.
OUTLINE = np.array([
    (-12.2, 1.6, 6.4, -1.0), (-11.6, 3.3, 7.9, 1.0), (-10.2, 4.5, 8.4, 3.0), (-8.0, 5.7, 8.2, 5.4), (-5.5, 6.5, 8.1, 6.8), (-2.5, 7.1, 8.3, 8.0),
    (0.0, 7.3, 8.3, 8.8), (3.0, 7.5, 8.9, 9.6), (6.0, 7.4, 8.7, 9.8), (9.0, 6.6, 7.2, 8.8), (11.0, 4.9, 5.0, 6.4), (12.2, 2.6, 2.6, 3.4), (12.6, 0.2, 0.2, 0.2),
])


def head(m, place, look):  # pylint: disable=too-many-locals
    """'look' changes the usual face: width, nose, brow, cheeks, jaw, age and so on."""
    rows, columns = 150, 200
    heights = -12.2 + 24.8 * (np.linspace(0, 1, rows))
    width, front, back = (np.interp(heights, OUTLINE[:, 0], OUTLINE[:, i]) for i in (1, 2, 3))
    kernel = np.exp(-np.linspace(-2, 2, 17) ** 2)
    kernel /= kernel.sum()
    width, front, back = (np.convolve(np.pad(v, 8, mode="edge"), kernel, mode="valid") for v in (width, front, back))
    jaw = np.interp(heights, (-12.2, -7, -3), (look.get("jaw", 1.0), look.get("jaw", 1.0), 1.0))
    width = width * look.get("width", 1.0) * jaw
    # More points in the front of the face than in the back.
    turn = np.linspace(-1, 1, columns, endpoint=False)
    angles = math.pi * (0.55 * turn + 0.45 * turn ** 3)
    a, z = np.meshgrid(angles, heights)
    cosine, sine = np.cos(a), np.sin(a)
    y = width[:, None] * np.sign(sine) * np.abs(sine) ** 0.86
    x = np.where(cosine > 0, front[:, None] * np.abs(cosine) ** 0.8, -back[:, None] * np.abs(cosine) ** 0.9)

    nose, brow, cheek, age = look.get("nose", 1.0), look.get("brow", 1.0), look.get("cheek", 1.0), look.get("age", 0.0)
    ridge = np.clip((1.6 - z) / 6.0, 0, 1)
    shape = np.where(z > 1.6, np.exp(-(((z - 1.6) / 1.4) ** 2)), np.where(z > -4.2, 1.0, np.exp(-(((z + 4.2) / 0.62) ** 2))))
    push = nose * (0.9 + 2.5 * ridge ** 1.1) * shape * np.exp(-((y / (0.95 + 0.55 * ridge)) ** 2))
    push = push + bump(y, z, (1.45, -4.0), (0.75, 0.75), 1.25 * nose)
    push = push + bump(y, z, (3.1, 0.3), (2.0, 1.35), -2.1) + bump(y, z, (3.3, 2.5), (2.2, 0.8), 0.85 * brow) + bump(y, z, (0, 2.6), (1.0, 0.9), 0.35 * brow)
    push = push + bump(y, z, (4.7, -2.1), (1.7, 1.4), 0.95 * cheek) + bump(y, z, (4.6, -5.6), (1.4, 1.9), -0.75 * cheek)
    mouth = -7.2 + look.get("smile", 0.0) * (np.abs(y) / 2.6) ** 2
    wide = look.get("mouth", 1.0)
    push = push + np.exp(-((y / (2.4 * wide)) ** 4)) * (0.75 * np.exp(-(((z - mouth - 0.62) / 0.55) ** 2)) + 0.95 * np.exp(-(((z - mouth + 0.72) / 0.62) ** 2)) - 0.75 * np.exp(-(((z - mouth) / 0.24) ** 2)))
    push = push + bump(y, z, (0, -9.1), (1.9, 0.55), -0.55) + bump(y, z, (0, -10.7), (1.9, 1.1), 0.95 * look.get("chin", 1.0))
    push = push - (0.12 + 0.7 * age) * np.exp(-(((np.abs(y) - 2.2 - 0.28 * (-4.2 - z)) / 0.38) ** 2)) * np.exp(-(((z + 5.6) / 1.5) ** 2))
    if age:
        for level in (4.6, 5.9, 7.2):
            push = push - 0.32 * age * np.exp(-(((z - level - 0.25 * np.cos(y * 0.9)) / 0.24) ** 2)) * np.exp(-((y / 4.2) ** 4))
        push = push + bump(y, z, (3.1, -1.5), (1.5, 0.32), -0.45 * age)
    x = x + push * (cosine > 0) * np.clip(cosine * 4, 0, 1)

    points = np.stack([x, y, z], axis=-1)
    count = columns
    skin, lips = [], []
    middle = (z[:-1] + z[1:]) / 2
    for i in range(rows - 1):
        for j in range(columns):
            k = (j + 1) % count
            face = (i * count + j, i * count + k, (i + 1) * count + k, (i + 1) * count + j)
            line = mouth[i, j]
            is_lip = cosine[i, j] > 0.3 and abs(y[i, j]) < 2.35 * wide and line - 1.3 * (1 - (y[i, j] / 2.5 / wide) ** 2) < middle[i, j] < line + 1.05 * (1 - (y[i, j] / 2.6 / wide) ** 2)
            (lips if is_lip else skin).append(face)
    flat = m.place(place, points).reshape(-1, 3)
    m.add(flat, skin, look["skin"], sharp=180)
    m.add(flat, lips, look["lips"], sharp=180)

    for side in (-1, 1):
        eye(m, place @ translate(5.35, side * 3.05, 0.3), side, look)
        # Ears.
        ear = place @ frame(-0.6, side * 7.4 * look.get("width", 1.0), -0.9, rz=side * 20, rx=side * 6)
        if look.get("ears", True):
            m.blob(ear, (1.9, 0.8, 3.0), look["skin"], detail=18)
            m.blob(ear @ translate(0.4, side * 0.5, 0.2), (1.0, 0.5, 1.8), look["lips"], detail=12)
        # Eyebrows.
        if look.get("brows"):
            generator = np.random.default_rng(7)
            for i in range(26):
                t = i / 25
                foot = Vector((8.75 - 1.7 * t * t - 0.2 * t, side * (1.3 + 4.1 * t), 2.35 + 0.95 * math.sin(math.pi * min(t * 0.8, 1)) - look.get("frown", 0.4) * (1 - t)))
                tip = foot + Vector((0.45, side * generator.uniform(0.5, 1.2), generator.uniform(0.1, 0.65)))
                m.tube([place @ foot, place @ tip], [0.42 * look.get("bushy", 1.0), 0.12], look["brows"], sharp=180, detail=6)
    m.limb(place @ Vector((-2.4, 0, -20)), place @ Vector((-1.6, 0, -6)), look.get("neck", 5.4), look.get("neck", 5.4) * 0.92, look["skin"])


def eye(m, place, side, look):
    radius = 2.05
    m.blob(place, (radius, radius, radius), look.get("white", "eyeball"), detail=26)
    gaze = place @ rotate(0, look.get("gaze", (0, 0))[1], look.get("gaze", (0, 0))[0])
    if look.get("iris"):
        m.lathe(gaze @ rotate(0, 90, 0), [(0.98, 1.84), (0.8, 1.98), (0.0, 2.1)], look["iris"], detail=18)
        m.lathe(gaze @ rotate(0, 90, 0), [(0.5, 2.0), (0.4, 2.14), (0.0, 2.18)], "pupil", detail=14)
        m.blob(gaze @ translate(2.12, -0.45, 0.5), (0.14, 0.26, 0.26), "eyeball", detail=8)
    # Eyelids are parts of a larger ball. The corner next to the nose is lower.
    opening = look.get("open", 0.75)
    for upper in (True, False):
        rows = []
        for i in range(9):
            row = []
            for j in range(25):
                a = math.radians(-86 + 172 * j / 24)
                arc = math.cos(a) ** 0.7
                edge = (0.15 + opening * arc if upper else -0.1 - 0.62 * arc) + 0.12 * side * math.sin(a)
                level = edge + (2.0 if upper else -2.0) * i / 8 * (1 if upper else 0.9)
                shell = radius + (0.34 if upper else 0.24) - (0.12 if i == 0 else 0)
                reach = math.sqrt(max(shell ** 2 - min(abs(level), shell * 0.98) ** 2, 0.05))
                row.append(tuple(place @ Vector((reach * math.cos(a) * 1.02, reach * math.sin(a) * 1.12, level))))
            rows.append(row)
        m.sheet(np.array(rows), look["skin"])
        m.tube([Vector(p) for p in rows[0]], [0.2 if upper else 0.1] * 25, look.get("lashes", "pupil") if upper else look["lips"], sharp=180, detail=6)


def strands(m, place, roots, material, size, seed=0):
    """Locks of hair: 'roots' is a list of paths."""
    generator = np.random.default_rng(seed)
    for path in roots:
        points = [place @ (Vector(p) + Vector(generator.normal(0, 0.18, 3))) for p in path]
        radii = [size * (0.75 + 0.35 * math.sin(math.pi * i / (len(points) - 1))) for i in range(len(points))]
        radii[-1] = 0.12
        m.tube(points, radii, material, sharp=180, detail=7)


# ---------------------------------------------------------------- Hair and beards. They are made for a head in its own frame.


def cap(m, place, material, size=1.0):
    """The skin of a head can not be seen between locks of hair."""
    m.blob(place @ translate(-2.0, 0, 3.4), (8.7 * size, 7.9 * size, 9.3 * size), material, detail=26)


def long_hair(m, place, material, seed=11, length=1.0, wave=1.0, open_face=0.0):
    paths = []
    for side in (-1, 1):
        for i in range(44):
            t = i / 43
            start = -7.5 + (14 - open_face) * t
            top = 12.3 - 0.045 * (start - 1) ** 2
            low = -12 - 14 * length * (1 - abs(2 * t - 1) * 0.4)
            out = 7.9 + wave * (1.4 * math.sin(3 * t) + 0.6 * math.sin(17 * t))
            forward = start * 0.75 - 1.2
            paths.append([(start, side * 0.4, top), (start * 1.0 + 0.2, side * 5.4, top - 2.6), (forward, side * out, 2.5), (forward - 0.8 * wave, side * (out + 0.5), -6),
                          (forward + 1.2 * wave * math.sin(8 * t), side * (out + 1.8 * wave), low * 0.6 - 4), (forward + 2, side * (out + 0.6 + wave * math.sin(9 * t)), low)])
    cap(m, place, material)
    strands(m, place, paths, material, 0.95, seed)


def swept_hair(m, place, material, seed=31, length=1.0):
    """Combed from the forehead to the back."""
    paths = []
    for i in range(70):
        side = -1 if i % 2 else 1
        t = (i // 2) / 34
        a = math.radians(6 + 160 * t)
        x, y = 5.6 * math.cos(a), side * 6.4 * math.sin(a)
        paths.append([(x + 0.8, y * 0.6, 11.2 - 0.18 * abs(y)), (x - 3, y * 0.95, 12.0 - 0.12 * y * y), (x - 7, y * 1.1, 6 - 4 * t), (x - 8, y * 1.15, -5 * length - 5 * t)])
    strands(m, place, paths, material, 1.0, seed)


def short_hair(m, place, material, seed=41, wild=0.35, length=3.4):
    """Locks which start everywhere on the skull. 'wild' lifts them."""
    generator = np.random.default_rng(seed)
    cap(m, place, material, 1.03)
    paths = []
    for _ in range(420):
        a, b = math.radians(generator.uniform(-180, 180)), math.radians(generator.uniform(2, 88))
        x, y, z = math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)
        if x > 0.42 and z < 0.62 or x > -0.1 and z < 0.12:
            continue
        foot = Vector((-1.8 + 9.0 * x, 7.7 * y, 3.4 + 9.2 * z))
        out = Vector((x, y, z))
        way = (out * wild + Vector((0.5 * x - 0.35, 0.75 * y, -0.75 + wild)) * (1 - 0.5 * wild)).normalized() * length * generator.uniform(0.7, 1.25)
        paths.append([foot, foot + way * 0.5 + out * 0.5, foot + way])
    strands(m, place, paths, material, 0.95, seed + 1)


def crest_hair(m, place, material, seed=43):
    """Only the middle of the head has hair, and it stands up."""
    generator = np.random.default_rng(seed)
    paths = []
    for i in range(80):
        a = math.radians(38 + 150 * i / 79)
        foot = Vector((-1.6 + 8.6 * math.cos(a), generator.uniform(-1.7, 1.7), 3.6 + 8.6 * math.sin(a)))
        way = Vector((math.cos(a) - 0.35, 0, math.sin(a))) * generator.uniform(4.5, 7.5)
        paths.append([foot, foot + way * 0.55, foot + way + Vector((-1.6, 0, 0))])
    strands(m, place, paths, material, 1.05, seed + 1)


def braids(m, place, material, seed=45, length=24):
    """Hair is parted in the middle and tied into two braids."""
    paths = []
    for side in (-1, 1):
        for i in range(30):
            t = i / 29
            start = -7.5 + 13.4 * t
            top = 12.3 - 0.045 * (start - 1) ** 2
            paths.append([(start, side * 0.3, top), (start * 0.95, side * 5.0, top - 2.4), (start * 0.7 - 0.6, side * 7.9, 3.0), (0.6 + 0.16 * start, side * 8.4, -4.5)])
        for k in range(3):
            braid = []
            for i in range(25):
                t = i / 24
                a = 2 * math.pi * (2.4 * t + k / 3)
                braid.append(place @ Vector((1.4 + 4.4 * t + 0.9 * math.cos(a), side * (8.7 + 1.0 * t) + 1.1 * math.sin(a), -4 - length * t)))
            m.tube(braid, [1.35 - 0.3 * i / 24 for i in range(25)], material, sharp=180, detail=8)
        m.ring(place @ translate(3.6, side * 9.3, -4 - length * 0.55), [(2.0, -0.9), (2.7, -0.9), (2.7, 0.9), (2.0, 0.9)], "gold", detail=16)
    cap(m, place, material)
    strands(m, place, paths, material, 0.95, seed)


def beard(m, place, material, seed=21, length=1.0, mustache=True, sides=True):
    paths = []
    if sides:
        for i in range(120):
            side = -1 if i % 2 else 1
            t = (i // 2) / 59
            a = math.radians(4 + 84 * t)
            start = (8.3 * math.cos(a) ** 0.8, side * 6.7 * math.sin(a), -9.6 + 7.5 * t ** 1.6 + 0.6 * math.sin(i))
            low = -11.5 - length * (9.5 - 5 * t + 1.5 * math.sin(i * 1.7))
            paths.append([start, (start[0] + 1.5 * (1 - t), start[1] * 1.12, start[2] - 3 * min(length, 1)), (start[0] + 0.9 - 2 * t, start[1] * (0.95 - 0.2 * t), (start[2] + low) / 2 - 1),
                          (start[0] - 1 - 3 * t, start[1] * (1 - 0.5 * min(length, 1)), low)])
    if mustache:
        for i in range(24):
            side = -1 if i % 2 else 1
            t = (i // 2) / 11
            paths.append([(9.9 - 0.4 * t, side * (0.3 + 0.9 * t), -5.4), (10.2 - 0.8 * t, side * (1.2 + 2.0 * t), -6.3), (9.4 - 1.2 * t, side * (2.6 + 1.6 * t), -8.6 - 0.8 * t), (8.6 - t, side * (3.0 + 1.4 * t), -11.5)])
    strands(m, place, paths, material, 0.72, seed)


def goatee(m, place, material, seed=32, length=1.0):
    paths = []
    for i in range(30):
        side = -1 if i % 2 else 1
        t = (i // 2) / 14
        paths.append([(8.8 - 1.2 * t, side * 2.4 * t, -10.6 + 0.8 * t), (10.0 - 1.4 * t, side * 1.7 * t, -12.0 - 1.6 * length), (9.4 - 1.4 * t, side * 0.7 * t, -11.8 - length * (5.7 - 2.4 * t))])
    strands(m, place, paths, material, 0.7, seed)


def tied_beard(m, place, material, seed=47):
    """A full beard whose end is a thick braid."""
    beard(m, place, material, seed, 0.35)
    for k in range(3):
        braid = []
        for i in range(15):
            t = i / 14
            a = 2 * math.pi * (1.5 * t + k / 3)
            braid.append(place @ Vector((9.0 + 1.6 * t + 0.8 * math.cos(a), 1.2 * math.sin(a), -12 - 11 * t)))
        m.tube(braid, [1.6 - 0.05 * i for i in range(15)], material, sharp=180, detail=8)
    m.ring(place @ translate(9.8, 0, -17.5), [(2.0, -1.0), (2.9, -1.0), (2.9, 1.0), (2.0, 1.0)], "gold", detail=16)


# ---------------------------------------------------------------- Things on a head


def circlet(m, place, gem="blue flame", leaves=None, metal="gold"):
    m.ring(place @ frame(0.2, 0, 6.2, ry=-7), [(8.6, -0.5), (9.4, -0.5), (9.4, 0.5), (8.6, 0.5)], metal, squash=0.88, detail=40)
    crystal(m, place @ frame(9.2, 0, 5.8), 2.9, gem)
    if leaves:
        for i, a in enumerate((-64, -38, 38, 64)):
            m.blob(place @ rotate(0, 0, a) @ frame(9.0 - 0.35 * abs(i - 1.5), 0, 7.6, ry=-20, rx=20 - 13 * i), (0.5, 1.2, 2.2), leaves, detail=10)


def crown(m, place, metal="gold", gem="blue flame", height=5.0, points=9):
    ring = place @ frame(-0.6, 0, 7.4, ry=-7)
    m.ring(ring, [(8.4, -1.6), (9.3, -1.6), (9.5, 1.6), (8.6, 1.6)], metal, squash=0.9, detail=44)
    for i in range(points):
        a = 2 * math.pi * i / points
        base = Vector((9.0 * math.cos(a), 8.1 * math.sin(a), 1.2))
        tall = height * (1.25 if i == 0 else 1.0)
        m.tube([ring @ base, ring @ (base * 1.05 + Vector((0, 0, tall * 0.5))), ring @ (base * 1.12 + Vector((0, 0, tall)))], [1.7, 1.2, 0.2], metal, sharp=180, detail=8)
        if i in (0, 1, points - 1):
            m.blob(ring @ translate(9.5 * math.cos(a), 8.6 * math.sin(a), 0), (0.7, 0.9, 1.1), gem, detail=12)


HORNS = {
    "side": [(3.4, 5.0, 8.0), (5.4, 9.4, 10.6), (3.6, 14.4, 14.4), (-1.6, 15.4, 21), (-3.6, 11.6, 27)],
    "ram": [(2.0, 5.6, 8.6), (0.4, 10.4, 11.4), (-4.4, 14.4, 8.0), (-3.8, 15.6, 0.6), (1.4, 14.8, -3.4), (5.0, 14.6, 0.4)],
    "tall": [(4.6, 3.6, 9.6), (6.2, 5.4, 13.4), (4.0, 7.4, 18.0), (0.4, 7.2, 24.0), (0.6, 5.0, 31.0)],
    "back": [(4.2, 4.4, 9.4), (3.6, 7.0, 13.4), (-3.6, 9.0, 16.6), (-11.0, 10.6, 16.0), (-17.0, 11.0, 19.0)],
    "small": [(5.6, 3.8, 8.6), (7.4, 4.9, 11.2), (7.6, 5.4, 14.2), (6.4, 5.0, 17.0)],
}


def horns(m, place, kind="side", material="black iron", size=2.7, ring="gold"):
    path = HORNS[kind]
    count = len(path)
    for side in (-1, 1):
        points = [place @ Vector((x, side * y, z)) for x, y, z in path]
        m.tube(points, [size * (1 - (i / (count - 1)) ** 1.6 * 0.95) for i in range(count)], material, sharp=180, detail=16)
        if ring:
            middle = points[0].lerp(points[1], 0.6)
            m.ring(studio.along(middle, points[1]), [(size * 0.95, -0.7), (size * 1.25, -0.7), (size * 1.25, 0.7), (size * 0.95, 0.7)], ring, detail=20)


def antlers(m, place, material="bone"):
    for side in (-1, 1):
        beam = [(1.0, 5.0, 10.0), (0.0, 8.6, 14.0), (-1.4, 13.4, 17.6), (-0.6, 16.4, 23.0), (1.6, 16.0, 29.0)]
        m.tube([place @ Vector((x, side * y, z)) for x, y, z in beam], [1.7, 1.5, 1.3, 1.0, 0.2], material, sharp=180, detail=10)
        for x, y, z, out, up in ((0.2, 8.0, 13.6, 0.5, 6.4), (-1.2, 12.6, 17.0, -1.2, 7.0), (-0.8, 15.8, 21.4, 3.4, 4.6)):
            foot = Vector((x, side * y, z))
            m.tube([place @ foot, place @ (foot + Vector((2.0, side * out * 0.6, up * 0.5))), place @ (foot + Vector((2.6, side * out, up)))], [1.0, 0.8, 0.15], material, sharp=180, detail=8)


def hood(m, place, material="violet", trim="gold", fur=None):
    rows = []
    for i in range(16):
        t = i / 15
        radius = 5.0 + 6.4 * math.sin(math.pi * min(t * 0.6, 0.5)) + 0.5 * t
        rows.append([tuple(place @ Vector((-13 + 19.5 * t - 2.2 * max(0, -math.sin(a)) * t + (1.6 * math.sin(a) if t > 0.8 else 0), radius * math.cos(a) * 0.98 + 0.25 * math.sin(7 * a + 3 * t),
                                           (radius * 1.22 + 0.4 * math.sin(5 * a)) * math.sin(a) - 0.6))) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
    m.grid(np.array(rows), material, sharp=180)
    edge = [Vector(p) for p in rows[-1]]
    if fur is None:
        m.tube([*edge, edge[0]], [0.9] * 61, trim, sharp=180, detail=8)
        return
    generator = np.random.default_rng(49)
    middle = place @ Vector((4, 0, -0.6))
    paths = []
    for point in edge:
        for _ in range(4):
            way = (point - middle).normalized() * generator.uniform(1.6, 3.4) + Vector(generator.normal(0, 0.8, 3))
            paths.append([point - way * 0.3, point + way * 0.5, point + way])
    strands(m, translate(0, 0, 0), paths, fur, 0.85, 50)


def skullcap(m, place, metal="steel", trim="gold", nose=True, tail=None):
    """An open helmet."""
    top = place @ translate(-1.4, 0, 3.6)
    m.lathe(top, [(9.6, -0.4), (9.4, 2.4), (7.6, 6.6), (4.2, 9.6), (0.5, 11.0)], metal, squash=0.9, detail=40)
    m.ring(top, [(9.2, -1.3), (10.2, -1.3), (10.1, 1.2), (9.2, 1.2)], trim, squash=0.9, detail=44)
    m.tube([top @ Vector((9.6, 0, 1.4)), top @ Vector((7.8, 0, 6.8)), top @ Vector((4.2, 0, 10)), top @ Vector((0, 0, 11.4))], [0.8] * 4, trim, sharp=180, detail=8)
    if nose:
        m.tube([top @ Vector((10.0, 0, 0.6)), top @ Vector((11.4, 0, -2.4)), top @ Vector((12.8, 0, -5.8))], [1.2, 1.0, 1.2], trim, sharp=180, detail=8)
    for side in (-1, 1):
        m.plate(top @ frame(1.8, side * 8.6, -0.6, rz=side * -12), [(-3.4, -9.4), (1.2, -10.4), (2.6, -5), (3.4, 0.8), (-4.6, 0.8)], 1.1, metal, bulge=0.5)
    if tail:
        paths = []
        generator = np.random.default_rng(51)
        for _ in range(60):
            side = generator.uniform(-1, 1)
            paths.append([(-1.4, 0.8 * side, 14.6), (-6 - generator.uniform(0, 2), 2.4 * side, 18.6 - generator.uniform(0, 3)), (-14 - generator.uniform(0, 3), 5 * side, 9 - generator.uniform(0, 6)), (-15 - generator.uniform(0, 3), 8 * side, -9 - generator.uniform(0, 8))])
        strands(m, place, paths, tail, 0.95, 52)


def headband(m, place, material="crimson"):
    m.ring(place @ frame(-0.6, 0, 6.0, ry=-7), [(8.6, -1.3), (9.5, -1.3), (9.5, 1.3), (8.6, 1.3)], material, squash=0.89, detail=40)


def goggles(m, place):
    headband(m, place, "leather")
    for side in (-1, 1):
        lens = place @ frame(8.4, side * 3.0, 7.0, ry=68, rz=0)
        m.ring(lens, [(1.9, -0.6), (3.0, -0.6), (2.9, 1.8), (2.0, 1.8)], "gold", detail=24)
        m.lathe(lens, [(2.2, 0.6), (1.4, 1.1), (0, 1.3)], "lava", detail=18)


def eye_patch(m, place, side=1):
    m.blob(place @ frame(7.6, side * 3.2, 0.2, rz=side * 20), (0.7, 2.5, 2.1), "raven", square=(0.8, 0.7), detail=20)
    m.tube([place @ Vector((8.0, side * 4.6, 1.0)), place @ Vector((9.5, side * 1.2, 3.6)), place @ Vector((9.3, side * -2.2, 5.4)), place @ Vector((7.6, side * -5.4, 6.6)), place @ Vector((1.0, side * -8.4, 6.6))], [0.6] * 5, "raven", sharp=180, detail=6)


def crystals(m, place, material="blue flame", seed=53):
    """They grow from the skull instead of hair."""
    generator = np.random.default_rng(seed)
    for _ in range(75):
        a, b = math.radians(generator.uniform(-180, 180)), math.radians(generator.uniform(4, 90))
        x, y, z = math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)
        if x > 0.5 and z < 0.75 or x > 0 and z < 0.35:
            continue
        foot = Vector((-1.8 + 7.8 * x, 6.6 * y, 3.0 + 8.4 * z))
        crystal(m, studio.along(place @ foot, place @ (foot + Vector((x - 0.3, y, z)))), generator.uniform(3.4, 6.4), material)


def flame_hair(m, place, seed=55):
    generator = np.random.default_rng(seed)
    cap(m, place, "lava", 0.93)
    for _ in range(80):
        a, b = math.radians(generator.uniform(-180, 180)), math.radians(generator.uniform(4, 90))
        x, y, z = math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)
        if x > 0.45 and z < 0.72 or x > 0.1 and z < 0.3:
            continue
        foot = Vector((-1.8 + 8.0 * x, 7.0 * y, 3.4 + 8.4 * z))
        rise = generator.uniform(5, 10) * (0.55 + 0.6 * z)
        points = [foot, foot + Vector((x * 1.6 - 0.8, y * 1.8, rise * 0.45)), foot + Vector((x * 0.6 - 2.6 + generator.normal(0, 0.8), y * 1.4 + generator.normal(0, 0.8), rise))]
        m.tube([place @ p for p in points], [2.2, 1.7, 0.15], "fire", sharp=180, detail=8, heat=(0.85, 0.8, 0.45))


def cracks(m, place):
    """The fire inside is seen through the skin."""
    for path in (((8.6, -4.7, -2.6), (8.0, -5.2, -4.4), (7.6, -4.6, -6.0), (7.2, -5.0, -7.8)), ((9.3, 1.6, 7.6), (9.4, 1.0, 5.9), (9.5, 1.5, 4.6)), ((8.6, 4.9, -2.4), (8.1, 5.0, -4.0), (7.6, 4.6, -5.4))):
        m.tube([place @ Vector(p) for p in path], [0.15, 0.34, 0.3, 0.12][: len(path)], "lava", sharp=180, detail=6)


def paint(m, place, material):
    """Two lines on the cheeks and a mark on the forehead."""
    for side in (-1, 1):
        for k in (0, 1):
            m.tube([place @ Vector((9.0 - 0.1 * k, side * 3.6, -1.7 - 1.3 * k)), place @ Vector((8.4 - 0.1 * k, side * 5.2, -2.0 - 1.4 * k)), place @ Vector((7.0 - 0.2 * k, side * 6.3, -1.4 - 1.4 * k))], [0.3, 0.42, 0.2], material, sharp=180, detail=6)
    m.tube([place @ Vector((9.1, 0, 4.6)), place @ Vector((9.1, 0, 7.6))], [0.45, 0.3], material, sharp=180, detail=6)


def pointed_ears(m, place, skin, length=1.0):
    for side in (-1, 1):
        points = [(0, 7.2, -1.4), (-1.2 * length, 7.2 + 2.4 * length, 1.2 * length), (-3.4 * length, 7.2 + 5.0 * length, 5.0 * length)]
        m.tube([place @ Vector((x, side * y, z)) for x, y, z in points], [1.9, 1.5, 0.2], skin, sharp=180, detail=10, flat=0.5)


# ---------------------------------------------------------------- Clothes. The neck is in the origin at the height of 44.


def leaf_cloak(m, colors=("leaves", "turf", "teal leaves"), under="teal leaves", skin="face"):
    m.blob(translate(-2, 0, 38), (10, 19, 10), under, detail=30)
    m.blob(translate(1.5, 0, 43), (7, 9, 5), skin, detail=24)
    generator = np.random.default_rng(12)
    for row in range(6):
        for i in range(17):
            a = math.radians(-100 + 200 * (i + 0.5 * (row % 2)) / 16)
            r = 8.6 + 2.0 * row
            m.blob(translate(-1 + r * 0.72 * math.cos(a), r * 1.13 * math.sin(a), 48.6 - 2.2 * row) @ rotate(0, 0, math.degrees(a)) @ rotate(0, 48 + generator.uniform(-9, 9), 0), (0.5, 1.7, 2.7), colors[int(generator.integers(0, len(colors)))], detail=9)


def fur_cloak(m, cloth="violet", fur="brown hair", gem="blue flame"):
    m.blob(translate(-3, 0, 38), (10, 21, 11), cloth, detail=30)
    generator = np.random.default_rng(22)
    paths = []
    for _ in range(420):
        a, h = math.radians(generator.uniform(-120, 120)), generator.uniform(-1, 1)
        r = 13.5 + 3.4 * math.cos(h * 1.5)
        foot = Vector((-2 + r * 0.72 * math.cos(a), r * 1.2 * math.sin(a), 43.5 + 3.6 * h))
        way = Vector((math.cos(a), math.sin(a), -0.7 + 0.5 * h)) * generator.uniform(2.4, 4.4)
        paths.append([foot, foot + way * 0.5 + Vector((0, 0, 0.5)), foot + way])
    strands(m, translate(0, 0, 0), paths, fur, 0.7, 23)
    m.lathe(frame(12.6, 0, 40, ry=84), [(3.4, 0), (3.2, 1), (1.4, 1.6)], "gold", detail=20)
    m.lathe(frame(14, 0, 40.2, ry=84), [(1.7, 0), (1.2, 0.8), (0, 1.1)], gem, detail=14)


def high_collar(m, plate="black iron", cloth="crimson", trim="gold", spikes="bone", gem="lava"):
    m.blob(translate(-2, 0, 36), (11, 21, 11), plate, detail=34)
    for side in (-1, 1):
        rows = [[(-7 + 17 * u, side * (15.5 - 6.8 * u * u + 2.2 * v), 40 + v * (17 - 9 * u)) for u in np.linspace(0, 1, 16)] for v in np.linspace(0, 1, 10)]
        m.sheet(np.array(rows), cloth)
        m.tube([Vector(p) for p in rows[-1]], [0.8] * 16, trim, sharp=180, detail=8)
        shoulder(m, side, plate, trim, spikes)
    m.lathe(frame(9.6, 0, 40, ry=74), [(3.6, 0), (3.4, 1.2), (2.4, 1.8)], trim, detail=20)
    m.lathe(frame(11.0, 0, 40.4, ry=74), [(2.3, 0), (1.6, 1.0), (0, 1.4)], gem, detail=16)


def shoulder(m, side, plate, trim, spikes=None):
    m.blob(translate(-1, side * 20, 40), (8, 7.4, 7), plate, square=(0.9, 0.95), detail=24)
    m.ring(translate(-1, side * 20.4, 38) @ rotate(side * -16), [(7.2, -0.8), (8.4, -0.8), (8.2, 0.8), (7.2, 0.8)], trim, detail=28)
    if spikes:
        town.spike(m, Vector((-1, side * 22, 45)), Vector((-1, side * 27, 54)), 2.4, spikes, 9)


def armor(m, plate="steel", trim="gold", scarf=None, mail="granite"):
    """Plates on the chest and shoulders with a ring around the neck."""
    m.blob(translate(-1, 0, 36), (12, 20, 12), plate, square=(0.9, 0.95), detail=34)
    m.tube([Vector((9.4, 0, 45)), Vector((11.4, 0, 40)), Vector((11.6, 0, 32))], [0.8, 1.0, 1.0], trim, sharp=180, detail=8)
    m.lathe(translate(-1, 0, 44), [(8.6, 0), (7.6, 3.0), (6.8, 6.2)], mail, detail=34)
    m.ring(translate(-1, 0, 44.6), [(8.4, -1.2), (9.8, -1.4), (9.6, 1.2), (8.2, 1.4)], trim, squash=1.1, detail=36)
    for side in (-1, 1):
        shoulder(m, side, plate, trim)
    if scarf:
        for k in range(3):
            m.ring(translate(-1 + 0.4 * k, 0, 46.4 + 2.0 * k) @ rotate(4 - 5 * k, 7 - 3 * k, 0), [(6.6, -1.5), (9.8 - k, -1.2), (9.6 - k, 1.4), (6.6, 1.7)], scarf, detail=30)


def robe(m, cloth="blue", trim="gold", gem="blue flame"):
    """Folds of cloth cross on the chest."""
    m.blob(translate(-2, 0, 36), (11, 19.5, 12), cloth, detail=34)
    for side in (-1, 1):
        for k in range(4):
            path = [Vector((-4, side * (9 + 1.4 * k), 49.5 - 1.6 * k)), Vector((4.6, side * (8 + 1.4 * k), 47 - 1.7 * k)), Vector((9.4 + 0.3 * k, side * (3.4 + k), 41.5 - 1.6 * k)), Vector((10.4, side * (-1 + k), 34 - 1.6 * k))]
            m.tube(path, [1.8, 2.0, 1.9, 1.7], trim if k == 0 else cloth, sharp=180, detail=9)
    m.lathe(frame(10.6, 0, 38, ry=80), [(2.9, 0), (2.8, 1), (1.4, 1.6)], trim, detail=20)
    m.lathe(frame(12.0, 0, 38.2, ry=80), [(1.6, 0), (1.1, 0.8), (0, 1.1)], gem, detail=14)


# ---------------------------------------------------------------- Heroes

MAN = {"skin": "face", "lips": "lips", "iris": "iris", "brows": "brown hair", "bushy": 1.0, "gaze": (-8, 0), "ears": False}
WOMAN = {**MAN, "bushy": 0.55, "jaw": 0.84, "width": 0.97, "nose": 0.62, "brow": 0.2, "cheek": 0.6, "chin": 0.55, "smile": 0.4, "frown": -0.75, "open": 1.05, "neck": 4.0, "mouth": 0.86, "lips": "red lips"}
ASH = {"skin": "ash face", "lips": "ash lips", "white": "lava", "iris": None, "brows": "raven"}
RED = {"skin": "red face", "lips": "ash lips", "white": "lava", "iris": None, "brows": "raven"}


def face(m, **look):
    place = translate(0, 0, 64)
    head(m, place, look)
    return place


# The Cinder Court.


def ashkarel(m, dressed=True):
    """A lord with a skin of ash."""
    place = face(m, **{**MAN, **ASH, "bushy": 1.3, "jaw": 1.12, "nose": 1.1, "brow": 1.9, "cheek": 1.7, "chin": 1.35, "smile": -0.25, "frown": 1.3, "open": 0.45, "neck": 6.2})
    horns(m, place, "side")
    pointed_ears(m, place, "ash face")
    cracks(m, place)
    swept_hair(m, place, "raven")
    goatee(m, place, "raven")
    if dressed:
        high_collar(m)


def brannoth(m):
    """A heavy warrior with horns of a ram."""
    place = face(m, **{**MAN, **RED, "bushy": 1.7, "jaw": 1.2, "width": 1.07, "nose": 1.35, "brow": 2.1, "cheek": 1.2, "chin": 1.3, "smile": -0.35, "frown": 1.4, "open": 0.45, "age": 0.6, "neck": 7.0})
    horns(m, place, "ram", "horn", 3.5)
    pointed_ears(m, place, "red face", 0.8)
    beard(m, place, "raven", length=0.75)
    armor(m, "black iron", "gold", mail="coal")


def cindrel(m):
    """A young sorceress, her hair is white like ash."""
    place = face(m, **{**WOMAN, **ASH, "lips": "red lips", "brows": "gray hair", "frown": -0.2, "cheek": 1.0, "open": 0.8})
    long_hair(m, place, "gray hair", 61, wave=1.3, open_face=1.0)
    horns(m, place, "small", "black iron", 1.7)
    circlet(m, place, "lava")
    high_collar(m, spikes=None)


def drevane(m):
    """A lean judge in a red hood."""
    place = face(m, **{**MAN, **ASH, "jaw": 0.9, "width": 0.95, "nose": 1.3, "brow": 1.6, "cheek": 2.1, "smile": -0.4, "frown": 0.9, "open": 0.5, "age": 0.9})
    cracks(m, place)
    hood(m, place, "crimson")
    goatee(m, place, "gray hair", 62, 0.8)
    robe(m, "crimson", "gold", "lava")


def embrys(m):
    """She has walked through fire and wears the crown of embers."""
    place = face(m, **{**WOMAN, "skin": "dark face", "lips": "dark lips", "white": "lava", "iris": None, "brows": "raven", "frown": -0.1, "open": 0.85, "cheek": 0.9})
    short_hair(m, place, "red hair", 63, 0.55, 4.2)
    crown(m, place, "gold", "lava", 6.5)
    paint(m, place, "lava")
    robe(m, "coal", "gold", "lava")


def fenrax(m):
    """A wild hunter."""
    place = face(m, **{**MAN, **RED, "bushy": 1.3, "nose": 1.0, "brow": 1.7, "cheek": 1.5, "smile": 0.4, "frown": 1.2, "open": 0.65, "jaw": 1.02, "neck": 6.0})
    short_hair(m, place, "raven", 64, 0.9, 6.0)
    horns(m, place, "back", "bone", 2.5, None)
    pointed_ears(m, place, "red face", 1.3)
    for side in (-1, 1):
        m.tube([place @ Vector((9.0, side * 1.9, -7.0)), place @ Vector((9.7, side * 2.0, -8.0)), place @ Vector((9.5, side * 1.9, -9.0))], [0.45, 0.4, 0.05], "bone", sharp=180, detail=6)
    fur_cloak(m, "crimson", "raven", "lava")


def gorvane(m):
    """An old master of the forges, a human."""
    place = face(m, **{**MAN, "skin": "dark face", "lips": "dark lips", "brows": "gray hair", "bushy": 1.5, "jaw": 1.15, "width": 1.04, "nose": 1.45, "brow": 1.3, "cheek": 1.0, "smile": 0.2, "frown": 0.5, "open": 0.6, "age": 1.0, "neck": 6.6, "ears": True})
    goggles(m, place)
    beard(m, place, "gray hair", 65, 0.45)
    armor(m, "leather", "gold", mail="coal")


def hessika(m):
    """A cold and proud countess."""
    place = face(m, **{**WOMAN, **RED, "lips": "red lips", "frown": 0.1, "open": 0.75, "cheek": 1.2, "smile": 0.2})
    long_hair(m, place, "raven", 66, wave=0.4, open_face=1.6)
    horns(m, place, "tall", "black iron", 2.3)
    circlet(m, place, "lava")
    high_collar(m, "black iron", "violet", "gold", None)


def ignara(m):
    """Her hair is a flame."""
    place = face(m, **{**WOMAN, **ASH, "lips": "red lips", "frown": -0.4, "open": 0.95, "smile": 0.5})
    flame_hair(m, place)
    cracks(m, place)
    pointed_ears(m, place, "ash face", 0.9)
    armor(m, "gold", "crimson", mail="coal")


# The Fourfold.


def tamsel(m, dressed=True):
    """A young druid with red hair and a cloak of leaves."""
    place = face(m, **{**WOMAN, "iris": "green iris", "brows": "red hair", "smile": 0.5})
    long_hair(m, place, "red hair")
    circlet(m, place, "blue flame", "leaves")
    if dressed:
        leaf_cloak(m)


def brannoc(m):
    """A keeper of the old woods."""
    place = face(m, **{**MAN, "iris": "green iris", "bushy": 1.6, "jaw": 1.1, "width": 1.03, "nose": 1.2, "brow": 1.2, "smile": 0.2, "frown": 0.4, "open": 0.7, "age": 0.4})
    long_hair(m, place, "brown hair", 71, 0.4, open_face=1.0)
    beard(m, place, "brown hair", 72, 0.9)
    antlers(m, place)
    leaf_cloak(m, ("leaves", "autumn", "turf"), "bark")


def ysolde(m):
    """An old and wise lady of the sea."""
    place = face(m, **{**WOMAN, "brows": "gray hair", "age": 0.55, "frown": -0.5, "open": 0.8, "smile": 0.35, "cheek": 1.0, "nose": 0.8})
    braids(m, place, "gray hair", 73)
    circlet(m, place, "foam")
    robe(m, "blue", "gold", "foam")


def quarrin(m):
    """Half of him has turned into stone."""
    place = face(m, **{**MAN, "skin": "stone face", "lips": "ash lips", "white": "blue flame", "iris": None, "brows": None, "jaw": 1.22, "width": 1.06, "nose": 1.2, "brow": 2.2, "cheek": 1.3, "chin": 1.4, "smile": -0.1, "open": 0.55, "neck": 7.0, "ears": True})
    crystals(m, place)
    armor(m, "sandstone", "gold", mail="menhir")


def maelis(m):
    """A daughter of a river."""
    place = face(m, **{**WOMAN, "skin": "water face", "lips": "blue", "iris": "iris", "brows": "blue", "frown": -0.8, "open": 1.05})
    long_hair(m, place, "blue", 75, wave=1.8, open_face=1.0)
    circlet(m, place, "foam", "coral")
    pointed_ears(m, place, "water face", 1.0)
    robe(m, "teal leaves", "white", "foam")


def ferrow(m):
    """A dancer with fire."""
    place = face(m, **{**MAN, "skin": "dark face", "lips": "dark lips", "iris": "ember iris", "brows": "red hair", "nose": 1.0, "brow": 0.9, "cheek": 1.2, "smile": 0.55, "frown": 0.1, "open": 0.8, "ears": True})
    crest_hair(m, place, "red hair")
    paint(m, place, "gold")
    armor(m, "leather", "gold", scarf="flame", mail="leather")


def sorrel(m):
    """She speaks with animals."""
    place = face(m, **{**WOMAN, "skin": "dark face", "lips": "dark lips", "iris": "green iris", "brows": "brown hair", "smile": 0.6})
    braids(m, place, "brown hair", 77)
    circlet(m, place, "moss", "autumn")
    fur_cloak(m, "moss", "bay", "moss")


def thessaly(m):
    """A storm follows her."""
    place = face(m, **{**WOMAN, "white": "blue flame", "iris": None, "brows": "gray hair", "frown": 0.0, "open": 0.9, "cheek": 1.0, "smile": 0.1})
    short_hair(m, place, "gray hair", 78, 1.0, 6.4)
    paint(m, place, "blue flame")
    robe(m, "storm", "lightning", "lightning")


def kestrin(m):
    """A young rider of the wind."""
    place = face(m, **{**MAN, "nose": 0.95, "brow": 0.6, "cheek": 0.8, "jaw": 0.96, "chin": 0.9, "smile": 0.5, "frown": 0.0, "open": 0.95, "ears": True})
    short_hair(m, place, "brown hair", 79, 0.5, 4.0)
    headband(m, place, "blue")
    for k in range(3):
        feather = place @ frame(-6.0, -7.4, 6.5, rx=24 + 9 * k, ry=-38 - 16 * k)
        m.blob(feather @ translate(0, 0, 6), (1.7, 0.4, 6.4), ("white", "blue", "white")[k], detail=14)
    armor(m, "leather", "gold", scarf="wind", mail="leather")


# The Duskmarch.


def harrow(m, dressed=True):
    """An old rider with a gray beard."""
    place = face(m, **{**MAN, "brows": "gray hair", "bushy": 1.5, "jaw": 1.08, "nose": 1.25, "brow": 1.5, "cheek": 1.25, "age": 1.0, "smile": -0.15, "frown": 0.7, "open": 0.55})
    beard(m, place, "gray hair")
    hood(m, place)
    if dressed:
        fur_cloak(m)


def edric(m):
    """A young captain of the riders."""
    place = face(m, **{**MAN, "bushy": 1.1, "nose": 1.05, "brow": 0.9, "cheek": 1.0, "smile": 0.2, "frown": 0.3, "open": 0.8})
    swept_hair(m, place, "brown hair", 81, 0.55)
    beard(m, place, "brown hair", 82, 0.12)
    armor(m, "steel", "gold", scarf="violet")


def wulfric(m):
    """A hunter in the fur of a wolf."""
    place = face(m, **{**MAN, "brows": "raven", "bushy": 1.4, "jaw": 1.1, "nose": 1.3, "brow": 1.6, "cheek": 1.5, "smile": -0.2, "frown": 0.9, "open": 0.55, "age": 0.4})
    beard(m, place, "raven", 83, 0.5)
    hood(m, place, "granite", fur="gray hair")
    fur_cloak(m, "granite", "gray hair", "fire")


def redmund(m):
    """A cheerful giant with a red beard."""
    place = face(m, **{**MAN, "iris": "green iris", "brows": "red hair", "bushy": 1.6, "jaw": 1.15, "width": 1.06, "nose": 1.4, "brow": 1.1, "cheek": 0.9, "smile": 0.5, "frown": 0.1, "open": 0.7, "age": 0.3, "neck": 6.6})
    long_hair(m, place, "red hair", 84, 0.5, open_face=1.4)
    tied_beard(m, place, "red hair")
    headband(m, place, "gold")
    armor(m, "iron", "gold", mail="granite")


def elswyth(m):
    """A shield maiden with golden braids."""
    place = face(m, **{**WOMAN, "brows": "fair hair", "frown": -0.4, "cheek": 0.8, "smile": 0.3})
    braids(m, place, "fair hair", 85)
    circlet(m, place, "blue flame")
    armor(m, "steel", "gold", mail="granite")


def merewen(m):
    """She guards the lamps of the dead."""
    place = face(m, **{**WOMAN, "brows": "raven", "frown": -0.9, "open": 0.95, "smile": 0.1, "nose": 0.7})
    long_hair(m, place, "raven", 86, 0.8, 0.4, 1.0)
    hood(m, place, "blue", "white")
    robe(m, "blue", "white", "white fire")


def torvald(m):
    """A one-eyed veteran."""
    place = face(m, **{**MAN, "brows": "gray hair", "bushy": 1.4, "jaw": 1.18, "width": 1.05, "nose": 1.5, "brow": 1.5, "cheek": 1.1, "smile": -0.2, "frown": 0.8, "open": 0.6, "age": 0.9, "neck": 6.8, "ears": True})
    eye_patch(m, place)
    tied_beard(m, place, "gray hair")
    fur_cloak(m, "violet", "bay", "gold")


def leofric(m):
    """The last heir of the old kings."""
    place = face(m, **{**MAN, "bushy": 1.2, "nose": 1.15, "brow": 1.1, "cheek": 1.2, "smile": 0.05, "frown": 0.4, "open": 0.7, "age": 0.5})
    long_hair(m, place, "brown hair", 87, 0.5, 0.8, 1.6)
    beard(m, place, "brown hair", 88, 0.22)
    crown(m, place, "gold", "violet", 5)
    fur_cloak(m, "violet", "white", "blue flame")


def osgar(m):
    """The commander of the heavy cavalry."""
    place = face(m, **{**MAN, "brows": "raven", "bushy": 1.3, "jaw": 1.12, "nose": 1.1, "brow": 1.4, "cheek": 1.2, "smile": -0.25, "frown": 0.8, "open": 0.6, "age": 0.3})
    beard(m, place, "raven", 89, 0.4)
    skullcap(m, place, tail="white")
    armor(m, "iron", "gold", scarf="crimson")


# All of them are in the same order as in the game.
HEROES = {
    "cinder_court": (ashkarel, brannoth, cindrel, drevane, embrys, fenrax, gorvane, hessika, ignara),
    "fourfold": (tamsel, brannoc, ysolde, quarrin, maelis, ferrow, sorrel, thessaly, kestrin),
    "duskmarch": (harrow, edric, wulfric, redmund, elswyth, merewen, torvald, leofric, osgar),
}
SCENERY = {"cinder_court": (330, 20), "fourfold": (300, 12), "duskmarch": (440, 16)}


COUNT = 9

# Size of the picture, how many times a head is larger than on the battlefield, and the height of the middle of the picture.
LARGE = ((101, 93), 3.1, 61.5)
SMALL = ((30, 22), 1.05, 61.5)

# Small portraits are on a plain background, as in the original game.
SMALL_BACKGROUND = 67


# The picture of a race in the list of players: its first hero.
RACE = ((54, 37), 0.92, 61)
RACE_BACKGROUND = [71, 70, 69, 68, 67, 66]


def race_picture(faction):
    (width, height), zoom, middle = RACE
    m = Model()
    HEROES[faction][0](m)
    m.transformed(rotate(0, 0, -58))
    area = (-width // 2, round(-middle * zoom - height / 2))
    sprite = studio.render(m, zoom=zoom, elevation=math.radians(4), shadow=False, area=(*area, area[0] + width, area[1] + height), samples=48, tone=1.45)
    y, x = np.mgrid[0:height, 0:width]
    # It is darker around the head.
    halo = 0.3 * np.exp(-(np.hypot((x - width / 2) / 14, (y - height / 2) / 18) ** 2))
    pixels = town.ramp(np.clip(x / width - halo, 0, 1), RACE_BACKGROUND).astype(np.uint8)
    left, top = sprite.x - area[0], sprite.y - area[1]
    rows, columns = sprite.pixels.shape
    solid = sprite.transform == studio.TRANSFORM_OPAQUE
    pixels[top : top + rows, left : left + columns][solid] = sprite.pixels[solid]
    return studio.Sprite(pixels, np.full(pixels.shape, studio.TRANSFORM_OPAQUE), 0, 0)


def portrait(faction, number, scenery=None, yaw=-58):
    """'scenery' is the picture of the town without buildings. Without it this is a small portrait."""
    (width, height), zoom, middle = SMALL if scenery is None else LARGE
    m = Model()
    HEROES[faction][number](m)
    m.transformed(rotate(0, 0, yaw))
    area = (-width // 2, round(-middle * zoom * 0.997 - height / 2))
    sprite = studio.render(m, zoom=zoom, elevation=math.radians(4), shadow=False, area=(*area, area[0] + width, area[1] + height), samples=48, tone=1.45, outlined=scenery is None)
    x, y = SCENERY[faction]
    pixels = np.full((height, width), SMALL_BACKGROUND, np.uint8)
    if scenery is not None:
        pixels[:] = town.darker(town.darker(scenery[y : y + height, x : x + width]))
    left, top = sprite.x - area[0], sprite.y - area[1]
    rows, columns = sprite.pixels.shape
    solid = sprite.transform == studio.TRANSFORM_OPAQUE
    pixels[top : top + rows, left : left + columns][solid] = sprite.pixels[solid]
    return studio.Sprite(pixels, np.full(pixels.shape, studio.TRANSFORM_OPAQUE), 0, 0)
