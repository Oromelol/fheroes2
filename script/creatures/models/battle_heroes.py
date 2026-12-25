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


"""Heroes on the battlefield: a rider for every new town."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
import numpy as np
from mathutils import Matrix, Vector

import captains
import hero_portraits as people
import studio
import town
from animation import find_tone
from horse import HORSE_STAND, horse
from humanoid import Build, skeleton
from studio import Model, frame, mix, rotate, translate
from town_fourfold import crystal

BUILD = Build(
    hip_height=0, hip_width=6, thigh=15, shin=14, waist=8, chest=15, shoulder_width=10.5, shoulder_height=13.5,
    upper_arm=12, forearm=12, neck=(1.4, 0, 19.5),
)

STAND = {
    **HORSE_STAND, "front_far": (3, 0), "bow": 0, "turn": 0, "nod": 0, "look": -16,
    "near_hand": (9, -17, 3), "far_hand": (12, 7, -3), "far_elbow": (-0.5, 1, -0.5), "weapon": (0.1, -0.35, 1.0), "wind": 0.0, "power": 0.0,
}

YAW = -52
ZOOM = 0.86

# The flag is drawn by the game, but not its pole. These are its columns and its tip, relative to the origin of a hero.
POLE_X, POLE_TOP = 10, -111
POLE_COLORS = (53, 59)
POLE_TIP = 115


def person(m, place, make):
    """The head of a portrait in the size of the battlefield."""
    other = Model()
    make(other, dressed=False)
    # The neck of a portrait is at the height of 52, its face looks forward.
    town.insert(m, other, place @ Matrix.Scale(0.74, 4) @ translate(0, 0, -53))


def ashlord(m, s, pose):
    """He rides a black horse with a mane of fire, and has a hammer with a furnace inside."""
    person(m, s.head, people.ashkarel)
    for i in range(7):
        a = math.radians(105 + 25 * i)
        foot = Vector((-1 + 6 * math.cos(a), 7.4 * math.sin(a), 17))
        m.tube([s.chest @ foot, s.chest @ (foot * 1.12 + Vector((0, 0, 7)))], [2.4, 0.4], "gold", sharp=180, detail=8)
    captains.cinder_weapon(m, s, pose, pose["wind"])


def primalist(m, s, pose):
    """She rides a white horse and carries a staff with four stones."""
    person(m, s.head, people.tamsel)
    for side in (-1, 1):
        crystal(m, s.chest @ frame(-1, side * 12, 14, rx=side * -30), 7, ("fire", "blue flame")[side > 0])
    captains.fourfold_weapon(m, s, pose, pose["wind"])


def reeve(m, s, pose):
    """An old rider with a hood and a long sword."""
    person(m, s.head, people.harrow)
    captains.dusk_weapon(m, s, pose, pose["wind"])


LOOKS = {
    "cinder_court": {"rider": ashlord, "horse": {"cloth": "crimson", "trim": "gold", "coat": "raven", "mane": "fire", "armor": "black iron"}},
    "fourfold": {"rider": primalist, "horse": {"cloth": "blue", "trim": "gold", "coat": "feather", "mane": "gilded"}},
    "duskmarch": {"rider": reeve, "horse": {"cloth": "violet", "trim": "gold", "coat": "menhir", "mane": "mane"}},
}


def model(name, pose):
    pose = {**STAND, **pose}
    m = Model()
    look = LOOKS[name]
    saddle, stirrups = horse(m, pose, **look["horse"])
    s = skeleton(BUILD, {
        "root": tuple(saddle.translation), "bow": pose["bow"], "turn": pose["turn"], "nod": pose["nod"], "look": pose["look"],
        "near_hand": pose["near_hand"], "far_hand": pose["far_hand"], "far_elbow": pose["far_elbow"],
        "near_foot": (stirrups[0].x, stirrups[0].y + 8, stirrups[0].z - 5, 0),
        "far_foot": (stirrups[1].x, stirrups[1].y - 8, stirrups[1].z - 5, 0),
    })
    clothes = captains.LOOKS[name]
    captains.armor(m, s, clothes)
    captains.cape(m, s, clothes["cape"], pose["wind"], 36)
    look["rider"](m, s, pose)
    m.transformed(rotate(0, 0, YAW))
    return m


def poses():
    """Their order is described in 'CustomTown', the first image is not used."""
    sad = {"nod": 20, "bow": 7, "near_hand": (9, -17, 0), "look": -10}
    sadder = {"nod": 34, "bow": 13, "near_hand": (9, -17, -3), "far_hand": (13, 3, 14), "look": 0}
    lift = {"near_hand": (7, -17, 14), "weapon": (0.0, -0.3, 1), "nod": -6, "bow": -3, "wind": 0.3}
    triumph = {"near_hand": (6, -14, 30), "weapon": (-0.15, -0.25, 1), "nod": -14, "bow": -8, "wind": 0.7, "far_hand": (10, 14, 4)}
    all_up = {**triumph, "far_hand": (8, 20, 24), "power": 1.0}
    ready = {"near_hand": (15, -15, 9), "weapon": (0.9, -0.4, 0.6), "turn": 8, "wind": 0.2, "power": 0.3}
    up = {**ready, "near_hand": (18, -8, 24), "weapon": (0.8, 0.0, 0.8), "bow": 4, "turn": 16, "nod": -10, "wind": 0.6, "power": 1.0}
    down = {**ready, "near_hand": (19, -9, 6), "weapon": (1.0, 0.0, 0.1), "bow": 10, "turn": 16, "nod": 8, "wind": 0.6, "power": 1.0}
    start = STAND
    return [
        {}, {},
        mix(start, {**start, **sad}, 0.5), sad, mix({**start, **sad}, {**start, **sadder}, 0.6), sadder,
        lift, mix({**start, **lift}, {**start, **triumph}, 0.55), triumph, {**triumph, "near_hand": (6, -14, 33), "wind": 1.0},
        {**lift, "far_hand": (9, 17, 8), "power": 0.5}, all_up,
        ready, up, down,
        {"look": -4, "wind": 0.2}, {"look": 8, "wind": 0.35}, {"look": -4, "wind": 0.2, "head": 5}, {"neck": 6, "head": 8, "tail": 0.15, "wind": 0.15},
    ]


COUNT = 19


def settings(name):
    result = {"zoom": ZOOM, "battle": True, "lift": studio.lowest_row(model(name, {})) * ZOOM + 1}
    return {**result, "tone": studio.render(model(name, {}), **result, shadow=False, measure=find_tone)}


def with_pole(sprite):
    """Draw the pole of the flag behind the hero."""
    top = min(sprite.y, POLE_TOP)
    height = sprite.y + sprite.pixels.shape[0] - top
    pixels = np.zeros((height, sprite.pixels.shape[1]), sprite.pixels.dtype)
    transform = np.full(pixels.shape, studio.TRANSFORM_SKIP, sprite.transform.dtype)
    pixels[sprite.y - top :], transform[sprite.y - top :] = sprite.pixels, sprite.transform
    column = POLE_X - sprite.x
    for x, color in ((-1, 36), (0, POLE_COLORS[0]), (1, POLE_COLORS[1]), (2, 36)):
        rows = np.arange(height)
        # It ends where the horse or the rider covers it.
        free = (transform[:, column + x] != studio.TRANSFORM_OPAQUE) & (rows >= POLE_TOP - top) & (rows < -24 - top)
        pixels[free, column + x] = color
        transform[free, column + x] = studio.TRANSFORM_OPAQUE
    pixels[POLE_TOP - top : POLE_TOP - top + 3, column : column + 2] = POLE_TIP
    return studio.Sprite(pixels, transform, sprite.x, top)


def image(name, number, options):
    return with_pole(studio.render(model(name, poses()[number]), **options))
