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

"""Thornshell: a horned beetle whose back is a thicket of thorns. A neutral creature of level 3."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Matrix, Vector

from animation import Animation, keys, step
from studio import Model, along, bend, frame, rotate, translate

STAND = {
    "yaw": -36, "root": (-2, 0, 12), "pitch": 0, "roll": 0, "nod": 0, "look": 0,
    "feet": ((0, 0),) * 6, "curl": 0.0, "bristle": 1.0, "jaws": 0.5, "alive": 1.0,
}

LEGS = ((9, 38, 19), (0, 2, 21), (-9, -40, 20))  # hip, direction and reach

# Thorns on the shell: angle around it, height, length.
THORNS = [
    (angle, height, length)
    for height, count, first, length in ((12, 9, 20, 9.5), (36, 7, 0, 11.5), (60, 4, 25, 12.5))
    for angle in [first + 360 * i / count for i in range(count)]
]


def thorn(m, start, direction, length, width):
    side = Vector((-0.45, 0, 0.35)) * length * 0.3
    m.tube([start - direction * 2, start + direction * length * 0.45, start + direction * length * 0.8 + side * 0.4, start + direction * length + side], [width, width * 0.8, width * 0.45, 0.2], "bone", sharp=180, detail=7)


def model(pose):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    body = translate(*pose["root"]) @ rotate(pose["roll"], pose["pitch"], 0)

    # The belly and the shell: two red wing cases with a dark seam between them.
    m.blob(body @ translate(-1, 0, -1), (17, 11, 6), "leather", detail=18)
    shell = body @ translate(-5, 0, 2)
    radii = Vector((17.5, 14.5, 14))
    for side in (-1, 1):
        m.blob(shell @ rotate(side * -3) @ translate(0, side * 0.9, 0), radii - Vector((0, 0.8, 0)), "hide", square=(0.9, 1), detail=26)
    seam = [shell @ Vector((radii.x * 1.02 * math.cos(t), 0, radii.z * 1.06 * math.sin(t))) for t in (0.25, 0.7, 1.2, 1.7, 2.2, 2.8)]
    m.tube(seam, 1.0, "dark", detail=6)
    m.lathe(shell @ translate(0, 0, -1.2), [(15.6, -1.8), (17.6, -1.4), (17.8, 0.4), (15.6, 1)], "horn", squash=0.86, detail=26)
    # Moss grows on the old parts of the shell.
    for x, y, size in ((-6, -8, 7), (-2, 7, 5.5), (-12, 4, 5), (4, -6.5, 4.4)):
        height = radii.z * math.sqrt(max(1 - (x / radii.x) ** 2 - (y / radii.y) ** 2, 0))
        m.blob(shell @ translate(x, y, height - 0.6), (size, size * 0.8, 2.6), "moss", detail=12)

    # A thicket of thorns.
    turn = shell.to_3x3()
    for angle, height, length in THORNS:
        a, h = math.radians(angle), math.radians(height)
        out = Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h)))
        if out.x > 0.8:
            continue
        place = Vector((out.x * radii.x, out.y * radii.y, out.z * radii.z))
        way = Vector((out.x / radii.x - 0.012, out.y / radii.y, out.z / radii.z)).normalized()
        thorn(m, shell @ place, turn @ way, length * pose["bristle"], 2.5)

    # The front shield with a horn which bends forward.
    chest = body @ translate(11, 0, 2) @ rotate(0, pose["nod"] * 0.4, pose["look"] * 0.4)
    m.blob(chest, (8.6, 11.4, 9.2), "hide", square=(0.85, 0.95), detail=22)
    m.lathe(chest @ frame(3.4, 0, 0, ry=90), [(8.6, -1), (10.4, -0.8), (10.2, 1), (8.4, 1)], "horn", squash=1.12, detail=22)
    m.tube([chest @ Vector(p) for p in ((0, 0, 7), (3, 0, 14), (9, 0, 19), (17, 0, 19.5))], [4.2, 3.4, 2.4, 0.4], "bone", sharp=180, detail=9)
    for side in (-1, 1):
        thorn(m, chest @ Vector((2, side * 9, 4)), chest.to_3x3() @ Vector((0.5, side * 0.8, 0.45)), 8.5, 2.4)

    # The head with a great horn, eyes and jaws.
    head = chest @ translate(9, 0, -2.4) @ rotate(0, pose["nod"], pose["look"])
    m.blob(head, (6.4, 6.6, 5.4), "coal", square=(0.85, 0.9), detail=18)
    m.tube([head @ Vector(p) for p in ((3, 0, 2), (11, 0, 2.5), (18, 0, 7), (22, 0, 15))], [3.9, 3.4, 2.6, 0.9], "bone", sharp=180, detail=9)
    for side in (-1, 1):
        m.tube([head @ Vector(p) for p in ((17, side * 0.6, 6.4), (20, side * 3.2, 9), (21.5, side * 4.6, 14))], [2.0, 1.6, 0.3], "bone", sharp=180, detail=7)
        m.blob(head @ translate(2.6, side * 4.9, 2.2), (2.3, 2.1, 2.3), "eye" if pose["alive"] > 0.4 else "dark", detail=10)
        spread = side * (2.0 + 2.6 * pose["jaws"])
        m.tube([head @ Vector(p) for p in ((4, side * 3, -2.4), (8.6, spread * 1.3, -3.4), (11.4, spread * 0.5, -3.8))], [2.0, 1.7, 0.3], "leather", sharp=180, detail=7)
        m.tube([head @ Vector(p) for p in ((3, side * 3.4, 3.4), (8, side * 7.4, 6), (9, side * 10.5, 3.6))], [0.9, 0.8, 0.9], "dark", detail=5)

    # Legs. They fold over the belly when the beetle dies.
    for i in range(6):
        x, angle, reach = LEGS[i // 2]
        side = -1 if i % 2 == 0 else 1
        forward, up = pose["feet"][i]
        angle, curl = math.radians(angle), pose["curl"]
        hip = body @ Vector((x, side * 8, -2))
        stretched = Vector((pose["root"][0] + x + reach * math.sin(angle) + forward, side * (6 + reach * math.cos(angle)), 0.8 + up))
        folded = body @ Vector((x + forward * 0.6, side * 7, -15 - 0.6 * up))
        knee, foot = bend(hip, stretched.lerp(folded, curl), 12.5, 15, Vector((0, side * 0.5, 2)).lerp(body.to_3x3() @ Vector((0, side * 2, -0.6)), curl))
        m.limb(hip, knee, 3.1, 2.7, "coal")
        m.blob(translate(*knee), (3.1, 3.1, 3.1), "hide", detail=10)
        m.tube([knee, knee.lerp(foot, 0.6), foot], [2.6, 2.0, 0.6], "coal", sharp=180, detail=8)
        m.tube([knee.lerp(foot, 0.35), knee.lerp(foot, 0.35) + (along(knee, foot).to_3x3() @ Vector((0, 0, 0.4)) + Vector((0, side, 0.4))) * 4.4], [1.4, 0.2], "bone", detail=5)

    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(Matrix.Scale(0.92, 4))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    # Breathes, thorns rise and fall.
    a.add("IDLE1", [{**STAND, "bristle": 1 + 0.28 * s, "root": (-2, 0, 12 + s), "nod": -4 * s, "jaws": o} for s, o in ((0.3, 0.7), (0.8, 1.0), (1.0, 0.2), (0.7, 0.8), (0.3, 0.3))], after=(0,))
    a.add("IDLE2", [{**STAND, "look": look, "nod": nod, "jaws": o} for look, nod, o in ((-9, 4, 0.8), (-18, 8, 0.2), (-18, 4, 1.0), (4, 0, 0.3), (14, -6, 0.9), (6, -3, 0.4))], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 4
        feet = tuple(step(p + ((leg // 2 + leg % 2) % 2) * 0.5, 14, 6) for leg in range(6))
        poses.append({**STAND, "yaw": -24, "feet": feet, "root": (-2, 0, 12 + 1.0 * math.sin(4 * math.pi * p)), "roll": 3 * math.sin(2 * math.pi * p), "pitch": 1.5 * math.sin(4 * math.pi * p + 1), "nod": 4 * math.sin(4 * math.pi * p)})
    a.add_walk(poses)

    # It puts the horn low, rushes forward and throws the enemy up.
    ready = {**STAND, "yaw": -30, "root": (-11, 0, 10), "pitch": 9, "nod": 20, "bristle": 1.3, "jaws": 1.0, "feet": ((9, 0),) * 6}
    hit = {"yaw": -20, "bristle": 1.35, "jaws": 1.0, "feet": ((-8, 0),) * 6}
    a.add_attack(STAND, ready, [
        {**hit, "root": (8, 0, 17), "pitch": -24, "nod": -24}, {**hit, "root": (12, 0, 13), "pitch": -9, "nod": -12}, {**hit, "root": (11, 0, 11), "pitch": 7, "nod": 12}],
        middle={"root": (4, 0, 10), "pitch": 8, "nod": 24}, back=3)
    hurt = {**STAND, "root": (-8, 0, 9), "pitch": -10, "roll": 7, "nod": 16, "bristle": 0.8, "jaws": 1.0}
    a.add_wince(STAND, hurt)
    # It is thrown on its back.
    a.add("DEATH", keys(
        STAND, (1, hurt), (1, {"root": (-9, 0, 17), "roll": -60, "pitch": -8, "curl": 0.5}), (1, {"root": (-8, 0, 22), "roll": -125, "pitch": 0, "curl": 0.7}),
        (1, {"root": (-7, 0, 19), "roll": -172, "curl": 0.6, "jaws": 0.6}), (1, {"root": (-7, 0, 20), "roll": -190, "curl": 0.8, "feet": ((3, 0), (-3, 0)) * 3}), (2, {"root": (-7, 0, 19), "roll": -178, "curl": 1.0, "nod": 6, "alive": 0.0, "bristle": 0.75})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.6
TIMING = {"move_speed": 520, "idle_priorities": (0.7, 0.3), "idle_delay": 6000}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"thornshell": 0.88}
VARIANTS = {"thornshell": ("THRN", {})}
