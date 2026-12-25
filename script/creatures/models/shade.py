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

"""Shade: an empty riding cloak which holds a cold blue lamp. A level 3 flyer of the Duskmarch."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

from animation import Animation, keys
from studio import Model, along, bend, frame, rotate, translate

STAND = {
    "yaw": -42, "root": (0, 0, 9), "lean": 6, "roll": 0, "turn": 0, "nod": 0, "look": 0,
    "trail": 5.0,  # how far the lower part of the cloak is behind
    "near_hand": (15, -13, 1), "far_hand": (13, 14, -5), "phase": 0.0, "lit": 1.0, "collapse": 0.0, "slash": 0.0,
}


def flame(m, center, size, phase, material="white fire"):
    m.blob(translate(*center), (2.6 * size, 2.6 * size, 3.2 * size), material, detail=12)
    for i in range(4):
        sway = math.sin(2 * math.pi * phase + i * 1.7)
        base = Vector(center) + Vector((math.cos(i * 1.6) * 1.6, math.sin(i * 1.6) * 1.6, 0)) * size
        m.tube([base, base + Vector((sway * 0.6, sway * 0.5, 4 * size)), base + Vector((-sway * 0.8, sway, 8.5 * size + sway))], [2.0 * size, 1.7 * size, 0.2], material, sharp=180, detail=7, heat=(0.95, 0.7, 0.35))


def model(pose, dusk=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    phase = pose["phase"] * 2 * math.pi
    lit = pose["lit"] > 0.35
    cloth, lining = ("dusk", "blue") if dusk else ("shade", "violet")
    size = 1.12 if dusk else 1.0
    height = 47 * (1 - 0.9 * pose["collapse"])
    hem = translate(*pose["root"])
    chest = hem @ translate(pose["trail"] * 0.9, 0, height) @ rotate(pose["roll"], pose["lean"], pose["turn"])

    # The cloak from the shoulders to the torn hem.
    columns = 40
    outside, inside = [], []
    for i in range(15):
        t = i / 14
        line, back = [], []
        for j in range(columns):
            angle = 2 * math.pi * j / columns
            front = math.cos(angle)
            fold = 1 + (0.05 + 0.13 * t) * math.sin(angle * 9 + 1.3 * math.sin(t * 5 - phase) + phase * 0)
            radius = 8.5 + 7.5 * t**1.4
            if t < 0.12:
                radius *= 0.72 + 2.4 * t
            tear = 1 + (0.17 if dusk else 0.11) * math.sin(j * 2.6) * max(t - 0.55, 0) / 0.45 + (0.09 if dusk else 0.03) * math.sin(j * 5.1) * max(t - 0.6, 0) / 0.4
            down = (height - 3) * min(t * tear, 1.12)
            wave = 2.4 * t * math.sin(t * 4.5 - phase + front)
            behind = pose["trail"] * (t**1.5) * 1.9
            local = Vector((radius * fold * front * 0.86, radius * fold * math.sin(angle) * 1.05, 0))
            point = chest @ Vector((local.x * (1 - t), local.y * (1 - t), 0)) + (rotate(0, 0, pose["turn"]) @ local) * t + Vector((-behind + wave, 0.5 * wave, 5 - down if t > 0.02 else 7))
            line.append(tuple(point))
            center = chest.translation + Vector((-behind + wave, 0.5 * wave, 5 - down))
            back.append(tuple(center + (point - center) * 0.9))
        outside.append(line)
        inside.append(back)
    m.grid(np.array(outside), cloth, sharp=180)
    m.grid(np.array(inside)[:, :, :], lining, sharp=180)

    # Shoulders and the hood with darkness inside.
    m.blob(chest @ translate(-0.5, 0, 6), (7.4, 11.5, 5.4), cloth, detail=20)
    m.ring(chest @ frame(1.5, 0, 9.5, ry=10), [(5.4, -1.1), (7.4, -1.6), (7.6, 0.6), (5.6, 1.2)], "white" if not dusk else "gold", detail=20)
    head = chest @ frame(2, 0, 17, ry=pose["nod"] - pose["lean"] * 0.7, rz=pose["look"])
    m.blob(head @ translate(3.8, 0, -0.5), (4.6, 4.9, 6.2), "mane", detail=16)
    rows = []
    for i in range(9):
        t = i / 8
        # Rings of the hood from the back of the head to its opening.
        radius = (3.2 + 6.2 * math.sin(math.pi * min(t * 0.62, 0.5)) + 0.6 * t)
        rows.append([tuple(head @ Vector((-8.5 + 14.5 * t + (2.2 * math.sin(a) if t > 0.7 else 0) * (t - 0.7) * 3, radius * math.cos(a) * 0.95, radius * math.sin(a) * 1.12 + 1.2 + 1.4 * (1 - t) * (math.sin(a) > 0)))) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)])
    m.grid(np.array(rows), cloth, sharp=180)
    m.blob(head @ translate(-8.2, 0, 1.5), (2.6, 3.4, 3.8), cloth, detail=12)
    if lit:
        for side in (-1, 1):
            m.blob(head @ frame(8.2, side * 2.4, 0.4, rx=side * 24), (1.1, 1.75, 1.2), "white fire", detail=10)
    if dusk:
        crown = head @ frame(-0.5, 0, 6.2, ry=-8)
        m.ring(crown, [(7.0, -1.4), (8.4, -1.4), (8.6, 1.4), (7.0, 1.4)], "steel", detail=20)
        for i in range(7):
            point = crown @ rotate(0, 0, i * 360 / 7)
            m.tube([point @ Vector((7.8, 0, 0)), point @ Vector((8.8, 0, 6.8 if i % 2 == 0 else 4.6)), point @ Vector((8.6, 0, 11.5 if i % 2 == 0 else 7.6))], [2.0, 1.4, 0.2], "steel", detail=6)

    # Sleeves with gauntlets.
    if pose["collapse"] < 0.6:
        hands = {}
        for name, side in (("near_hand", -1), ("far_hand", 1)):
            shoulder = chest @ Vector((0, side * 9.5, 6))
            elbow, hand = bend(shoulder, chest @ Vector(pose[name]), 12, 13, (-0.6, side, -0.6))
            hands[name] = hand
            m.limb(shoulder, elbow, 4.6, 4.2, cloth)
            place = along(elbow, hand)
            m.lathe(place, [(3.6, -1), (4.4, 2), (6.6, 10.5), (5.4, 10.5)], cloth, detail=14)
            m.blob(translate(*hand), (3.2, 3.2, 3.2), "steel", detail=10)
            for i in (-1, 0, 1):
                m.tube([hand, place @ Vector((1.2, i * 1.8, (hand - elbow).length + 4))], [1.3, 0.8], "steel", detail=6)

        # The lamp hangs from the near hand.
        hand = hands["near_hand"]
        swing = pose["trail"] * 0.5 + 1.5 * math.sin(phase)
        top = hand + Vector((-swing * 0.4, 0, -4))
        lamp = translate(*top) @ rotate(0, swing * 2, 0) @ Matrix.Scale(1.25, 4) @ translate(0, 0, -7.5)
        m.chain([hand, top], 1.2, "white")
        metal = "gold" if dusk else "white"
        m.lathe(lamp, [(1, 7.5), (2.2, 6.2), (5.6, 4.6), (5.8, 3.6), (1, 3.6)], metal, detail=8)
        m.lathe(lamp, [(1, -4.2), (5.2, -4.2), (5.4, -5.8), (3, -7.2), (1, -7.4)], metal, detail=8)
        for i in range(4):
            post = lamp @ rotate(0, 0, 45 + 90 * i)
            m.tube([post @ Vector((4.9, 0, -4.5)), post @ Vector((5.0, 0, 4))], 0.65, metal, detail=5)
        if lit:
            m.blob(lamp @ translate(0, 0, -0.4), (3.9, 3.9, 4.2), "white fire", detail=14)
            flame(m, lamp @ Vector((0, 0, 0)), 0.8, pose["phase"])
        else:
            m.blob(lamp, (3, 3, 3.6), "dark", detail=10)

        if dusk:
            # A long sword in the other hand.
            hand = hands["far_hand"]
            blade = along(hand, hand + chest.to_3x3() @ Vector(pose.get("blade", (0.05, 0.15, 0.97))))
            m.tube([blade @ Vector((0, 0, -5)), blade @ Vector((0, 0, 3))], 1.2, "leather", detail=7)
            m.tube([blade @ Vector((-5.4, 0, 3.4)), blade @ Vector((5.4, 0, 3.4))], 1.3, "gold", detail=7)
            m.blob(blade @ translate(0, 0, 19), (2.2, 0.9, 17), "white", square=(0.7, 0.5), detail=12)

    if pose["slash"] > 0:
        # Cold fire is thrown forward.
        start = chest @ Vector((22, -4, 0))
        for i in range(9):
            angle = -1.0 + 2.0 * i / 8
            reach = (19 + 6 * (i % 2)) * pose["slash"]
            out = chest.to_3x3() @ Vector((math.cos(angle * 0.8), -0.15 + 0.25 * (i % 3 - 1), math.sin(angle)))
            m.tube([start + out * 3, start + out * reach * 0.55, start + out * reach], [3.2, 2.8, 0.2], "white fire", sharp=180, heat=(1, 0.8, 0.35), detail=7)

    m.transformed(Matrix.Scale(size, 4))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()

    def hover(pose, count, height=2.0):
        x, y, z = pose["root"]
        return [{**pose, "root": (x, y, z + height * math.sin(2 * math.pi * i / count)), "phase": pose["phase"] + i / count, "trail": pose["trail"] + 1.2 * math.sin(2 * math.pi * i / count + 1)} for i in range(count)]

    idle = hover(STAND, 8)
    a.add("STATIC", idle[:1])
    a.add("IDLE1", idle[1:], after=(0,))
    # Raises the lamp and looks around.
    lift = [0.4, 0.8, 1, 1, 1, 0.7, 0.3]
    a.add("IDLE2", [{**pose, "near_hand": (15 + 3 * s, -13 - 2 * s, 1 + 15 * s), "look": look, "nod": -6 * s} for pose, s, look in zip(idle[1:], lift, (0, -10, -24, -10, 14, 10, 0))], after=(0,))

    fly = {**STAND, "yaw": -26, "root": (-6, 0, 14), "lean": 34, "trail": 19, "near_hand": (18, -11, 12), "far_hand": (-4, 14, -8), "nod": -12, "blade": (-0.3, 0.3, -0.9)}
    a.add("MOVE_START", [{**STAND, "root": (-2, 0, 6), "lean": -6, "trail": 0, "yaw": -36}, {**fly, "root": (-3, 0, 11), "lean": 20, "trail": 11}])
    a.add("MOVE_MAIN", hover(fly, 8, 2.5))
    a.add("MOVE_STOP", [{**STAND, "root": (0, 0, 12), "lean": -10, "trail": -3, "yaw": -34, "phase": 0.4}, {**STAND, "root": (0, 0, 7), "lean": 0, "trail": 2, "phase": 0.7}])

    # It draws back, then rushes forward with the lamp and the cold fire.
    ready = {**STAND, "yaw": -36, "root": (-9, 0, 12), "lean": -14, "trail": -4, "turn": -34, "look": 26, "near_hand": (4, -21, 20), "far_hand": (8, 16, 16), "phase": 0.3, "blade": (0.1, 0.4, 0.9)}
    hit = {"yaw": -20, "root": (6, 0, 10), "turn": 30, "look": -22, "trail": 17, "near_hand": (20, -11, 8), "far_hand": (22, 9, 16), "phase": 0.8, "slash": 1.0, "blade": (1.0, -0.25, 0.1)}
    a.add_attack(STAND, ready, [{**hit, "lean": 2, "root": (6, 0, 17), "near_hand": (20, -11, 16), "far_hand": (20, 9, 24), "blade": (0.8, -0.2, 0.55)}, {**hit, "lean": 18}, {**hit, "lean": 38, "near_hand": (22, -11, 6), "root": (2, 0, 9), "far_hand": (22, 9, 14), "blade": (1.0, -0.2, 0.15)}],
                 middle={"slash": 0.0, "near_hand": (12, -21, 18)}, back=3)
    for number in (1, 2, 3):
        end = a.sequences[f"ATTACK{number}_END"]
        for index, size in zip(end[:-1], (1.3, 0, 0)):
            a.poses[index]["slash"] = size

    hurt = {**STAND, "root": (-9, 0, 9), "lean": -20, "trail": -7, "nod": -14, "near_hand": (14, -20, 10), "far_hand": (12, 21, 9), "phase": 0.5}
    a.add_wince(STAND, hurt)
    # The light goes out and the empty cloak falls down.
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-6, 0, 4), "lean": 10, "trail": 2, "nod": 24, "near_hand": (10, -12, -10), "far_hand": (10, 12, -10), "phase": 0.9, "lit": 0.6, "collapse": 0.25}),
        (2, {"root": (-2, 0, 1), "lean": 26, "trail": 4, "collapse": 0.7, "lit": 0.0, "nod": 40}), (2, {"root": (0, 0, 0), "lean": 40, "trail": 5, "collapse": 1.0, "phase": 1.1})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[1:6:2], *two[2:5:2])), a.poses[a.sequences["ATTACK2"][-1]]]


# Height above the ground on the battlefield, in pixels.
HOVER = 2
MAP_ZOOM = 0.58
TIMING = {"move_speed": 200, "idle_priorities": (0.8, 0.2), "idle_delay": 300, "flight_speed": 80}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"duskwraith": 0.88}
VARIANTS = {"shade": ("SHAD", {}), "duskwraith": ("DWRA", {"dusk": True})}
