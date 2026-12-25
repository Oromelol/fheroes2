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

"""Tidewalker: a broad figure of standing water without a face. A level 2 creature of the Fourfold."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Matrix, Vector

from animation import Animation, keys, step
from humanoid import Build, aim, skeleton
from studio import Model, along, frame, rotate, translate

BUILD = Build(
    hip_height=22, hip_width=7, thigh=12, shin=12, waist=7, chest=15, shoulder_width=13, shoulder_height=12,
    upper_arm=13, forearm=13, neck=(2, 0, 18),
)

STAND = {
    "yaw": -40, "root": (0, 0, 0), "bow": 6, "turn": 0, "nod": 0, "look": 0, "lean": 0, "twist": 0,
    "near_foot": (-2, -2, 0, 0), "far_foot": (4, 2, 0, 0),
    "near_hand": (8, -19, -8), "near_elbow": (-0.8, -1, 0), "far_hand": (10, 18, -6), "far_elbow": (-0.8, 1, 0),
    "phase": 0.0, "melt": 0.0, "splash": 0.0, "fist": 1.0,
}


def model(pose, great=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    chest, phase = s.chest, pose["phase"] * 2 * math.pi
    skin = ("body", 0.9, 5)

    # The body is one drop: wide shoulders, thick arms and legs which run into the ground.
    m.blob(chest @ translate(0, 0, 8), (9.5, 14, 10), "water", soft=skin)
    m.blob(chest @ translate(0, 0, -2), (8, 10, 8), "water", soft=skin)
    m.blob(s.hips @ translate(0, 0, 1), (8, 9.5, 7), "water", soft=skin)
    m.blob(s.head @ translate(1, 0, 0), (6.6, 6.4, 7.4), "water", soft=skin)
    for arm in (s.near, s.far):
        m.limb(arm.shoulder, arm.elbow, 7, 5.4, "water", soft=skin)
        m.limb(arm.elbow, arm.hand, 5.4, 5.8, "water", soft=skin)
        m.blob(translate(*arm.hand), (7 * pose["fist"], 6.8 * pose["fist"], 7 * pose["fist"]), "water", soft=skin)
        m.limb(arm.hip, arm.knee, 7, 6, "water", soft=skin)
        m.limb(arm.knee, arm.ankle, 6, 6.6, "water", soft=skin)
        m.blob(translate(arm.ankle.x + 1, arm.ankle.y, max(arm.ankle.z - 3, 1.5)), (9.5, 8, 3.2), "water", soft=skin)

    # Currents run over the chest and the arms, foam is around the feet.
    if pose["melt"] < 0.5:
        for i in range(3):
            points = []
            for k in range(9):
                t = k / 8
                angle = -1.5 + 3.0 * t
                points.append(chest @ Vector((10.2 * math.cos(angle), 14.0 * math.sin(angle), 12 - 7.5 * i + 1.8 * math.sin(t * 7 + phase + i * 1.6))))
            m.tube(points, [0.2, 0.9, 1.2, 1.2, 1.2, 1.2, 1.2, 0.9, 0.2], "foam", sharp=180, detail=6)
        for arm in (s.near, s.far):
            for i in range(2):
                place = along(arm.elbow, arm.hand) @ translate(0, 0, 2 + 6 * i + 1.5 * math.sin(phase + i)) @ rotate(16, 0, 0)
                m.ring(place, [(5.2, -0.8), (6.5, -0.8), (6.5, 0.8), (5.2, 0.8)], "foam", detail=14)
        # A dark hollow with two glints is there instead of a face.
        m.blob(s.head @ translate(4.4, 0, 0.6), (3.4, 6.4, 3.4), "deep", detail=16)
        for side in (-1, 1):
            m.blob(s.head @ translate(7.2, side * 2.9, 0.8), (1.6, 1.9, 1.5), "white fire", detail=8)
        if not great:
            # Small waves break on the head and along the back.
            for x, y, z, size in ((-2, -4, 2.5, 1.0), (-2, 0, 3.5, 1.0), (-2, 4, 2.5, 1.0), (-9, 0, 9, 0.8), (-10, 0, 0, 0.8)):
                place = (s.head if size == 1.0 else chest) @ translate(x, y, z)
                sway = math.sin(phase + y) * 1.2
                m.tube([place @ Vector(p) for p in ((1, 0, -4), (-3, 0, 2 * size), (-2 + sway, 0, 7 * size), (5 + sway, 0, 7.5 * size))], [4.6 * size, 4.0 * size, 2.6 * size, 0.6], "water", sharp=180, detail=9)
                m.tube([place @ Vector(p) for p in ((-3.6 + sway, 0, 6 * size), (0 + sway, 0, 10 * size), (7 + sway, 0, 7 * size))], [1.0, 2.0 * size, 0.5], "foam", sharp=180, detail=7)
    for arm in (s.near, s.far):
        for i in range(8):
            angle = i * math.pi / 4 + 0.3
            wave = math.sin(phase + i * 1.9)
            m.blob(translate(arm.ankle.x + 1 + 9.5 * math.cos(angle), arm.ankle.y + 8 * math.sin(angle), max(arm.ankle.z - 4, 0.5)), (2.4 + 0.6 * wave, 2.4, 1.6), "foam", detail=8)

    if great:
        # A breaking wave rises behind the shoulders, plates of coral cover them.
        if pose["melt"] < 0.6:
            rows = []
            for j in range(15):
                u = j / 7 - 1
                line = []
                high = 25 * (1 - 0.45 * u * u) + 2.0 * math.sin(phase + u * 4)
                for k in range(9):
                    t = k / 8
                    curl = t * t * 15
                    line.append(chest @ Vector((-9 - 7 * math.sin(math.pi * t * 0.9) + curl, u * (11 + 8 * t), 2 + high * math.sin(t * math.pi * 0.62))))
                rows.append([tuple(p) for p in line])
            m.sheet(rows, "water")
            for j in range(15):
                m.blob(translate(*rows[j][-1]), (2.6 + 0.7 * math.sin(phase + j * 2.1), 2.4, 2.6), "foam", detail=8)
                m.blob(translate(*rows[j][-2]), (1.6, 1.8, 1.6), "foam", detail=8)
        for arm in (s.near, s.far):
            side = arm.side
            place = translate(*arm.shoulder) @ chest.to_3x3().to_4x4() @ rotate(side * -24)
            m.rock(place @ translate(0, side * 2, 4), (7.6, 6.6, 4.4), "coral", seed=5 + side, rough=0.08, detail=12)
            for x, z, size in ((-3, 5, 7), (0, 7, 10), (3.5, 5, 7)):
                m.tube([place @ Vector((x, side * 2, z)), place @ Vector((x * 1.4, side * 4.5, z + size * 0.6)), place @ Vector((x * 1.2 + 1, side * 4, z + size))], [2.2, 1.7, 0.7], "coral", detail=7)
            band = along(arm.elbow, arm.hand)
            m.lathe(band, [(5, 2), (7, 3), (7.4, 9), (5.4, 11)], "coral", detail=12, sharp=20)
        crown = s.head @ translate(0, 0, 5)
        for i in range(5):
            angle = math.radians((i - 2) * 38)
            m.tube([crown @ Vector((5 * math.cos(angle), 5.4 * math.sin(angle), 0)), crown @ Vector((6.4 * math.cos(angle), 7.6 * math.sin(angle), 8 - abs(i - 2)))], [2, 0.4], "gold", detail=6)

    if pose["splash"] > 0:
        # Drops fly from the fist at the moment of a hit.
        hand, size = s.near.hand, pose["splash"]
        for i in range(12):
            angle = i * 2 * math.pi / 12
            reach = (15 + 5 * (i % 3)) * size
            out = Vector((0.55 + 0.3 * (i % 2), math.cos(angle), math.sin(angle)))
            m.tube([hand + out * reach * 0.45, hand + out * reach * 0.75, hand + out * reach], [2.4, 2.6, 0.3], "foam" if i % 2 else "water", sharp=180, detail=7)

    melt = pose["melt"]
    if melt > 0:
        m.transformed(Matrix.Diagonal((1 + 0.75 * melt, 1 + 0.75 * melt, 1 - 0.94 * melt, 1)))
    size = 1.18 if great else 1.0
    m.transformed(Matrix.Scale(size, 4))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    flow = [{**STAND, "phase": i / 6, "root": (0, 0, 0.9 * math.sin(i * math.pi / 3)), "near_hand": (8, -19, -8 + 1.6 * math.sin(i * math.pi / 3 + 1)), "far_hand": (10, 18, -6 + 1.6 * math.sin(i * math.pi / 3 + 2))} for i in range(6)]
    a.add("IDLE1", flow[1:], after=(0,))
    lift = {**STAND, "near_hand": (16, -13, 10), "far_hand": (17, 12, 11), "nod": 10, "phase": 0.5}
    a.add("IDLE2", keys(STAND, (2, lift), (2, {"phase": 1.0, "near_hand": (17, -10, 14)}), (2, {**STAND, "phase": 1.5}))[:5], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        way = math.cos(2 * math.pi * p)
        near, far = step(p, 20, 6), step(p + 0.5, 20, 6)
        poses.append({
            **STAND, "yaw": -28, "root": (0, 0, -1.5 * abs(way)), "lean": 5, "bow": 8, "twist": 7 * way, "turn": -14 * way, "nod": -6, "phase": i / 4,
            "near_foot": (near[0], -2, near[1], 0), "far_foot": (far[0], 2, far[1], 0),
            "near_hand": (6 - 11 * way, -18, -8 + 3 * abs(way)), "far_hand": (6 + 11 * way, 18, -8 + 3 * abs(way)),
        })
    a.add_walk(poses)

    # A blow from the side with the whole weight.
    ready = {
        **STAND, "yaw": -36, "root": (-6, 0, -3), "bow": -6, "turn": -38, "look": 32, "near_hand": aim(-38, -14, -22, 24), "near_elbow": aim(-38, -0.4, -1, 0),
        "far_hand": aim(-38, 17, 12, 4), "near_foot": (-8, -2, 0, 0), "far_foot": (6, 2, 3, -10), "phase": 0.3, "fist": 1.2,
    }
    hit = {"yaw": -18, "root": (10, 0, -3), "turn": 34, "look": -28, "near_elbow": aim(34, -0.2, -1, -0.4), "far_hand": aim(34, -6, 17, -2), "near_foot": (-14, -2, 0, 14), "far_foot": (18, 2, 0, 0), "phase": 0.7, "fist": 1.35, "splash": 1.0}
    a.add_attack(STAND, ready, [
        {**hit, "near_hand": aim(34, 26, -9, 26), "bow": 0}, {**hit, "near_hand": aim(34, 28, -9, 12), "bow": 14}, {**hit, "near_hand": aim(34, 25, -9, -2), "bow": 28}],
        middle={"splash": 0.0, "near_hand": (6, -30, 20), "near_elbow": (-0.6, -0.6, -1)}, back=3)
    for number in (1, 2, 3):
        end = a.sequences[f"ATTACK{number}_END"]
        for index, size in zip(end[:-1], (1.35, 0, 0)):
            a.poses[index]["splash"] = size

    hurt = {**STAND, "root": (-5, 0, -2), "bow": -14, "nod": -14, "turn": 10, "near_hand": (4, -24, 6), "far_hand": (6, 23, 8), "far_foot": (-6, 2, 0, 0), "phase": 0.5}
    a.add_wince(STAND, hurt)
    # It loses its shape and becomes a puddle.
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-2, 0, -4), "bow": 24, "nod": 24, "near_hand": (8, -18, -14), "far_hand": (8, 18, -14), "melt": 0.3, "phase": 0.9}),
        (2, {"melt": 0.75, "phase": 1.3}), (2, {"melt": 1.0, "phase": 1.6})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.62
TIMING = {"move_speed": 540, "idle_priorities": (0.8, 0.2), "idle_delay": 1000}
VARIANTS = {"tidewalker": ("TIDE", {}), "great_tidewalker": ("GTID", {"great": True})}
