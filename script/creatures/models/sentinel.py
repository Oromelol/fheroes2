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

"""Sentinel: a floating golden ring of wings around a single flame. A level 5 flyer of the angelic Knight."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Vector

from animation import Animation, keys
from studio import Model, along, frame, mix, rotate, translate

CENTER_HEIGHT = 50

STAND = {
    "yaw": -52, "root": (0, 0, 0), "lean": 0, "roll": 0,
    "spin": 0.0,  # of the ring, in degrees
    "spread": 0.8,  # wings are folded for 0
    "close": 1.0,  # wings point up and down for 1, and to all sides for 0
    "beat": 0.0,  # wings are bent forward for 1 and back for -1
    "phase": 0.0,  # of the flame
    "flame": 1.0, "ray": 0.0, "tilt": 0.0, "ring": 1.0,
}


def feathered_wing(m, place, size, spread, beat, tip):
    """A small wing. It goes out along +Z of the frame, feathers point along -X. The front is at +Y."""
    count = 9
    bone = [Vector((0, 0, 0)), Vector((size * 0.10, beat * size * 0.08, size * 0.26)), Vector((size * 0.02, beat * size * 0.22, size * 0.5))]
    axes = place.to_3x3()
    for row, (scale, width, depth) in enumerate(((1.0, 4.3, 0.0), (0.62, 4.5, 1.5), (0.36, 4.0, 2.8))):
        for i in range(count):
            t = i / (count - 1)
            base = bone[0].lerp(bone[1], t * 2) if t < 0.5 else bone[1].lerp(bone[2], t * 2 - 1)
            angle = math.radians(176 - (170 * t**0.95) * (0.3 + 0.7 * spread))
            ray = Vector((-math.sin(angle), beat * 0.35 * t, math.cos(angle)))
            length = size * (0.40 + 0.36 * t) * scale
            start = place @ (base + Vector((0, depth, 0)))
            m.blob(along(start, start + axes @ ray, up=axes @ Vector((0, 1, 0))) @ translate(0, 0, length * 0.46), (0.9, width * (0.8 + 0.25 * t), length * 0.54), tip if row == 0 else "feather", detail=10)
    m.tube([place @ (p + Vector((0, 2, 0))) for p in bone], [3.4, 3.2, 2.2], "feather", sharp=180, detail=8)


def model(pose, high=False):  # pylint: disable=too-many-locals
    pose = {**STAND, **pose}
    m = Model()
    lit = pose["flame"] > 0.25
    # The ring stands upright, its axis is the direction of the look.
    body = translate(*pose["root"]) @ translate(0, 0, CENTER_HEIGHT) @ rotate(pose["roll"], pose["lean"], pose["tilt"])
    facing = body @ rotate(0, 90, 0)  # Z of this frame looks forward

    radius = 17 if high else 16
    for i, (distance, width, spin) in enumerate(((radius, 2.6, 1.0), (radius + 6.5, 1.5, -1.5)) if high else ((radius, 2.8, 1.0),)):
        inner = facing @ rotate(0, 0, pose["spin"] * spin)
        if i == 1:
            # The outer ring is inclined and turns the other way.
            inner = facing @ rotate(24, 14, 0) @ rotate(0, 0, pose["spin"] * spin)
        m.ring(inner, [(distance - width, -1.6), (distance + width, -1.6), (distance + width, 1.6), (distance - width, 1.6)], "gold", detail=36)
        if i == 0:
            m.ring(inner, [(distance - width - 0.8, 1.2), (distance - width + 0.8, 1.2), (distance - width + 0.8, 2.6), (distance - width - 0.8, 2.6)], "white", detail=36)
            # Eyes around the ring.
            for k in range(8):
                eye = inner @ rotate(0, 0, k * 45 + 22) @ translate(distance + 0.4, 0, 2.0)
                m.blob(eye, (1.7, 2.7, 1.3), "white", detail=10)
                m.blob(eye @ translate(0, 0, 0.9), (0.95, 1.1, 0.9), "blue", detail=8)
        else:
            for k in range(6):
                m.blob(inner @ rotate(0, 0, k * 60) @ translate(distance, 0, 0), (2.6, 2.6, 2.6), "holy" if lit else "gold", detail=10)

    # Pairs of wings: the upper ones go up, the lower ones cover the bottom.
    tip = "gilded" if high else "feather"
    pairs = ((34, 16, 42, 1), (86, 50, 38, 1), (140, 162, 33, -1)) if high else ((50, 20, 42, 1), (126, 158, 34, -1))
    for angle, closed, size, order in pairs:
        angle = mix(angle, closed, pose["close"])
        for side in (-1, 1):
            turned = side * (angle + 7 * pose["beat"] * order)
            # X of the wing frame is up along the ring, Z goes out.
            out = Vector((0, side * math.sin(math.radians(angle)), math.cos(math.radians(angle))))
            root = body @ (out * (radius - 1) + Vector((-2.5, 0, 0)))
            direction = body.to_3x3() @ Vector((0, math.sin(math.radians(turned)), math.cos(math.radians(turned))))
            upward = body.to_3x3() @ Vector((0, -side * math.cos(math.radians(turned)), side * math.sin(math.radians(turned)) * side))
            place = along(root, root + direction, up=upward if order > 0 else -upward)
            # The front side of the wing has to look forward.
            if (place.to_3x3() @ Vector((0, 1, 0))).dot(body.to_3x3() @ Vector((1, 0, 0))) < 0:
                place = place @ mirror_y()
            feathered_wing(m, place, size, pose["spread"], pose["beat"], tip)

    # The flame in the middle.
    size = pose["flame"]
    if size > 0.05:
        base = body @ Vector((0, 0, -8 * size))
        for i in range(6):
            turn = i * math.pi / 3 + 0.5
            wave = math.sin(2 * math.pi * pose["phase"] + i * 1.7)
            out = body.to_3x3() @ Vector((math.cos(turn), math.sin(turn), 0))
            up = Vector((0, 0, 1))
            height = (17 + 3.5 * wave) * size
            path = [base + out * 1.5, base + out * 5 * size + up * height * 0.35, base + out * 3 * size + up * height * 0.7 + Vector((0, wave, 0)), base + up * height + out * (0.5 + wave)]
            m.tube(path, [3 * size, 4.4 * size, 2.8 * size, 0.2], "fire", sharp=180, heat=(0.8, 0.75, 0.6, 0.35), detail=8)
        m.blob(body @ translate(3.5, 0, -1), (5.6 * size, 5.4 * size, 7.6 * size), "holy", detail=16)
    else:
        m.blob(body, (3, 3, 3), "dark")

    if pose["ray"] > 0:
        # A burst of light in front of the ring at the moment of a hit.
        for i in range(10):
            turn = i * math.pi / 5
            out = Vector((1.5, math.cos(turn), math.sin(turn))).normalized()
            reach = (30 if i % 2 else 21) * pose["ray"]
            center = Vector((16, 0, 0))
            m.tube([body @ (center + out * 3), body @ (center + out * reach * 0.5), body @ (center + out * reach)], [3.4, 2.6, 0.2], "fire", detail=6, sharp=180, heat=(1, 1, 0.75, 0.5))

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def mirror_y():
    return rotate(0, 0, 0) @ np_matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))


def np_matrix(rows):
    from mathutils import Matrix  # pylint: disable=import-outside-toplevel

    return Matrix(rows).to_4x4()


def hover(pose, count, bob=2.5, beat=0.8, turns=1.0, spin=45):
    """A cycle of floating. The ring has 8 eyes, so it looks the same after 45 degrees."""
    result = []
    for i in range(count):
        angle = 2 * math.pi * i / count
        x, y, z = pose["root"]
        result.append({
            **pose, "root": (x, y, z + bob * math.cos(angle)), "beat": pose["beat"] + beat * math.sin(angle), "spread": pose["spread"] - 0.12 * (1 - math.cos(angle)) / 2,
            "phase": pose["phase"] + turns * i / count, "spin": pose["spin"] + spin * i / count,
        })
    return result


def animate():
    a = Animation()
    floating = hover(STAND, 8)
    a.add("STATIC", floating[:1])
    a.add("IDLE1", floating[1:], after=(0,))
    a.add("IDLE2", [{**pose, "tilt": tilt, "spread": spread} for pose, tilt, spread in zip(floating[1:], (12, 28, 34, 34, 24, 10, 0), (0.7, 0.6, 0.55, 0.6, 0.7, 0.75, 0.8))], after=(0,))

    fly = {**STAND, "spread": 1.0, "close": 0.0, "yaw": -40, "root": (0, 0, 9), "lean": 22}
    a.add("MOVE_START", [{**STAND, "root": (-3, 0, -3), "lean": -10, "beat": 0.8, "yaw": -48}, {**fly, "root": (0, 0, 5), "lean": 12, "beat": -0.3}])
    a.add("MOVE_MAIN", hover(fly, 10, bob=4, beat=1.3))
    a.add("MOVE_STOP", [{**fly, "root": (0, 0, 6), "lean": -12, "beat": 1.0}, {**STAND, "root": (0, 0, 3), "lean": -5, "beat": 0.4}])

    # It folds the wings, turns like a wheel and hits with the edge of the ring and a burst of light.
    ready = {**STAND, "yaw": -46, "root": (-12, 0, 4), "lean": -20, "spread": 0.45, "close": 0.0, "beat": -1.0, "spin": -50, "phase": 0.3, "flame": 0.75}
    hit = {"yaw": -36, "spread": 1.0, "beat": 0.9, "spin": 90, "phase": 1.0, "flame": 1.3, "ray": 1.0}
    a.add_attack(STAND, ready, [
        {**hit, "root": (16, 0, 14), "lean": -16}, {**hit, "root": (20, 0, 0), "lean": 12}, {**hit, "root": (16, 0, -12), "lean": 38}], middle={"ray": 0.0, "flame": 0.9})
    for number in (1, 2, 3):
        for index in a.sequences[f"ATTACK{number}_END"][:-1]:
            a.poses[index]["ray"] = 0.0

    hurt = {**STAND, "root": (-9, 0, 2), "lean": -24, "roll": 10, "spread": 0.5, "close": 0.4, "beat": 1.2, "flame": 0.6, "phase": 0.5}
    a.add_wince(STAND, hurt)
    # The flame goes out and the ring falls flat on the ground.
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-6, 0, -10), "lean": -8, "roll": -14, "flame": 0.35, "spin": 60, "spread": 0.7, "beat": -0.6}),
        (2, {"root": (0, 0, -24), "lean": 24, "roll": 4, "flame": 0.15, "spin": 90, "beat": -1.0}), (3, {"root": (4, 0, CENTER_HEIGHT * -1 + 5), "lean": 86, "roll": 0, "flame": 0.0, "spread": 0.95, "close": 0.0, "beat": 0.2, "yaw": -30})))
    return a


def map_poses():
    a = animate()
    idle = a.sequences["IDLE1"]
    return [*(a.poses[i] for i in (0, *idle[:5])), a.poses[a.sequences["ATTACK2"][-1]]]


# Height above the ground on the battlefield, in pixels.
HOVER = 5
MAP_ZOOM = 0.52
TIMING = {"move_speed": 200, "idle_priorities": (0.85, 0.15), "idle_delay": 150, "flight_speed": 90}
# How creatures are scaled to have the same size on the battlefield as the original ones.
BATTLE_ZOOM = {"sentinel": 0.86, "high_sentinel": 0.84}
VARIANTS = {"sentinel": ("SENT", {}), "high_sentinel": ("HSEN", {"high": True})}
