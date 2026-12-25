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

"""A horse for riders. It can be used by other creatures: a function adds it to a model and returns the place for the rider."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import step
from studio import bend, frame, rotate, translate

# Feet: (forward, up) from the place under the shoulder or hip.
HORSE_STAND = {
    "body": (0, 0, 0),  # position
    "pitch": 0,  # positive values lower the front
    "roll": 0,
    "neck": 0,  # degrees, positive values lower the head
    "head": 0,
    "front_near": (0, 0), "front_far": (8, 5), "back_near": (-4, 0), "back_far": (3, 0),
    "tail": 0.0,
    "hem": 0.0,
}

SHOULDER = (15, 33)
HIP = (-17, 34)


def trot(phase, stride=30):
    """Diagonal legs move together."""
    result = {"body": (0, 0, 1.5 + 1.5 * math.cos(4 * math.pi * phase)), "pitch": 2 * math.sin(4 * math.pi * phase), "neck": 8 + 3 * math.cos(4 * math.pi * phase)}
    for leg, shift in (("front_near", 0), ("back_far", 0.05), ("front_far", 0.5), ("back_near", 0.55)):
        result[leg] = step(phase + shift, stride, 11)
    return result


def gallop(phase):
    """The front legs and the back legs work in pairs, the horse is stretched and then collected."""
    result = {}
    for leg, shift in (("front_near", 0.0), ("front_far", 0.1), ("back_near", 0.52), ("back_far", 0.62)):
        t = 2 * math.pi * (phase + shift)
        result[leg] = (19 * math.cos(t) + (2 if leg.startswith("front") else -2), max(0.0, -math.sin(t)) * 13)
    t = 2 * math.pi * phase
    result.update({"body": (0, 0, 2.5 + 2.8 * math.sin(t + 1.2)), "pitch": 5 * math.sin(t - 0.4), "neck": 12 + 8 * math.sin(t + 0.6), "tail": 0.8 + 0.15 * math.sin(t)})
    return result


def horse(m, pose, cloth, trim, armor=None, coat="horse", mane="mane", blanket=False):  # pylint: disable=too-many-locals,too-many-statements
    body = translate(*pose["body"]) @ translate(0, 0, 34) @ rotate(pose["roll"], pose["pitch"], 0) @ translate(0, 0, -34)
    skin = ("horse", 0.8, 6)

    # Barrel, chest and rump.
    m.blob(body @ translate(0, 0, 38), (20, 9, 9.5), coat, soft=skin)
    m.blob(body @ translate(14, 0, 38), (10, 8.5, 11.5), coat, soft=skin)
    m.blob(body @ translate(-16, 0, 39.5), (11, 9.5, 10.5), coat, soft=skin)

    # Neck and head.
    neck = body @ frame(17, 0, 43, ry=pose["neck"])
    poll = neck @ Vector((13, 0, 20))
    m.limb(neck @ Vector((-1, 0, -3)), neck @ Vector((7, 0, 11)), 9, 6, coat, soft=skin)
    m.limb(neck @ Vector((7, 0, 11)), poll, 6, 4.6, coat, soft=skin)
    head = translate(*poll) @ neck.to_3x3().to_4x4() @ rotate(0, 38 + pose["head"], 0)
    m.limb(head @ Vector((0, 0, 0)), head @ Vector((9, 0, -1)), 5, 3.8, coat, soft=("head", 0.6, 3))
    m.limb(head @ Vector((9, 0, -1)), head @ Vector((16, 0, -1.5)), 3.6, 3, coat, soft=("head", 0.6, 3))
    for side in (-1, 1):
        m.tube([head @ Vector((-2, side * 2.4, 3)), head @ Vector((-3, side * 3.2, 9))], [1.9, 0.3], coat, detail=6)
        m.blob(head @ translate(5, side * 3.9, 1.4), (1.4, 0.8, 1.1), "dark", detail=8)
        m.tube([head @ Vector((13, side * 3.4, 0)), head @ Vector((2, side * 5, -3)), body @ Vector((13, side * 5, 49))], 0.6, "leather", detail=5)
    m.ring(head @ frame(11, 0, -1, ry=90), [(3.4, -0.8), (4.3, -0.8), (4.3, 0.8), (3.4, 0.8)], trim, detail=12)

    # Mane and tail.
    for i in range(7):
        t = i / 6
        start = (neck @ Vector((-3, 0, 6))).lerp(poll + Vector((-1, 0, 4)), t)
        m.tube([start, start + Vector((-4, -2, -1)), start + Vector((-7, -4, -7))], [2.6, 2.4, 0.4], mane, detail=6)
    swing = pose["tail"]
    m.tube([body @ Vector(p) for p in ((-26, 0, 45), (-32 - 4 * swing, 0, 43 + 4 * swing), (-36 - 9 * swing, 1, 31 + 9 * swing), (-34 - 15 * swing, 1, 16 + 14 * swing))], [2.4, 3.6, 4.2, 0.5], mane, sharp=180, detail=8)

    # Legs. The knees of front legs bend forward, the hocks of back legs bend backward.
    for name, (x, z), width, upper, lower in (
        ("front", SHOULDER, 5.5, 16, 14), ("back", HIP, 6, 17, 15)):
        for leg, side in (("near", -1), ("far", 1)):
            forward, up = pose[f"{name}_{leg}"]
            top = body @ Vector((x, side * width, z))
            foot = Vector((pose["body"][0] + x + forward, side * width + pose["body"][1], 3.5 + up))
            if name == "front":
                knee, foot = bend(top, foot, upper, lower, (1, 0, 0.1))
                m.limb(top, knee, 5.4, 3.0, coat, soft=skin)
                m.limb(knee, foot, 2.7, 2.0, coat, soft=("legs", 0.6, 2))
            else:
                # The thigh goes forward to the stifle, and then back to the hock.
                hock, foot = bend(top, foot, upper, lower, (-1, 0, 0))
                stifle = top.lerp(hock, 0.45) + Vector((4.5, 0, 0))
                m.limb(top, stifle, 7.5, 5, coat, soft=skin)
                m.limb(stifle, hock, 4.6, 2.8, coat, soft=skin)
                m.limb(hock, foot, 2.7, 2.0, coat, soft=("legs", 0.6, 2))
            tilt = min(up * 4, 50)
            hoof = translate(*foot) @ rotate(0, tilt, 0)
            m.lathe(hoof @ translate(0.8, 0, -3.5), [(3.4, 0), (2.4, 4)], "dark", detail=10)

    # Cloth over the horse: two halves, open in front of the legs.
    hem = pose["hem"]
    for x0, x1, drop in ((-12, 12, 9),) if blanket else ((-27, -3, 19), (5, 25, 17)):
        rows, columns = 21, 12
        points = np.zeros((rows, columns, 3))
        for i in range(rows):
            u = i / (rows - 1) * 2 - 1  # from the near hem over the back to the far one
            for j in range(columns):
                t = j / (columns - 1)
                x = x0 + (x1 - x0) * t
                around = max(-1.0, min(1.0, u * 2.0))
                angle = around * math.pi / 2
                below = max(0.0, abs(u) - 0.5) * 2
                bulge = math.sin(math.pi * (0.18 + 0.64 * t))
                y = math.sin(angle) * (10.2 + 3.6 * bulge) + math.copysign(below * 2.5, u)
                top = 41 + (9.6 if x < 0 else 9.2) * math.cos(angle)
                fold = math.sin(t * 15 + hem * 2 * math.pi + (0 if u < 0 else 2)) * 1.1 * below
                z = top - below * (drop + (2.0 if j % 4 < 2 else 0))
                points[i, j] = body @ Vector((x - below * 2.5 * math.sin(hem * 2 * math.pi), y + fold, z))
        m.sheet(points, cloth)
        for i in (0, rows - 1):
            m.tube([Vector(points[i, j]) for j in range(columns)], 1.0, trim, detail=6)

    if armor:
        # Plates on the head and the chest.
        m.blob(head @ translate(4, 0, 2.6), (8, 4.2, 3), armor, square=(0.8, 0.8), detail=14)
        m.tube([head @ Vector((3, 0, 5)), head @ Vector((7, 0, 13))], [1.6, 0.2], trim, detail=6)
        for i in range(4):
            place = neck @ frame(5.5 + 3.6 * i, 0, 0.5 + 5.2 * i, ry=35)
            m.blob(place, (6.4 - 0.8 * i, 7.2 - 0.9 * i, 3), armor, detail=16)

    # Saddle.
    m.blob(body @ translate(1, 0, 49), (8, 6.5, 3), "leather", detail=14)
    m.blob(body @ translate(-7, 0, 52), (1.8, 6, 4), "leather", detail=12)
    saddle = body @ translate(1, 0, 53)
    stirrups = [body @ Vector((7, side * 14.5, 30)) for side in (-1, 1)]
    return saddle, stirrups
