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

"""Chainguard: empty horned armour, glowing inside and wrapped in chains, with a flail. Level 2 of the Cinder Court."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys, step
from humanoid import Build, fallen, skeleton
from studio import Model, along, frame, rotate, translate

BUILD = Build(
    hip_height=27, hip_width=5.5, thigh=14, shin=13, waist=8, chest=15, shoulder_width=12, shoulder_height=13,
    upper_arm=12, forearm=12, neck=(2, 0, 19),
)

STAND = {
    "yaw": -40, "root": (0, 0, -1), "bow": 5, "turn": 0, "nod": 0, "look": 0, "lean": 0, "twist": 0,
    "near_foot": (4, -3, 0, 0), "far_foot": (-3, 3, 0, 0), "near_hand": (8, -21, 3), "far_hand": (13, 14, -7),
    "haft": (-0.2, -0.95, 0.3), "ball": (0.1, -0.15, -1.0),  # direction of the handle and of the chain with the ball
    "phase": 0.0, "fire": 1.0, "fall": 0, "fall_lift": 0, "fall_slide": 0,
}


def model(pose, iron=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    plate, trim = ("steel", "gold") if iron else ("rust", "iron")
    lit = pose["fire"] > 0.4
    fire = "lava" if lit else "dark"
    chest = s.chest

    # The glow inside is seen in the gaps between the plates.
    m.blob(chest @ translate(0, 0, 4), (6.5, 8.5, 11), fire)
    m.blob(s.hips @ translate(0, 0, 1), (5.4, 6.8, 5), fire)
    m.limb(chest @ Vector((0, 0, 12)), s.head @ Vector((0, 0, 0)), 4.6, 4.2, fire)

    # Chest plate made of three bands.
    m.blob(chest @ translate(0.5, 0, 9.8), (9.3, 11.6, 6), plate, square=(0.7, 0.85), detail=24)
    m.lathe(chest @ translate(0.3, 0, 1.2), [(6, -1.8), (8.2, -1.8), (8.8, 1.6), (6, 1.6)], plate, squash=1.2, detail=20)
    m.lathe(chest @ translate(0, 0, -4), [(5.4, -1.7), (7.4, -1.7), (7.8, 1.4), (5.4, 1.4)], plate, squash=1.15, detail=20)
    m.plate(chest @ frame(9.2, 0, 9, rz=90), [(-2.6, -4), (0, -6), (2.6, -4), (2.2, 3), (-2.2, 3)], 1.4, trim)
    for angle in (-80, -28, 28, 80, 140, -140, 180):
        place = s.hips @ rotate(0, 0, angle) @ frame(7, 0, 3, ry=-16)
        m.blob(place @ translate(0, 0, -5.5), (1.3, 3.8, 6.4), plate, square=(0.5, 0.6), detail=12)

    # Chains across the chest and hanging from the belt.
    for turn in (-1, 1):
        points = []
        for i in range(9):
            t = i / 8 * 2 * math.pi
            points.append(chest @ Vector((11.2 * math.cos(t), 13.0 * math.sin(t), 4.5 + turn * 8 * math.sin(t))))
        m.chain(points, 1.9, trim if iron else "steel")

    for arm in (s.near, s.far):
        side = arm.side
        m.limb(arm.shoulder, arm.elbow, 2.7, 2.4, fire)
        m.limb(arm.elbow, arm.hand, 2.4, 2.2, fire)
        m.limb(arm.hip, arm.knee, 3.4, 3.0, fire)
        m.limb(arm.knee, arm.ankle, 3.0, 2.6, fire)
        up = chest.to_3x3().to_4x4()
        place = translate(*(arm.shoulder + up.to_3x3() @ Vector((0, side * 1.6, 1.4)))) @ up @ rotate(side * -24)
        big = 1.25 if iron else 1.0
        m.blob(place, (6.6 * big, 6 * big, 5.2 * big), plate, square=(0.85, 0.9), detail=20)
        m.ring(place @ translate(0, 0, -3), [(5.4 * big, -0.9), (7 * big, -0.9), (6.9 * big, 1), (5.4 * big, 1)], trim, squash=0.92)
        if iron:
            for x in (-3.5, 0.5, 4.5):
                m.tube([place @ Vector((x, side * 2, 4.5)), place @ Vector((x * 1.4, side * 6, 11))], [2, 0.3], "bone", detail=6)
        m.lathe(along(arm.shoulder, arm.elbow), [(2.5, 5), (4, 5), (3.6, 10), (2.4, 10)], plate, detail=12)
        m.lathe(along(arm.elbow, arm.hand), [(2.6, 0), (4.6, 0), (3.6, 9), (2.4, 9)], plate, detail=12)
        m.blob(translate(*arm.hand), (3.2, 3.2, 3.2), trim, square=(0.8, 0.8), detail=12)
        m.lathe(along(arm.hip, arm.knee), [(3.4, 3), (4.8, 3), (4.4, 10), (3.2, 10)], plate, detail=12)
        m.blob(translate(*arm.knee) @ translate(2, 0, 0), (3.2, 3.8, 3.8), trim, square=(0.8, 0.8), detail=12)
        m.lathe(along(arm.knee, arm.ankle, up=(1, 0, 0)), [(3, 2.5), (4.9, 2.5), (4.2, 12.5), (3, 12.5)], plate, detail=12)
        m.blob(arm.foot @ translate(2.8, 0, -1.6), (6.8, 3.9, 3.2), plate, square=(0.6, 0.7), detail=14)

    # An empty helm: fire behind the visor.
    head = s.head
    m.blob(head @ translate(0.6, 0, 3.0), (5, 4.6, 5), fire)
    for angle in (-62, -31, 31, 62):
        bar = head @ rotate(0, 0, angle)
        m.tube([bar @ Vector((5.6, 0, 6)), bar @ Vector((6.2, 0, 2)), bar @ Vector((5.6, 0, -2.6))], 0.75, "black iron", detail=6)
    m.blob(head @ translate(-0.8, 0, 5.2), (6.2, 6, 5.6), plate, square=(0.85, 0.95), detail=20)
    m.blob(head @ translate(2.4, 0, -1.8), (4.6, 5, 2.6), plate, square=(0.7, 0.8), detail=16)
    m.blob(head @ translate(5.4, 0, 3), (1.4, 1.1, 4.8), "black iron", square=(0.6, 0.6), detail=10)
    for side in (-1, 1):
        path = [(-1, side * 4.8, 6.5), (-1.5, side * 10, 7), (0.5, side * 14, 11), (3.5, side * 13, 18)]
        m.tube([head @ Vector(p) for p in path], [2.7, 2.5, 1.9, 0.3], "bone", sharp=180)
    if iron and lit:
        for i in range(4):
            lick = math.sin(pose["phase"] * 2 * math.pi + i * 1.7) * 2.2
            base = head @ Vector((2.5 - i * 2.4, 0, 9.4 - 0.5 * i))
            m.tube([base, base + Vector((-2 + lick * 0.3, 0, 4)), base + Vector((-6 + lick, 0, 11 - i))], [2.6, 2.6, 0.2], "fire", sharp=180, heat=(1, 0.75, 0.25))

    # The flail.
    haft = (chest.to_3x3() @ Vector(pose["haft"])).normalized()
    hand = s.near.hand
    tip = hand + haft * 12
    m.tube([hand - haft * 6, tip], 1.4, "leather", detail=8)
    m.blob(translate(*tip), (2, 2, 2), trim, detail=8)
    for number, (length, shift) in enumerate(((15, 0),) if not iron else ((16, 0.25), (10, -0.35))):
        way = (Vector(pose["ball"]) + Vector((shift, shift * 0.6, 0))).normalized()
        center = tip + way * length
        m.chain([tip, tip.lerp(center, 0.5) + Vector((0, 0, -1)), center], 1.6, "steel")
        size = 4.4 - number * 0.5
        m.blob(translate(*center), (size, size, size), "iron", detail=14)
        for i, direction in enumerate(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0.7, -0.7, 0.4), (-0.7, -0.6, -0.4))):
            del i
            way = Vector(direction).normalized()
            m.tube([center + way * (size - 1), center + way * (size + 3)], [1.5, 0.2], "steel", detail=6)

    # The far hand holds a loose piece of chain.
    end = s.far.hand
    m.chain([end, end + Vector((1, 1, -8)), end + Vector((-1, 2, -16))], 1.7, "steel")

    m.transformed(fallen(pose))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    swing = [{**STAND, "ball": (0.1 + 0.5 * math.sin(i * math.pi / 3), -0.1, -1.0), "root": (0, 0, -1 - 0.8 * math.sin(i * math.pi / 6)), "phase": i / 6} for i in range(1, 6)]
    a.add("IDLE1", swing, after=(0,))
    # The ball is swung in a circle.
    whirl = {**STAND, "near_hand": (13, -17, 7), "haft": (0.5, -0.2, 0.85), "look": -10}
    a.add("IDLE2", [{**whirl, "ball": (math.sin(i * math.pi / 3), -0.25, -math.cos(i * math.pi / 3)), "phase": i / 6} for i in range(7)], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 8
        near, far = step(p, 25, 6), step(p + 0.5, 25, 6)
        way = math.cos(2 * math.pi * p)
        poses.append({**STAND, "yaw": -26, "root": (0, 0, -2 - 1.2 * abs(way)), "lean": 4, "bow": 6, "twist": 6 * way, "turn": -10 * way, "nod": -4,
                      "near_foot": (near[0], -1, near[1], near[1] * 3), "far_foot": (far[0], 1, far[1], far[1] * 3),
                      "near_hand": (10 - 5 * way, -16, -3), "far_hand": (6 + 9 * way, 14, -7), "ball": (0.2 - 0.4 * way, -0.1, -1), "phase": i / 8})
    a.add_walk(poses)

    ready = {**STAND, "yaw": -36, "root": (-3, 0, -2), "bow": -8, "turn": -28, "look": 16, "near_hand": (-6, -14, 24), "near_elbow": (-0.4, -1, 0.1), "haft": (-0.6, -0.1, 0.8),
             "ball": (-1, -0.2, -0.3), "near_foot": (-8, -3, 0, 0), "far_foot": (8, 3, 0, 0), "far_hand": (12, 14, 2), "phase": 0.3}
    strike = {"yaw": -22, "turn": 18, "look": -12, "near_foot": (-13, -2, 0, 14), "far_foot": (14, 2, 0, 0), "far_hand": (-4, 15, -4), "phase": 0.7}
    a.add_attack(STAND, ready, [
        {**strike, "root": (7, 0, -1), "bow": 4, "near_hand": (18, -6, 20), "haft": (0.85, 0, 0.5), "ball": (0.9, 0, 0.35)},
        {**strike, "root": (8, 0, -3), "bow": 14, "near_hand": (19, -6, 12), "haft": (0.95, 0, 0.1), "ball": (1, 0, -0.25)},
        {**strike, "root": (7, 0, -5), "bow": 26, "near_hand": (18, -6, 6), "haft": (0.85, 0, -0.2), "ball": (0.75, 0, -0.8)},
    ], middle={"near_hand": (8, -14, 26), "haft": (0.2, 0, 1), "ball": (-0.5, -0.1, 0.9)}, hit_frames=2)
    hurt = {**STAND, "root": (-5, 0, -2), "bow": -14, "nod": -14, "turn": 12, "near_hand": (12, -18, 3), "far_hand": (10, 16, 5), "ball": (0.8, -0.2, -0.6), "far_foot": (-8, 3, 0, 0), "phase": 0.5}
    a.add_wince(STAND, hurt)
    kneel = {"root": (-3, 0, -13), "bow": 20, "nod": 24, "near_foot": (-12, -3, 0, 45), "far_foot": (6, 3, 0, 0), "near_hand": (13, -14, -10), "haft": (0.8, -0.2, 0.2), "ball": (0.6, -0.3, -0.7), "far_hand": (12, 12, -10)}
    lie = {"root": (0, 0, 0), "bow": 0, "nod": 0, "turn": 0, "near_foot": (1, -3, 0, 30), "far_foot": (0, 3, 0, 30), "near_hand": (0, -21, -2), "haft": (0, -0.3, 0.95), "ball": (-0.3, -1, -0.2),
           "far_hand": (0, 20, 2), "fall": -88, "fall_lift": 8, "fall_slide": 28, "yaw": -30}
    a.add("DEATH", keys(STAND, (1, hurt), (2, kneel), (3, lie), (1, {"fire": 0.0})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [a.poses[i] for i in (0, one[1], one[2], one[3], one[4], two[1], a.sequences["ATTACK2"][-1])]


MAP_ZOOM = 0.6
TIMING = {"move_speed": 560, "idle_priorities": (0.7, 0.3), "idle_delay": 5000}
VARIANTS = {"chainguard": ("CHGD", {}), "iron_chainguard": ("ICHG", {"iron": True})}
