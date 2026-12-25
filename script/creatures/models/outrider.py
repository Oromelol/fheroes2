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

"""Outrider: a light rider with a short bow. A level 2 shooter of the Duskmarch, takes two cells."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import Animation, keys
from horse import HORSE_STAND, gallop, horse
from humanoid import Build, aim, skeleton
from studio import Model, along, frame, mix, rotate, translate

BUILD = Build(
    hip_height=0, hip_width=5, thigh=14, shin=13, waist=6, chest=12, shoulder_width=8, shoulder_height=11,
    upper_arm=10.5, forearm=11, neck=(1.5, 0, 16.5),
)

CENTER = 22

STAND = {
    **HORSE_STAND,
    "bow_lean": 6, "turn": 0, "nod": 0, "look": -18, "ride": 0,
    "near_hand": (10, -9, -4), "near_elbow": (-1, -0.8, -0.3), "far_hand": (14, 9, 0), "far_elbow": (-0.5, 1, -0.5),
    "bow": (0.25, 0.2, 1.0),  # direction from the lower end of the bow to the upper one
    "draw": 0.0, "arrow": 0.0, "knife": 0.0, "blade": (0.5, 0, 0.8), "flutter": 0.0, "wind": 0.5,
    "yaw": -22, "topple": 0, "topple_lift": 0, "topple_shift": 0,
}


def model(pose, far=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    trim, coat, mane = ("gold", "raven", "bone") if far else ("steel", "bay", "mane")
    tunic, cloak = ("steel", "crimson") if far else ("ochre", "violet")

    saddle, stirrups = horse(m, pose, cloth="crimson" if far else "violet", trim=trim, armor=None, coat=coat, mane=mane, blanket=True)
    rider = {
        "root": tuple(saddle.translation), "bow": pose["bow_lean"], "turn": pose["turn"], "nod": pose["nod"], "look": pose["look"], "lean": pose["ride"],
        "near_hand": pose["near_hand"], "far_hand": pose["far_hand"], "near_elbow": pose["near_elbow"], "far_elbow": pose["far_elbow"],
        "near_foot": (stirrups[0].x, stirrups[0].y + 7, stirrups[0].z - 5, 0), "far_foot": (stirrups[1].x, stirrups[1].y - 7, stirrups[1].z - 5, 0),
    }
    s = skeleton(BUILD, rider)
    chest, axes = s.chest, s.chest.to_3x3()

    m.blob(chest @ translate(0, 0, 5), (5.6, 7.6, 8.6), tunic, square=(0.9, 0.9), detail=18)
    m.blob(s.hips @ translate(0, 0, 0), (6.4, 7.0, 5.4), "leather", detail=16)
    m.lathe(s.hips @ translate(0, 0, 3.6), [(5, -1.2), (6.8, -1.2), (6.8, 1.2), (5, 1.2)], "leather" if not far else "gold", detail=16)
    if far:
        for z in (2, 6, 10):
            m.ring(chest @ translate(0, 0, z), [(5.2, -0.6), (6.9, -0.6), (6.9, 0.6), (5.2, 0.6)], "gold", squash=1.12, detail=16)
    # A quiver with arrows.
    quiver = chest @ frame(-6.5, -5, 3, rx=-24, ry=-12)
    m.lathe(quiver, [(2.2, -8), (3.0, -7), (3.3, 7), (2, 7)], "leather", detail=10)
    m.ring(quiver @ translate(0, 0, 6), [(2.4, -0.9), (3.8, -0.9), (3.8, 0.9), (2.4, 0.9)], trim, detail=10)
    for i, (x, y) in enumerate(((-1, 1), (1, 0.6), (0, -1.2), (1.4, -1.4))):
        m.tube([quiver @ Vector((x, y, 5)), quiver @ Vector((x * 1.4, y * 1.4, 12 + i % 2))], [0.6, 1.5], "feather" if not far else "gold", detail=5)

    # A cloak blown back by the ride.
    points = np.zeros((9, 9, 3))
    wind = pose["wind"]
    for i in range(9):
        t = i / 8
        for j in range(9):
            u = j / 4 - 1
            wave = math.sin(pose["flutter"] * 2 * math.pi - t * 5 + u) * 2.4 * t
            local = Vector((-5.0 - 2 * (1 - u * u) - (17 * wind) * t**1.3 + wave * 0.3, u * (6 + 4 * t) + wave * 0.5, 12.5 - (21 - 9 * wind) * t + wave * wind))
            points[i, j] = chest @ local
    m.sheet(points, cloak)
    m.lathe(chest @ translate(0, 0, 11), [(8.6, -3.4), (7.4, -0.6), (4.4, 2.2), (2, 2.6)], cloak, squash=1.12, sharp=180, detail=18)

    # The head in a pointed hood.
    head = s.head
    m.blob(head @ translate(1.2, 0, 0.5), (4.2, 4.0, 5), "skin" if not far else "steel", detail=14)
    if far:
        m.blob(head @ translate(4.6, 0, 1.4), (1.2, 2.8, 0.9), "dark", detail=8)
    else:
        m.blob(head @ translate(3.6, 0, -2.0), (2.4, 3.6, 3), cloak, detail=12)  # a scarf
        for side in (-1, 1):
            m.blob(head @ translate(4.8, side * 1.7, 1.8), (0.8, 0.9, 0.8), "dark", detail=8)
    hood = []
    for i in range(9):
        t = i / 8
        radius = 2.0 + 4.7 * math.sin(math.pi * min(t * 0.66, 0.5))
        hood.append([tuple(head @ Vector((-7 + 10.6 * t + (1.5 * math.sin(a) if t > 0.7 else 0) * (t - 0.7) * 3, radius * 0.95 * math.cos(a), radius * 1.08 * math.sin(a) + 1.4 + 2.2 * (1 - t) * (math.sin(a) > 0)))) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)])
    m.grid(np.array(hood), cloak, sharp=180)
    if far:
        m.tube([head @ Vector(p) for p in ((2.5, -4.6, 4.5), (-3, -5.6, 8), (-10 - 3 * wind, -5.6, 8.5), (-15 - 5 * wind, -5, 4))], [0.8, 1.9, 2.0, 0.3], "gold", sharp=180, detail=7, flat=0.7)
    else:
        m.tube([head @ Vector((-5, 0, 4.6)), head @ Vector((-9.5, 0, 4)), head @ Vector((-13, 0, 0))], [3.1, 2.0, 0.3], cloak, sharp=180, detail=8)

    for arm in (s.near, s.far):
        m.limb(arm.shoulder, arm.elbow, 3.4, 3.0, tunic if far else "leather")
        m.lathe(along(arm.elbow, arm.hand), [(2, 0), (3.2, 0), (2.9, 8), (2, 8)], trim if far else "leather", detail=10)
        m.blob(translate(*arm.hand), (2.5, 2.5, 2.5), "leather" if far else "skin", detail=10)
        m.limb(arm.hip, arm.knee, 4.2, 3.4, "leather")
        m.limb(arm.knee, arm.ankle, 3.3, 2.7, "dark")
        m.blob(arm.foot @ translate(2.2, 0, -1.6), (5, 2.6, 2.4), "dark", detail=12)

    # The bow is in the far hand.
    grip = s.far.hand
    upright = (axes @ Vector(pose["bow"])).normalized()
    forward = axes @ Vector((1, 0, 0))
    forward = (forward - upright * forward.dot(upright)).normalized()
    size = 1.18 if far else 1.0
    limbs = [grip + upright * (z * size) + forward * (x * size) for z, x in ((-19, -5), (-15, -5.4), (-8, 0.2), (0, 0.8), (8, 0.2), (15, -5.4), (19, -5))]
    m.tube(limbs, [0.7, 1.3, 1.9, 1.6, 1.9, 1.3, 0.7], "gold" if far else "leather", detail=7)
    middle = (limbs[0] + limbs[-1]) / 2
    pull = middle.lerp(s.near.hand, pose["draw"])
    m.tube([limbs[0], pull], 0.45, "bone", detail=4)
    m.tube([pull, limbs[-1]], 0.45, "bone", detail=4)
    if pose["arrow"] > 0.5:
        line = (grip - pull).normalized() if pose["draw"] > 0.2 else forward
        arrow(m, pull, line, far, 27)

    if pose["knife"] > 0.5:
        blade = along(s.near.hand, s.near.hand + axes @ Vector(pose["blade"]))
        m.tube([blade @ Vector((-3.4, 0, 2.4)), blade @ Vector((3.4, 0, 2.4))], 1.0, trim, detail=6)
        m.blob(blade @ translate(0, 0, 15.5), (2.5, 0.9, 14), "white", square=(0.7, 0.5), detail=12)

    m.transformed(frame(0, pose["topple_shift"], pose["topple_lift"], rx=pose["topple"]))
    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(translate(CENTER, 0, 0))
    return m


def arrow(m, start, direction, far, length):
    place = along(start, start + direction)
    m.tube([place @ Vector((0, 0, 0)), place @ Vector((0, 0, length))], 0.85, "gold" if far else "bone", detail=6)
    m.lathe(place @ translate(0, 0, length - 1), [(0.8, 0), (2.4, 1), (0.1, 7)], "steel", detail=6, sharp=30)
    for i in range(3):
        fin = place @ rotate(0, 0, 120 * i + 30)
        m.plate(fin, [(0.5, 0), (3.0, -1.5), (3.0, 5), (0.5, 8)], 0.8, "crimson" if far else "feather")


MISSILE_ANGLES = (90, 50, 25, 0, -25, -50, -90)


def missile(angle, far=False):
    m = Model()
    arrow(m, Vector((-24, 0, 0)), Vector((1, 0, 0)), far, 25)
    m.transformed(rotate(0, -angle, 0))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "flutter": i / 6, "tail": 0.3 * math.sin(i * math.pi / 3), "neck": 6 * math.sin(i * math.pi / 6), "look": -18 - 6 * math.sin(i * math.pi / 6)} for i in range(1, 6)], after=(0,))
    paw = [{**STAND, "front_far": f, "neck": n, "head": h, "tail": 0.25 * (i % 2), "look": look, "flutter": i / 6}
           for i, (f, n, h, look) in enumerate((((14, 12), 4, 6, 10), ((16, 5), 9, 10, 30), ((2, 1), 14, 12, 34), ((13, 11), 9, 8, 20), ((10, 4), 3, 2, 0)))]
    a.add("IDLE2", paw, after=(0,))

    ride = {**STAND, "yaw": -18, "bow_lean": 24, "ride": 6, "nod": -18, "wind": 1.4, "near_hand": (13, -8, -2), "far_hand": (13, 11, -2), "bow": (0.75, 0.2, 0.6)}
    a.add_walk([{**ride, **gallop(i / 8), "flutter": i / 8} for i in range(8)])

    # Close combat: the horse rears and kicks, and the rider strikes with a sword.
    ready = {
        **STAND, "body": (-10, 0, 0), "pitch": -14, "neck": -8, "head": 8, "front_near": (6, 10), "front_far": (12, 18), "back_near": (6, 0), "back_far": (13, 0), "knife": 1.0, "wind": 0.9,
        "bow_lean": -2, "turn": -24, "look": 16, "near_hand": aim(-24, -8, -15, 20), "blade": aim(-24, -0.5, -0.2, 0.85), "far_hand": aim(-24, 11, 12, -4), "flutter": 0.3, "tail": 0.5,
    }
    hit = {"body": (9, 0, 0), "neck": 6, "head": 4, "turn": 26, "look": -26, "back_near": (-14, 0), "back_far": (-8, 0), "wind": 1.5, "flutter": 0.8, "far_hand": aim(26, 6, 13, -4), "tail": 0.9}
    a.add_attack(STAND, ready, [
        {**hit, "pitch": -20, "front_near": (15, 24), "front_far": (20, 30), "bow_lean": 14, "near_hand": aim(26, 20, -12, 23), "blade": aim(26, 0.8, -0.3, 0.75)},
        {**hit, "neck": 22, "head": 0, "pitch": -8, "front_near": (15, 12), "front_far": (20, 17), "bow_lean": 24, "near_hand": aim(26, 22, -10, 20), "blade": aim(26, 1, -0.3, 0.42)},
        {**hit, "pitch": 2, "front_near": (9, 4), "front_far": (14, 9), "bow_lean": 36, "near_hand": aim(26, 19, -11, -1), "blade": aim(26, 0.8, 0, -0.6)}], back=3)

    # Shooting: turned in the saddle, the bow is drawn to the cheek.
    aiming = {
        **STAND, "yaw": -20, "turn": -52, "look": 46, "bow_lean": 0, "draw": 1.0, "arrow": 1.0, "neck": 6, "tail": 0.1,
        "far_hand": aim(-52, 25, 4, 13), "near_hand": aim(-52, 0, -6, 14), "near_elbow": aim(-52, -1, -0.6, 0.2), "far_elbow": aim(-52, 0, 1, -0.6), "bow": aim(-52, 0.05, -0.2, 1),
    }
    first = None
    for number, (hand, lean, bow) in enumerate((((21, 4, 25), -14, (-0.5, -0.2, 0.86)), ((25, 4, 13), 0, (0.05, -0.2, 1)), ((22, 4, 2), 14, (0.5, -0.2, 0.86))), 1):
        drawn = {**aiming, "far_hand": aim(-52, *hand), "bow_lean": lean, "bow": aim(-52, *bow), "near_hand": aim(-52, 0, -6, 14)}
        loose = {**drawn, "draw": 0.0, "arrow": 0.0, "near_hand": aim(-52, -7, -11, 15), "flutter": 0.5}
        half = {**mix(STAND, drawn, 0.6), "draw": 0.0, "arrow": 1.0, "near_hand": aim(-52, 13, -2, 12), "turn": -52, "far_hand": aim(-52, *hand)}
        if first is None:
            a.add("SHOOT1", [keys(STAND, (2, half))[0], half, drawn, loose])
            first = a.sequences["SHOOT1"][:1]
        else:
            a.add(f"SHOOT{number}", [half, drawn, loose], before=first)
        a.add(f"SHOOT{number}_END", keys(loose, (3, STAND))[:2], after=(0,))

    hurt = {**STAND, "body": (-5, 0, 0), "pitch": -9, "neck": -16, "head": 14, "bow_lean": -16, "nod": -12, "front_near": (4, 7), "front_far": (10, 14), "flutter": 0.4, "tail": 0.6, "far_hand": (10, 15, 10)}
    a.add_wince(STAND, hurt)
    sink = {**STAND, "body": (0, 0, -13), "pitch": 12, "neck": 26, "head": 10, "bow_lean": 26, "nod": 24, "front_near": (-10, 0), "front_far": (-6, 0), "back_near": (6, 0), "back_far": (9, 0), "wind": 0.2}
    lie = {**sink, "body": (0, 0, -8), "pitch": 0, "neck": 34, "head": 0, "bow_lean": 6, "nod": 10, "topple": 76, "topple_lift": 9, "topple_shift": 34, "front_near": (8, 6), "front_far": (12, 12),
           "back_near": (-4, 4), "back_far": (2, 10), "wind": 0.1, "tail": 0.1}
    a.add("DEATH", keys(STAND, (1, hurt), (3, sink), (3, lie)))
    return a


def map_poses():
    a = animate()
    return [*(a.poses[i] for i in (0, *a.sequences["IDLE1"][:5])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.52
TIMING = {
    "move_speed": 280, "idle_priorities": (0.6, 0.4), "idle_delay": 3500, "shoot_speed": 440,
    "missile_offsets": ((48, -86), (56, -68), (48, -52)), "missile_angles": MISSILE_ANGLES,
}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"outrider": 0.9, "far_outrider": 0.9}
VARIANTS = {"outrider": ("OUTR", {}), "far_outrider": ("FOUT", {"far": True})}
