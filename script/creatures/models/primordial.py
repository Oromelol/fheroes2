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

"""Primordial: a towering body of rock with a furnace in the chest, a river around one arm and the wind on its back. The level 6 creature of the Fourfold, it sleeps before the upgrade."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

from animation import Animation, keys, step
from humanoid import Build, skeleton
from studio import Model, along, frame, rotate, translate
from thunderhead import bolt, zigzag

BUILD = Build(
    hip_height=39, hip_width=10, thigh=20, shin=20, waist=10, chest=24, shoulder_width=22, shoulder_height=20,
    upper_arm=20, forearm=21, neck=(6, 0, 30),
)

STAND = {
    "yaw": -38, "root": (0, 0, -2), "bow": 6, "turn": 0, "nod": 0, "look": 0, "lean": 0, "twist": 0, "side": 0,
    "near_foot": (-4, -3, 0, 0), "far_foot": (5, 3, 0, 0),
    "near_hand": (10, -32, -12), "near_elbow": (-0.6, -1, 0), "far_hand": (13, 31, -10), "far_elbow": (-0.6, 1, 0),
    "phase": 0.0, "power": 1.0, "blast": 0.0,
}


def stones(m, start, end, sizes, material, seed):
    """Rocks along a limb."""
    start, end = Vector(start), Vector(end)
    place = along(start, end)
    length = (end - start).length
    for i, size in enumerate(sizes):
        t = (i + 0.5) / len(sizes)
        m.rock(place @ translate(0, 0, length * t) @ rotate(0, 0, 35 * i), (size, size * 1.04, length / len(sizes) * 0.62), material, seed=seed + i, rough=0.09, detail=12)


def model(pose, awake=True):  # pylint: disable=too-many-locals,too-many-statements,too-many-branches
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    chest, axes, phase = s.chest, s.chest.to_3x3(), pose["phase"] * 2 * math.pi
    alive = awake and pose["power"] > 0.4
    rock = "granite"

    # The torso is a ring of boulders around the opening of the furnace.
    m.rock(chest @ translate(-5, 0, 11), (12, 20, 17), rock, seed=1, rough=0.06, detail=16)
    m.rock(chest @ frame(3, 0, 26, ry=-8), (11, 17, 7.5), rock, seed=2, rough=0.07, detail=14)
    for side in (-1, 1):
        m.rock(chest @ frame(6, side * 13, 13, rx=side * -10), (9, 7.6, 14), rock, seed=3 + side, rough=0.08, detail=12)
    m.rock(chest @ frame(5, 0, -3, ry=10), (9.4, 14.5, 6), rock, seed=6, rough=0.08, detail=12)
    m.rock(s.hips @ translate(0, 0, 0), (10.5, 14, 7.5), rock, seed=7, rough=0.08, detail=14)
    heart = chest @ translate(7.5, 0, 11.5)
    if alive:
        m.blob(heart, (7.4, 8.6, 10), "fire", detail=18)
        for i in range(5):
            wave = math.sin(phase + i * 1.9)
            y = (i - 2) * 3
            m.tube([heart @ Vector((5, y, -6)), heart @ Vector((8.4, y + wave, 0)), heart @ Vector((6.6, y - wave, 8 + 2.5 * wave))], [2.4, 2.4, 0.2], "fire", sharp=180, heat=(1, 0.75, 0.35), detail=7)
    else:
        m.blob(heart, (6, 7.6, 9), "dark", detail=16)
        if not awake and pose["power"] > 0.4:
            # Embers which are almost cold.
            for i in range(5):
                m.blob(heart @ translate(5, (i - 2) * 2.6, -5 + 1.4 * (i % 2)), (2, 1.9, 1.7), "lava", detail=8)

    # Legs.
    for i, leg in enumerate((s.near, s.far)):
        stones(m, leg.hip, leg.knee, (8.6, 8.0), rock, 10 + i)
        stones(m, leg.knee, leg.ankle, (8.0, 9.0), rock, 14 + i)
        m.rock(translate(*leg.knee) @ translate(3, 0, 0), (6.6, 7, 6.6), "basalt", seed=18 + i, detail=12)
        m.rock(leg.foot @ translate(3.5, 0, -1), (12.5, 9.2, 5.4), rock, seed=20 + i, rough=0.08, detail=12)
        if not awake:
            m.blob(translate(*leg.knee) @ translate(3, 0, 5.4), (5, 5.6, 2.2), "moss", detail=10)

    # Arms and fists.
    for i, arm in enumerate((s.near, s.far)):
        side = arm.side
        stones(m, arm.shoulder, arm.elbow, (8.4, 7.8), rock, 24 + i)
        stones(m, arm.elbow, arm.hand, (8.2, 9.6), rock, 28 + i)
        shoulder = translate(*arm.shoulder) @ axes.to_4x4() @ rotate(side * -18)
        m.rock(shoulder @ translate(0, side * 2, 4), (12.6, 11.5, 10), rock, seed=32 + i, rough=0.08, detail=14)
        fist = along(arm.elbow, arm.hand) @ translate(0, 0, (arm.hand - arm.elbow).length + 3)
        m.rock(fist, (10.4, 10, 9), "basalt", seed=36 + i, rough=0.08, detail=12)
        for k in range(3):
            m.rock(fist @ translate(-5.5 + 5.5 * k, side * 5.5, 5.5), (3.4, 4, 4.4), "basalt", seed=40 + k, detail=8)
        if not awake:
            m.blob(shoulder @ translate(-1, side * 2, 12.6), (9.5, 9, 3.2), "moss", detail=12)
            m.blob(shoulder @ translate(5, side * 6, 10.5), (5, 5, 2.6), "moss", detail=10)

    # The head: a low boulder with a heavy brow.
    head = s.head
    m.rock(head @ translate(0, 0, 3), (9.4, 9.4, 9), rock, seed=44, rough=0.07, detail=14)
    m.rock(head @ frame(6.4, 0, 6.2, ry=12), (4.6, 9, 3), "basalt", seed=45, detail=10)
    m.rock(head @ frame(4.6, 0, -4.2, ry=-8), (6.4, 7.4, 3.8), "basalt", seed=46, detail=10)
    for side in (-1, 1):
        m.blob(head @ translate(8.2, side * 3.8, 1.6), (1.8, 2.5, 1.7), "eye" if alive else "lava" if not awake and pose["power"] > 0.4 else "dark", detail=10)

    if awake:
        # The river comes out of the near shoulder, runs around the arm and falls from the fist.
        if pose["power"] > 0.2:
            arm = s.near
            points, radii = [], []
            for k in range(26):
                t = k / 25
                base = arm.shoulder.lerp(arm.elbow, t * 2) if t < 0.5 else arm.elbow.lerp(arm.hand, t * 2 - 1)
                place = along(arm.shoulder, arm.elbow) if t < 0.5 else along(arm.elbow, arm.hand)
                angle = 1.0 + t * 9
                radius = 11.0 - 4.5 * t * (1 - t) - 1.5 * (0.5 - abs(t - 0.5))
                points.append(base + place.to_3x3() @ Vector((radius * math.cos(angle), radius * math.sin(angle), 0)))
                radii.append(3.9 + 0.5 * math.sin(phase * 2 + t * 20))
            m.tube(points, radii, "water", sharp=180, detail=8)
            for k in range(1, 26, 2):
                out = (points[k] - points[k].lerp(arm.elbow, 0.2)).normalized()
                m.blob(translate(*(points[k] + out * 2.6)), (1.7, 1.7, 1.5), "foam", detail=8)
            for i in range(5):
                fall = (pose["phase"] * 2 + i / 5) % 1
                drop = arm.hand + Vector((3 * math.sin(i * 2.4), 3 * math.cos(i * 2.4), -10 - 20 * fall))
                if drop.z > 2:
                    m.tube([drop + Vector((0, 0, 5)), drop], [0.4, 2.0], "water", detail=7)

        # Wind streams from the shoulders and the neck like a cloak.
        if pose["power"] > 0.2:
            grown = min(pose["power"] * 1.2, 1)
            for i in range(13):
                u = i / 6 - 1
                wave = phase + i * 2.1
                reach = (17 + 7 * math.cos(u * 1.4) + 5 * (i % 3)) * grown
                rise = (27 - 18 * abs(u) + 5 * (i % 2)) * grown
                start = Vector((-7 - 5 * math.cos(u * 1.5), 27 * u, 31 - 5 * abs(u)))
                points = [start]
                for t in (0.35, 0.7, 1.0):
                    points.append(start + Vector((-reach * t, u * 9 * t + 2.5 * t * math.sin(wave + 3 * t), rise * math.sin(t * 1.9) + 2.5 * t * math.cos(wave + 4 * t))))
                m.tube([chest @ p for p in points], [5.4 * grown, 5.6 * grown, 3.8 * grown, 0.3], "wind", sharp=180, flat=0.6, detail=9)
            if alive and int(pose["phase"] * 8) % 4 == 2:
                bolt(m, zigzag(chest @ Vector((2, 27, 33)), s.far.elbow + Vector((9, 6, 0)), 5, 5, 6), 2.0)
        # Lightning runs around the far arm.
        if alive:
            for k in range(2):
                seed = int(pose["phase"] * 8) * 3 + k
                angle = seed * 1.3
                start = s.far.elbow.lerp(s.far.hand, 0.15 + 0.35 * k) + Vector((7.5 * abs(math.cos(angle)) + 3, -6 + 12 * k, 6 * math.sin(angle)))
                bolt(m, zigzag(start, s.far.hand + Vector((11, 5 - 9 * k, 4 * math.cos(angle))), seed, 4, 5), 1.7)

    if pose["blast"] > 0:
        # All the elements at once at the place of a hit.
        center = (s.near.hand + s.far.hand) / 2 + Vector((10, 0, 0))
        for i in range(15):
            angle = i * 2 * math.pi / 15
            reach = (26 + 7 * (i % 2)) * pose["blast"]
            out = Vector((0.7, math.cos(angle), math.sin(angle)))
            if awake:
                material = ("fire", "water", "lightning")[i % 3]
            else:
                material = ("basalt", "granite", "granite")[i % 3]
                m.rock(translate(*(center + out * reach * 0.8)) @ rotate(40 * i, 25 * i, 0), (3.4, 3, 3), material, seed=70 + i, detail=8)
                continue
            m.tube([center + out * reach * 0.35, center + out * reach * 0.7, center + out * reach], [3.8, 3.0, 0.3], material, sharp=180, detail=7)

    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(Matrix.Scale(1.04 if awake else 0.98, 4))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    breath = [{**STAND, "phase": i / 8, "root": (0, 0, -2 + 1.0 * math.sin(i * math.pi / 4)), "bow": 6 + 1.5 * math.sin(i * math.pi / 4), "near_hand": (10, -32, -12 + 1.5 * math.sin(i * math.pi / 4 + 1)),
               "far_hand": (13, 31, -10 + 1.5 * math.sin(i * math.pi / 4 + 1))} for i in range(8)]
    a.add("IDLE1", breath[1:], after=(0,))
    # It looks at its own hands.
    look = {**STAND, "far_hand": (30, 14, 8), "near_hand": (27, -18, 2), "nod": 14, "look": 14, "phase": 0.5}
    a.add("IDLE2", keys(STAND, (3, look), (2, {"look": -14, "far_hand": (28, 16, 2), "near_hand": (30, -14, 8), "phase": 0.75}), (3, {**STAND, "phase": 1.0}))[:7], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        way = math.cos(2 * math.pi * p)
        near, far = step(p, 30, 9), step(p + 0.5, 30, 9)
        poses.append({
            **STAND, "yaw": -28, "root": (0, 0, -3 - 2.5 * abs(way)), "lean": 5, "bow": 8, "side": 4 * way, "twist": 7 * way, "turn": -14 * way, "nod": -8, "phase": i / 8,
            "near_foot": (near[0], -3, near[1], -8 * near[1] / 9), "far_foot": (far[0], 3, far[1], -8 * far[1] / 9), "near_hand": (8 - 16 * way, -31, -12), "far_hand": (8 + 16 * way, 31, -12),
        })
    a.add_walk(poses)

    # Both fists go over the head and come down together.
    ready = {
        **STAND, "yaw": -34, "root": (-8, 0, 0), "lean": -6, "bow": -16, "nod": 10, "near_hand": (-8, -15, 56), "near_elbow": (0.4, -1, 0.2), "far_hand": (-6, 13, 57), "far_elbow": (0.4, 1, 0.2),
        "near_foot": (-10, -3, 0, 0), "far_foot": (8, 3, 0, 0), "phase": 0.25,
    }
    hit = {"yaw": -20, "root": (10, 0, -6), "lean": 6, "nod": -8, "near_elbow": (-0.3, -1, -0.6), "far_elbow": (-0.3, 1, -0.6), "near_foot": (-16, -3, 0, 12), "far_foot": (20, 3, 0, 0), "phase": 0.75, "blast": 1.0}
    a.add_attack(STAND, ready, [
        {**hit, "bow": 2, "near_hand": (36, -8, 32), "far_hand": (36, 8, 32)}, {**hit, "bow": 18, "near_hand": (38, -8, 18), "far_hand": (38, 8, 18)}, {**hit, "bow": 32, "near_hand": (36, -8, 6), "far_hand": (36, 8, 6)}],
        middle={"blast": 0.0, "near_hand": (22, -11, 50), "far_hand": (22, 11, 50), "near_elbow": (0.3, -1, 0), "far_elbow": (0.3, 1, 0)}, ready_frames=3, back=3)
    for number in (1, 2, 3):
        end = a.sequences[f"ATTACK{number}_END"]
        for index, size in zip(end[:-1], (1.25, 0, 0)):
            a.poses[index]["blast"] = size

    hurt = {**STAND, "root": (-6, 0, -4), "bow": -10, "nod": -14, "turn": 12, "near_hand": (6, -36, 4), "far_hand": (10, 35, 6), "far_foot": (-5, 3, 0, 0), "phase": 0.5}
    a.add_wince(STAND, hurt)
    # Elements leave it one after another and the rock falls apart on its knees.
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-4, 0, -16), "bow": 22, "nod": 20, "near_foot": (-18, -3, 0, 40), "far_foot": (6, 3, 0, 0), "near_hand": (18, -28, -14), "far_hand": (18, 28, -14), "phase": 0.75, "power": 0.8}),
        (2, {"root": (2, 0, -28), "lean": 24, "bow": 34, "nod": 24, "far_foot": (-14, 3, 0, 40), "near_foot": (-20, -3, 0, 50), "near_hand": (26, -26, -2), "far_hand": (26, 26, -2), "power": 0.45, "phase": 1.0}),
        (3, {"root": (10, 0, -31), "lean": 52, "bow": 32, "nod": 10, "near_hand": (14, -30, 20), "far_hand": (14, 30, 20), "power": 0.0, "phase": 1.2, "near_foot": (-26, -3, 0, 60), "far_foot": (-22, 3, 0, 60)})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[1:6:2], *two[2:5:2])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.42
PORTRAIT = {}
TIMING = {"move_speed": 620, "idle_priorities": (0.8, 0.2), "idle_delay": 800}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"dormant_primordial": 0.92, "primordial": 0.82}
VARIANTS = {"dormant_primordial": ("DPRI", {"awake": False}), "primordial": ("PRIM", {})}
