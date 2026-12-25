#!/usr/bin/env python3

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

"""Captains of castles: images for the battlefield and portraits.

All three wear helmets which hide their faces, so they stay recognizable at every size.
"""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

import studio
import town
from animation import find_tone
from humanoid import Build, skeleton
from studio import Model, along, frame, mix, rotate, translate
from town_fourfold import crystal

BUILD = Build(
    hip_height=31, hip_width=5, thigh=16, shin=15, waist=9, chest=15, shoulder_width=10.5, shoulder_height=13.5,
    upper_arm=12, forearm=12, neck=(1.4, 0, 19.5),
)

STAND = {
    "yaw": -42, "root": (0, 0, -1), "bow": 0, "turn": 0, "nod": 0, "look": 0, "near_foot": (3, -3, 0, 0), "far_foot": (-3, 2, 0, 0),
    "near_hand": (8, -20, 0), "far_hand": (7, 15, -7), "weapon": (-0.34, -0.42, 1.0), "wind": 0.0, "power": 0.0,
}


def cape(m, s, material, wind, length=46):
    """It hangs from the shoulders."""
    rows = []
    for i in range(12):
        t = i / 11
        width = 9.5 + 6 * t
        line = []
        for j in range(25):
            u = j / 12 - 1
            fold = (0.6 + 2.0 * t) * math.sin(9 * u + 1.5 * t + wind)
            line.append(s.chest @ Vector((-5.5 + 3.5 * u * u * (1 - t) - 4 * t - wind * 5 * t * t + fold * 0.6, u * width, 16.5 - length * t)))
        rows.append(line)
    m.sheet(rows, material)


def armor(m, s, look):  # pylint: disable=too-many-statements
    plate, trim, cloth, under = look["plate"], look["trim"], look["cloth"], look["under"]
    chest, hips = s.chest, s.hips
    m.blob(chest @ translate(0, 0, 1), (6.4, 8, 9), under)
    m.blob(hips @ translate(0, 0, 1), (6, 7.4, 5.4), under)
    # A breastplate with a ridge in the middle and two bands below it.
    m.blob(chest @ translate(0.6, 0, 9), (8, 10, 7.6), plate, square=(0.8, 0.9), detail=30)
    m.tube([chest @ Vector((8.0, 0, 14)), chest @ Vector((9.0, 0, 9)), chest @ Vector((7.8, 0, 3.4))], [0.5, 1.1, 0.5], trim, sharp=180, detail=8)
    for i, z in enumerate((1.6, -2.4)):
        m.lathe(chest @ translate(0.2, 0, z), [(5.4, -2.2), (7.6 - 0.4 * i, -2.2), (8.0 - 0.4 * i, 1.4), (5.4, 1.4)], plate, squash=1.12, detail=28)
    m.ring(chest @ translate(0.6, 0, 16), [(4.4, -1.4), (6.6, -1.8), (6.2, 1.2), (4.6, 2.2)], trim, squash=1.1, detail=28)
    m.ring(hips @ translate(0, 0, 4.6), [(6.2, -1.4), (8.0, -1.4), (8.0, 1.4), (6.2, 1.4)], "leather", squash=1.1, detail=28)
    m.lathe(hips @ frame(8.4, 0, 4.6, ry=90), [(2.6, 0), (2.6, 1), (1.2, 1.4)], trim, detail=14)
    # A skirt of cloth, longer in the front and in the back.
    rows = []
    for i in range(8):
        t = i / 7
        line = []
        for j in range(40):
            a = 2 * math.pi * j / 40
            down = (15 + 6 * math.cos(a) ** 2) * t
            line.append(hips @ Vector(((7 + 3.4 * t) * math.cos(a), (7.8 + 3.0 * t) * math.sin(a) * (1 + 0.08 * t * math.sin(8 * a)), 3.4 - down)))
        rows.append(line)
    m.grid(np.array([[tuple(p) for p in line] for line in rows]), cloth, sharp=180)
    for angle in (-70, -24, 24, 70, 125, -125):
        place = hips @ rotate(0, 0, angle) @ frame(8.6, 0, 3.4, ry=-14)
        m.blob(place @ translate(0, 0, -4.6), (1.2, 3.7, 5.6), plate, square=(0.5, 0.7), detail=14)

    for arm in (s.near, s.far):
        side = arm.side
        m.limb(arm.shoulder, arm.elbow, 3.2, 2.8, under)
        m.limb(arm.elbow, arm.hand, 2.8, 2.4, under)
        m.limb(arm.hip, arm.knee, 4.0, 3.4, under)
        m.limb(arm.knee, arm.ankle, 3.4, 2.8, under)
        place = Matrix.Translation(arm.shoulder + chest.to_3x3() @ Vector((0, side * 0.8, 0.8))) @ chest.to_3x3().to_4x4() @ rotate(side * -22)
        m.blob(place @ translate(0, 0, 1), (5.8, 5.4, 5.0), plate, square=(0.9, 0.95), detail=24)
        m.blob(place @ translate(0, side * 1.4, -2.6), (5.2, 4.8, 3.2), plate, square=(0.8, 0.9), detail=20)
        m.ring(place @ translate(0, 0.2 * side, -0.8), [(5.2, -0.6), (6.3, -0.6), (6.2, 0.6), (5.2, 0.6)], trim, squash=0.93, detail=26)
        m.lathe(along(arm.elbow, arm.hand), [(2.6, -0.5), (4.3, 0), (3.4, 8.4), (4.0, 9.6), (2.4, 9.6)], plate, detail=16)
        m.blob(translate(*arm.elbow), (3.2, 3.2, 3.2), trim, detail=14)
        m.blob(translate(*arm.hand), (2.9, 2.9, 2.9), plate, square=(0.85, 0.85), detail=14)
        m.lathe(along(arm.knee, arm.ankle, up=(1, 0, 0)), [(3, 1), (4.5, 2), (3.7, 12), (4.2, 14), (3, 14)], plate, detail=16)
        m.blob(translate(*arm.knee) @ translate(1.6, 0, 0), (3.0, 3.4, 3.6), trim, square=(0.8, 0.8), detail=14)
        m.blob(arm.foot @ translate(2.8, 0, -1.8), (6.4, 3.4, 3.0), plate, square=(0.6, 0.7), detail=16)


def shaft(s, pose):
    """The hand and the direction of a weapon in it."""
    way = (s.chest.to_3x3() @ Vector(pose["weapon"])).normalized()
    return s.near.hand, way


# ---------------------------------------------------------------- The Cinder Court


def cinder_head(m, head, phase):
    m.blob(head @ translate(-0.8, 0, 5.4), (6.3, 6.0, 5.8), "black iron", square=(0.9, 0.95), detail=30)
    # A closed visor with burning eyes, and slits below them for the breath.
    m.blob(head @ translate(1.8, 0, -0.2), (5.0, 4.9, 6.0), "iron", square=(0.75, 0.85), detail=30)
    for side in (-1, 1):
        m.blob(head @ frame(6.2, side * 2.5, 2.9, rx=side * 20, rz=side * 24), (1.0, 1.9, 0.95), "lava", detail=14)
        for k in range(3):
            m.blob(head @ frame(6.4 - 0.5 * k, side * (1.3 + 0.2 * k), -1.0 - 1.5 * k, rz=side * 20), (0.7, 0.9, 0.42), "lava", detail=10)
        m.tube([head @ Vector((6.6, 0, 4.4)), head @ Vector((6.3, side * 2.8, 5.4)), head @ Vector((3.4, side * 5.6, 5.8))], [1.1, 1.2, 0.9], "gold", sharp=180, detail=8)
        horn = [(-0.8, side * 5.0, 7), (-1.4, side * 10.5, 7.6), (0.4, side * 14, 12.6), (3.6, side * 12.6, 20)]
        m.tube([head @ Vector(p) for p in horn], [2.8, 2.5, 1.8, 0.3], "bone", sharp=180, detail=14)
        m.ring(head @ frame(-1.0, side * 6.6, 7.1, rx=side * -84), [(2.3, -0.9), (3.2, -0.9), (3.2, 0.9), (2.3, 0.9)], "gold", detail=16)
    m.tube([head @ Vector((6.6, 0, 4.4)), head @ Vector((7.2, 0, 1.4)), head @ Vector((6.9, 0, -5.0))], [1.0, 0.9, 0.5], "gold", sharp=180, detail=8)
    m.tube([head @ Vector((5.5, 0, 8)), head @ Vector((0, 0, 11.4)), head @ Vector((-6.4, 0, 7))], [0.9, 1.2, 0.8], "gold", sharp=180, detail=8)
    m.lathe(head @ translate(-0.4, 0, -4.6), [(4.8, 0), (6.4, -0.6), (6.0, 3.0), (4.8, 3.0)], "black iron", detail=24)
    town.flames(m, head @ translate(-1.5, 0, 9.6), 3.4, phase, count=5, seed=4)


def cinder_weapon(m, s, pose, phase):
    """A war hammer whose head is a small furnace."""
    hand, way = shaft(s, pose)
    m.tube([hand - way * 22, hand + way * 22], 1.35, "leather", detail=10)
    place = along(hand + way * 20, hand + way * 40)
    town.box(m, place @ translate(0, 0, 0), (9, 15, 11), "black iron")
    for side in (-1, 1):
        town.box(m, place @ translate(0, side * 7.6, 0.8), (11, 3, 9.4), "gold")
        m.blob(place @ frame(0, side * 9.4, 5.5), (3, 0.8, 3), "lava", detail=12)
        m.blob(place @ frame(side * 4.6, 0, 5.5), (0.7, 4.2, 2.6), "lava", detail=12)
    town.spike(m, place @ Vector((0, 0, 10)), place @ Vector((0, 0, 18)), 2.4, "gold")
    town.flames(m, place @ translate(0, 0, 11), 3 + 4 * pose["power"], phase, count=6, seed=9)


# ---------------------------------------------------------------- The Fourfold


def fourfold_head(m, head, phase):
    del phase
    m.blob(head @ translate(0.6, 0, 2), (4.6, 4.3, 5.6), "mane")
    for side in (-1, 1):
        m.blob(head @ translate(5.7, side * 2.2, 3.0), (0.9, 1.5, 1.0), "white fire", detail=10)
    m.blob(head @ translate(-0.8, 0, 5.2), (6.2, 5.8, 6.2), "white", square=(0.95, 1.0), detail=30)
    # A smooth golden mask, open at the eyes.
    m.blob(head @ translate(2.4, 0, -1.2), (4.7, 4.7, 4.4), "gold", square=(0.85, 0.9), detail=24)
    m.tube([head @ Vector((5.2, 0, 8)), head @ Vector((6.9, 0, 4)), head @ Vector((7.4, 0, 0.6))], [1.0, 1.2, 0.9], "gold", sharp=180, detail=8)
    for side in (-1, 1):
        m.tube([head @ Vector((5.6, side * 0.6, 5.4)), head @ Vector((5.2, side * 3.4, 5.2)), head @ Vector((2.4, side * 5.4, 4.2)), head @ Vector((-2.0, side * 5.8, 4.4))], [0.9, 1.0, 1.0, 0.8], "gold", sharp=180, detail=8)
        # Wings made of crystals, one color for every element.
        for i, (material, angle, size) in enumerate((("fire", 14, 8.4), ("blue flame", 38, 7.2), ("moss", 62, 5.8))):
            crystal(m, head @ translate(-1.5 - 1.4 * i, side * 5.2, 5.4 - 0.6 * i) @ rotate(side * -34, -angle, 0), size, material)
    crystal(m, head @ translate(4.6, 0, 8.2) @ rotate(0, -8, 0), 7.4, "blue flame")
    m.lathe(head @ translate(4.4, 0, 7.4), [(2.6, 0), (3.0, 1.4), (1.6, 2.2)], "gold", detail=12)
    m.ring(head @ translate(-0.4, 0, -4.4), [(4.8, -0.8), (6.2, -0.8), (6.0, 1.4), (4.8, 1.4)], "gold", detail=24)


def fourfold_weapon(m, s, pose, phase):
    """A staff with four stones around a light."""
    hand, way = shaft(s, pose)
    m.tube([hand - way * 30, hand + way * 26], 1.3, "white", detail=10)
    place = along(hand + way * 26, hand + way * 46)
    for i, material in enumerate(("fire", "blue flame", "moss", "cloud")):
        a = 90 * i + 360 * phase / 4
        m.tube([place @ Vector((0, 0, -2)), place @ rotate(0, 0, a) @ Vector((6.4, 0, 1)), place @ rotate(0, 0, a) @ Vector((7.2, 0, 8)), place @ rotate(0, 0, a) @ Vector((4.4, 0, 13))], [1.2, 1.1, 0.9, 0.3], "gold", sharp=180, detail=8)
        crystal(m, place @ rotate(0, 0, a + 45) @ translate(5.6, 0, 2), 4.4, material)
    size = 3.6 + 2.4 * pose["power"]
    m.blob(place @ translate(0, 0, 7), (size, size, size), "white fire", detail=16)


# ---------------------------------------------------------------- The Duskmarch


def dusk_head(m, head, phase):
    m.blob(head @ translate(0.6, 0, 1.8), (4.7, 4.3, 5.8), "mane")
    for side in (-1, 1):
        m.blob(head @ translate(5.0, side * 1.9, 2.6), (0.7, 1.15, 0.7), "white fire", detail=10)
        # Cheek guards.
        m.plate(head @ frame(2.6, side * 4.6, 0.6, rz=side * -22), [(-4.0, -5.8), (2.4, -6.4), (3.4, -1), (2.0, 2.6), (-4.0, 2.6)], 1.5, "steel", bulge=0.5)
        m.lathe(head @ frame(-0.8, side * 5.6, 3.6, rx=side * -90), [(2.3, -0.4), (2.3, 0.6), (0.8, 1.2)], "gold", detail=16)
    m.lathe(head @ translate(-0.4, 0, 4.4), [(6.6, -0.6), (6.4, 1.4), (5.4, 5.0), (3.0, 7.8), (0.4, 9.4)], "steel", detail=28)
    m.ring(head @ translate(-0.4, 0, 4.6), [(6.0, -1.1), (7.1, -1.1), (7.0, 1.1), (6.0, 1.1)], "gold", detail=28)
    m.tube([head @ Vector((6.4, 0, 5.4)), head @ Vector((7.2, 0, 2.4)), head @ Vector((6.9, 0, -0.8))], [1.3, 1.0, 0.8], "gold", sharp=180, detail=8)
    # A tail of a horse falls from the top of the helmet to the back.
    m.lathe(head @ translate(-0.4, 0, 13), [(1.7, 0), (1.5, 4), (2.3, 5.4)], "gold", detail=12)
    generator = np.random.default_rng(5)
    for i in range(16):
        side = generator.uniform(-1, 1)
        sway = 1.6 * math.sin(2 * math.pi * phase + i)
        path = [(-0.4, 0.5 * side, 17.4), (-4 - generator.uniform(0, 2), 2 * side, 22 - generator.uniform(0, 3)), (-12 - generator.uniform(0, 3), 4 * side + sway * 0.4, 15 - generator.uniform(0, 4)), (-14 - generator.uniform(0, 4), 6 * side + sway, 1 - generator.uniform(0, 7))]
        m.tube([head @ Vector(p) for p in path], [1.3, 1.6, 1.4, 0.2], "white", sharp=180, detail=7)


def dusk_weapon(m, s, pose, phase):
    """A long sword and a round shield."""
    del phase
    hand, way = shaft(s, pose)
    m.tube([hand - way * 6, hand + way * 4], 1.3, "leather", detail=10)
    m.blob(translate(*(hand - way * 7)), (2.0, 2.0, 2.0), "gold", detail=12)
    place = along(hand + way * 3.6, hand + way * 50)
    m.tube([place @ Vector((0, -6.6, 1.4)), place @ Vector((0, 0, 0)), place @ Vector((0, 6.6, 1.4))], [1.1, 1.5, 1.1], "gold", sharp=180, detail=8)
    glow = "white fire" if pose["power"] > 0.5 else "steel"
    m.plate(place @ rotate(0, 0, 90), [(-2.3, 0), (2.3, 0), (1.9, 34), (0, 41), (-1.9, 34)], 1.3, glow, bulge=0.4)
    arm = s.far
    shield = along(arm.hand + s.chest.to_3x3() @ Vector((1.5, 3.0, 2)), arm.hand + s.chest.to_3x3() @ Vector((8, 12, 3)))
    m.lathe(shield, [(12.6, 0), (12.2, 1), (8, 2.8), (3, 3.8), (0.2, 4)], "violet", detail=30)
    m.ring(shield, [(11.6, -0.4), (13.4, -0.4), (13.2, 1.8), (11.6, 1.8)], "gold", detail=30)
    m.lathe(shield @ translate(0, 0, 3), [(3.6, 0), (3.2, 1.8), (1.0, 3.2)], "gold", detail=16)
    for i in range(6):
        ray = shield @ rotate(0, 0, 60 * i)
        m.tube([ray @ Vector((4.4, 0, 3.7)), ray @ Vector((10.4, 0, 2.2))], [0.9, 0.4], "gold", sharp=180, detail=6)


LOOKS = {
    "cinder_court": {"plate": "black iron", "trim": "gold", "cloth": "crimson", "under": "coal", "cape": "crimson", "head": cinder_head, "weapon": cinder_weapon},
    "fourfold": {"plate": "white", "trim": "gold", "cloth": "blue", "under": "leather", "cape": "blue", "head": fourfold_head, "weapon": fourfold_weapon},
    "duskmarch": {"plate": "iron", "trim": "gold", "cloth": "violet", "under": "raven", "cape": "violet", "head": dusk_head, "weapon": dusk_weapon},
}


def model(name, pose, armed=True):
    pose = {**STAND, **pose}
    look = LOOKS[name]
    m = Model()
    s = skeleton(BUILD, pose)
    phase = pose["wind"]
    armor(m, s, look)
    cape(m, s, look["cape"], pose["wind"])
    m.limb(s.chest @ Vector((0, 0, 14)), s.head @ Vector((0, 0, 0)), 4.4, 4.2, look["under"])
    look["head"](m, s.head, phase)
    if armed:
        look["weapon"](m, s, pose, phase)
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def poses():
    """Images have the same meaning as in the original game: 1 is standing, 2-4 cast a spell on everybody, 5-7 up and down, 8-10 are idle."""
    lifted = {"near_hand": (9, -17, 20), "weapon": (-0.12, -0.25, 1), "far_hand": (8, 17, 6), "bow": -4, "nod": -8, "wind": 0.3, "power": 0.6}
    raised = {**lifted, "near_hand": (9, -11, 33), "far_hand": (6, 21, 17), "bow": -8, "nod": -14, "wind": 0.7, "power": 1.0, "root": (0, 0, 0)}
    ready = {"near_hand": (13, -16, 8), "weapon": (1.0, -0.4, 0.55), "wind": 0.2, "power": 0.3, "turn": 8, "near_foot": (7, -3, 0, 0)}
    up = {**ready, "near_hand": (17, -8, 24), "weapon": (0.8, 0.1, 0.75), "bow": 4, "turn": 18, "nod": -12, "wind": 0.6, "power": 1.0}
    down = {**ready, "near_hand": (18, -8, 6), "weapon": (1.0, 0.1, -0.12), "bow": 12, "turn": 18, "nod": 8, "wind": 0.6, "power": 1.0}
    look = {"look": -26, "wind": 0.35, "far_hand": (7, 15, -6)}
    return [{}, {}, lifted, mix({**STAND, **lifted}, {**STAND, **raised}, 0.6), raised, ready, up, down,
            {**look, "look": -14}, look, {"wind": 0.6, "root": (0, 0, -1.6), "bow": 2, "near_hand": (8, -20, -0.8)}]


BATTLE_ZOOM = 1.0

# Middle tones of portraits are made darker, see studio.render().
PORTRAIT_TONE = 1.6


def battle_images(name):
    """The place of the images is relative to the point between the feet."""
    # Feet stand on the same line as the ones of creatures.
    lift = studio.lowest_row(model(name, poses()[1])) * BATTLE_ZOOM + 1
    settings = {"zoom": BATTLE_ZOOM, "battle": True, "lift": lift}
    settings["tone"] = studio.render(model(name, poses()[1]), **settings, shadow=False, measure=find_tone)
    result = [studio.render(model(name, pose), **settings) for pose in poses()[1:]]
    return [result[0], *result]


# ---------------------------------------------------------------- Portraits

# Size, how many times the figure is larger than on the battlefield, height of the middle of the picture, and the length of the flagpole.
PORTRAITS = (((84, 81), 2.3, 63, 7), ((84, 81), 2.3, 63, 7), ((101, 93), 2.7, 63, 8), ((30, 22), 0.86, 66, None))
SCENERY = {"cinder_court": (330, 20), "fourfold": (300, 12), "duskmarch": (170, 16)}

PORTRAIT = {"yaw": -44, "near_hand": (5, -17, -6), "look": -10, "nod": 0, "wind": 0.15, "power": 0.2}


def portraits(name, scenery):
    """'scenery' is the picture of the town without buildings."""
    result = []
    for (width, height), zoom, middle, pole in PORTRAITS:
        m = model(name, PORTRAIT, armed=False)
        area = (-width // 2, round(-middle * zoom * 0.97 - height / 2))
        sprite = studio.render(m, zoom=zoom, elevation=math.radians(7), shadow=False, area=(*area, area[0] + width, area[1] + height), samples=40, tone=PORTRAIT_TONE)
        x, y = SCENERY[name]
        pixels = town.darker(scenery[y : y + height, x : x + width]).copy()
        if pole is not None:
            pixels[pole:, 7 if width < 90 else 9] = 53
            pixels[pole:, 8 if width < 90 else 10] = 59
            pixels[pole - 3 : pole, 7 if width < 90 else 9] = 115
        left, top = sprite.x - area[0], sprite.y - area[1]
        rows, columns = sprite.pixels.shape
        place = pixels[top : top + rows, left : left + columns]
        solid = sprite.transform == studio.TRANSFORM_OPAQUE
        place[solid] = sprite.pixels[solid]
        result.append(studio.Sprite(pixels, np.full(pixels.shape, studio.TRANSFORM_OPAQUE), 0, 0))
    return result
