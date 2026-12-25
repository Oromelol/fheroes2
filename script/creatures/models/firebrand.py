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

"""Firebrand: a pillar of flame wearing an iron lantern for a head. A level 4 shooter of the Fourfold."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

from animation import Animation, keys
from studio import Model, along, frame, rotate, translate

YAW = -48

STAND = {
    "phase": 0.0,  # of the flames, from 0 to 1
    "root": (0, 0, 0),
    "height": 45,  # of the pillar
    "lean": (2, 0),  # how far the top is moved forward and aside
    "size": 1.0,  # of the flames
    "tilt": 0,  # of the lantern
    "turn": -14,
    "near_hand": (8, -27, 30), "far_hand": (10, 25, 36),
    "yaw": YAW, "head_drop": 0.0,  # how far the lantern has fallen, from 0 to 1
    "ball": 0.0,  # size of the fire ball in the near hand
    "lit": 1.0,  # the lantern goes out when the creature dies
}


def wave(phase, *shift):
    """Smooth and cyclic noise."""
    return math.sin(2 * math.pi * phase + shift[0]) * 0.6 + math.sin(4 * math.pi * phase + shift[0] * 2.3 + 1) * 0.4


def tongue(m, base, direction, height, width, phase, seed, material, heat=(0.88, 0.8, 0.55, 0.32, 0.1), straight=False):
    """A tongue of flame which curls while it goes up."""
    base, direction = Vector(base), Vector(direction)
    side = Vector((-direction.z, 0.3, direction.x)).normalized()
    path = []
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        curl = math.sin(seed + t * 4.5 - phase * 2 * math.pi) * width * 0.42 * t
        path.append(base + direction * (height * t) + Vector((0, 0, 0 if straight else height * 0.55 * t * t)) + side * curl)
    m.tube(path, [width * 0.42, width * 0.6, width * 0.48, width * 0.26, 0.15], material, sharp=180, detail=10, heat=heat)


def model(pose, white=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    core, edge = ("white fire", "blue flame") if white else ("fire", "flame")
    metal, trim = ("gold", "steel") if white else ("black iron", "iron")
    phase, height, size = pose["phase"], pose["height"], pose["size"]
    root = Vector(pose["root"])

    def axis(t):
        """The line in the middle of the pillar."""
        lx, ly = pose["lean"]
        sway = 1.6 * math.sin(2 * math.pi * phase + t * 3) * t * (1 - t) * 4
        return root + Vector((lx * t * t + sway, ly * t * t, height * t))

    # The pillar: wide at the ground, thin at the waist, wide at the shoulders.
    if size > 0.05:
        rows = []
        angles = np.linspace(0, 2 * math.pi, 28, endpoint=False)
        for t in np.linspace(0, 1, 18):
            radius = 8 * (1 - t) ** 3 + 4.4 + 4.6 * math.exp(-(((t - 0.78) / 0.2) ** 2))
            radius *= min(1, (1.04 - t) * 6) * size
            # Ribs of flame twist around the pillar.
            ribs = 1 + 0.3 * np.sin(angles * 4 + t * 7 - phase * 2 * math.pi) + 0.08 * np.sin(angles * 7 - t * 5 + 1)
            center = axis(t)
            rows.append(np.stack([center.x + radius * ribs * np.cos(angles), center.y + radius * ribs * np.sin(angles), np.full(28, center.z + 1)], axis=-1))
        m.grid(np.array(rows), core, caps=True, sharp=180, heat=np.interp(np.linspace(0, 1, 18), (0, 0.25, 0.7, 1), (0.45, 0.85, 1.05, 0.9)))

        # Tongues around it: a hot base, and a tip which cools down. They rise in three rows, the upper ones only behind the lantern.
        for count, first, start, distance, length, width, outwards in (
            (9, 5, 0.0, 9, 23, 8.5, 0.62), (7, 25, 0.27, 4.5, 23, 7.5, 0.55), (4, 105, 0.66, 6.0, 25, 7.5, 0.6)):
            for i in range(count):
                angle = math.radians(first + i * (360 / count if count > 4 else 50))
                pulse = 1 + 0.3 * wave(phase, i * 1.9 + first)
                out = Vector((math.cos(angle), math.sin(angle), 0))
                center = axis(start + 0.04 * (i % 2)) + out * (distance * size)
                direction = (out * outwards + Vector((-0.12, 0, 1))).normalized()
                tongue(m, center, direction, length * pulse * size, width * size, phase, i * 1.3 + first, core)

    # Arms of flame in iron shackles.
    for name, side in (("near_hand", -1), ("far_hand", 1)):
        if size < 0.4:
            break
        shoulder = axis(0.8) + Vector((0, side * 8, 0))
        hand = root + Vector(pose[name])
        middle = shoulder.lerp(hand, 0.55) + Vector((-2, side * 3, -4))
        m.tube([shoulder, middle, hand], [5, 4, 3.2], core, sharp=180, heat=(0.75, 0.6, 0.8))
        m.ring(along(shoulder.lerp(middle, 0.95), hand), [(3, 2), (5.2, 2), (5.2, 6.5), (3, 6.5)], metal, detail=12)
        direction = (hand - middle).normalized()
        for i in range(3):
            spread = Vector((0, (i - 1) * 0.45, 0.35 + 0.2 * (i == 1)))
            tongue(m, hand, (direction + spread).normalized(), 13 + 3 * wave(phase, i * 2 + side), 6, phase, i * 2 + side, core)
        if name == "near_hand" and pose["ball"] > 0:
            fireball(m, hand + direction * 5, pose["ball"], phase, core, edge)

    # An iron mantle, chains hang down from it.
    neck = axis(0.93)
    neck.z = max(neck.z, 6) * (1 - pose["head_drop"]) + 5 * pose["head_drop"]
    mantle = translate(*neck) @ rotate(0, pose["lean"][0] * 0.8, 0)
    if pose["head_drop"] < 0.3:
        m.ring(mantle, [(5, 1), (10.5, -3), (11.5, -5), (10, -5), (5, -1)], metal, detail=10, sharp=25)
        m.ring(mantle, [(11, -4), (12.6, -4.5), (12.6, -6), (11, -6)], trim, detail=10, sharp=25)

    # The lantern.
    head = mantle @ frame(1.5, 0, 12 - 7 * pose["head_drop"], ry=pose["tilt"], rz=pose["turn"]) @ Matrix.Scale(1.25, 4)
    lantern(m, head, metal, trim, core if pose["lit"] > 0.5 else "dark", white)
    if pose["lit"] > 0.5:
        for i in range(3):
            tongue(m, head @ Vector((-4, (i - 1) * 3.4, 11)), Vector((-0.45, 0, 1)).normalized(), (8 if not white else 13) * (1 + 0.3 * wave(phase, i * 2)) * size, 4.5, phase, i * 1.7, core)

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def fireball(m, center, size, phase, core, edge):
    m.blob(translate(*center), (6 * size, 6 * size, 6 * size), core, detail=14)
    for i in range(5):
        out = Vector((-0.6, math.cos(i * 1.3) * 0.7, 0.4 + math.sin(i * 1.3) * 0.7)).normalized()
        tongue(m, Vector(center) + out * 3 * size, out, 9 * size, 5 * size, phase, i, edge)


def lantern(m, head, metal, trim, light, white):
    """A tall square lantern in a thick frame, with a ring on the top. Two dark slits in the front pane are the eyes."""
    square = head @ rotate(0, 0, 45)
    m.lathe(square, [(2, -10.5), (9.6, -10.5), (11.4, -9.0), (11.4, -7.0), (8, -6.4), (1, -6.4)], metal, detail=4, sharp=25)
    pane = "pane" if light != "dark" and not white else light
    m.blob(head @ translate(0, 0, 0), (6.7, 6.7, 7.2), pane, square=(0.35, 0.35), detail=20)
    for i in range(4):
        post = square @ rotate(0, 0, 90 * i)
        m.tube([post @ Vector((9.6, 0, -8)), post @ Vector((9.6, 0, 8))], 1.7, metal, detail=6)
    m.lathe(square, [(1, 6.6), (11.4, 6.6), (11.4, 8.8), (9, 10.4), (4.6, 12.0), (4.2, 14.4), (1, 15)], metal, detail=4, sharp=25)
    m.ring(square, [(9.8, 8.6), (11.8, 8.6), (11.8, 9.8), (9.8, 9.8)], trim, detail=4, sharp=25)
    m.ring(head @ frame(0, 0, 18.6, rx=90, rz=20), [(3.0, -0.9), (4.8, -0.9), (4.8, 0.9), (3.0, 0.9)], metal, detail=14)
    for side in (-1, 1):
        m.blob(head @ frame(6.8, side * 2.9, 1.6, rx=side * 26), (1.2, 2.5, 1.5), "dark", detail=10)
    if white:
        for i in range(4):
            post = square @ rotate(0, 0, 90 * i)
            m.tube([post @ Vector((10.4, 0, 8)), post @ Vector((13.4, 0, 11)), post @ Vector((12.8, 0, 18))], [2.2, 1.8, 0.3], metal, detail=6)


MAP_ZOOM = 0.56
MISSILE_ANGLES = (90, 50, 25, 0, -25, -50, -90)


def missile(angle, white=False):
    m = Model()
    core, edge = ("white fire", "blue flame") if white else ("fire", "flame")
    m.blob(translate(-5, 0, 0), (5.5, 5, 5), core, detail=16)
    for i in range(7):
        turn = i * 2 * math.pi / 7
        out = Vector((0, math.cos(turn), math.sin(turn)))
        tongue(m, Vector((-7, 0, 0)) + out * 2.6, (out * 0.16 + Vector((-1, 0, 0))).normalized(), 17 + 5 * (i % 2), 5, 0.3, i * 1.7, core if i % 2 else edge, straight=True)
    m.transformed(rotate(0, -angle, 0))
    return m


def animate():
    a = Animation()

    def burning(poses, turns=1.0, start=0.0):
        """Flames never stop."""
        count = len(poses)
        return [{**pose, "phase": start + turns * i / count} for i, pose in enumerate(poses)]

    a.add("STATIC", [STAND])
    sway = [{**STAND, "near_hand": (8, -27, 30 + 1.5 * math.sin(i * math.pi / 3)), "far_hand": (10, 25, 36 - 1.5 * math.sin(i * math.pi / 3)),
             "lean": (2 + 1.2 * math.sin(i * math.pi / 3), 0)} for i in range(6)]
    a.add("IDLE1", burning(sway)[1:], after=(0,))
    glance = keys(STAND, (3, {"turn": 22, "tilt": -4}), (3, {"turn": -30, "tilt": 6}), (2, {"turn": -14, "tilt": 0}))
    a.add("IDLE2", burning(glance, start=0.1), after=(0,))

    glide = [{**STAND, "yaw": -36, "lean": (9, 0), "tilt": -4, "root": (0, 0, 1.5 + math.sin(i * math.pi / 2)), "near_hand": (-6, -24, 32), "far_hand": (-4, 23, 36)} for i in range(8)]
    a.add_walk(burning(glide, 2))

    back = {**STAND, "lean": (-6, 0), "tilt": -6, "near_hand": (-18, -26, 48), "far_hand": (20, 20, 38), "ball": 0.75, "yaw": -44}
    # Both hands lash out in close combat.
    first = None
    for number, z, lean in ((1, 62, 6), (2, 40, 13), (3, 18, 18)):
        hit = {**STAND, "yaw": -22, "root": (12, 0, 0), "lean": (lean, 0), "tilt": 6, "near_hand": (33, -25, z - 6), "far_hand": (38, 8, z + 4), "size": 1.1}
        ready = burning(keys(STAND, (2, {**back, "ball": 0.0, "far_hand": (-8, 22, 46)})), 0.3)
        if first is None:
            a.add(f"ATTACK{number}", [*ready, {**hit, "phase": 0.5}])
            first = a.sequences["ATTACK1"][:2]
        else:
            a.add(f"ATTACK{number}", [{**hit, "phase": 0.5}], before=first)
        a.add(f"ATTACK{number}_END", burning(keys(hit, (3, STAND))[:2], 0.4, 0.6), after=(0,))

        throw = {**STAND, "yaw": -34, "lean": (lean - 2, 0), "tilt": 4, "near_hand": (34, -22, z - 2), "far_hand": (-4, 24, 36)}
        if number == 1:
            a.add("SHOOT1", [*burning(keys({**STAND, "ball": 0.1}, (3, back)), 0.6), {**throw, "phase": 0.8}])
            aiming = a.sequences["SHOOT1"][:3]
        else:
            a.add(f"SHOOT{number}", [{**throw, "phase": 0.8}], before=aiming)
        a.add(f"SHOOT{number}_END", burning(keys(throw, (3, STAND))[:2], 0.4, 0.9), after=(0,))

    hurt = {**STAND, "lean": (-10, 0), "tilt": -16, "size": 0.82, "near_hand": (4, -28, 44), "far_hand": (6, 26, 46), "root": (-3, 0, 0)}
    a.add("WINCE_UP", burning(keys(STAND, (2, hurt)), 0.4))
    a.add("WINCE_END", burning(keys(hurt, (2, STAND))[:1], 0.4, 0.5), after=(0,))

    # The fire burns down and the empty lantern falls.
    a.add("DEATH", burning(keys(
        hurt,
        (1, {"size": 0.9, "height": 40, "near_hand": (6, -26, 24), "far_hand": (6, 24, 26)}),
        (2, {"size": 0.5, "height": 22, "lean": (0, 0), "tilt": 14, "near_hand": (8, -20, 6), "far_hand": (8, 18, 6)}),
        (2, {"size": 0.22, "height": 8, "tilt": 50, "root": (4, 0, 0), "head_drop": 0.8}),
        (1, {"size": 0.0, "height": 2, "tilt": 98, "root": (10, 0, 0), "head_drop": 1.0, "lit": 0.0}),
        (1, {"tilt": 86, "root": (12, 0, 0)}),
    ), 1.4))
    return a


def map_poses():
    a = animate()
    return [*(a.poses[i] for i in (0, *a.sequences["IDLE1"][:5])), a.poses[a.sequences["ATTACK2"][-1]]]


# The creature never stands still because its flames always move.
TIMING = {
    "move_speed": 520, "idle_priorities": (0.85, 0.15), "idle_delay": 150, "shoot_speed": 480,
    "missile_offsets": ((26, -66), (30, -44), (28, -20)), "missile_angles": MISSILE_ANGLES,
}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"firebrand": 0.94, "white_firebrand": 0.94}
# Asset name: (the first letters of the animation file, arguments of the model).
VARIANTS = {"firebrand": ("FBRD", {}), "white_firebrand": ("WFBR", {"white": True})}
