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

"""Skeleton of creatures with two arms and two legs."""

from collections import namedtuple
from types import SimpleNamespace

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from studio import bend, frame, rotate, translate

# All lengths are in pixels.
Build = namedtuple(
    "Build", "hip_height hip_width thigh shin waist chest shoulder_width shoulder_height upper_arm forearm neck"
)

# A pose is a dictionary. The near side is the right one, the far side is the left one.
#   root:             offset of the body from its usual place (x, y, z)
#   lean, twist, side: rotation of the hips
#   bow, turn, tip:   rotation of the chest relative to the hips
#   nod, look:        rotation of the head relative to the chest
#   near_foot, far_foot: (x, y, z, pitch) relative to the place under the hip
#   near_hand, far_hand: (x, y, z) relative to the chest
#   near_elbow, far_elbow: direction where the elbow points to, in the chest frame
#   fall:             rotation of the whole creature around its feet, z_fall lifts it afterwards
NEUTRAL = {
    "root": (0, 0, 0),
    "lean": 0,
    "twist": 0,
    "side": 0,
    "bow": 0,
    "turn": 0,
    "tip": 0,
    "nod": 0,
    "look": 0,
    "near_foot": (0, 0, 0, 0),
    "far_foot": (0, 0, 0, 0),
    "near_elbow": (-1, -0.6, -0.4),
    "far_elbow": (-1, 0.6, -0.4),
}


def skeleton(build, pose, near_hand=None, far_hand=None):
    """Return frames of all body parts. Hands can be given in the coordinates of the creature, for example, on a weapon."""
    pose = {**NEUTRAL, **pose}
    s = SimpleNamespace()

    hips = (
        translate(*pose["root"])
        @ translate(0, 0, build.hip_height)
        @ rotate(pose["side"], pose["lean"], pose["twist"])
    )
    chest = (
        hips
        @ translate(0, 0, build.waist)
        @ rotate(pose["tip"], pose["bow"], pose["turn"])
    )
    s.hips, s.chest = hips, chest
    s.head = (
        chest
        @ translate(*build.neck)
        @ rotate(0, pose["nod"], pose["look"])
    )

    for name, side in (("near", -1), ("far", 1)):
        hip = hips @ Vector((0, side * build.hip_width, 0))
        fx, fy, fz, pitch = pose[name + "_foot"]
        ankle = Vector((fx, side * (build.hip_width + 2) + fy, fz + 5))
        # The toes point slightly outwards.
        pole = (hips.to_3x3() @ Vector((1, side * 0.25, 0.0)))
        knee, ankle = bend(hip, ankle, build.thigh, build.shin, pole)
        foot = translate(*ankle) @ rotate(0, pitch, side * 12)

        shoulder = chest @ Vector((0, side * build.shoulder_width, build.shoulder_height))
        given = near_hand if name == "near" else far_hand
        hand = Vector(given) if given is not None else chest @ Vector(pose[name + "_hand"])
        elbow_pole = chest.to_3x3() @ Vector(pose[name + "_elbow"])
        elbow, hand = bend(shoulder, hand, build.upper_arm, build.forearm, elbow_pole)

        setattr(
            s,
            name,
            SimpleNamespace(
                side=side, hip=hip, knee=knee, ankle=ankle, foot=foot, shoulder=shoulder, elbow=elbow, hand=hand
            ),
        )
    return s


def fallen(pose):
    """The final rotation of a falling creature around its heels."""
    angle, lift = pose.get("fall", 0), pose.get("fall_lift", 0)
    slide = pose.get("fall_slide", 0)
    return frame(slide, 0, lift, ry=angle)


def aim(turn, *vector):
    """Hands are given relative to the chest. This converts directions of the creature to directions of a turned chest."""
    return tuple(rotate(0, 0, -turn) @ Vector(vector))
