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

"""Cinderling: a knee-high demon of cracked coal with stub horns. Level 1 of the Cinder Court."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Matrix, Vector

from animation import Animation, keys, step
from humanoid import Build, fallen, skeleton
from studio import Model, frame, rotate, translate

BUILD = Build(
    hip_height=11, hip_width=5, thigh=7, shin=6, waist=4, chest=10, shoulder_width=8.5, shoulder_height=7,
    upper_arm=8, forearm=8, neck=(3, 0, 12),
)

STAND = {
    "yaw": -42, "root": (0, 0, -1), "bow": 12, "turn": 0, "nod": -10, "look": 0, "lean": 0, "twist": 0,
    "near_foot": (3, -2, 0, 0), "far_foot": (-2, 2, 0, 0), "near_hand": (9, -14, -1), "far_hand": (10, 13, 3),
    "jaw": 0.3, "tail": 0, "phase": 0.0, "fire": 1.0, "fall": 0, "fall_lift": 0, "fall_slide": 0,
}


def model(pose):
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    fire = "lava" if pose["fire"] > 0.4 else "dark"

    # A body of coal with cracks full of fire.
    m.rock(s.chest @ translate(0, 0, 3), (7.6, 8.8, 9), "coal", seed=3, rough=0.07, detail=14)
    m.rock(s.hips @ translate(0, 0, 0), (6.2, 7.0, 5), "coal", seed=4, rough=0.07, detail=12)
    for points in (((0, 9), (-2.4, 5), (1.2, 1), (-0.6, -4)), ((-2.4, 5), (-6, 3), (-7, -1)), ((1.2, 1), (5, 0.5), (7, 4)), ((-0.6, -4), (4, -6))):
        path = []
        for y, z in points:
            x = 7.9 * math.sqrt(max(0.05, 1 - (y / 9.4) ** 2 - ((z - 0) / 14) ** 2))
            path.append(s.chest @ Vector((x, y, z + 3)))
        m.tube(path, [1.5] * (len(path) - 1) + [0.7], fire, sharp=180, detail=6)

    # A big head: burning eyes, a wide grin, horns and flames between them.
    head = s.head @ Matrix.Scale(1.12, 4)
    m.rock(head @ translate(-0.6, 0, 4.6), (8.2, 9.0, 6.6), "coal", seed=20, rough=0.06, detail=16)
    m.blob(head @ translate(1.4, 0, -1.0), (6.0, 7.4, 3.2), fire, detail=16)
    m.rock(head @ frame(1.2, 0, -3.2 - 3.2 * pose["jaw"], ry=18 * pose["jaw"]), (6.8, 7.4, 2.6), "coal", seed=22, rough=0.07, detail=12)
    for i in range(5):
        y = (i - 2) * 2.7
        m.tube([head @ Vector((7.8 - 0.28 * y * y / 2.7, y, 0.9)), head @ Vector((8.0 - 0.28 * y * y / 2.7, y, -2.2))], [1.25, 0.2], "bone", detail=6)
    for side in (-1, 1):
        m.blob(head @ frame(6.9, side * 3.7, 4.6, rx=side * 28), (1.8, 2.9, 1.9), "eye" if pose["fire"] > 0.4 else "dark", detail=12)
        m.tube([head @ Vector((-1, side * 6, 8)), head @ Vector((-1, side * 10, 11)), head @ Vector((2, side * 11, 16.5))], [3.2, 2.6, 0.3], "bone", sharp=180)
    if pose["fire"] > 0.4:
        for i in range(4):
            lick = math.sin(pose["phase"] * 2 * math.pi + i * 1.6)
            base = head @ Vector((2.5 - 3.0 * i, 0, 9.4 - 0.5 * i))
            m.tube([base, base + Vector((-1.5, lick * 0.6, 5)), base + Vector((-4 - lick, lick, 10.5 - 1.2 * i + lick))], [2.5, 2.9, 0.2], "fire", sharp=180, heat=(1, 0.75, 0.3), detail=8)

    for arm in (s.near, s.far):
        m.limb(arm.shoulder, arm.elbow, 3.1, 2.7, "coal")
        m.limb(arm.elbow, arm.hand, 2.9, 3.4, "coal")
        m.limb(arm.hip, arm.knee, 3.8, 3.2, "coal")
        m.limb(arm.knee, arm.ankle, 3.2, 3.0, "coal")
        m.blob(translate(*arm.elbow), (3.2, 3.2, 3.2), fire, detail=10)
        m.blob(translate(*arm.hand), (4.0, 4.0, 3.8), "coal", detail=12)
        reach = (arm.hand - arm.elbow).normalized()
        for i in (-1, 0, 1):
            m.tube([arm.hand + reach * 2 + Vector((0, i * 2.2, 0)), arm.hand + reach * 6 + Vector((0, i * 3.0, 0.6)), arm.hand + reach * 9 + Vector((0, i * 2.6, -1.6))], [1.6, 1.3, 0.2], "bone", detail=6)
        m.rock(arm.foot @ translate(2.4, 0, -2.4), (6, 4.2, 2.8), "coal", seed=40, detail=10)

    # The tail ends with a small flame.
    if pose["fire"] > 0.4:
        sway = pose["tail"]
        path = [s.hips @ Vector(p) for p in ((-5, 0, 1), (-11, sway * 3, 0), (-16, sway * 6, 6), (-15, sway * 8, 14))]
        m.tube(path, [2.6, 2.2, 1.7, 1.3], "coal", detail=8)
        lick = math.sin(pose["phase"] * 2 * math.pi) * 2
        tip = path[-1]
        m.tube([tip - Vector((0, 0, 2)), tip + Vector((lick * 0.4, 0, 4)), tip + Vector((lick, 0, 11))], [2.4, 2.8, 0.2], "fire", sharp=180, heat=(1, 0.7, 0.25))

    m.transformed(Matrix.Scale(1.2, 4))
    m.transformed(fallen(pose))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "root": (0, 0, -1 + (i % 2) * 1.2), "tail": math.sin(i * 1.6), "phase": i / 4, "jaw": 0.3 + 0.25 * (i % 2)} for i in range(1, 5)], after=(0,))
    # Jumps on the spot.
    a.add("IDLE2", [
        {**STAND, "root": (0, 0, -4), "bow": 20, "phase": 0.2},
        {**STAND, "root": (0, 0, 8), "near_foot": (0, -3, 7, 20), "far_foot": (0, 3, 7, 20), "near_hand": (4, -14, 15), "far_hand": (4, 14, 15), "jaw": 1.0, "bow": 0, "phase": 0.5},
        {**STAND, "root": (0, 0, -3), "bow": 16, "phase": 0.8}], after=(0,))

    poses = []
    for i in range(8):
        # Two short steps for every cell.
        p = (i + 0.5) / 4
        near, far = step(p, 17, 7), step(p + 0.5, 17, 7)
        swing = math.cos(2 * math.pi * p)
        poses.append({**STAND, "yaw": -26, "bow": 20, "nod": -20, "root": (1, 0, -1 + 3.0 * abs(math.sin(2 * math.pi * p))), "twist": 8 * swing,
                      "near_foot": (near[0], 0, near[1], near[1] * 4), "far_foot": (far[0], 0, far[1], far[1] * 4),
                      "near_hand": (6 - 10 * swing, -13, 2 + 3 * abs(swing)), "far_hand": (6 + 10 * swing, 13, 2 + 3 * abs(swing)), "tail": swing, "phase": i / 4})
    a.add_walk(poses)

    # It crouches, jumps at the enemy with both arms over the head and tears down with the claws.
    ready = {**STAND, "yaw": -34, "root": (-8, 0, -4), "bow": 24, "nod": -26, "near_hand": (-7, -15, 6), "far_hand": (-5, 15, 7), "jaw": 0.2, "phase": 0.3, "near_foot": (0, -2, 0, 0), "far_foot": (6, 2, 0, 0), "tail": 1}
    jump = {"yaw": -20, "nod": -14, "phase": 0.9, "jaw": 1.1, "tail": -1}
    a.add_attack(STAND, ready, [
        {**jump, "root": (19, 0, 17), "bow": 4, "near_hand": (15, -8, 14), "far_hand": (15, 8, 15), "near_foot": (2, -1, 16, 45), "far_foot": (13, 1, 20, 20)},
        {**jump, "root": (21, 0, 5), "bow": 24, "near_hand": (15, -8, 5), "far_hand": (15, 8, 6), "near_foot": (3, -1, 5, 40), "far_foot": (20, 1, 5, 10)},
        {**jump, "root": (19, 0, -3), "bow": 44, "near_hand": (15, -8, 2), "far_hand": (15, 8, 3), "near_foot": (6, -1, 0, 35), "far_foot": (24, 1, 0, 0)}],
        middle={"root": (8, 0, 15), "bow": -6, "near_hand": (4, -13, 19), "far_hand": (5, 13, 20), "near_foot": (-6, -1, 11, 45), "far_foot": (6, 1, 15, 10), "jaw": 1.0, "yaw": -26}, back=3)
    hurt = {**STAND, "root": (-5, 0, -1), "bow": -14, "nod": -18, "near_hand": (6, -15, 10), "far_hand": (6, 15, 10), "jaw": 1.0, "tail": 1, "phase": 0.6}
    a.add_wince(STAND, hurt)
    lie = {"root": (0, 0, 0), "bow": 0, "near_hand": (0, -16, 6), "far_hand": (0, 16, 8), "near_foot": (3, -3, 1, 20), "far_foot": (3, 3, 2, 20), "fall": -86, "fall_lift": 7, "fall_slide": 14}
    a.add("DEATH", keys(STAND, (1, hurt), (3, lie), (2, {"fire": 0.0, "jaw": 0.6})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [a.poses[i] for i in (0, one[0], one[1], one[2], two[0], two[1], a.sequences["ATTACK2"][-1])]


MAP_ZOOM = 0.74
TIMING = {"move_speed": 460, "idle_priorities": (0.7, 0.3), "idle_delay": 5000}
VARIANTS = {"cinderling": ("CNDR", {})}
