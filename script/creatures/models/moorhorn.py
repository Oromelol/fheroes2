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

"""Moorhorn: a shaggy war ox with wide horns capped with iron. A level 4 creature of the Duskmarch, takes two cells."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import Animation, keys, step
from studio import Model, along, bend, frame, rotate, translate

CENTER = 22

STAND = {
    "yaw": -30, "body": (0, 0, 0), "pitch": 0, "roll": 0, "neck": 0, "head": 0, "look": -8,  # positive values of neck lower the head
    "front_near": (0, 0), "front_far": (5, 0), "back_near": (-3, 0), "back_far": (3, 0),
    "tail": 0.0, "hair": 0.0, "topple": 0, "topple_lift": 0, "topple_shift": 0, "steam": 0.0,
}


def model(pose):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    body = translate(*pose["body"]) @ translate(0, 0, 34) @ rotate(pose["roll"], pose["pitch"], 0) @ translate(0, 0, -34)
    skin = ("ox", 0.9, 5)
    sway = pose["hair"] * 2 * math.pi

    # A heavy body with a hump over the shoulders.
    m.blob(body @ translate(-2, 0, 36), (25, 13.5, 13.5), "shag", soft=skin)
    m.blob(body @ translate(13, 0, 41), (15, 14, 16), "shag", soft=skin)
    m.blob(body @ translate(-19, 0, 37), (11.5, 12.5, 12.5), "shag", soft=skin)

    # Long hair hangs from the sides, the belly and the neck.
    generator = np.random.default_rng(5)
    for side in (-1, 1):
        for row, (z, out, length) in enumerate(((46, 11.0, 13), (38, 13.6, 14), (31, 13.4, 17))):
            count = 15
            for i in range(count):
                x = -28 + 55 * (i + 0.5 * (row % 2)) / (count - 1)
                shape = math.sqrt(max(0.05, 1 - (abs(x + 0.5) / 33) ** 2.4))
                hump = 4.5 * math.exp(-(((x - 13) / 11) ** 2))
                y = side * out * shape * (1.0 + 0.06 * math.exp(-(((x - 13) / 11) ** 2)))
                start = Vector((x, y, z * (0.5 + 0.5 * shape) + hump - (1 - shape) * -6))
                long = length * generator.uniform(0.85, 1.2)
                wave = 1.7 * math.sin(sway + x * 0.25)
                m.tube([body @ start, body @ (start + Vector((-1.5 - wave * 0.4, side * 1.6, -long * 0.5))), body @ (start + Vector((-3 - wave, side * 0.4, -long)))],
                       [2.3, 2.7, 0.3], "shag" if (i + row) % 4 else "bay", sharp=180, detail=7)

    # Legs with hair down to the hoofs.
    for name, x, width, upper, lower, pole in (("front", 15, 8, 13, 13, 1), ("back", -18, 8, 14, 13, -1)):
        for leg, side in (("near", -1), ("far", 1)):
            forward, up = pose[f"{name}_{leg}"]
            top = body @ Vector((x, side * width, 27))
            foot = Vector((pose["body"][0] + x + forward, side * (width + 0.5) + pose["body"][1], 4 + up))
            knee, foot = bend(top, foot, upper, lower, (pole, 0, 0.1))
            m.limb(top, knee, 7.6, 5, "shag", soft=skin)
            m.limb(knee, foot, 4.6, 4.2, "shag", soft=("legs", 0.8, 2))
            for i in range(6):
                angle = i * math.pi / 3
                out = Vector((math.cos(angle), math.sin(angle), 0))
                m.tube([foot + out * 3 + Vector((0, 0, 6)), foot + out * 5 + Vector((0, 0, 1)), foot + out * 5 + Vector((0, 0, -2))], [1.9, 2, 0.4], "shag", sharp=180, detail=6)
            m.lathe(translate(*foot) @ rotate(0, min(up * 4, 45), 0) @ translate(1, 0, -4), [(5.0, 0), (4, 4.4)], "dark", detail=10)

    # The head hangs in front of the shoulders.
    neck = body @ frame(24, 0, 46, ry=pose["neck"])
    head = neck @ frame(9, 0, -3, ry=pose["head"] + 36, rz=pose["look"])
    m.limb(body @ Vector((16, 0, 42)), head @ Vector((-1, 0, 1)), 12, 8.6, "shag", soft=skin)
    m.blob(head, (8, 8, 8), "shag", soft=("head", 0.7, 3))
    m.limb(head @ Vector((3, 0, -0.5)), head @ Vector((13, 0, -1.5)), 6.8, 5.4, "shag", soft=("head", 0.7, 3))
    m.blob(head @ translate(16, 0, -1.8), (4.4, 5.6, 4.8), "ash", detail=14)
    for side in (-1, 1):
        m.blob(head @ translate(19.4, side * 2.4, -0.6), (1.1, 1.3, 1.4), "dark", detail=8)
        m.blob(head @ translate(6.4, side * 6.6, 3.0), (1.9, 1.3, 1.6), "dark", detail=8)
        m.blob(head @ translate(7.4, side * 7.2, 3.4), (0.8, 0.7, 0.8), "gold", detail=6)
        m.tube([head @ Vector((-2, side * 7, 2)), head @ Vector((-4, side * 12, 0)), head @ Vector((-5, side * 15, -4))], [2.6, 2.8, 0.4], "shag", detail=8, flat=0.6)
        # A ring in the nose.
    m.ring(head @ frame(20.6, 0, -4.4, ry=20), [(2.0, -0.6), (3.2, -0.6), (3.2, 0.6), (2.0, 0.6)], "gold", detail=12)
    # Hair over the forehead and a beard.
    for i in range(9):
        y = (i - 4) * 1.7
        m.tube([head @ Vector((-3, y, 7.6)), head @ Vector((3, y * 1.15, 8.4)), head @ Vector((9 + 1.4 * math.sin(i * 2.1), y * 1.3, 5.2))], [2.2, 2.1, 0.3], "bay" if i % 3 == 1 else "shag", sharp=180, detail=6)
        m.tube([head @ Vector((4, y, -5)), head @ Vector((5, y * 1.1, -11)), head @ Vector((2 + math.sin(sway + i), y * 0.8, -17 + abs(i - 4)))], [2.2, 2.2, 0.3], "shag", sharp=180, detail=6)

    # Wide horns with iron caps and rings.
    for side in (-1, 1):
        path = [head @ Vector(p) for p in ((-1, side * 6, 5.5), (-3, side * 15, 7), (-6, side * 23, 13), (-10, side * 27, 22), (-13, side * 25, 30))]
        m.tube(path, [4.2, 3.9, 3.3, 2.5, 1.6], "bone", sharp=180, detail=10)
        m.tube([path[3].lerp(path[4], 0.1), path[4], path[4] + (path[4] - path[3]) * 0.8 + head.to_3x3() @ Vector((1.0, -side * 2.0, 0))], [3.2, 2.5, 0.2], "steel", detail=9)
        m.ring(along(path[1], path[2]), [(3.4, -1.2), (4.9, -1.2), (4.9, 1.2), (3.4, 1.2)], "steel", detail=12)

    # A harness: a violet blanket with a golden hem, and straps with iron plates.
    rows, columns = 21, 9
    points = np.zeros((rows, columns, 3))
    for i in range(rows):
        u = i / (rows - 1) * 2 - 1
        for j in range(columns):
            t = j / (columns - 1)
            angle = max(-1.0, min(1.0, u * 1.7)) * math.pi / 2
            below = max(0.0, abs(u) - 0.59) / 0.41
            points[i, j] = body @ Vector((-17 + 17 * t, math.sin(angle) * 15.6, 39 + 13.5 * math.cos(angle) - below * (11 + (3 if j in (3, 4, 5) else 0))))
    m.sheet(points, "violet")
    for i in (0, rows - 1):
        m.tube([Vector(points[i, j]) for j in range(columns)], 1.2, "gold", detail=6)
    for j in (0, columns - 1):
        m.tube([Vector(points[i, j]) for i in range(0, rows, 2)], 1.0, "gold", detail=6)
    m.ring(body @ frame(9, 0, 40.5, ry=90), [(17.0, -1.4), (18.4, -1.4), (18.4, 1.4), (17.0, 1.4)], "leather", squash=0.9, detail=28)
    for angle in (-60, -30, 0, 30, 60, 90, 120, 240):
        m.blob(body @ frame(9, 0, 40.5, ry=90) @ rotate(0, 0, angle + 180) @ translate(18.2, 0, 0), (1.3, 2.6, 2.6), "steel", detail=10)

    # The tail.
    swing = pose["tail"]
    m.tube([body @ Vector(p) for p in ((-30, 0, 42), (-35, 2 * swing, 36), (-36 - 5 * swing, 7 * swing, 25 + 4 * swing))], [2.2, 1.6, 1.4], "shag", detail=7)
    m.tube([body @ Vector(p) for p in ((-36 - 5 * swing, 7 * swing, 26 + 4 * swing), (-37 - 6 * swing, 8 * swing, 20 + 5 * swing), (-37 - 8 * swing, 9 * swing, 13 + 6 * swing))], [1.4, 3.4, 0.4], "bay", sharp=180, detail=8)

    if pose["steam"] > 0:
        for side in (-1, 1):
            for i in range(3):
                size = (1.6 + 1.0 * i) * pose["steam"]
                m.blob(head @ translate(22 + 4.5 * i * pose["steam"], side * (3 + 1.5 * i), -1 + 0.8 * i), (size, size, size), "cloud", detail=8)

    m.transformed(frame(0, pose["topple_shift"], pose["topple_lift"], rx=pose["topple"]))
    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(translate(CENTER, 0, 0))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "hair": i / 6, "tail": math.sin(i * math.pi / 3), "neck": 4 * math.sin(i * math.pi / 6), "look": -8 - 8 * math.sin(i * math.pi / 6)} for i in range(1, 6)], after=(0,))
    # Digs the ground with a hoof and blows steam.
    a.add("IDLE2", [{**STAND, "neck": n, "front_near": f, "steam": s, "hair": i / 6, "tail": 0.5 * (-1) ** i} for i, (n, f, s) in enumerate(((8, (6, 7), 0), (14, (9, 1), 0.7), (16, (-7, 0), 1.2), (14, (5, 7), 0.6), (8, (-2, 1), 0)))], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        legs = {leg: step(p + shift, 24, 7) for leg, shift in (("front_near", 0), ("back_far", 0.05), ("front_far", 0.5), ("back_near", 0.55))}
        poses.append({**STAND, **legs, "yaw": -24, "body": (0, 0, 1.2 * math.cos(4 * math.pi * p)), "roll": 3 * math.sin(2 * math.pi * p), "pitch": 2, "neck": 10 + 4 * math.cos(4 * math.pi * p), "hair": i / 8, "tail": math.sin(2 * math.pi * p), "look": 0})
    a.add_walk(poses)

    # The head goes low, then the horns are thrown up with the whole weight of the body.
    ready = {**STAND, "yaw": -26, "body": (-14, 0, -4), "pitch": 7, "neck": 38, "head": 18, "look": 0, "front_near": (10, 0), "front_far": (15, 0), "back_near": (9, 0), "back_far": (14, 0), "hair": 0.3, "steam": 0.8, "tail": 0.8}
    hit = {"yaw": -20, "steam": 0.0, "hair": 0.8, "front_near": (3, 3), "front_far": (11, 8), "back_near": (-17, 0), "back_far": (-12, 0), "tail": -0.6}
    a.add_attack(STAND, ready, [
        {**hit, "body": (14, 0, 4), "pitch": -14, "neck": -4, "head": 0}, {**hit, "body": (20, 0, 0), "pitch": -2, "neck": 26, "head": 26}, {**hit, "body": (18, 0, -4), "pitch": 9, "neck": 38, "head": 34, "front_near": (3, 0), "front_far": (10, 0)}],
        middle={"neck": 40, "head": 26, "pitch": 6, "body": (3, 0, -3)}, back=3)

    hurt = {**STAND, "body": (-6, 0, 0), "pitch": -8, "neck": -12, "head": -14, "look": 16, "front_near": (5, 5), "front_far": (10, 9), "tail": 1.0, "hair": 0.5}
    a.add_wince(STAND, hurt)
    sink = {**STAND, "body": (0, 0, -14), "pitch": 8, "neck": 30, "head": 8, "front_near": (-8, 0), "front_far": (-5, 0), "back_near": (5, 0), "back_far": (8, 0), "hair": 0.8}
    lie = {**sink, "body": (0, 0, -10), "pitch": 0, "neck": 20, "head": -12, "look": 0, "topple": 72, "topple_lift": 9, "topple_shift": 30, "front_near": (8, 6), "front_far": (12, 10), "back_near": (-4, 5), "back_far": (2, 9), "hair": 1.0}
    a.add("DEATH", keys(STAND, (1, hurt), (3, sink), (3, lie)))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.48
TIMING = {"move_speed": 420, "idle_priorities": (0.6, 0.4), "idle_delay": 3500}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"moorhorn": 0.83}
VARIANTS = {"moorhorn": ("MOOR", {})}
