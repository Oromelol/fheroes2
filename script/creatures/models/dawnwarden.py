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

"""Dawnwarden: a winged guardian in white plate with a tower shield and a lantern-headed mace. Level 6 of the angelic Knight."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys
from humanoid import Build, aim, fallen, skeleton
from studio import Model, along, frame, mix, rotate, translate

BUILD = Build(
    hip_height=38, hip_width=6, thigh=20, shin=18, waist=9, chest=18, shoulder_width=13, shoulder_height=16,
    upper_arm=15, forearm=15, neck=(1.5, 0, 24),
)

YAW = -40

STAND = {
    "root": (0, 0, -1), "bow": 0, "turn": 4, "nod": 0, "look": 0,
    "near_foot": (-3, -3, 0, 0), "far_foot": (5, 3, 0, 0),
    "near_hand": (8, -21, -6), "near_elbow": (-1, -0.8, 0), "far_hand": (17, 14, 2), "far_elbow": (-0.4, 1, -0.7),
    "haft": (0.25, -0.35, -0.9), "yaw": YAW, "sway": 0, "fall": 0, "fall_lift": 0, "fall_slide": 0, "lit": 1.0,
    "shield_turn": 12, "shield_lean": 0,
    # Wings: how high they are, how much they are open and how far they are turned back.
    "wing": (62, 0.15, 75), "wing_turn": 30, "wing_lag": 0,
}


def wing(m, chest, side, pose, herald):  # pylint: disable=too-many-locals
    lift, spread, sweep = pose["wing"]
    if side > 0:
        # The far wing would be seen from its edge otherwise.
        sweep -= pose["wing_turn"]
    size = 68 if herald else 61
    axes = chest.to_3x3()
    root = chest @ Vector((-7, side * 4, 14))
    up = axes @ Vector((-0.12, 0, 1)).normalized()

    def direction(angle, t):
        """Also returns the direction to the front of the wing. The tip of a beating wing is late."""
        turned = math.radians(sweep + pose["wing_lag"] * t)
        out = axes @ Vector((-math.sin(turned), side * math.cos(turned), 0))
        angle = math.radians(angle)
        return out * math.cos(angle) + up * math.sin(angle), out.cross(up).normalized() * -side

    elbow = root + direction(lift + 32, 0)[0] * size * 0.34
    wrist = elbow + direction(lift + 6 + 18 * (1 - spread), 0.6)[0] * size * 0.32 * (0.55 + 0.45 * spread)

    count = 12
    for row, (length_scale, width, depth) in enumerate(((1.0, 3.9, 0.0), (0.58, 4.1, 1.6), (0.3, 4.1, 3.0))):
        for i in range(count):
            t = i / (count - 1)
            base = root.lerp(elbow, t / 0.45) if t < 0.45 else elbow.lerp(wrist, (t - 0.45) / 0.55)
            ray, normal = direction(-84 + (lift + 78) * spread * t**1.25, t)
            length = size * (0.42 + 0.5 * t - 0.1 * t**6) * length_scale
            shift = normal * (depth + i * 0.25)
            place = along(base + shift, base + shift + ray, up=normal)
            tip = "gilded" if herald and row == 0 else "feather"
            m.blob(place @ translate(0, 0, length * 0.48), (0.9, width * (0.8 + 0.3 * t), length * 0.54), tip, detail=12)
    normal = direction(0, 0.3)[1]
    m.tube([root + normal * 3, elbow + normal * 4, wrist + normal * 3.5], [3.6, 3.4, 2.4], "feather", sharp=180)
    m.blob(translate(*(elbow + normal * 4.5)), (3, 3, 3), "gold", detail=10)


def lantern_mace(m, hand, haft, herald, lit):
    haft = Vector(haft).normalized()
    place = along(hand, hand + haft, up=(1, 0, 0))
    m.tube([place @ Vector((0, 0, -9)), place @ Vector((0, 0, 17))], 1.3, "gold", detail=8)
    lamp = place @ translate(0, 0, 22)
    m.lathe(lamp, [(1.5, -6), (4.6, -4.5), (4.6, -3.2), (1, -3.2)], "steel", detail=6)
    m.blob(lamp, (3.6, 3.6, 4.2), "holy" if lit > 0.3 else "dark", detail=12)
    for i in range(6):
        flange = lamp @ rotate(0, 0, 60 * i)
        m.tube([flange @ Vector((4, 0, -4)), flange @ Vector((6.4, 0, 0)), flange @ Vector((3.6, 0, 5))], 0.8, "gold", detail=6)
    m.lathe(lamp, [(1, 3.6), (4.8, 3.8), (3.2, 6), (1, 8.5), (0.2, 11)], "gold" if herald else "steel", detail=8)


def shield(m, chest, hand, pose, herald):
    place = translate(*hand) @ chest.to_3x3().to_4x4() @ rotate(0, pose["shield_lean"], pose["shield_turn"] - 90)
    # The plate frame looks along -Y, so it has to be turned to look forward.
    place = place @ rotate(0, 0, 180) @ translate(0, -3, -3)
    outline = [(-10, 17), (0, 20), (10, 17), (11.5, 2), (8, -14), (0, -23), (-8, -14), (-11.5, 2)]
    m.plate(place, outline, 2.4, "gold", bulge=2)
    inner = [(x * 0.8, z * 0.86) for x, z in outline]
    m.plate(place @ translate(0, -1.6, 0), inner, 2.0, "white" if herald else "blue", bulge=2.5)
    sun = place @ translate(0, -5.2, 1)
    m.blob(sun, (4, 1.4, 4), "gold", detail=14)
    for i in range(8):
        ray = sun @ rotate(0, i * 45, 0)
        m.tube([ray @ Vector((0, 0, 3)), ray @ Vector((0, 0, 8.5 if i % 2 == 0 else 6.5))], [1.3, 0.2], "gold", detail=6)


def model(pose, herald=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    chest, up = s.chest, s.chest.to_3x3().to_4x4()

    for arm in (s.near, s.far):
        wing(m, chest, arm.side, pose, herald)

    # Torso.
    m.blob(chest @ translate(0.5, 0, 8), (9, 11.5, 10.5), "white", square=(0.85, 0.9), detail=26)
    m.blob(chest @ translate(0, 0, -3), (6.5, 8.5, 6), "steel", square=(0.9, 0.9))
    m.lathe(chest @ translate(0.5, 0, 16.5), [(3, -1), (7, -1), (5.5, 2.5), (3, 2.5)], "gold", squash=1.1, detail=14)
    m.blob(chest @ translate(9, 0, 9), (1.6, 3, 4.5), "gold", detail=10)
    m.lathe(s.hips @ translate(0, 0, 4.5), [(6, -1.6), (8, -1.6), (8, 1.6), (6, 1.6)], "gold", squash=1.1)

    # Long blue tabard under white tassets.
    for angle in range(-160, 181, 20):
        front = abs(angle) < 30 or abs(angle) > 150
        sway = pose["sway"] * (1 if abs(angle) < 90 else 1.6)
        place = s.hips @ rotate(0, 0, angle) @ frame(7, 0, 4, ry=-12)
        length = 11 if front else 8
        m.blob(place @ rotate(0, sway * math.cos(math.radians(angle))) @ translate(0, 0, -length), (1.2, 2.9, length), "blue", square=(0.6, 0.6), detail=10)
    for angle in (-90, -50, 50, 90, 130, -130):
        place = s.hips @ rotate(0, 0, angle) @ frame(8.4, 0, 4, ry=-20)
        m.blob(place @ translate(0, 0, -5), (1.4, 4.2, 6), "white", square=(0.6, 0.6), detail=12)

    for arm in (s.near, s.far):
        side = arm.side
        m.limb(arm.shoulder, arm.elbow, 4.2, 3.6, "steel")
        m.lathe(along(arm.elbow, arm.hand), [(3, 1), (4.6, 1), (3.8, 13), (2.6, 13)], "white", detail=12)
        m.blob(translate(*arm.elbow), (4, 4, 4), "gold", detail=12)
        m.blob(translate(*arm.hand), (3.4, 3.4, 3.4), "steel", detail=12)
        place = translate(*(arm.shoulder + up.to_3x3() @ Vector((0, side * 2, 1)))) @ up @ rotate(side * -25)
        m.blob(place @ translate(0, 0, 0.5), (7.6, 7, 6), "white", square=(0.9, 0.95), detail=20)
        m.ring(place @ translate(0, 0, -2.5), [(6.6, -1), (8.4, -1), (8.2, 1), (6.6, 1)], "gold", squash=0.93)

        m.limb(arm.hip, arm.knee, 5.2, 4.2, "steel")
        shin = along(arm.knee, arm.ankle, up=(1, 0, 0))
        m.lathe(shin, [(3, 0), (5.2, 0), (5.4, 6), (3.8, 17), (3, 17)], "white", detail=12)
        m.blob(translate(*arm.knee) @ translate(2, 0, 0), (3.4, 4, 4.4), "gold", detail=12)
        m.blob(arm.foot @ translate(3, 0, -1.8), (7.2, 3.8, 3.2), "white", square=(0.7, 0.7), detail=16)

    # Closed helm.
    head = s.head
    m.blob(head @ translate(0, 0, 2.5), (6.2, 5.6, 7.4), "white", square=(0.8, 0.9), detail=24)
    m.blob(head @ translate(4.9, 0, 3.4), (1.8, 4.6, 1.0), "holy" if pose["lit"] > 0.3 else "dark", square=(0.5, 0.6), detail=12)
    m.blob(head @ translate(5.4, 0, -0.6), (1.6, 0.9, 3.8), "dark", square=(0.6, 0.6), detail=10)
    m.tube([head @ Vector((5.6, 0, 6)), head @ Vector((1, 0, 10.4)), head @ Vector((-5.4, 0, 7))], [1, 1.6, 1], "gold", detail=8)
    if herald:
        # A sun behind the helm.
        halo = head @ frame(-5, 0, 6, ry=82)
        m.ring(halo, [(10, -1), (13, -1), (13, 1), (10, 1)], "holy" if pose["lit"] > 0.3 else "gold", detail=28)
        for i in range(8):
            ray = halo @ rotate(0, 0, i * 45)
            m.tube([ray @ Vector((12, 0, 0)), ray @ Vector((21, 0, 0))], [2.2, 0.2], "gold", detail=6)
    else:
        for side in (-1, 1):
            m.plate(head @ frame(-1, side * 5.4, 6, ry=-30, rz=side * 14), [(-1.5, -3), (2.5, -1), (-1, 9), (-4, 5)], 1.0, "gold")

    lantern_mace(m, s.near.hand, chest.to_3x3() @ Vector(pose["haft"]), herald, pose["lit"])
    shield(m, chest, s.far.hand, pose, herald)

    m.transformed(fallen(pose))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


MAP_ZOOM = 0.52


def animate():
    a = Animation()
    a.add("STATIC", [STAND])

    # Settles the wings.
    open_wings = {**STAND, "wing": (50, 0.55, 45), "root": (0, 0, 0), "nod": -4, "sway": 4}
    a.add("IDLE1", keys(STAND, (3, open_wings), (2, {"wing": (58, 0.3, 65), "root": (0, 0, -2), "nod": 2, "sway": -3})), after=(0,))
    # Raises the lantern to look around.
    light = {**STAND, "near_hand": (9, -27, 14), "haft": (0.2, -0.45, 0.85), "look": -18, "nod": -4, "wing": (60, 0.25, 68), "near_elbow": (-0.6, -1, -0.6)}
    a.add("IDLE2", keys(STAND, (3, light)))
    look = keys(light, (2, {"look": 14}))
    a.add("IDLE2", look, before=a.sequences["IDLE2"], after=(*a.sequences["IDLE2"][::-1], 0))

    # Flying: the body is stretched forward behind the lantern, legs trail. The game moves the creature, so it stays in place.
    fly = {
        **STAND, "yaw": -24, "root": (-2, 0, 22), "lean": 56, "bow": 4, "nod": -48, "near_foot": (-32, 0, 35, 68), "far_foot": (-29, 0, 31, 60),
        "near_hand": (11, -15, 37), "near_elbow": (0.6, -1, 0), "haft": (0.12, -0.05, 1), "far_hand": (17, 9, 6), "shield_lean": -20, "sway": 16, "wing_turn": 0,
    }

    def beat(t):
        """Wings are at the lowest point for t = 0. The body goes up while they go down."""
        angle = 2 * math.pi * t
        return {
            **fly, "root": (-2, 0, 22 + 5 * math.cos(angle + 0.5)), "wing": (22 + 4 * math.sin(angle), 0.96 - 0.12 * math.sin(angle), 18 - 52 * math.cos(angle)),
            "wing_lag": -30 * math.sin(angle), "lean": 56 - 3 * math.cos(angle), "sway": 16 + 5 * math.sin(angle),
            "near_foot": (-32, 0, 35 + 3 * math.sin(angle), 68), "far_foot": (-29, 0, 31 - 3 * math.sin(angle), 60),
        }

    crouch = {**STAND, "root": (0, 0, -10), "bow": 18, "wing": (52, 0.95, 40), "wing_turn": 30, "near_foot": (-8, -3, 0, 8), "yaw": -32}
    leap = {
        **mix(crouch, beat(0.8), 0.5), "root": (0, 0, 8), "lean": 26, "nod": -26, "near_foot": (-16, 0, 6, 40), "far_foot": (-6, 0, 10, 30), "wing": (30, 1.0, 20),
        "near_hand": (18, -20, 14), "haft": (0.6, -0.3, 0.6), "wing_turn": 10,
    }
    a.add("MOVE_START", [crouch, leap, {**beat(0.92), "root": (-2, 0, 17), "lean": 44, "nod": -40}])
    a.add("MOVE_MAIN", [beat(i / 12) for i in range(12)])
    brake = {**leap, "lean": 2, "bow": -4, "nod": -6, "near_foot": (4, 0, 8, -10), "far_foot": (14, 0, 12, -14), "wing_turn": 20}
    a.add("MOVE_STOP", [{**brake, "root": (-2, 0, 18), "lean": 34, "nod": -32, "near_foot": (-16, 0, 18, 40), "far_foot": (-8, 0, 18, 24), "wing": (28, 1.0, -8), "wing_turn": 8}, {**brake, "wing": (44, 1.0, 40)}, {**crouch, "root": (0, 0, -7), "wing": (40, 0.85, 34)}])

    # The mace goes far back, makes a wide arc at the side without the shield, and the whole body follows it.
    raised = {
        **STAND, "yaw": -34, "root": (-9, 0, -5), "bow": -12, "turn": -42, "look": 38, "nod": 6,
        "near_hand": aim(-42, -20, -25, 31), "near_elbow": aim(-42, -0.6, -1, -0.2), "haft": aim(-42, -0.75, -0.2, 0.65),
        "far_hand": aim(-42, 19, 10, 6), "shield_turn": 40, "near_foot": (-12, -3, 0, 0), "far_foot": (6, 3, 4, -12), "wing": (50, 0.95, 40),
    }
    first = None
    for name, hand, haft, arc, bow, z, wings in (
        ("ATTACK1", (31, -12, 33), (0.8, -0.1, 0.62), (8, -34, 6), 0, 0, 18),
        ("ATTACK2", (34, -13, 19), (1, -0.12, -0.05), (4, -30, 38), 14, -6, 12),
        ("ATTACK3", (32, -13, 8), (0.8, -0.1, -0.6), (8, -26, 42), 26, -9, 26)):
        hit = {
            **raised, "yaw": -14, "root": (14, 0, z), "bow": bow, "turn": 42, "look": -36, "nod": -bow / 2, "near_hand": aim(42, *hand), "haft": aim(42, *haft),
            "near_elbow": aim(42, -0.2, -1, -0.5), "near_foot": (-22, -3, 0, 32), "far_foot": (23, 3, 0, 0), "far_hand": aim(42, 3, 19, 4), "shield_turn": -10,
            "wing": (wings, 1.0, 30), "wing_turn": 20, "sway": -10,
        }
        middle = {
            **raised, "yaw": -24, "root": (4, 0, -3), "bow": bow / 2, "turn": 0, "look": 0, "near_hand": arc, "near_elbow": (-0.3, -0.6, -1),
            "haft": (0.25, -0.6, -0.7) if name == "ATTACK1" else (0.1, -0.45, 0.9), "far_hand": (13, 17, 5), "far_foot": (18, 3, 5, -10), "near_foot": (-16, -3, 0, 14), "wing": (36, 1.0, 36),
        }
        start = keys(STAND, (2, raised))
        if first is None:
            a.add(name, [*start, middle, hit])
            first = a.sequences[name][:2]
        else:
            a.add(name, [middle, hit], before=first)
        # The strike is held for a moment before stepping back.
        held = {**hit, "root": (15, 0, z - 1), "bow": bow + 3, "wing": (wings - 6, 1.0, 24)}
        a.add(name + "_END", [held, *keys(hit, (3, STAND))[:2]], after=(0,))

    hurt = {**STAND, "root": (-6, 0, -4), "bow": -12, "nod": -12, "look": 16, "turn": 12, "wing": (12, 0.45, 40), "near_hand": (12, -20, 4), "haft": (0.7, -0.3, 0.3),
            "far_foot": (-6, 3, 0, 0), "shield_lean": -10, "sway": 8}
    a.add("WINCE_UP", keys(STAND, (2, hurt)))
    a.add("WINCE_END", keys(hurt, (2, STAND))[:1], after=(0,))

    kneel = {**hurt, "root": (-4, 0, -19), "bow": 20, "nod": 26, "near_foot": (-16, -3, 0, 45), "far_foot": (8, 3, 0, 0), "wing": (-6, 0.6, 30), "near_hand": (14, -16, -10),
             "haft": (0.6, -0.2, -0.6), "shield_lean": 6}
    lie = {**STAND, "yaw": -26, "root": (0, 0, -1), "nod": -4, "near_foot": (2, -4, 0, 25), "far_foot": (1, 4, 0, 30), "near_hand": (1, -27, 4), "haft": (0, -0.35, 0.9),
           "far_hand": (15, 6, 0), "shield_turn": 40, "wing": (10, 0.9, 4), "wing_turn": 0, "fall": -88, "fall_lift": 9, "fall_slide": 38, "lit": 0.0}
    a.add("DEATH", keys(STAND, (1, hurt), (2, kneel), (1, {"root": (-8, 0, -12), "bow": -8, "nod": -20, "fall": -16, "near_hand": (12, -26, 12), "wing": (30, 0.8, 24), "lit": 0.8}), (3, lie)))
    return a


def map_poses():
    a = animate()
    wings, light, hit = (a.sequences[n] for n in ("IDLE1", "IDLE2", "ATTACK2"))
    return [a.poses[i] for i in (0, wings[1], wings[2], light[1], light[2], light[3], hit[-1])]


TIMING = {"move_speed": 200, "idle_priorities": (0.6, 0.4), "idle_delay": 7000, "flight_speed": 90}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"dawnwarden": 0.92, "dawn_herald": 0.92}
# Asset name: (the first letters of the animation file, arguments of the model).
VARIANTS = {"dawnwarden": ("DWRD", {}), "dawn_herald": ("DHLD", {"herald": True})}
