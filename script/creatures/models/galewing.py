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

"""Galewing: a great bird drawn in ribbons of wind, it has no legs. A level 3 flyer of the Fourfold, it takes two cells."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys
from studio import Model, frame, rotate, translate

CENTER = 22

STAND = {
    "yaw": -24, "root": (0, 0, 42), "pitch": 0, "roll": 0,
    "sweep": 22,  # wings: degrees above the horizon
    "lag": 0.0, "fold": 0.0, "head": 0, "turn": 0, "beak": 0.2, "phase": 0.0, "tail": 0, "fade": 0.0,
}


def model(pose):  # pylint: disable=too-many-locals
    pose = {**STAND, **pose}
    m = Model()
    phase, fade = pose["phase"] * 2 * math.pi, pose["fade"]
    body = translate(*pose["root"]) @ rotate(pose["roll"], pose["pitch"], 0)
    thin = 1 - 0.75 * fade

    # The body: a core with ribbons wound around it.
    m.blob(body, (17 * thin, 7.2 * thin, 6.6 * thin), "wind", detail=20)
    m.blob(body @ frame(12, 0, 3, ry=-24), (9 * thin, 5.4 * thin, 5.4 * thin), "wind", detail=16)
    for i in range(3):
        points, radii = [], []
        for k in range(12):
            t = k / 11
            angle = t * 7.5 + i * 2.1 - phase
            radius = 8.4 * math.sin(math.pi * (0.12 + 0.8 * t)) * thin
            points.append(body @ Vector((17 - 38 * t, radius * math.cos(angle), radius * 0.92 * math.sin(angle))))
            radii.append(1.5 * math.sin(math.pi * min(t + 0.1, 1)) + 0.2)
        m.tube(points, radii, ("water", "foam", "water")[i], sharp=180, detail=6)

    # The head with a crest, a hooked beak and a bright eye.
    head = body @ frame(20, 0, 9, ry=pose["head"] - pose["pitch"] * 0.6, rz=pose["turn"])
    m.blob(head, (7.2, 5.6, 5.8), "wind", detail=18)
    opened = 16 * pose["beak"]
    m.tube([head @ Vector(p) for p in ((5, 0, 1.2), (10, 0, 1.0), (14.5, 0, -1.4), (15, 0, -4.4))], [3.4, 2.7, 1.6, 0.2], "gold", sharp=180, detail=8)
    jaw = head @ frame(4, 0, -1.8, ry=opened)
    m.tube([jaw @ Vector((0, 0, 0)), jaw @ Vector((5, 0, -0.4)), jaw @ Vector((8.4, 0, 0))], [2.4, 1.8, 0.2], "gold", sharp=180, detail=8)
    for side in (-1, 1):
        m.blob(head @ translate(3.4, side * 4.6, 1.8), (1.9, 1.3, 1.6), "dark", detail=8)
        m.blob(head @ translate(4.0, side * 5.2, 2.0), (0.9, 0.8, 0.8), "gold", detail=8)
    for i in range(4):
        lift = 5 + 2.6 * i
        wave = 1.6 * math.sin(phase + i)
        m.tube([head @ Vector(p) for p in ((1 - i, 0, 4.6), (-6 - i, wave * 0.4, 5.5 + lift * 0.7), (-15 - 2 * i, wave, 4 + lift), (-22 - 2 * i, wave * 1.4, 6.5 + lift))], [2, 2.3, 1.6, 0.2], ("foam", "wind", "water", "wind")[i], sharp=180, detail=7, flat=0.6)

    # Wings: feathers of wind hang on an arm, and long ones spread from its end.
    fold, size = pose["fold"], 1 - 0.35 * fade
    for side in (-1, 1):

        def on_wing(out, behind, ripple=0.0, side=side):
            """A point of the wing: the distance from the shoulder and to the back."""
            out *= size * (1 - 0.35 * fold)
            angle = math.radians(pose["sweep"] + pose["lag"] * min(out / 60, 1.1))
            return body @ Vector((9 - behind * (1 - 0.4 * fade), side * (4 + out * math.cos(angle)), 4 + out * math.sin(angle) - behind * 0.08 + ripple))

        def feather(start, degrees, length, width, material, number, on_wing=on_wing):
            points, radii = [], []
            for k in range(7):
                u = k / 6
                turn = math.radians(degrees + 30 * fold + 16 * u)
                ripple = 1.6 * u * math.sin(u * 5 - phase + number * 0.8)
                points.append(on_wing(start[0] + length * u * math.cos(turn), start[1] + length * u * math.sin(turn), ripple))
                radii.append((width * math.sin(math.pi * (0.2 + 0.76 * u)) + 0.3) * (1 - 0.5 * fade))
            m.tube(points, radii, material, sharp=180, detail=8, flat=0.8)

        wrist = (27, -9 + 12 * fold)
        arm = [(0, 0), (9, 1), (18, -4), wrist]
        for i in range(6):
            t = i / 5
            feather((3 + 22 * t, 1 - 8 * t), 86 - 10 * t, 27 + 5 * t, 3.4, ("water", "wind")[i % 2], i)
        for i in range(6):
            t = i / 5
            feather((wrist[0], wrist[1] + 3 * t), 2 + 62 * t, 37 - 5 * t, 3.3, ("foam", "wind", "water")[i % 3], i + 6)
        for i in range(6):
            t = i / 5
            feather((4 + 24 * t, -1 - 8 * t), 80 - 22 * t, 14, 3.2, "foam", i + 12)
        m.tube([on_wing(*p, 1.2) for p in arm], [3.6 * thin, 3.4 * thin, 3.2 * thin, 2.4 * thin], "wind", detail=9)

    # The tail: streams which wave behind.
    for i in range(5):
        side = (i - 2) / 2
        points, radii = [], []
        for k in range(8):
            u = k / 7
            wave = 3.4 * u * math.sin(u * 6 - phase + i * 1.3)
            points.append(body @ rotate(0, pose["tail"] * u, 0) @ Vector((-13 - (40 - 6 * abs(side)) * u, side * (3 + 15 * u) + wave * 0.6, 1 - 5 * u * u + wave)))
            radii.append((2.7 * math.sin(math.pi * (0.2 + 0.78 * u)) + 0.2) * (1 - 0.5 * fade))
        m.tube(points, radii, ("water", "wind", "foam", "wind", "water")[i], sharp=180, detail=7)

    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(translate(CENTER, 0, 0))
    return m


def beat(pose, count, size=1.0, height=4.0, start=0.0):
    """Wings are up at the start."""
    result = []
    x, y, z = pose["root"]
    for i in range(count):
        angle = 2 * math.pi * (i / count + start)
        result.append({
            **pose, "root": (x, y, z - height * math.sin(angle)), "sweep": pose["sweep"] + 42 * size * math.cos(angle), "lag": pose["lag"] + 34 * size * math.sin(angle),
            "phase": pose["phase"] + i / count, "tail": 6 * math.sin(angle),
        })
    return result


def animate():
    a = Animation()
    idle = beat(STAND, 10)
    a.add("STATIC", idle[:1])
    a.add("IDLE1", idle[1:], after=(0,))
    a.add("IDLE2", [{**pose, "turn": turn, "beak": opened, "head": -8 if opened > 0.5 else 0} for pose, turn, opened in zip(idle[1:], (10, 24, 30, 30, 30, 20, 8, 0, 0), (0.2, 0.6, 1.4, 1.4, 0.8, 0.2, 0.2, 0.2, 0.2))], after=(0,))

    fly = {**STAND, "yaw": -16, "pitch": 6, "root": (0, 0, 46)}
    a.add("MOVE_START", [{**STAND, "root": (-2, 0, 38), "sweep": 50, "lag": 10, "pitch": -6, "yaw": -22}, {**fly, "root": (0, 0, 44), "sweep": -10, "lag": 30, "phase": 0.2}])
    a.add("MOVE_MAIN", beat(fly, 10, size=1.15, height=5, start=0.4))
    a.add("MOVE_STOP", [{**STAND, "yaw": -20, "root": (0, 0, 46), "sweep": 36, "lag": -10, "pitch": -20}, {**STAND, "root": (0, 0, 44), "sweep": 24, "pitch": -8, "phase": 0.5}])

    # A dive with the beak forward.
    ready = {**STAND, "yaw": -22, "root": (-16, 0, 54), "pitch": -26, "sweep": 62, "lag": 14, "beak": 1.0, "phase": 0.3, "tail": 20}
    hit = {"yaw": -14, "sweep": 26, "lag": -20, "fold": 0.75, "beak": 1.2, "phase": 0.9, "tail": -8}
    a.add_attack(STAND, ready, [
        {**hit, "root": (14, 0, 56), "pitch": -24}, {**hit, "root": (18, 0, 38), "pitch": 12}, {**hit, "root": (14, 0, 26), "pitch": 38}])
    hurt = {**STAND, "root": (-10, 0, 44), "pitch": -22, "roll": 12, "sweep": 52, "lag": 30, "beak": 1.2, "head": -14, "phase": 0.6}
    a.add_wince(STAND, hurt)
    # The wind drops: ribbons fall down and become thin.
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-4, 0, 26), "pitch": 26, "roll": 30, "sweep": 40, "lag": 40, "fade": 0.2, "phase": 1.0}),
        (2, {"root": (0, 0, 8), "pitch": 6, "roll": 8, "sweep": 4, "lag": -8, "fade": 0.5, "phase": 1.4}), (2, {"root": (2, 0, 3), "pitch": 0, "roll": 4, "sweep": -2, "lag": 0, "fade": 0.85, "phase": 1.7, "tail": 4})))
    return a


def map_poses():
    a = animate()
    idle = a.sequences["IDLE1"]
    return [*(a.poses[i] for i in (0, *idle[1:9:2], idle[8])), a.poses[a.sequences["ATTACK2"][-1]]]


# Height above the ground on the battlefield, in pixels.
HOVER = 5
MAP_ZOOM = 0.46
TIMING = {"move_speed": 180, "idle_priorities": (0.85, 0.15), "idle_delay": 150, "flight_speed": 70}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"galewing": 0.86}
VARIANTS = {"galewing": ("GALE", {})}
