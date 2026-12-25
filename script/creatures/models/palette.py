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

"""Materials of creatures. A material is a range of colors of the game palette, from the darkest to the lightest one.

Only numbers of colors are used here, so the palette of the original game is not required to build creatures.
Colors 214-241 must not be used because the game changes them to animate water and lava.
"""

from collections import namedtuple

import numpy as np

# colors:    palette indices from dark to light
# warm:      the same for surfaces lit by a fire nearby, None if the material ignores it
# glow:      strength of light given by the material, 0 for ordinary materials
# gain, contrast, bias: how to convert brightness to a position within the range of colors
# weight:    values above 1 keep small bright details, such as eyes, from being lost when the image is reduced
Material = namedtuple(
    "Material", "colors warm glow roughness shine gain contrast weight outline"
)

GRAY = list(range(35, 9, -1))
BROWN = list(range(62, 36, -1))
BLUE = list(range(84, 62, -1))
GREEN = list(range(107, 84, -1))
GOLD = list(range(130, 107, -1))
PURPLE = list(range(151, 130, -1))
TEAL = list(range(174, 151, -1))
RED = list(range(197, 174, -1))
ORANGE = list(range(213, 197, -1))

EMBER = [196, 194, 192, 190, 188, 187, 208, 207, 206, 204, 202, 200, 199]


def material(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    colors, warm=None, glow=0.0, roughness=0.6, shine=0.3, gain=1.0, contrast=1.0, weight=1.0, outline=0.5
):
    return Material(colors, warm, glow, roughness, shine, gain, contrast, weight, outline)


FIRE = [195, 193, 191, 190, 189, 209, 208, 207, 207, 206, 206, 119, 117, 115, 114, 113, 112, 111, 110, 109]
WHITE_FIRE = [77, 73, 70, 67, 65, 63, 152, 11, 10, 10, 10]

MATERIALS = {
    # Common metals and cloth.
    "iron": material([35, 34, 33, 32, 32, 31, 31, 30, 30, 29, 28, 27, 26, 25, 24, 22, 20, 18, 16, 14], EMBER, roughness=0.3, shine=1.0, gain=0.8, contrast=1.2),
    # Stays dark next to fire.
    "black iron": material([35, 35, 34, 34, 33, 33, 32, 32, 31, 30, 29, 28, 26, 24, 22, 19, 16], None, roughness=0.3, shine=1.0, gain=0.75, contrast=1.2),
    "steel": material(GRAY[3:], EMBER, roughness=0.3, shine=1.0, contrast=1.2),
    "white": material(GRAY[5:], None, roughness=0.35, shine=0.8, gain=0.97, contrast=1.25),
    "gold": material(GOLD[2:], None, roughness=0.3, shine=0.9, contrast=1.2, weight=1.3),
    "leather": material(BROWN[2:18], EMBER),
    "dark": material(GRAY[0:9], EMBER[:7], gain=0.8),
    "blue": material(BLUE[2:18], None, contrast=1.1),
    "crimson": material(RED[2:18], EMBER, contrast=1.1),
    "violet": material(PURPLE[1:16], None, gain=0.95, contrast=1.25),
    # Shadows of feathers are neutral. Blue ones flicker when wings beat.
    "feather": material([24, 22, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 10], None, roughness=0.8, shine=0.05, gain=1.0, contrast=1.3, outline=0.6),
    "gilded": material([122, 120, 118, 117, 116, 115, 114, 113, 112, 111, 110, 109, 108, 10], None, roughness=0.8, shine=0.05, gain=0.9, contrast=1.3, outline=0.55),
    "horse": material([33, 31, 29, 27, 25, 24, 22, 20, 18, 17, 16, 15, 14, 13, 12], None, roughness=0.6, shine=0.4, gain=0.95, contrast=1.1),
    "mane": material(GRAY[0:12], None, gain=0.9),
    "holy": material([204, 201, 112, 111, 110, 109, 108, 10, 10], None, glow=2.5, weight=1.8, outline=0.7),
    "flame": material([195, 194, 193, 192, 191, 190, 189, 188, 209, 208, 208, 207, 207, 206, 206, 205, 117, 115], None, glow=1.5, contrast=1.2, outline=0.7),
    "white fire": material([77, 74, 71, 69, 68, 67, 66, 65, 155, 154, 153, 152, 152, 11, 10, 10], None, glow=1.0, weight=1.6, contrast=1.2, outline=0.7),
    "blue flame": material([82, 80, 78, 76, 74, 72, 71, 70, 69, 68, 67, 66, 65, 155, 154], None, glow=0.8, contrast=1.2, outline=0.6),
    "bone": material(BROWN[8:] + [10], None, roughness=0.5, shine=0.4, contrast=1.1, weight=1.2),
    "brown": material(BROWN[3:22], EMBER, contrast=1.1),
    "ochre": material([130, 128, 126, 124, 123, 122, 121, 120, 119, 118, 201, 200, 199], EMBER, contrast=1.1),
    # Demons.
    "coal": material(GRAY[0:16], EMBER, roughness=0.5, shine=0.7, gain=0.85, contrast=1.25),
    "ash": material([33, 31, 29, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16, 15], EMBER, roughness=0.7, contrast=1.2),
    "rust": material([35, 34, 62, 61, 61, 213, 212, 60, 211, 59, 210, 58, 209, 57, 55, 53, 51, 48, 44, 40], EMBER, roughness=0.35, shine=0.9, contrast=1.25),
    "brick": material([61, 212, 211, 210, 209, 208, 208, 207, 207, 206, 206, 205, 204], EMBER, roughness=0.8, shine=0.1, contrast=1.2),
    "wing": material([196, 195, 194, 193, 192, 191, 190, 189, 188, 187, 186, 185, 184], EMBER, roughness=0.6, shine=0.3, contrast=1.15),
    "hide": material(RED[1:15], EMBER, roughness=0.5, shine=0.5, contrast=1.1),
    "horn": material(BROWN[4:], None, roughness=0.4, shine=0.5, contrast=1.1, weight=1.2),
    "fire": material(FIRE, None, glow=6.0, weight=1.6, contrast=1.2, outline=0.6),
    # Lava in cracks and fire inside of armour. It is not as bright as an open flame.
    "lava": material([194, 192, 190, 189, 188, 209, 208, 207, 207, 206, 206, 205, 117, 115, 113, 112], None, glow=1.6, weight=1.3, contrast=1.15, outline=0.6),
    # Cloaks of wraiths.
    "shade": material([35, 151, 150, 149, 148, 147, 146, 145, 144, 143, 142, 141, 140, 138, 136], None, roughness=0.9, shine=0.05, gain=0.95, contrast=1.3),
    "dusk": material(GRAY[0:16], None, roughness=0.9, shine=0.05, gain=0.72, contrast=1.3),
    "skin": material([59, 57, 55, 53, 51, 49, 47, 45, 43, 42, 41, 40, 39, 38], None, roughness=0.7, shine=0.15, contrast=1.1),
    # Hair and coats of animals.
    "bay": material([35, 62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49, 48, 46], None, roughness=0.6, shine=0.4, contrast=1.2),
    "raven": material(GRAY[0:14], None, roughness=0.45, shine=0.7, gain=0.95, contrast=1.3),
    "shag": material([35, 62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49, 48, 47, 46, 44], None, roughness=0.9, shine=0.05, gain=1.0, contrast=1.3),
    "menhir": material([33, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16, 15, 14], None, roughness=0.9, shine=0.05, contrast=1.25),
    # Stone, water, wind and storm.
    "sandstone": material(BROWN[2:], None, roughness=0.9, shine=0.05, contrast=1.2),
    "granite": material(GRAY[3:22], None, roughness=0.9, shine=0.05, contrast=1.2),
    "basalt": material(GRAY[0:15], None, roughness=0.8, shine=0.15, gain=0.95, contrast=1.3),
    "moss": material([107, 105, 103, 101, 99, 97, 95, 93, 91, 89, 87, 86], None, roughness=1.0, shine=0.0, contrast=1.15),
    "water": material([174, 172, 170, 169, 168, 167, 166, 165, 164, 163, 162, 161, 160, 159, 158, 157, 156, 155, 154, 153, 152, 11, 10], None, roughness=0.12, shine=1.0, gain=0.9, contrast=1.15),
    "deep": material([174, 173, 172, 171, 170, 169, 168, 167, 166], None, roughness=0.4, shine=0.2, gain=0.7),
    "foam": material([164, 160, 157, 154, 153, 152, 13, 12, 11, 10, 10], None, roughness=0.8, shine=0.1, contrast=1.1, outline=0.6),
    "coral": material([194, 192, 190, 188, 187, 186, 185, 184, 183, 182, 181, 180, 179, 178, 177], None, roughness=0.6, contrast=1.1),
    "wind": material([168, 165, 162, 160, 158, 156, 155, 154, 153, 152, 13, 11, 10], None, roughness=0.7, shine=0.1, gain=0.82, contrast=1.35, outline=0.55),
    "storm": material([35, 35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17], None, roughness=1.0, shine=0.0, gain=0.95, contrast=1.35, outline=0.8),
    "cloud": material([30, 28, 26, 24, 22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10], None, roughness=1.0, shine=0.0, gain=1.0, contrast=1.15, outline=0.86),
    "lightning": material([118, 114, 112, 111, 110, 109, 10, 10, 10], None, glow=0.0, weight=2.2, gain=2.0, outline=0.8),
    # Glass with a bright light behind it.
    "pane": material([206, 119, 117, 115, 114, 113, 112, 111, 110, 109, 108], None, glow=2.0, weight=1.4, outline=0.7),
    "eye": material([202, 110, 108, 10], None, glow=3.0, weight=4.0, outline=1.0),
}


def colorize(names, best, light, warmth, depth, opaque):
    """Convert brightness of every pixel to a color. Contours and overlapping parts are darkened to be readable at the size of the game."""
    height, width = best.shape
    padded_depth = np.pad(np.where(opaque, depth, 1e6), 1, constant_values=1e6)
    padded = np.pad(opaque, 1)

    level = np.clip(light, 0, None) ** 0.75

    # Sharpen the light a bit, only within the creature.
    total, count = np.zeros_like(level), np.zeros_like(level)
    padded_level = np.pad(np.where(opaque, level, 0), 1)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            window = np.s_[1 + dy : 1 + dy + height, 1 + dx : 1 + dx + width]
            total += padded_level[window]
            count += padded[window]
    level = level + (level - total / np.maximum(count, 1)) * 0.55

    contour = np.zeros((height, width), bool)
    crease = np.zeros((height, width), bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        window = np.s_[1 + dy : 1 + dy + height, 1 + dx : 1 + dx + width]
        contour |= ~padded[window]
        crease |= padded[window] & (padded_depth[window] < depth - 5)

    pixels = np.zeros((height, width), np.uint8)
    for number, name in enumerate(names, 1):
        mask = opaque & (best == number)
        if not mask.any():
            continue
        info = MATERIALS[name]
        value = (level[mask] * info.gain - 0.5) * info.contrast + 0.5
        value = np.where(contour[mask], value * info.outline, value)
        value = np.where(crease[mask] & ~contour[mask], value * (0.5 + info.outline / 2) * 0.8, value)
        colors = np.array(info.colors)
        result = colors[
            np.clip(np.round(value * (len(colors) - 1)), 0, len(colors) - 1).astype(int)
        ]
        if info.warm:
            warm_colors = np.array(info.warm)
            amount = warmth[mask]
            position = np.clip(value * 0.5 + amount * 0.55, 0, 1)
            warm_result = warm_colors[
                np.round(position * (len(warm_colors) - 1)).astype(int)
            ]
            result = np.where(amount > 0.16, warm_result, result)
        pixels[mask] = result
    return pixels
