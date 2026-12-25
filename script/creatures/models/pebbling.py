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

"""Pebbling: three stacked stones which throw chips of themselves. A level 1 shooter of the Fourfold."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys
from studio import Model, frame, rotate, translate

# Every stone: forward, aside, up, pitch, roll. Zero is its place in the stack.
STAND = {
    "yaw": -42, "root": (0, 0, 0), "low": (0, 0, 0, 0, 0), "middle": (0, 0, 0, 0, 0), "head": (0, 0, 0, 0, 0), "look": 0,
    "near_hand": (6, -16, 17), "far_hand": (7, 15, 18), "chip": 1.0, "awake": 1.0,
}


def model(pose):
    pose = {**STAND, **pose}
    m = Model()
    root = translate(*pose["root"])

    def stone(name, height):
        x, y, z, pitch, roll = pose[name]
        return root @ translate(x, y, z + height) @ rotate(roll, pitch, 0)

    low = stone("low", 9)
    for side in (-1, 1):
        m.rock(root @ translate(4, side * 7, 3), (8.5, 6, 3.6), "basalt", seed=40 + side, rough=0.1, detail=10)
    m.rock(low, (12.5, 13.5, 9), "granite", seed=4, rough=0.08, detail=14)
    for x, y, z, size in ((2, -10, 5, 4.5), (-8, -4, 6, 4), (4, 7, 6, 4)):
        m.blob(low @ translate(x, y, z), (size, size, 2.2), "moss", detail=10)
    middle = stone("middle", 23)
    m.rock(middle, (9.6, 10.5, 7.2), "basalt", seed=9, rough=0.08, detail=14)
    # Bright cracks cross the middle stone.
    crack = [middle @ Vector((10.4 * math.cos(t), 11.2 * math.sin(t), z)) for t, z in ((-1.9, -1.5), (-1.3, 2.4), (-0.9, -1.6), (-0.3, 2.2), (0.2, -1.8), (0.8, 1.8), (1.4, -1))]
    m.tube(crack, [0.4, 1.1, 1.4, 1.5, 1.4, 1.1, 0.4], "pane" if pose["awake"] > 0.4 else "dark", detail=6)
    head = stone("head", 36.5) @ rotate(0, 0, pose["look"])
    m.rock(head, (9.2, 9.8, 8.4), "granite", seed=15, rough=0.07, detail=14)
    m.blob(head @ translate(-2, 0, 7), (6.5, 7, 2.8), "moss", detail=12)
    # A brow, eyes, a nose and a mouth.
    m.rock(head @ frame(7, 0, 4.0, ry=14), (3.4, 7.6, 2.0), "granite", seed=16, detail=10)
    for side in (-1, 1):
        m.blob(head @ translate(8.2, side * 3.4, 0.8), (1.6, 2.2, 1.9), "gold" if pose["awake"] > 0.4 else "dark", detail=10)
        m.blob(head @ translate(9.6, side * 3.2, 0.8), (0.8, 0.9, 1.2), "dark", detail=8)
    m.blob(head @ translate(8.4, 0, -4), (1.4, 3.8, 0.9), "dark", detail=8)

    # Hands are small stones which float at the sides.
    for name, seed in (("near_hand", 21), ("far_hand", 22)):
        hand = root @ translate(*pose[name])
        m.rock(hand, (5.6, 5.4, 5.0), "basalt", seed=seed, rough=0.1, detail=10)
        if name == "near_hand" and pose["chip"] > 0.3:
            m.rock(hand @ translate(2.2, -0.6, 5.6), (4.2, 3.8, 3.6), "menhir", seed=30, rough=0.2, detail=8)

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


MISSILE_ANGLES = (90, 50, 25, 0, -25, -50, -90)


def missile(angle):
    m = Model()
    m.rock(translate(-3, 0, 0) @ rotate(20, 30, 10), (5, 4, 3.8), "granite", seed=30, rough=0.2, detail=8)
    for x, y, z, size in ((-10, 1, 2, 1.8), (-13, -1, -2, 1.4), (-17, 0, 1, 1.1)):
        m.rock(translate(x, y, z), (size, size, size), "basalt", seed=int(size * 10), detail=6)
    m.transformed(rotate(0, -angle, 0))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    # Stones shift and the hands bob.
    a.add("IDLE1", [{
        **STAND, "middle": (0, 1.4 * s, 0, 0, 5 * s), "head": (0, 2.4 * s, 0, 0, 8 * s), "near_hand": (6, -16, 17 + 3 * c), "far_hand": (7, 15, 18 - 3 * c), "look": -14 * s,
    } for s, c in ((math.sin(i * math.pi / 3), math.sin(i * math.pi / 3 + 1)) for i in range(1, 6))], after=(0,))
    # It throws the chip up and catches it.
    a.add("IDLE2", keys(STAND, (1, {"near_hand": (8, -17, 12)}), (1, {"near_hand": (8, -17, 25), "chip": 0.0, "head": (0, 0, 1, -10, 0)}), (2, {"head": (0, 0, 0, -14, 0), "look": 12}), (1, {"near_hand": (8, -17, 14), "chip": 1.0})), after=(0,))

    # The lowest stone rolls, the others keep balance on it.
    poses = []
    for i in range(8):
        t = 2 * math.pi * (i + 0.5) / 4
        hop = abs(math.sin(t / 2))
        poses.append({
            **STAND, "yaw": -30, "low": (0, 0, 3 * hop, 45 * i, 0), "middle": (1.5 + 1.5 * math.sin(t), 0, 4 * hop, 6 * math.sin(t), 0), "head": (3 + 2.5 * math.sin(t - 0.6), 0, 5 * hop, 9 * math.sin(t - 0.6), 0),
            "near_hand": (4 + 7 * math.sin(t), -16, 19 + 3 * hop), "far_hand": (4 - 7 * math.sin(t), 15, 19 + 3 * hop),
        })
    a.add_walk(poses)

    # The upper stones swing back, then the head hits like a hammer.
    ready = {**STAND, "yaw": -36, "low": (0, 0, 0, -8, 0), "middle": (-5, 0, 0, -16, 0), "head": (-12, 0, -1, -34, 0), "near_hand": (-9, -17, 26), "far_hand": (-6, 15, 26)}
    hit = {"yaw": -24, "root": (6, 0, 0), "near_hand": (12, -15, 20), "far_hand": (12, 14, 20)}
    a.add_attack(STAND, ready, [
        {**hit, "middle": (9, 0, 4, 8, 0), "head": (20, 0, 7, 14, 0)}, {**hit, "middle": (9, 0, 0, 22, 0), "head": (22, 0, -8, 46, 0)}, {**hit, "middle": (8, 0, -2, 34, 0), "head": (22, 0, -20, 78, 0)}])

    aim = {**STAND, "yaw": -38, "middle": (-3, 0, 0, -8, 0), "head": (-5, 0, 0, -14, 0), "near_hand": (-15, -17, 32), "far_hand": (14, 13, 24), "look": 8}
    throw = {"yaw": -26, "root": (3, 0, 0), "middle": (4, 0, 0, 8, 0), "head": (7, 0, 0, 12, 0), "far_hand": (-7, 15, 16), "chip": 0.0}
    a.add_attack(STAND, aim, [{**throw, "near_hand": (24, -12, 44)}, {**throw, "near_hand": (29, -13, 30)}, {**throw, "near_hand": (25, -13, 16)}], name="SHOOT", ready_frames=3)

    hurt = {**STAND, "root": (-4, 0, 0), "middle": (-4, 0, 2, -14, 0), "head": (-7, 0, 5, -24, 0), "near_hand": (2, -21, 26), "far_hand": (2, 20, 27)}
    a.add_wince(STAND, hurt)
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"middle": (-10, -3, -7, -60, -20), "head": (-20, 5, -9, -90, 20), "near_hand": (6, -23, 12), "far_hand": (8, 20, 12), "low": (3, 0, 0, 20, 0)}),
        (2, {"middle": (-15, -9, -16.5, -90, -30), "head": (-27, 10, -28.5, -160, 20), "near_hand": (14, -20, 4), "far_hand": (14, 19, 4), "awake": 0.0, "chip": 0.0}), (1, {"head": (-29, 11, -29, -175, 10), "near_hand": (16, -20, 3.5)})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.72
TIMING = {
    "move_speed": 480, "idle_priorities": (0.6, 0.4), "idle_delay": 3500, "shoot_speed": 440,
    "missile_offsets": ((22, -46), (26, -34), (22, -20)), "missile_angles": MISSILE_ANGLES,
}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"pebbling": 1.2}
VARIANTS = {"pebbling": ("PEBL", {})}
