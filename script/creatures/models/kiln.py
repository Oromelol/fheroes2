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

"""Kiln: a squat walking furnace of brick on four iron legs. It spits molten slag. A level 4 shooter of the Cinder Court."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys, step
from studio import Model, bend, frame, rotate, translate

STAND = {
    "yaw": -44, "root": (0, 0, 0), "pitch": 0, "roll": 0, "squash": 1.0,
    "feet": ((0, 0), (0, 0), (0, 0), (0, 0)),  # front near, front far, back near, back far: (forward, up)
    "door": 0.35, "glow": 1.0, "phase": 0.0, "splay": 1.0,
}

HEIGHT = 17


def flame(m, base, height, width, phase, seed, material="fire", back=0.25):
    sway = math.sin(phase * 2 * math.pi + seed) * width * 0.35
    base = Vector(base)
    m.tube([base, base + Vector((sway * 0.4, 0, height * 0.35)), base + Vector((-height * back * 0.5 - sway * 0.5, 0, height * 0.7)), base + Vector((-height * back + sway, 0, height))],
           [width * 0.45, width * 0.6, width * 0.35, 0.2], material, sharp=180, detail=8, heat=(1, 0.85, 0.5, 0.15))


def model(pose, great=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    lit = pose["glow"] > 0.4
    band, stone = ("gold", "brick") if great else ("iron", "brick")
    size = 1.12 if great else 1.0
    body = translate(*pose["root"]) @ translate(0, 0, HEIGHT) @ rotate(pose["roll"], pose["pitch"], 0)

    def around(z):
        """The furnace is wider in the middle."""
        return (15.5 - 0.016 * (z - 11) ** 2 * (1 if z < 11 else 1.35)) * size

    # Rows of bricks, every other row is turned by a half of a brick.
    rows = 7
    for row in range(rows):
        z = 1.5 + row * 4.2
        count = 14 if row < 5 else 11
        for i in range(count):
            angle = (i + 0.5 * (row % 2)) * 360 / count
            facing = (angle + 180) % 360 - 180
            if abs(facing) < 38 and 1 <= row <= 3:
                continue  # the mouth of the furnace
            radius = around(z) - 1.6
            place = body @ frame(0, 0, z * pose["squash"], rz=angle) @ frame(radius, 0, 0, ry=(z - 11) * -1.6)
            m.blob(place, (2.4, math.pi * radius / count * 0.94, 1.95), stone, square=(0.35, 0.35), detail=12)
    m.lathe(body, [(8, -1.5), (13.4 * size, -1.5), (14.6 * size, 0.5), (14 * size, 26), (9 * size, 29.5)], "dark", detail=18)

    # Iron bands and a domed top with a chimney.
    for z in (-0.6, 19.6):
        r = around(z) + 0.5
        m.ring(body @ translate(0, 0, z * pose["squash"]), [(r - 1.6, -1.2), (r + 0.5, -1.2), (r + 0.5, 1.2), (r - 1.6, 1.2)], band, detail=24)
    top = body @ translate(0, 0, 28.5 * pose["squash"])
    m.lathe(top, [(5, -2), (11.4 * size, -1.5), (9 * size, 2.4), (5.2, 4.4), (1, 4.6)], band if great else "iron", detail=18)
    chimneys = ((-3, 0, 1.0),) if not great else ((-5, -5, 1.0), (-5, 5, 1.0), (3, 0, 0.75))
    for i, (x, y, tall) in enumerate(chimneys):
        pipe = top @ translate(x, y, 2)
        m.lathe(pipe, [(3.6, 0), (3.2, 9 * tall), (4.6, 9.5 * tall), (4.6, 11.5 * tall), (3, 11.5 * tall)], "iron", detail=12)
        if lit:
            flame(m, pipe @ Vector((0, 0, 9.5 * tall)), 14 if great else 9, 7, pose["phase"], i * 2.1)

    # The mouth: an arch with bars, teeth of iron and fire behind them. Two holes above it look like eyes.
    front = around(9)
    m.blob(body @ translate(front - 4.6, 0, 9.4), (4.6, 8.6, 7.0), "fire" if lit else "dark", detail=16)
    path = [body @ Vector((front - 0.4, y, z)) for y, z in ((-9.4, 3), (-9.4, 9), (-6, 15), (0, 17), (6, 15), (9.4, 9), (9.4, 3))]
    m.tube(path, 1.9, band, detail=8)
    m.tube([body @ Vector((front + 0.4, y, 2.8)) for y in (-10, 0, 10)], 2.2, band, detail=8)
    for y in (-5, 0, 5):
        lift = pose["door"] * 7
        m.tube([body @ Vector((front + 0.8, y, 3)), body @ Vector((front + 1.2, y, 9.4 - lift))], [1.7, 0.3], "steel", detail=6)
        m.tube([body @ Vector((front + 0.2, y, 16)), body @ Vector((front + 1.2, y, 9.6 + lift * 0.6))], [1.7, 0.3], "steel", detail=6)
    for side in (-1, 1):
        m.blob(body @ frame(around(22) - 1.0, 0, 0) @ translate(0, side * 5, 22.4 * pose["squash"]), (2.2, 2.7, 1.9), "eye" if lit else "dark", detail=10)
        m.tube([body @ Vector((around(24) + 0.6, side * 1.8, 23.4)), body @ Vector((around(24) - 0.6, side * 8.4, 26.6))], 1.2, "iron", detail=6)

    # Legs.
    for i, (x, side) in enumerate(((9, -1), (9, 1), (-9, -1), (-9, 1))):
        forward, up = pose["feet"][i]
        hip = body @ Vector((x * 0.95, side * 9.5, 0))
        foot = Vector((pose["root"][0] + x * (0.9 + 0.55 * pose["splay"]) + forward, side * (10 + 6 * pose["splay"]), 2.5 + up))
        knee, foot = bend(hip, foot, 12, 14, (math.copysign(0.8, x), side * 0.9, 1.2))
        m.limb(hip, knee, 3.6, 3.0, "iron")
        m.limb(knee, foot, 2.9, 2.4, "iron")
        m.blob(translate(*knee), (3.8, 3.8, 3.8), band if great else "steel", detail=12)
        m.lathe(translate(foot.x, foot.y, foot.z - 2.5), [(4.8, 0), (4.2, 2.4), (2.2, 4.4)], "iron", detail=10)

    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


MISSILE_ANGLES = (90, 50, 25, 0, -25, -50, -90)


def missile(angle, great=False):
    """A lump of slag with a burning tail."""
    m = Model()
    size = 1.2 if great else 1.0
    m.rock(translate(-5, 0, 0), (5.4 * size, 5 * size, 5 * size), "coal", seed=3, detail=10)
    for i in range(5):
        turn = i * 2 * math.pi / 5 + 0.4
        out = Vector((0, math.cos(turn), math.sin(turn)))
        m.tube([Vector((-3, 0, 0)) + out * 3.6 * size, Vector((-9, 0, 0)) + out * 4.6 * size, Vector((-20 * size, 0, 0)) + out * 1.6], [2.4 * size, 2.6 * size, 0.2], "fire", sharp=180, heat=(1, 0.7, 0.2))
    m.transformed(rotate(0, -angle, 0))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "phase": i / 6, "door": 0.35 + 0.15 * math.sin(i * math.pi / 3), "squash": 1 + 0.02 * math.sin(i * math.pi / 3)} for i in range(1, 6)], after=(0,))
    # It shakes and chews on its coal.
    a.add("IDLE2", [{**STAND, "phase": i / 4, "roll": 3 * (-1) ** i, "door": (0.0, 0.9)[i % 2], "root": (0, 0, i % 2)} for i in range(6)], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 4
        feet = tuple(step(p + shift, 14, 5) for shift in (0, 0.5, 0.5, 0))
        poses.append({**STAND, "yaw": -30, "feet": feet, "roll": 5 * math.cos(2 * math.pi * p), "pitch": 3, "root": (0, 0, abs(math.sin(2 * math.pi * p)) * 1.5), "phase": i / 4})
    a.add_walk(poses)

    ready = {**STAND, "yaw": -38, "root": (-7, 0, -4), "pitch": -10, "door": 0.0, "phase": 0.3, "squash": 0.95}
    ram = {"yaw": -26, "door": 1.0, "phase": 0.8, "squash": 1.0, "feet": ((6, 0), (6, 0), (-8, 0), (-8, 0))}
    a.add_attack(STAND, ready, [
        {**ram, "root": (12, 0, 4), "pitch": -20, "feet": ((9, 6), (9, 6), (-8, 0), (-8, 0))}, {**ram, "root": (15, 0, 0), "pitch": 6}, {**ram, "root": (12, 0, -4), "pitch": 22}])
    aim = {**STAND, "yaw": -36, "root": (-4, 0, -4), "pitch": -8, "door": 0.1, "squash": 0.9, "phase": 0.4}
    spit = {"root": (4, 0, 2), "door": 1.0, "squash": 1.06, "phase": 0.7, "yaw": -30}
    a.add_attack(STAND, aim, [{**spit, "pitch": -26}, {**spit, "pitch": -6}, {**spit, "pitch": 12}], name="SHOOT", ready_frames=3, hit_frames=1)

    hurt = {**STAND, "root": (-5, 0, -2), "pitch": -14, "roll": 6, "door": 0.9, "phase": 0.5}
    a.add_wince(STAND, hurt)
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (0, 0, -9), "pitch": 6, "roll": -8, "splay": 1.7, "phase": 1.0, "squash": 0.92}),
        (2, {"root": (2, 0, -15), "pitch": 12, "roll": 14, "splay": 2.4, "door": 1.0, "phase": 1.4, "squash": 0.84, "glow": 0.7}), (2, {"glow": 0.0, "root": (2, 0, -16)})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[:2])), a.poses[a.sequences["SHOOT2"][-1]]]


MAP_ZOOM = 0.62
TIMING = {
    "move_speed": 600, "idle_priorities": (0.8, 0.2), "idle_delay": 1200, "shoot_speed": 460,
    "missile_offsets": ((22, -50), (28, -28), (24, -14)), "missile_angles": MISSILE_ANGLES,
}
VARIANTS = {"kiln": ("KILN", {}), "great_kiln": ("GKLN", {"great": True})}
