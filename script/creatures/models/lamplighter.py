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

"""Lamplighter: a hooded villager with a lantern on a long hooked pole. A level 1 creature of the Duskmarch."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

from animation import Animation, keys, step
from humanoid import Build, aim, fallen, skeleton
from studio import Model, along, frame, rotate, translate

BUILD = Build(
    hip_height=22, hip_width=4.2, thigh=12, shin=11, waist=6, chest=11, shoulder_width=8, shoulder_height=9.5,
    upper_arm=9, forearm=9.5, neck=(1.5, 0, 14),
)

STAND = {
    "yaw": -40, "root": (0, 0, -1), "bow": 6, "turn": 0, "nod": 0, "look": 0, "lean": 0, "twist": 0,
    "near_foot": (-3, -1, 0, 0), "far_foot": (4, 1, 0, 0),
    "near_hand": (7, -15, 3), "near_elbow": (-0.6, -1, -0.6), "far_hand": (9, 6, -4), "far_elbow": (-0.6, 1, -0.6),
    "pole": (0.1, -0.16, 1.0), "swing": 0.0,  # of the lantern, degrees
    "hem": 0.0, "lit": 1.0, "fall": 0, "fall_lift": 0, "fall_slide": 0,
}


def lantern(m, hook, swing, lit):
    """It always hangs down from the hook."""
    lamp = translate(*hook) @ rotate(0, swing, 0) @ translate(0, 0, -11)
    m.tube([lamp @ Vector((0, 0, 11)), lamp @ Vector((0, 0, 7))], 0.7, "iron", detail=5)
    m.lathe(lamp, [(1, 7.6), (2.4, 6.6), (6.2, 4.6), (6.4, 3.6), (1, 3.6)], "black iron", detail=6, sharp=25)
    m.lathe(lamp, [(1, -4.4), (5.6, -4.4), (5.8, -6), (3, -7)], "black iron", detail=6, sharp=25)
    for i in range(6):
        post = lamp @ rotate(0, 0, 60 * i)
        m.tube([post @ Vector((5.2, 0, -5)), post @ Vector((5.4, 0, 4))], 0.55, "black iron", detail=5)
    if lit > 0.4:
        m.blob(lamp @ translate(0, 0, -0.4), (4.7, 4.7, 4.6), "fire", detail=14)
        m.blob(lamp @ translate(2.8, -1, -0.8), (2.4, 2.4, 2.6), "holy", detail=10)
    else:
        m.blob(lamp, (3.4, 3.4, 3.8), "dark", detail=10)


def model(pose):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    # The pole is held with both hands.
    s = skeleton(BUILD, pose)
    near = s.near.hand
    direction = (s.chest.to_3x3() @ Vector(pose["pole"])).normalized()
    s = skeleton(BUILD, pose, far_hand=near - direction * 9 if pose["fall"] == 0 else None)
    chest = s.chest

    # A long coat.
    columns, rows = 24, []
    for i in range(9):
        t = i / 8
        line = []
        for j in range(columns):
            angle = 2 * math.pi * j / columns
            radius = 6.0 + 4.6 * t
            fold = 1 + 0.09 * t * math.sin(angle * 6 + 1)
            top = chest @ Vector((radius * 0.9 * math.cos(angle), radius * 1.05 * math.sin(angle), 6))
            low = s.hips @ Vector((radius * 0.95 * fold * math.cos(angle) + pose["hem"] * t * 5, radius * fold * math.sin(angle), -11 - 1.5 * math.sin(j * 2.3)))
            line.append(tuple(top.lerp(low, t)))
        rows.append(line)
    m.grid(np.array(rows), "ochre", sharp=180)
    m.ring(s.hips @ translate(0, 0, 4), [(6.0, -1.2), (8.4, -1.2), (8.4, 1.2), (6.0, 1.2)], "leather", detail=18)
    m.blob(s.hips @ translate(7.6, 1, 4), (1.2, 2, 2), "gold", detail=8)
    m.blob(s.hips @ translate(2, -8.6, 0), (3, 2.4, 3.6), "leather", detail=10)
    for leg in (s.near, s.far):
        m.limb(leg.hip, leg.knee, 3.8, 3.2, "leather")
        m.limb(leg.knee, leg.ankle, 3.2, 2.8, "dark")
        m.blob(leg.foot @ translate(2, 0, -2), (5, 2.7, 2.6), "dark", detail=12)

    # A short violet cape with a hood, a pale face with a beard.
    m.lathe(chest @ translate(0, 0, 8), [(10.6, -6.4), (10.0, -4), (7.2, 1.2), (4, 4.5), (2, 5)], "violet", squash=1.08, sharp=180, detail=20)
    m.ring(chest @ translate(0, 0, 8), [(10.0, -7.0), (11.4, -7.0), (11.2, -5.4), (9.8, -5.4)], "gold", squash=1.08, detail=20)
    head = s.head
    m.blob(head @ translate(1.2, 0, 1), (4.6, 4.3, 5.4), "skin", detail=16)
    m.blob(head @ translate(5.6, 0, 0.4), (1.4, 1.1, 1.4), "skin", detail=8)
    m.blob(head @ translate(3.4, 0, -4), (3, 3.4, 4), "ash", detail=12)
    for side in (-1, 1):
        m.blob(head @ translate(5.0, side * 1.9, 2.0), (0.9, 1.0, 0.8), "dark", detail=8)
    hood = []
    for i in range(9):
        t = i / 8
        radius = 2.2 + 5.2 * math.sin(math.pi * min(t * 0.66, 0.5))
        hood.append([tuple(head @ Vector((-7.6 + 11.4 * t + (1.6 * math.sin(a) if t > 0.7 else 0) * (t - 0.7) * 3, radius * 0.95 * math.cos(a), radius * 1.1 * math.sin(a) + 1.8 + 2.6 * (1 - t) * (math.sin(a) > 0)))) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)])
    m.grid(np.array(hood), "violet", sharp=180)
    m.tube([head @ Vector((-5.5, 0, 5)), head @ Vector((-10, 0, 4)), head @ Vector((-12.5, 0, -1))], [3.4, 2.2, 0.3], "violet", sharp=180, detail=8)

    for arm in (s.near, s.far):
        m.limb(arm.shoulder, arm.elbow, 3.8, 3.4, "ochre")
        m.lathe(along(arm.elbow, arm.hand), [(3.0, -0.5), (3.4, 2), (4.3, 7.6), (2.8, 7.6)], "ochre", detail=12)
        m.blob(translate(*arm.hand), (2.7, 2.7, 2.7), "skin", detail=10)

    # The pole with a hook.
    start, top = near - direction * 26, near + direction * 34
    m.tube([start, near, top], 1.35, "leather", detail=7)
    side = Vector((direction.z, 0, -direction.x)).normalized()
    if side.x < 0 and pose["fall"] == 0:
        side = -side
    hook = top + side * 8 + direction * 1
    m.tube([top - direction * 2, top + direction * 5 + side * 1.5, top + direction * 6.5 + side * 6, hook], [1.6, 1.4, 1.3, 1.0], "steel", detail=7)
    m.transformed(Matrix.Identity(4))
    fall = fallen(pose)
    m.transformed(fall)
    # The lantern is added after the fall because it always hangs or lies.
    point = fall @ hook
    if point.z < 13:
        point = Vector((point.x, point.y, 13))
    lantern(m, point, pose["swing"], pose["lit"])

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "swing": 12 * math.sin(i * math.pi / 3), "bow": 6 + math.sin(i * math.pi / 3), "nod": 2 * math.sin(i * math.pi / 3)} for i in range(1, 6)], after=(0,))
    # Lifts the lantern and looks around under it.
    lift = {**STAND, "near_hand": (12, -7, 11), "pole": (0.35, 0, 0.94), "look": -24, "nod": -10, "swing": -10}
    a.add("IDLE2", keys(STAND, (2, lift), (2, {"look": 20, "swing": 8}), (2, {**STAND, "swing": -4})), after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        way = math.cos(2 * math.pi * p)
        near, far = step(p, 24, 7), step(p + 0.5, 24, 7)
        poses.append({
            **STAND, "yaw": -28, "root": (0, 0, -1 - 1.6 * abs(way)), "lean": 5, "bow": 10, "twist": 8 * way, "turn": -10 * way, "nod": -8,
            "near_foot": (near[0], -1, near[1], -20 * near[1] / 7 if way < 0 else 14 * near[1] / 7), "far_foot": (far[0], 1, far[1], 0),
            "near_hand": (9, -13, 3 + abs(way)), "pole": (0.24 + 0.06 * way, -0.12, 0.95), "swing": 14 * math.sin(4 * math.pi * p), "hem": -0.6 + 0.4 * way,
        })
    a.add_walk(poses)

    # The pole goes over the shoulder and the lantern comes down on the enemy.
    ready = {
        **STAND, "yaw": -36, "root": (-6, 0, -2), "bow": -12, "turn": -34, "look": 28, "near_hand": aim(-34, -6, -13, 17), "pole": aim(-34, -0.82, -0.25, 0.6),
        "near_foot": (-9, -1, 0, 0), "far_foot": (6, 1, 3, -10), "swing": 25,
    }
    hit = {"yaw": -20, "root": (8, 0, -3), "turn": 24, "look": -18, "near_foot": (-13, -1, 0, 25), "far_foot": (14, 1, 0, 0), "swing": -30, "hem": -0.8}
    a.add_attack(STAND, ready, [
        {**hit, "bow": 2, "near_hand": aim(24, 15, -6, 14), "pole": aim(24, 0.72, 0, 0.7)}, {**hit, "bow": 16, "near_hand": aim(24, 16, -6, 8), "pole": aim(24, 0.97, 0, 0.36)},
        {**hit, "bow": 28, "near_hand": aim(24, 15, -6, 3), "pole": aim(24, 1.0, 0, 0.12)}],
        middle={"swing": 50, "near_hand": (8, -10, 20), "pole": (0.1, -0.1, 1.0)}, back=3)

    hurt = {**STAND, "root": (-5, 0, -2), "bow": -14, "nod": -14, "turn": 12, "near_hand": (8, -13, 6), "pole": (-0.2, -0.15, 1), "far_foot": (-5, 1, 0, 0), "swing": -25}
    a.add_wince(STAND, hurt)
    kneel = {"root": (-2, 0, -11), "bow": 16, "nod": 20, "near_foot": (-13, -1, 0, 45), "far_foot": (6, 1, 0, 0), "near_hand": (11, -10, 0), "pole": (0.25, -0.2, 0.95), "swing": 10}
    lie = {**STAND, "root": (0, 0, 0), "bow": 0, "nod": -4, "yaw": -26, "near_foot": (2, -2, 0, 25), "far_foot": (1, 2, 0, 30), "near_hand": (6, -13, -2), "far_hand": (7, 10, -3), "pole": (0.1, -0.28, 0.95),
           "fall": -88, "fall_lift": 7, "fall_slide": 26, "lit": 0.0, "swing": 0}
    a.add("DEATH", keys(STAND, (1, hurt), (2, kneel), (1, {"root": (-6, 0, -6), "bow": -8, "nod": -18, "fall": -22}), (3, lie)))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.62
TIMING = {"move_speed": 480, "idle_priorities": (0.6, 0.4), "idle_delay": 3500}
VARIANTS = {"lamplighter": ("LAMP", {})}
