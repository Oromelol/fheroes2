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

"""Tyrant: a giant horned demon in black plate with a furnace in its chest and a war hammer. Level 6 of the Cinder Court."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys, step
from humanoid import Build, fallen, skeleton
from studio import Model, along, frame, rotate, translate

BUILD = Build(
    hip_height=46, hip_width=9, thigh=24, shin=22, waist=12, chest=24, shoulder_width=21, shoulder_height=20,
    upper_arm=20, forearm=20, neck=(8, 0, 29),
)

YAW = -42

STAND = {
    "root": (0, 0, -3), "bow": 8, "turn": -6, "nod": -2, "look": 0,
    "yaw": YAW, "fire": 1.0,
    "near_foot": (6, -5, 0, 0), "far_foot": (-3, 5, 0, 0),
    "near_hand": (12, -29, -8), "near_elbow": (-1, -1.2, 0.2), "far_elbow": (-0.6, 1.2, -0.6),
    # The hammer: position of the far hand, direction of the handle. 'both' puts the near hand on the handle too.
    "grip": (21, 31, 44), "haft": (0.02, 0.2, 0.95), "both": 0, "roll": 25, "phase": 0.0,
    "fall": 0, "fall_lift": 0, "fall_slide": 0,
}


def flame(model, base, height, width, phase, material="fire", lean=0.0):
    """A tongue of flame."""
    base = Vector(base)
    points = [
        base + Vector((lean * t * height + math.sin(phase + t * 4) * width * 0.35 * t, 0, t * height))
        for t in (0, 0.3, 0.65, 1.0)
    ]
    model.tube(points, [width * 0.55, width * 0.6, width * 0.35, 0.1], material, sharp=180, detail=8)


def horn(model, head, side, material):
    path = [head @ Vector(p) for p in (
        (0, side * 6, 6), (-3, side * 14, 7), (-2, side * 21, 14), (5, side * 21, 24), (12, side * 16, 30))]
    model.tube(path, [4.2, 4.0, 3.2, 2.0, 0.3], material, sharp=180)


def model(pose, crowned=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()

    grip, haft = Vector(pose["grip"]), Vector(pose["haft"]).normalized()
    s = skeleton(BUILD, pose, far_hand=grip)
    if pose["both"] > 0:
        near = (s.chest @ Vector(pose["near_hand"])).lerp(grip - haft * 11, pose["both"])
        s = skeleton(BUILD, pose, near_hand=near, far_hand=grip)
    # The arm may be too short to reach the wanted place.
    grip = s.far.hand
    fire = "fire" if pose["fire"] > 0.5 else "dark"
    trim = "gold" if crowned else "steel"
    skin = ("body", 0.9, 5)

    # The body under the armour.
    m.blob(s.hips @ translate(0, 0, 5), (8, 10, 8), "hide", soft=skin)
    m.blob(s.chest @ translate(0, 0, 10), (13, 18, 14), "hide", soft=skin)
    m.limb(s.chest @ Vector((2, 0, 20)), s.head @ Vector((-1, 0, 2)), 8, 7, "hide", soft=skin)
    for arm in (s.near, s.far):
        m.blob(translate(*arm.shoulder), (8, 8, 8), "hide", soft=skin)
        m.limb(arm.shoulder, arm.elbow, 6.5, 5, "hide", bulge=1.8, soft=skin)
        m.limb(arm.elbow, arm.hand, 5, 4, "hide", bulge=1.2, soft=skin)
        m.limb(arm.hip, arm.knee, 7.5, 5.5, "hide", bulge=1, soft=skin)
        m.limb(arm.knee, arm.ankle, 5.5, 4.5, "hide", soft=skin)

    # Breastplate around the furnace.
    chest = s.chest
    m.blob(chest @ translate(1, 0, 10), (14.5, 19, 13.5), "iron", square=(0.75, 0.8), detail=28)
    m.blob(chest @ translate(1, 0, -4), (11, 14, 6), "iron", square=(0.8, 0.9))
    m.lathe(chest @ frame(14, 0, 9.5, ry=84), [(0.1, -1), (9, -1), (9, 1.5), (0.1, 1.5)], fire, sharp=60)
    m.ring(chest @ frame(14, 0, 9.5, ry=84), [(8.4, -2), (11.4, -2), (10.6, 2.6), (8.4, 2.6)], trim, detail=8, sharp=30)
    for offset in (-4, 0, 4):
        m.tube([chest @ Vector((16.2, offset, 2)), chest @ Vector((16.2, offset, 16))], 0.8, "dark", detail=6)

    # Belt and tassets.
    m.lathe(s.hips @ translate(0, 0, 6), [(11, -2.5), (13, -2.5), (13, 2.5), (11, 2.5)], trim, squash=1.05)
    for angle in (-75, -35, 0, 35, 75, 130, 180, -130):
        place = s.hips @ rotate(0, 0, angle) @ frame(11.5, 0, 4, ry=-16)
        m.blob(place @ translate(0, 0, -9), (1.8, 6.5, 11), "iron", square=(0.5, 0.6), detail=12)

    cloth = s.hips @ frame(13, 0, 2, ry=-10)
    m.blob(cloth @ translate(0, 0, -11), (1.2, 4.5, 13), "hide", square=(0.4, 0.5), detail=12)

    # Pauldrons, bracers and gauntlets.
    for arm in (s.near, s.far):
        side = arm.side
        up = chest.to_3x3()
        place = translate(*(arm.shoulder + up @ Vector((0, side * 3, 2)))) @ up.to_4x4() @ rotate(side * -22)
        m.blob(place @ translate(0, 0, 2), (12, 11, 8.5), "iron", square=(0.85, 0.9), detail=24)
        m.blob(place @ frame(0, side * 1.5, -5), (10.5, 9.5, 7), "iron", square=(0.85, 0.9), detail=24)
        m.lathe(place @ translate(0, 0, -3), [(10, -1.5), (13, -1.5), (12.6, 1.5), (10, 1.5)], trim, squash=0.95)
        for x in (-5, 4):
            tip = place @ Vector((x, side * 7, 15))
            m.tube([place @ Vector((x * 0.7, side * 3, 7)), tip], [3, 0.3], "horn", detail=8)

        m.lathe(along(arm.elbow, arm.hand), [(5, 5), (7.2, 5), (5.8, 17), (4, 17)], "iron", detail=12)
        m.lathe(along(arm.elbow, arm.hand), [(6, 3.6), (7.8, 3.6), (7.8, 6.4), (6, 6.4)], trim, detail=12)
        m.blob(translate(*arm.hand), (5, 5, 5), "dark", square=(0.8, 0.8))

        # Greaves and boots.
        shin = along(arm.knee, arm.ankle, up=(1, 0, 0))
        m.lathe(shin, [(5, 2), (8, 2), (8.6, 8), (6.5, 19), (5, 19)], "iron", detail=12)
        m.blob(translate(*arm.knee) @ translate(3, 0, 0), (5, 6, 6), trim, square=(0.8, 0.8), detail=14)
        m.blob(arm.foot @ translate(4.5, 0, -1.2), (10.5, 6, 4.6), "iron", square=(0.6, 0.7))
        m.blob(arm.foot @ translate(12.5, 0, -2.2), (3.4, 5, 3), trim, square=(0.7, 0.7), detail=12)

    # Head.
    head = s.head
    m.blob(head @ translate(0, 0, 4), (8, 7.5, 8), "hide", soft=("head", 0.6, 3))
    m.blob(head @ translate(5, 0, -1), (5.5, 5.5, 4.5), "hide", soft=("head", 0.6, 3))
    m.blob(head @ translate(4.5, 0, 7), (5, 7, 2.2), "hide", soft=("head", 0.6, 3))
    for side in (-1, 1):
        m.blob(head @ translate(7.6, side * 3.2, 4), (1.6, 2.0, 1.4), "eye" if pose["fire"] > 0.2 else "dark", detail=10)
        horn(m, head, side, "horn")
        m.tube([head @ Vector((9, side * 3, -3)), head @ Vector((11, side * 3.6, 2))], [1.4, 0.3], "horn", detail=6)

    phase = pose["phase"] * 2 * math.pi
    if crowned:
        ring = head @ translate(-0.5, 0, 9)
        m.lathe(ring, [(6.5, 0), (8, 0), (8.4, 4), (6.5, 4)], "gold")
        for i in range(8):
            place = ring @ rotate(0, 0, i * 45)
            m.tube([place @ Vector((7.6, 0, 3)), place @ Vector((8.8, 0, 10.5))], [2.2, 0.3], "gold", detail=6)
        for i, (x, y) in enumerate(((0, 0), (-3, -3), (2, 3)) if pose["fire"] > 0.5 else ()):
            flame(m, ring @ Vector((x, y, 2)), 15 - abs(x), 7, phase + i * 2, lean=-0.25)

    # The hammer.
    hammer = along(grip, grip + haft, up=(1, 0, 0)) @ rotate(0, 0, pose["roll"])
    end = 40
    m.tube([hammer @ Vector((0, 0, -18)), hammer @ Vector((0, 0, end + 6))], 2.2, "leather", detail=8)
    m.lathe(hammer @ translate(0, 0, -19), [(1, -3), (3.6, -1), (3.6, 1), (1, 3)], trim, detail=8)
    head_place = hammer @ translate(0, 0, end)
    m.blob(head_place, (15, 9, 9), "iron", square=(0.45, 0.45), detail=24)
    for x in (-13, 13):
        m.blob(head_place @ translate(x, 0, 0), (3, 10.5, 10.5), trim, square=(0.35, 0.35), detail=20)
    m.blob(head_place, (10, 9.8, 1.8), fire, square=(0.4, 0.4), detail=16)
    for x in (-5, 5):
        m.blob(head_place @ translate(x, 0, 0), (1.2, 9.8, 4.5), fire, square=(0.4, 0.4), detail=12)
    if crowned and pose["fire"] > 0.5:
        for i, x in enumerate((-9, 0, 9)):
            flame(m, head_place @ Vector((x, 0, 3)), 17, 9, phase + i * 2.1, lean=-0.35)

    m.transformed(fallen(pose))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


MAP_ZOOM = 0.54


def animate():
    a = Animation()
    a.add("STATIC", [STAND])

    # Heavy breathing.
    breath = {**STAND, "root": (0, 0, -4), "bow": 11, "nod": -6, "grip": (21, 31, 42), "near_hand": (12, -30, -10), "phase": 0.5}
    a.add("IDLE1", keys(STAND, (2, breath)), after=(1, 0))
    # Weighs the hammer in the hand.
    lifted = {**STAND, "grip": (22, 31, 55), "haft": (-0.15, 0.22, 0.95), "look": 14, "nod": -8, "root": (0, 0, -2), "phase": 1.0}
    dropped = {**STAND, "grip": (22, 30, 41), "haft": (0.18, 0.18, 0.94), "root": (0, 0, -5), "bow": 11, "phase": 2.0}
    a.add("IDLE2", keys(STAND, (3, lifted), (2, dropped)), after=(0,))

    count = 8
    poses = []
    for i in range(count):
        p = (i + 0.5) / count
        near, far = step(p, 26, 8), step(p + 0.5, 26, 8)
        swing = math.cos(2 * math.pi * p)
        poses.append({
            **STAND, "yaw": -28, "root": (1, 0, -3 - 1.6 * abs(swing)), "lean": 5, "bow": 7, "twist": 5 * swing, "turn": -10 * swing,
            "near_foot": (near[0], -2, near[1], near[1] * 2.5), "far_foot": (far[0], 2, far[1], far[1] * 2.5),
            "near_hand": (6 - 11 * swing, -28, -10 + 2 * abs(swing)),
            "grip": (18 + 3 * swing, 30, 48 + abs(swing)), "haft": (0.12 + 0.08 * swing, 0.15, 0.93), "phase": i / count,
        })
    a.add_walk(poses)

    # The last frame of an attack is the moment when the target gets hit.
    raised = {
        **STAND, "yaw": -34, "both": 1, "root": (-8, 0, -4), "bow": -14, "turn": -22, "nod": 6, "look": 10,
        "near_foot": (-10, -4, 0, 0), "far_foot": (9, 4, 0, 0), "grip": (3, 14, 92), "haft": (-0.75, 0.1, 0.62), "roll": 0, "phase": 0.3,
    }
    for name, haft, grip, bow, z in (
        ("ATTACK1", (0.8, 0, 0.6), (30, 6, 70), 6, -3),
        ("ATTACK2", (0.98, 0, -0.08), (28, 4, 54), 20, -6),
        ("ATTACK3", (0.76, 0, -0.65), (27, 4, 46), 32, -11)):
        hit = {
            **raised, "yaw": -22, "root": (15, 0, z), "lean": 7, "bow": bow, "turn": 12, "nod": -8, "look": 0,
            "near_foot": (-16, -4, 0, 20), "far_foot": (26, 4, 0, 0), "grip": tuple(a + b for a, b in zip(grip, (9, 0, 0))), "haft": haft, "phase": 0.6,
        }
        middle = {**raised, "yaw": -28, "root": (3, 0, -3), "bow": bow / 3, "turn": 0, "grip": (20, 8, 84), "haft": (0.35, 0, 0.93), "phase": 0.45}
        first = keys(STAND, (2, raised))
        if name == "ATTACK1":
            a.add(name, [*first, middle, hit])
            shared = a.sequences[name][:2]
        else:
            a.add(name, [middle, hit], before=shared)
        back = keys(hit, (3, {**STAND, "both": 0}))
        a.add(name + "_END", [{**hit, "root": (15, 0, z - 1), "bow": bow + 3, "phase": 0.75}, *back[:2]], after=(0,))

    hurt = {**STAND, "root": (-6, 0, -5), "bow": -12, "turn": 10, "nod": -14, "look": 14, "grip": (16, 32, 58), "haft": (-0.25, 0.3, 0.9),
            "near_hand": (16, -24, 4), "near_foot": (-2, -5, 0, 0), "far_foot": (-12, 5, 0, 0), "phase": 0.7}
    a.add("WINCE_UP", keys(STAND, (2, hurt)))
    a.add("WINCE_END", keys(hurt, (2, STAND))[:1], after=(0,))

    kneel = {**hurt, "root": (-6, 0, -22), "bow": 16, "nod": 18, "near_foot": (-16, -4, 0, 40), "far_foot": (10, 4, 0, 0), "grip": (22, 30, 30),
             "haft": (0.5, 0.2, 0.8), "near_hand": (18, -22, -8)}
    lie = {**STAND, "yaw": -34, "root": (0, 0, -1), "bow": 0, "nod": -8, "near_foot": (3, -4, 0, 25), "far_foot": (1, 4, 0, 30), "near_hand": (2, -36, 8),
           "grip": (1, 38, 60), "haft": (-0.05, 0.12, 0.98), "fall": -88, "fall_lift": 13, "fall_slide": 46, "fire": 0.0}
    a.add("DEATH", keys(STAND, (1, hurt), (2, kneel), (1, {"root": (-10, 0, -14), "bow": -10, "nod": -20, "fall": -14, "haft": (0.2, 0.3, 0.9), "fire": 0.9, "near_hand": (18, -30, 10)}), (3, lie)))
    return a


def map_poses():
    a = animate()
    breath, lift, hit = (a.sequences[n] for n in ("IDLE1", "IDLE2", "ATTACK2"))
    return [a.poses[i] for i in (0, breath[0], breath[1], lift[1], lift[2], lift[3], hit[-1])]


TIMING = {"move_speed": 620, "idle_priorities": (0.7, 0.3), "idle_delay": 7000}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"tyrant": 0.8, "crowned_tyrant": 0.8}
# Asset name: (the first letters of the animation file, arguments of the model).
VARIANTS = {"tyrant": ("TYRN", {}), "crowned_tyrant": ("CTYR", {"crowned": True})}
