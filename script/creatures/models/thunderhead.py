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

"""Thunderhead: a storm cloud which walks on two columns of rain. A level 5 creature of the Fourfold."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import Animation, keys, step
from studio import Model, frame, rotate, translate

STAND = {
    "yaw": -42, "root": (0, 0, 0), "lean": 0, "roll": 0, "swell": 1.0, "phase": 0.0,
    "near_foot": (-2, 0, 0), "far_foot": (3, 0, 0),  # forward, aside, up
    "near_hand": (9, -30, -5), "far_hand": (10, 29, -4),
    "spark": 0,  # which small lightning is seen, 0 is for none
    "bolt": None,  # where the lightning of an attack goes to
    "angry": 0.0, "rain": 1.0, "puddle": 0.0,
}

def make_puffs():
    """Puffs of the cloud: position, size and material. Small ones cover big ones, the lower side is dark."""
    generator = np.random.default_rng(12)
    result = [((0, 0, 2), 17, "storm"), ((0, -12, 1), 12, "storm"), ((0, 12, 1), 12, "storm"), ((-2, 0, 15), 13, "storm")]
    count = 46
    for i in range(count):
        # Points are spread evenly over a sphere, then it is made wide with a tall top.
        z = 1 - 2 * (i + 0.5) / count
        angle = i * 2.39996
        flat = math.sqrt(1 - z * z)
        x, y = flat * math.cos(angle), flat * math.sin(angle)
        if x > 0.6 and -0.55 < z < 0.4 and abs(y) < 0.6:
            continue  # the face is here
        wide = 21 - 7 * max(z, 0)
        place = (15 * x - 2 * z, wide * y, 4 + (22 if z > 0 else 13) * z)
        size = generator.uniform(5.2, 8.6)
        result.append((place, size, "cloud" if z > 0.12 + 0.12 * generator.uniform(-1, 1) else "storm"))
    return result


PUFFS = make_puffs()


def zigzag(start, end, seed, count=6, size=5.0):
    """Points of a lightning."""
    generator = np.random.default_rng(seed)
    start, end = Vector(start), Vector(end)
    points = [start]
    for i in range(1, count):
        shift = Vector(generator.uniform(-1, 1, 3))
        shift.y *= 0.5
        side = 1 if i % 2 else -1
        points.append(start.lerp(end, i / count) + Vector((0, 0, side * size * 0.6)) + shift * size * 0.6)
    return [*points, end]


def bolt(m, points, width, material="lightning"):
    for i, (first, second) in enumerate(zip(points, points[1:])):
        t = i / (len(points) - 1)
        m.tube([first, second], [width * (1 - 0.7 * t), width * (1 - 0.7 * (t + 1 / len(points)))], material, detail=5)


def model(pose):  # pylint: disable=too-many-locals
    pose = {**STAND, **pose}
    m = Model()
    phase = pose["phase"] * 2 * math.pi
    swell = pose["swell"]
    body = translate(*pose["root"]) @ translate(0, 0, 62) @ rotate(pose["roll"], pose["lean"], 0)

    for i, ((x, y, z), size, material) in enumerate(PUFFS):
        size *= swell * (1 + 0.05 * math.sin(phase + i * 2.1))
        place = Vector((x, y, z)) * (0.4 + 0.6 * swell)
        m.blob(body @ translate(*place), (size, size, size * 0.86), material, detail=18)

    # The face: burning eyes under a heavy brow.
    if swell > 0.55:
        for side in (-1, 1):
            m.blob(body @ frame(18.6, side * 6.4, 2.5, rx=side * (18 + 14 * pose["angry"])), (2.2, 4.4, 2.3), "lightning", detail=12)
            m.blob(body @ frame(17.4, side * 7.4, 7.2, rx=side * (16 + 14 * pose["angry"])), (4.6, 7.4, 3.0), "storm", detail=12)
        if pose["angry"] > 0.5:
            m.blob(body @ translate(17.6, 0, -6), (2, 5.4, 2.6), "dark", detail=12)
            bolt(m, [body @ Vector((19.8, y, -6 + z)) for y, z in ((-4.5, 0), (-2, 1.2), (0, -1.2), (2, 1.2), (4.5, 0))], 0.9)

    # Fists of cloud.
    for name in ("near_hand", "far_hand"):
        hand = Vector(pose[name])
        if swell > 0.5:
            start = Vector((0, math.copysign(18, hand.y), 0))
            for t, size in ((0.45, 5.4), (0.8, 5.8)):
                m.blob(body @ translate(*start.lerp(hand, t)), (size, size, size), "storm", detail=12)
            m.blob(body @ translate(*hand), (8.4 * swell, 8 * swell, 7.8 * swell), "storm", detail=14)
            for k in range(5):
                angle = k * 1.257
                m.blob(body @ translate(hand.x + 3, hand.y + 5 * math.cos(angle), hand.z + 5 * math.sin(angle)), (4.8, 4.8, 4.8), "cloud", detail=10)

    # Two columns of rain are the legs.
    if pose["rain"] > 0.05:
        for name, side in (("near_foot", -1), ("far_foot", 1)):
            fx, fy, fz = pose[name]
            top = body @ Vector((0, side * 9, -9))
            foot = Vector((pose["root"][0] * 0.3 + fx, side * 12 + fy, fz))
            count = 15
            for i in range(count):
                angle = i * 2.4
                distance = 8.2 * math.sqrt((i + 0.5) / count)
                out = Vector((math.cos(angle) * distance, math.sin(angle) * distance, 0))
                begin, end = top + out, foot + out * 0.86
                line = end - begin
                # Every stream consists of long drops which fall all the time.
                for k in range(3):
                    t = (k / 3 + pose["phase"] * 2 + i * 0.37) % 1
                    first, last = begin + line * t, begin + line * min(t + 0.27, 1)
                    m.tube([first, first.lerp(last, 0.6), last], [0.5, 1.5 * pose["rain"], 1.0 * pose["rain"]], "water" if i % 3 else "foam", detail=5)
            m.lathe(translate(foot.x, foot.y, foot.z + 2) , [(3, 0), (6.2, 0), (5.0, 24), (3, 24)], "water", detail=12)
            for i in range(9):
                angle = i * 2 * math.pi / 9 + 0.4
                up = 1.5 + 1.4 * math.sin(phase * 2 + i * 2.2)
                m.blob(translate(foot.x + 9.5 * math.cos(angle), foot.y + 8.5 * math.sin(angle), foot.z + up), (2.2, 2.2, 2.0), "foam", detail=8)

    if pose["puddle"] > 0:
        for x, y, size in ((0, 0, 17), (9, -12, 10), (-6, 13, 11), (12, 9, 8), (-12, -9, 9)):
            m.blob(translate(x * pose["puddle"], y * pose["puddle"], 0.4), (size * pose["puddle"], size * pose["puddle"], 1.4), "water", detail=16)

    # Lightnings.
    if pose["spark"]:
        seed = int(round(pose["spark"]))
        side = -1 if seed % 2 else 1
        bolt(m, zigzag(body @ Vector((16, side * 4, -9)), body @ Vector((19, side * 17, -38)), seed, 5, 6), 1.8)
        bolt(m, zigzag(body @ Vector((13, side * 12, 14)), body @ Vector((16, side * 27, 2)), seed + 7, 4, 5), 1.3)
    if pose["bolt"] is not None:
        hand = body @ Vector(pose["near_hand"])
        target = Vector(pose["bolt"])
        m.blob(translate(*hand), (9.6, 9.2, 9.2), "lightning", detail=12)
        path = zigzag(hand, target, 3, 6, 6)
        bolt(m, path, 3.0)
        for i, seed in ((2, 11), (4, 12)):
            bolt(m, zigzag(path[i], path[i] + (target - hand) * 0.35 + Vector((0, 0, 13 if i == 2 else -13)), seed, 3, 4), 1.5)

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])

    def raining(count, sparks=(), turns=1.0):
        return [{
            **STAND, "phase": turns * i / count, "root": (0, 0, 1.6 * math.sin(2 * math.pi * i / count)), "spark": sparks[i] if i < len(sparks) else 0,
            "near_hand": (9, -30, -5 + 2 * math.sin(2 * math.pi * i / count + 1)), "far_hand": (10, 29, -4 + 2 * math.sin(2 * math.pi * i / count + 2)),
        } for i in range(count)]

    a.add("IDLE1", raining(8)[1:], after=(0,))
    a.add("IDLE2", raining(8, (0, 0, 1, 1, 0, 4, 0, 0))[1:], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        way = math.cos(2 * math.pi * p)
        near, far = step(p, 24, 7), step(p + 0.5, 24, 7)
        poses.append({
            **STAND, "yaw": -30, "root": (2, 0, -2 * abs(way)), "lean": 7, "roll": 5 * way, "phase": i / 4,
            "near_foot": (near[0], 0, near[1]), "far_foot": (far[0], 0, far[1]), "near_hand": (8 - 13 * way, -28, -6), "far_hand": (8 + 13 * way, 28, -6),
        })
    a.add_walk(poses)

    # The cloud swells, a fist goes up and throws a lightning into the enemy.
    ready = {**STAND, "yaw": -36, "root": (-7, 0, 2), "lean": -14, "swell": 1.1, "near_hand": (-6, -28, 28), "far_hand": (17, 24, -6), "angry": 1.0, "phase": 0.4, "near_foot": (-6, 0, 0), "far_foot": (8, 0, 0)}
    hit = {"yaw": -20, "root": (8, 0, 0), "swell": 1.04, "far_hand": (0, 30, 4), "phase": 0.9, "near_foot": (-9, 0, 0), "far_foot": (13, 0, 0)}
    a.add_attack(STAND, ready, [
        {**hit, "lean": 0, "near_hand": (27, -13, 14), "bolt": (74, -4, 108)}, {**hit, "lean": 9, "near_hand": (28, -13, -2), "bolt": (78, -4, 44)}, {**hit, "lean": 18, "near_hand": (25, -14, -12), "bolt": (66, -4, 8)}])
    for number in (1, 2, 3):
        strike = a.sequences[f"ATTACK{number}"]
        a.poses[strike[-2]]["bolt"] = None
        end = a.sequences[f"ATTACK{number}_END"][:-1]
        held = dict(a.poses[strike[-1]])
        held["phase"] = 1.0
        a.poses[end[0]] = held
        a.poses[end[1]]["bolt"] = None

    hurt = {**STAND, "root": (-7, 0, -3), "lean": -16, "roll": 8, "swell": 0.92, "angry": 1.0, "near_hand": (4, -33, 10), "far_hand": (6, 32, 12), "phase": 0.5}
    a.add_wince(STAND, hurt)
    # It rains itself out.
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"swell": 0.74, "root": (-3, 0, -16), "lean": 6, "roll": -6, "near_hand": (8, -24, -10), "far_hand": (8, 24, -10), "phase": 1.0, "rain": 1.0, "angry": 0.0}),
        (2, {"swell": 0.5, "root": (0, 0, -40), "lean": 0, "roll": 0, "rain": 0.7, "phase": 1.5, "puddle": 0.8}), (2, {"swell": 0.36, "root": (-4, 0, -56), "rain": 0.0, "phase": 1.8, "puddle": 1.2})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[1:6:2], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.48
TIMING = {"move_speed": 520, "idle_priorities": (0.7, 0.3), "idle_delay": 600}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"thunderhead": 0.95}
VARIANTS = {"thunderhead": ("THUN", {})}
