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

"""Lancer: a heavy rider in dark scale with a very long lance and a torn banner. Level 5 of the Duskmarch, takes two cells."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import Animation, keys
from horse import HORSE_STAND, gallop, horse
from humanoid import Build, skeleton
from studio import Model, along, frame, rotate, translate

BUILD = Build(
    hip_height=0, hip_width=6, thigh=15, shin=14, waist=7, chest=15, shoulder_width=10, shoulder_height=13,
    upper_arm=11, forearm=11, neck=(1.5, 0, 19),
)

YAW = -20

# The anchor point is in the middle of the rear cell, and the creature stands in the middle of two cells.
CENTER = 22

STAND = {
    **HORSE_STAND,
    "bow": 4, "turn": 0, "nod": 0, "look": -14,
    "near_hand": (7, -12, 0), "near_elbow": (-1, -0.7, -0.3),
    "far_hand": (12, 7, -2), "far_elbow": (-0.5, 1, -0.5),
    "lance": (0.45, -0.1, 0.9), "flutter": 0.0, "wind": 1.0,
    "yaw": YAW, "ride": 0, "topple": 0, "topple_lift": 0, "topple_shift": 0,
}


def banner(m, start, direction, pose, banneret):
    """A torn cloth on the lance. It hangs down and is blown backwards."""
    direction = Vector(direction).normalized()
    length, drop = (34, 25) if banneret else (25, 16)
    phase, wind = pose["flutter"] * 2 * math.pi, pose["wind"]
    back = Vector((-wind, 0.12, -1.0 + 0.45 * wind)).normalized()
    rows, columns = 9, 22
    points = np.zeros((rows, columns, 3))
    for j in range(columns):
        t = j / (columns - 1)
        # The tail is torn into strips of different length.
        for i in range(rows):
            u = i / (rows - 1)
            strip = 1.0 if i in (0, 1, 5, 8) else (0.8 if i in (2, 4) else 0.66 if i in (3, 7) else 0.9)
            reach = length * t * strip
            wave = math.sin(t * 6.5 - phase + u * 1.2) * 3.2 * t
            position = Vector(start) - direction * (u * drop) + back * reach
            points[i, j] = position + Vector((0.25 * wave, wave, 0.35 * wave - 3 * t * t))
    m.sheet(points, "gilded" if banneret else "violet")
    if banneret:
        m.sheet(points[2:6, 2:15] + np.array((0, -0.7, 0)), "violet")
        m.sheet(points[3:7, 2:15] + np.array((0, 0.7, 0)), "violet")


def model(pose, banneret=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    trim = "gold" if banneret else "steel"
    armor = "steel" if banneret else "iron"

    saddle, stirrups = horse(m, pose, cloth="crimson" if banneret else "violet", trim=trim, armor=armor if banneret else None)

    # The rider sits on the horse, so the feet are in the stirrups.
    seat = saddle.translation
    rider_pose = {
        "root": tuple(seat), "bow": pose["bow"], "turn": pose["turn"], "nod": pose["nod"], "look": pose["look"],
        "near_hand": pose["near_hand"], "far_hand": pose["far_hand"], "near_elbow": pose["near_elbow"], "far_elbow": pose["far_elbow"],
        "near_foot": (stirrups[0].x, stirrups[0].y + 8, stirrups[0].z - 5, 0),
        "far_foot": (stirrups[1].x, stirrups[1].y - 8, stirrups[1].z - 5, 0),
        "lean": pose["ride"],
    }
    s = skeleton(BUILD, rider_pose)
    chest, up = s.chest, s.chest.to_3x3().to_4x4()

    # Coat of scales: rows of plates.
    for row in range(5):
        z = 14 - row * 4
        radius = 7.6 + (0.7 if row in (1, 2) else 0) - (0.8 if row == 0 else 0)
        for i in range(12):
            place = chest @ translate(0, 0, z) @ rotate(0, 0, i * 30 + row * 15) @ frame(radius * 0.82, 0, 0, ry=-14)
            m.blob(place, (1.5, 2.6, 3.4), armor, detail=8)
    m.blob(chest @ translate(0, 0, 6), (6, 7.4, 10), "dark")
    for i in range(12):
        place = s.hips @ rotate(0, 0, i * 30) @ frame(6.5, 0, 1, ry=-35)
        m.blob(place @ translate(0, 0, -4), (1.4, 2.8, 6), armor, detail=8)
    m.lathe(s.hips @ translate(0, 0, 3), [(5, -1.2), (7.2, -1.2), (7.2, 1.2), (5, 1.2)], trim, detail=14)

    # Cloak.
    points = np.zeros((9, 9, 3))
    for i in range(9):
        t = i / 8
        for j in range(9):
            u = j / 4 - 1
            lift = pose["wind"] * 9 * t * t + math.sin(pose["flutter"] * 2 * math.pi + t * 4 + u) * 1.6 * t
            local = Vector((-5.5 - 2 * (1 - u * u) - lift - 5 * t, u * (6.5 + 4 * t), 16 - 27 * t))
            points[i, j] = chest @ local
    m.sheet(points, "violet")

    for arm in (s.near, s.far):
        side = arm.side
        m.limb(arm.shoulder, arm.elbow, 3.4, 2.9, "dark")
        m.lathe(along(arm.elbow, arm.hand), [(2.2, 0), (3.7, 0), (3, 9), (2, 9)], armor, detail=10)
        m.blob(translate(*arm.hand), (2.8, 2.8, 2.8), "leather", detail=10)
        place = translate(*(arm.shoulder + up.to_3x3() @ Vector((0, side * 1.2, 0.5)))) @ up @ rotate(side * -25)
        for i, z in enumerate((1.5, -1.5, -4)):
            m.blob(place @ translate(0, 0, z), (5.2 + 0.2 * i, 4.8 + 0.2 * i, 3), trim if i == 0 else armor, detail=14)
        m.limb(arm.hip, arm.knee, 4.4, 3.6, "dark")
        m.lathe(along(arm.knee, arm.ankle, up=(1, 0, 0)), [(2.5, -1), (4.2, -1), (4.2, 5), (3, 13), (2, 13)], armor, detail=10)
        m.blob(arm.foot @ translate(2.5, 0, -1.6), (5.6, 2.8, 2.5), armor, square=(0.8, 0.8), detail=12)

    # Helm with a tall crest of hair.
    head = s.head
    m.blob(head @ translate(0, 0, 2.5), (5, 4.6, 6), armor, square=(0.85, 0.95), detail=18)
    m.ring(head @ translate(0, 0, 3.4), [(4.2, -0.7), (5.6, -0.7), (5.6, 0.9), (4.2, 0.9)], trim, detail=14)
    m.blob(head @ translate(3.9, 0, 1.4), (1.6, 3, 0.8), "dark", detail=10)
    plume = "crimson" if banneret else "mane"
    sway = pose["wind"] * 3
    m.tube([head @ Vector(p) for p in ((3, 0, 8.5), (-1, 0, 11.5), (-6 - sway, 0, 9.5), (-10 - sway * 1.4, 0, 3))], [1.4, 2.6, 2.6, 0.4], plume, sharp=180, flat=0.7)
    m.tube([head @ Vector((4, 0, 6)), head @ Vector((0, 0, 9.4)), head @ Vector((-4.6, 0, 6.5))], 1.0, trim, detail=6)

    # The lance.
    direction = Vector(pose["lance"]).normalized()
    hand = s.near.hand
    front = 62
    m.tube([hand - direction * 20, hand + direction * front], [1.5, 1.2], "leather", detail=8)
    grip = along(hand, hand + direction)
    m.lathe(grip, [(1, 4), (4.4, 3.4), (3.4, 6), (1.5, 11)], trim, detail=12)
    m.lathe(grip @ translate(0, 0, front - 1), [(1.4, 0), (2.8, 3), (0.1, 15)], "steel", detail=8, sharp=30)
    banner(m, hand + direction * (front - 4), direction, pose, banneret)

    m.transformed(frame(0, pose["topple_shift"], pose["topple_lift"], rx=pose["topple"]))
    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(translate(CENTER, 0, 0))
    return m


MAP_ZOOM = 0.48
PORTRAIT = {"lance": (0.45, -0.06, 0.9)}


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "flutter": i / 6, "tail": 0.25 * math.sin(i * math.pi / 3), "neck": 5 * math.sin(i * math.pi / 6)} for i in range(1, 6)], after=(0,))
    # The horse paws the ground.
    paw = [{**STAND, "front_far": f, "flutter": i / 6, "neck": n, "head": h, "tail": 0.2 * (i % 2), "look": -14 + 5 * i}
           for i, (f, n, h) in enumerate((((14, 12), 4, 6), ((16, 5), 9, 10), ((2, 1), 12, 12), ((13, 11), 9, 8), ((10, 4), 3, 2)))]
    a.add("IDLE2", paw, after=(0,))

    ride = {**STAND, "lance": (0.88, -0.08, 0.42), "bow": 12, "wind": 1.7, "tail": 0.55, "ride": 5, "near_hand": (6, -12, 1), "nod": -8}
    a.add_walk([{**ride, **gallop(i / 8), "flutter": i / 8 * 2, "hem": i / 8} for i in range(8)])

    # The lance goes down and the horse jumps forward.
    first = None
    for name, lance, hand, pitch in (
        ("ATTACK1", (0.9, -0.03, 0.42), (13, -11, 8), -9),
        ("ATTACK2", (1.0, -0.03, -0.05), (14, -11, 4), 0),
        ("ATTACK3", (0.88, -0.03, -0.46), (13, -11, 2), 3)):
        back = {**STAND, "body": (-13, 0, 0), "pitch": -11, "head": 8, "lance": (0.9, -0.05, 0.42), "near_hand": (-1, -13, 3), "bow": -2, "neck": -6, "wind": 1.2,
                "front_near": (5, 8), "front_far": (11, 15), "back_near": (8, 0), "back_far": (14, 0), "flutter": 0.3, "hem": 0.2}
        hit = {**STAND, "body": (17, 0, 1), "pitch": pitch, "lance": lance, "near_hand": hand, "bow": 16, "ride": 6, "neck": 10, "wind": 2.0, "tail": 0.8, "nod": -10,
               "front_near": (6, 7 - pitch * 0.5), "front_far": (12, 13 - pitch * 0.5), "back_near": (-19, 2), "back_far": (-14, 0), "flutter": 0.8, "hem": 0.6}
        middle = {**back, "body": (3, 0, 2), "pitch": -5, "lance": tuple((x + y) / 2 for x, y in zip(lance, back["lance"])), "near_hand": (5, -12, 3), "bow": 8, "wind": 1.6,
                  "front_near": (4, 5), "front_far": (12, 11), "back_near": (-6, 0), "back_far": (0, 0), "flutter": 0.55}
        if first is None:
            a.add(name, [*keys(STAND, (2, back)), middle, hit])
            first = a.sequences[name][:2]
        else:
            a.add(name, [middle, hit], before=first)
        held = {**hit, "body": (18, 0, 0), "flutter": 0.95, "bow": 19}
        a.add(name + "_END", [held, *keys(hit, (3, {**STAND, "flutter": 1.2}))[:2]], after=(0,))

    hurt = {**STAND, "body": (-5, 0, 0), "pitch": -7, "neck": -14, "head": 14, "bow": -14, "nod": -12, "lance": (0.35, -0.1, 0.93), "front_near": (4, 5), "front_far": (10, 11),
            "flutter": 0.4, "tail": 0.5}
    a.add("WINCE_UP", keys(STAND, (2, hurt)))
    a.add("WINCE_END", keys(hurt, (2, STAND))[:1], after=(0,))

    sink = {**STAND, "body": (0, 0, -13), "pitch": 12, "neck": 26, "head": 10, "bow": 24, "nod": 24, "lance": (0.8, -0.3, 0.3), "front_near": (-10, 0), "front_far": (-6, 0),
            "back_near": (6, 0), "back_far": (9, 0), "wind": 0.4}
    lie = {**sink, "body": (0, 0, -8), "pitch": 0, "neck": 34, "head": 0, "bow": 6, "nod": 10, "topple": 76, "topple_lift": 9, "topple_shift": 34, "lance": (0.96, 0.2, 0.18),
           "near_hand": (8, -10, -6), "front_near": (8, 6), "front_far": (12, 12), "back_near": (-4, 4), "back_far": (2, 10), "wind": 0.2, "tail": 0.1}
    a.add("DEATH", keys(STAND, (1, hurt), (3, sink), (3, lie)))
    return a


def map_poses():
    a = animate()
    return [*(a.poses[i] for i in (0, *a.sequences["IDLE1"][:5])), a.poses[a.sequences["ATTACK2"][-1]]]


TIMING = {"move_speed": 330, "idle_priorities": (0.7, 0.3), "idle_delay": 4000}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"lancer": 0.86, "banneret": 0.86}
# Asset name: (the first letters of the animation file, arguments of the model).
VARIANTS = {"lancer": ("LANC", {}), "banneret": ("BANN", {"banneret": True})}
