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

"""Cairn King: a crowned king of stacked standing stones, as tall as a house. The level 6 creature of the Duskmarch."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

from animation import Animation, keys
from humanoid import aim
from studio import Model, along, bend, frame, rotate, translate

STAND = {
    "yaw": -40, "root": (0, 0, 0), "lean": 0, "sway": 0, "bow": 0, "turn": 0, "nod": 4, "look": 0,
    "steps": (0.0,) * 9,  # how high the stones of the robe are lifted
    "near_hand": (14, -33, 4), "far_hand": (17, 27, -2), "blade": (0.02, -0.5, 0.88),
    "glow": 1.0, "ruin": 0.0, "phase": 0.0, "dust": 0.0,
}

SLAB = (0.28, 0.32)


def slab(m, place, radii, seed, material="menhir", rough=0.05):
    m.rock(place, radii, material, seed=seed, rough=rough, square=SLAB, detail=12)


def model(pose, high=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    lit = pose["glow"] > 0.4
    ruin = pose["ruin"]
    light = "white fire" if lit else "dark"
    root = translate(*pose["root"])

    def falling(seed, place):
        """In the end every stone falls to its own side."""
        if ruin <= 0:
            return place
        point = place.translation
        turn = seed * 2.399
        out = 11 + 9 * (seed * 0.618 % 1)
        ground = Vector((point.x * 0.7 + out * math.cos(turn), point.y * 0.75 + out * math.sin(turn), 5 + 5 * (seed * 0.37 % 1)))
        t = ruin
        there = point.lerp(ground, t)
        there.z = point.z + (ground.z - point.z) * t * t
        return translate(*there) @ rotate(seed * 47 % 70 * t, (60 + seed * 31 % 50) * t, seed * 61 % 90 * t) @ (translate(*(-point)) @ place)

    # The robe is a circle of standing stones. They step one after another.
    count = 9
    for i in range(count):
        angle = 360 / count * i + 20
        lifted = pose["steps"][i]
        tall = 21 + 3 * (i * 0.618 % 1)
        place = root @ rotate(pose["sway"], pose["lean"], 0) @ rotate(0, 0, angle) @ frame(12.5, 0, tall + lifted, ry=-9)
        slab(m, falling(i, place), (4.8, 6.4, tall), i)
        if high and lit and i % 2 == 0:
            m.tube([place @ Vector((5.4, y, z)) for y, z in ((0, 9), (0, -7))], 0.9, light, detail=5)
            m.tube([place @ Vector((5.4, y, z)) for y, z in ((0, 5), (3, 8))], 0.8, light, detail=5)
            m.tube([place @ Vector((5.4, y, z)) for y, z in ((0, 1), (-3, 4))], 0.8, light, detail=5)
    m.rock(falling(20, root @ translate(0, 0, 20)), (11, 12, 18), "basalt", seed=20, detail=12)

    # The body: flat stones lie on each other.
    waist = root @ rotate(pose["sway"], pose["lean"], 0) @ translate(0, 0, 44)
    chest = waist @ rotate(0, pose["bow"], pose["turn"])
    for i, (x, z, rx, ry, rz) in enumerate(((0, 1, 11.5, 14.5, 3.8), (0.8, 8.2, 12.5, 16.5, 4.0), (0.4, 16, 13.5, 19.5, 4.6), (0, 25, 12.5, 23, 5.2))):
        slab(m, falling(21 + i, chest @ frame(x, 0, z, rz=(-6, 5, -3, 4)[i], ry=(2, -2, 1, 0)[i])), (rx, ry, rz), 21 + i, material="menhir" if i % 2 else "basalt")
    if lit:
        # Cold light in the gaps.
        for z, r in ((4.6, 11), (12, 12.4), (20.4, 13)):
            m.lathe(chest @ translate(0, 0, z), [(r - 1.5, -0.9), (r, -0.9), (r, 0.9), (r - 1.5, 0.9)], light, squash=1.25, detail=16)
    # A chain of the king.
    if ruin < 0.5:
        m.chain([chest @ Vector(p) for p in ((8, -17, 30), (13.5, -9, 23), (15, 0, 18), (13.5, 9, 23), (8, 17, 30))], 1.9, "gold")
        m.blob(chest @ translate(15.6, 0, 15.5), (2, 3.8, 3.8), "gold" if not high else light, detail=12)

    # What is left of the royal cloak, and a cloth in front of the robe.
    def cloth(corners, seed, folds, torn):
        rows, columns = 10, 13
        (left, right, low_left, low_right) = (Vector(c) for c in corners)
        points = np.zeros((rows, columns, 3))
        for i in range(rows):
            for j in range(columns):
                t, u = i / (rows - 1), j / (columns - 1)
                t *= 1 - torn * (0.5 + 0.5 * math.sin(j * 2.6 + seed)) ** 2
                point = left.lerp(right, u).lerp(low_left.lerp(low_right, u), t)
                wave = math.sin(u * folds + pose["phase"] * 2 * math.pi + t * 2) * 2.4 * t
                point = point + Vector((wave, 0, 0))
                # It sinks to the ground when the king falls apart.
                points[i, j] = point.lerp(Vector((point.x * 1.1, point.y * 1.15, 2 + (i + j) % 3)), min(1.0, ruin * 1.2))
        m.sheet(points, "violet")
        return points

    top = [chest @ Vector((-9, side * 24, 31)) for side in (-1, 1)]
    low = [root @ Vector((-27 - 1.2 * pose["bow"] * 0.3, side * 25, 10)) for side in (-1, 1)]
    cloth((*top, *low), 0.5, 13, 0.3)
    top = [chest @ Vector((13.2, side * 6.5, 3)) for side in (-1, 1)]
    low = [root @ Vector((19.5, side * 7.5, 9)) for side in (-1, 1)]
    front = cloth((*top, *low), 2.0, 7, 0.16)
    if ruin < 0.3:
        for side in (0, -1):
            m.tube([Vector(front[i, side]) + Vector((0.6, 0, 0)) for i in range(0, 10, 3)], 1.0, "gold" if high else "steel", detail=6)

    # Shoulders with moss.
    for side in (-1, 1):
        place = falling(30 + side, chest @ frame(-1, side * 22, 29, rx=side * -14))
        slab(m, place, (9.4, 8.4, 7.4), 30 + side)
        m.blob(place @ translate(-1, 0, 7), (8, 7.2, 2.4), "moss", detail=12)

    # Arms.
    for index, (name, side) in enumerate((("near_hand", -1), ("far_hand", 1))):
        shoulder = chest @ Vector((0, side * 23, 26))
        elbow, hand = bend(shoulder, chest @ Vector(pose[name]), 18, 19, (-0.7, side, -0.4))
        for k, (start, end, wide) in enumerate(((shoulder, elbow, 5.6), (elbow, hand, 6.6))):
            slab(m, falling(40 + index * 4 + k, along(start.lerp(end, 0.55), end)), (wide, wide, (end - start).length * 0.46), 40 + index * 4 + k, material="basalt" if k == 0 else "menhir")
        slab(m, falling(42 + index * 4, translate(*hand) @ chest.to_3x3().to_4x4()), (6.4, 6.4, 6), 42 + index * 4)
        if high and ruin < 0.3:
            m.lathe(along(elbow, hand), [(7.2, 5), (9.2, 5.5), (9.2, 8.5), (7.2, 9)], "gold", detail=4, sharp=20)
        if index == 0:
            # A great sword of stone.
            blade = falling(50, along(hand, hand + chest.to_3x3() @ Vector(pose["blade"])))
            m.tube([blade @ Vector((0, 0, -11)), blade @ Vector((0, 0, 9))], 2.2, "leather", detail=8)
            slab(m, blade @ translate(0, 0, 10), (10.5, 3.6, 2.6), 51, material="gold" if high else "basalt")
            slab(m, blade @ translate(0, 0, 37), (5.6, 2.4, 26), 52, material="menhir")
            m.rock(blade @ translate(0, 0, 64), (3.6, 1.8, 7), "menhir", seed=53, detail=8)
            if high and lit:
                m.tube([blade @ Vector((0, -2.7, 18)), blade @ Vector((0, -2.7, 56))], 1.1, light, detail=6)
                for z in (26, 38, 50):
                    m.tube([blade @ Vector((-3.4, -2.6, z + 3)), blade @ Vector((0, -2.7, z)), blade @ Vector((3.4, -2.6, z + 3))], 0.9, light, detail=6)

    # The head: a long stone face with a beard of moss.
    head = falling(60, chest @ frame(3.5, 0, 42, ry=pose["nod"], rz=pose["look"]))
    slab(m, head, (8, 8, 12), 60)
    slab(m, head @ translate(6.4, 0, 4), (3.6, 8.4, 2.4), 61, material="basalt")
    slab(m, head @ translate(8.4, 0, -1.6), (2.2, 2.0, 4.4), 62)
    for side in (-1, 1):
        m.blob(head @ translate(8.0, side * 4.2, 0.4), (1.3, 2.3, 1.6), light, detail=10)
    for i in range(7):
        y = (i - 3) * 2.3
        m.tube([head @ Vector((7.0, y, -4.2)), head @ Vector((10, y * 0.85, -12)), head @ Vector((9, y * 0.45, -24 + abs(i - 3) * 2.2))], [1.8, 2.1, 0.4], "moss", detail=7)

    # The crown of standing stones.
    crown = head @ translate(-0.5, 0, 11.5)
    m.lathe(crown, [(5, -1.6), (10.6, -1.6), (10.8, 1.6), (5, 1.6)], "gold", detail=16)
    for i in range(7):
        place = crown @ rotate(0, 0, i * 360 / 7) @ frame(9.4, 0, 7, ry=9)
        tall = (9.5 if i % 2 == 0 else 6.5) + (3 if high else 0)
        slab(m, place @ translate(0, 0, tall - 7), (2.2, 3.0, tall), 70 + i, material="gold" if high else "menhir")
    if high and lit:
        for i in range(7):
            sway = math.sin(2 * math.pi * pose["phase"] + i * 1.7)
            base = crown @ rotate(0, 0, i * 360 / 7 + 25) @ Vector((6, 0, 2))
            m.tube([base, base + Vector((sway, 0, 8)), base + Vector((-2 - sway, sway, 16 + 2 * sway))], [2.6, 2.4, 0.2], light, sharp=180, detail=7, heat=(1, 0.8, 0.35))

    if pose["dust"] > 0:
        # Stones fly up where the sword hits.
        tip = blade @ Vector((0, 0, 52))
        for i in range(12):
            angle = i * math.pi / 6
            reach = (13 + 6 * (i % 3)) * pose["dust"]
            place = translate(tip.x + 0.6 * reach * math.cos(angle), tip.y + reach * math.sin(angle) * 0.8, max(tip.z + reach * 0.7 * abs(math.sin(i * 1.9)), 3))
            m.rock(place @ rotate(i * 40, i * 25, 0), (3.2, 2.7, 2.5), "menhir" if i % 2 else "basalt", seed=80 + i, detail=8)
            if high:
                m.tube([tip, tip.lerp(place.translation, 0.6), place.translation + Vector((0, 0, 6))], [2.4, 2.0, 0.2], light, sharp=180, detail=6)

    if high:
        m.transformed(Matrix.Scale(1.06, 4))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "phase": i / 6, "bow": 2 * math.sin(i * math.pi / 3), "near_hand": (14, -33, 4 + 1.2 * math.sin(i * math.pi / 3)), "far_hand": (17, 27, -2 + 1.5 * math.sin(i * math.pi / 3 + 1))} for i in range(1, 6)], after=(0,))
    # It looks around like a king.
    a.add("IDLE2", keys(STAND, (3, {"look": 30, "far_hand": (24, 22, 6), "phase": 0.5}), (3, {"look": -26, "phase": 1.0}), (2, {**STAND, "phase": 1.5})), after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        steps = tuple(7 * max(0.0, math.sin(2 * math.pi * p * 1.0 + k * 2 * math.pi / 9 * 2)) for k in range(9))
        way = math.sin(2 * math.pi * p)
        poses.append({**STAND, "yaw": -30, "steps": steps, "root": (0, 0, abs(way)), "sway": 4 * way, "lean": 3, "bow": 4, "turn": -6 * way, "look": 6 * way, "nod": 0, "phase": i / 8, "near_hand": (14 + 3 * way, -33, 4), "far_hand": (14 - 6 * way, 28, -4)})
    a.add_walk(poses)

    # The sword goes behind the head and falls down with all its weight.
    ready = {
        **STAND, "yaw": -34, "root": (-6, 0, 0), "lean": -5, "bow": -9, "turn": -26, "look": 22, "near_hand": aim(-26, -4, -22, 50), "far_hand": aim(-26, 24, 18, 14), "blade": aim(-26, -0.75, -0.2, 0.62), "phase": 0.3,
    }
    hit = {"yaw": -20, "root": (9, 0, 0), "lean": 9, "turn": 22, "look": -18, "far_hand": aim(22, -6, 28, 0), "phase": 0.8, "dust": 1.0, "nod": 8}
    a.add_attack(STAND, ready, [
        {**hit, "bow": 0, "near_hand": aim(22, 31, -10, 32), "blade": aim(22, 0.85, 0, 0.55)}, {**hit, "bow": 12, "near_hand": aim(22, 32, -10, 18), "blade": aim(22, 1, 0, -0.02)},
        {**hit, "bow": 20, "near_hand": aim(22, 30, -10, 8), "blade": aim(22, 0.9, 0, -0.45)}],
        middle={"dust": 0.0, "near_hand": (17, -18, 50), "blade": (0.25, -0.1, 1.0)}, ready_frames=3, back=3)
    for number in (1, 2, 3):
        end = a.sequences[f"ATTACK{number}_END"]
        for index, size in zip(end[:-1], (1.35, 0, 0)):
            a.poses[index]["dust"] = size

    hurt = {**STAND, "root": (-6, 0, 0), "lean": -7, "sway": 5, "bow": -7, "turn": 10, "nod": -10, "near_hand": (12, -34, 14), "far_hand": (14, 31, 10), "blade": (-0.2, -0.3, 1), "steps": (0, 3, 0, 0, 4, 0, 0, 3, 0)}
    a.add_wince(STAND, hurt)
    a.add("DEATH", keys(STAND, (1, hurt), (2, {"ruin": 0.22, "lean": 4, "bow": 10, "glow": 0.8}), (2, {"ruin": 0.62, "glow": 0.3}), (2, {"ruin": 1.0, "glow": 0.0})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[2:6:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.42
TIMING = {"move_speed": 700, "idle_priorities": (0.7, 0.3), "idle_delay": 3000}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"cairn_king": 0.82, "high_cairn_king": 0.77}
VARIANTS = {"cairn_king": ("CKNG", {}), "high_cairn_king": ("HCKG", {"high": True})}
