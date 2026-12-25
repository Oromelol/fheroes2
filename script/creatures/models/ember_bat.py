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

"""Ember Bat: a large bat with burning wing edges. A level 3 flyer of the Cinder Court."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import Animation, keys
from studio import Model, frame, rotate, translate

STAND = {
    "yaw": -44, "root": (0, 0, 30), "pitch": 18, "flap": 20, "lag": 0.0, "fold": 0.0, "head": 0, "turn": 0, "jaw": 0.25,
    "claws": 0.0, "phase": 0.0, "fire": 1.0, "roll": 0,
}


def wing(m, body, side, pose):
    """A membrane between long fingers. Its back edge burns."""
    flap, fold = math.radians(pose["flap"]), pose["fold"]

    def place(out, back, bend=1.0):
        """A point of the wing: distance from the body and distance behind the shoulder."""
        out *= 1 - 0.55 * fold
        angle = flap * (0.55 + 0.6 * min(out / 30, 1) * bend) + math.radians(pose["lag"]) * min(out / 40, 1)
        return body @ Vector((3 - back, side * (4 + out * math.cos(angle)), 4 + out * math.sin(angle) - 0.06 * back))

    shoulder, elbow, wrist = place(0, 0), place(13, -5), place(24, -7)
    tips = [place(43, 5), place(38, 17), place(26, 22), place(12, 21), place(1, 15)]
    m.tube([shoulder, elbow, wrist], [2.6, 2.0, 1.6], "wing", sharp=180)
    for tip in tips[:4]:
        m.tube([wrist, wrist.lerp(tip, 0.55) + Vector((0, 0, 1)), tip], [1.3, 1.0, 0.5], "bone", detail=6)
    m.tube([wrist, wrist + Vector((4, 0, 3))], [1.4, 0.2], "bone", detail=6)

    # The membrane: from the front edge to the scalloped back edge.
    front = [wrist, wrist, wrist, wrist.lerp(elbow, 0.7), shoulder]
    rows = []
    edge = []
    for i in range(4):
        for t in np.linspace(0, 1, 6, endpoint=i == 3):
            start = front[i].lerp(front[i + 1], t)
            end = tips[i].lerp(tips[i + 1], t)
            middle = tips[i].lerp(tips[i + 1], 0.5).lerp(start, 0.30)
            end = end.lerp(middle, math.sin(math.pi * t) * 0.62)
            rows.append([start.lerp(end, u) + Vector((0, 0, 1.6 * math.sin(math.pi * u))) for u in np.linspace(0, 1, 5)])
            edge.append(end)
    m.sheet(np.array([[tuple(p) for p in row] for row in rows]), "wing")

    if pose["fire"] > 0.4:
        m.tube([edge[0], *edge[1:-1:2], edge[-1]], 1.35, "fire", sharp=180, detail=6)
        for i in range(1, len(edge) - 2, 2):
            lick = math.sin(pose["phase"] * 2 * math.pi + i * 1.3)
            back = (body.to_3x3() @ Vector((-1, 0, 0.45))).normalized()
            size = 6.5 + 2.6 * lick
            m.tube([edge[i], edge[i] + back * size * 0.5 + Vector((0, lick, 1)), edge[i] + back * size + Vector((0, 0, 2))], [2.0, 1.7, 0.2], "fire", sharp=180, detail=6, heat=(0.95, 0.6, 0.2))


def model(pose):
    pose = {**STAND, **pose}
    m = Model()
    body = translate(*pose["root"]) @ rotate(pose["roll"], pose["pitch"], 0)
    skin = ("bat", 0.6, 4)

    m.blob(body @ translate(-1, 0, 0), (9.5, 6.4, 6.6), "ash", soft=skin)
    m.blob(body @ translate(-8, 0, -1), (6, 4.4, 4.4), "ash", soft=skin)
    m.blob(body @ translate(5, 0, 2), (6, 6, 6), "ash", soft=skin)
    # Glowing chest.
    m.blob(body @ translate(4.5, 0, -2.6), (4.8, 3.6, 3), "lava" if pose["fire"] > 0.4 else "dark")

    head = body @ frame(11, 0, 5, ry=-pose["pitch"] * 0.8 + pose["head"], rz=pose["turn"])
    m.blob(head, (5.8, 5.4, 5.2), "ash", soft=("head", 0.5, 3))
    m.blob(head @ translate(5, 0, -1), (3.4, 3.4, 2.6), "ash", soft=("head", 0.5, 3))
    m.blob(head @ frame(4.6, 0, -3.4 - 2 * pose["jaw"], ry=25 * pose["jaw"]), (3.6, 2.8, 1.4), "ash", detail=12)
    m.blob(head @ translate(5.4, 0, -2.6), (2.6, 2.4, 1.2), "crimson", detail=10)
    for side in (-1, 1):
        m.tube([head @ Vector((-1, side * 3, 3)), head @ Vector((-2, side * 5.6, 9)), head @ Vector((0, side * 7, 15))], [3.4, 2.9, 0.3], "ash", sharp=180, flat=0.6)
        m.tube([head @ Vector((0.2, side * 3.4, 4)), head @ Vector((-0.6, side * 5.6, 9)), head @ Vector((0.4, side * 6.8, 13))], [2, 1.8, 0.2], "crimson", sharp=180, flat=0.6)
        m.blob(head @ translate(4.6, side * 2.7, 1.4), (1.5, 1.6, 1.4), "eye" if pose["fire"] > 0.4 else "dark", detail=8)
        m.tube([head @ Vector((7.4, side * 1.6, -2)), head @ Vector((7.8, side * 1.6, -5))], [0.9, 0.2], "bone", detail=5)
        # Legs with claws.
        reach = pose["claws"]
        foot = body @ Vector((-9 + 13 * reach, side * 3.6, -7 - 3 * reach))
        m.limb(body @ Vector((-6 + 6 * reach, side * 3, -3)), foot, 2, 1.4, "ash")
        for i in (-1, 0, 1):
            m.tube([foot, foot + body.to_3x3() @ Vector((3.5 + reach, i * 1.8, -2.4))], [1.1, 0.2], "bone", detail=5)
        wing(m, body, side, pose)

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def flap(pose, count, start=0.0, size=1.0, height=3.0):
    result = []
    for i in range(count):
        angle = 2 * math.pi * (i / count + start)
        x, y, z = pose["root"]
        result.append({**pose, "flap": pose["flap"] + 42 * size * math.cos(angle), "lag": 26 * size * math.sin(angle), "root": (x, y, z - height * math.sin(angle)), "phase": pose["phase"] + i / count})
    return result


def animate():
    a = Animation()
    # It always flies, so the first idle animation is played all the time.
    a.add("STATIC", flap(STAND, 8)[:1])
    a.add("IDLE1", flap(STAND, 8)[1:], after=(0,))
    a.add("IDLE2", [{**pose, "turn": turn, "jaw": jaw} for pose, turn, jaw in zip(flap(STAND, 8)[1:], (12, 26, 32, 32, 26, 12, 0), (0.6, 1, 1, 1, 0.8, 0.5, 0.3))], after=(0,))

    fly = {**STAND, "yaw": -30, "root": (0, 0, 36), "pitch": 8}
    a.add("MOVE_START", [{**STAND, "root": (0, 0, 27), "flap": 50, "pitch": 4}, {**fly, "root": (0, 0, 33), "flap": -8}])
    a.add("MOVE_MAIN", flap(fly, 9, height=4, start=0.45))
    a.add("MOVE_STOP", [{**STAND, "root": (0, 0, 33), "flap": 40, "pitch": -14}, {**STAND, "flap": 0, "phase": 0.5}])

    ready = {**STAND, "yaw": -34, "root": (-7, 0, 38), "flap": 58, "pitch": -26, "jaw": 1.0, "claws": 0.7, "phase": 0.3}
    bite = {"yaw": -24, "claws": 1.0, "jaw": 1.0, "phase": 0.8}
    a.add_attack(STAND, ready, [
        {**bite, "root": (16, 0, 42), "flap": -14, "pitch": -24}, {**bite, "root": (18, 0, 28), "flap": -6, "pitch": -4}, {**bite, "root": (15, 0, 18), "flap": 20, "pitch": 26}])
    hurt = {**STAND, "root": (-8, 0, 33), "pitch": -18, "flap": 62, "jaw": 1.0, "head": -14, "phase": 0.6}
    a.add_wince(STAND, hurt)
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-4, 0, 18), "pitch": 40, "roll": 30, "flap": 46, "fold": 0.3, "phase": 1.2}),
        (2, {"root": (0, 0, 6), "pitch": 4, "roll": 8, "flap": 4, "fold": 0.1, "yaw": -36, "claws": 0, "phase": 1.8}), (2, {"fire": 0.0, "jaw": 0.4, "root": (0, 0, 5)})))
    return a


def map_poses():
    a = animate()
    idle = a.sequences["IDLE1"]
    return [*(a.poses[i] for i in (0, *idle[:5])), a.poses[a.sequences["ATTACK2"][-1]]]


# Height above the ground on the battlefield, in pixels.
HOVER = 5
MAP_ZOOM = 0.6
TIMING = {"move_speed": 180, "idle_priorities": (0.8, 0.2), "idle_delay": 150, "flight_speed": 70}
VARIANTS = {"ember_bat": ("EBAT", {})}
