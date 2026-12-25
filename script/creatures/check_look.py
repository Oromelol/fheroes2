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

"""Check that creatures on the battlefield look like the ones of the original game: outlines, brightness, feet, shadows and sizes.

Usage: check_look.py [creature ...], all creatures from the folder "rendered" by default. It measures the first battlefield frame, in which
a creature stands. The limits come from measurements of 19 original creatures. No files of the game are needed.
"""

import os
import sys

import numpy as np

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [FOLDER, os.path.join(FOLDER, "models")]

import palette  # noqa: E402 pylint: disable=wrong-import-position
import rendered  # noqa: E402 pylint: disable=wrong-import-position
from creature_assets import TRANSFORM_OPAQUE, TRANSFORM_SHADOW  # noqa: E402 pylint: disable=wrong-import-position

# Creatures which take two cells.
WIDE = "banneret far_outrider galewing lancer magma_scorpion moorhorn outrider".split()

# Creatures which hover above the ground or float, so their lowest pixel is higher.
HOVERING = "duskwraith ember_bat galewing high_sentinel sentinel shade".split()

# The tallest original creature is a Black Titan. Tips of wings and weapons may stick out a little, so the body has its own limit:
# it is the width without 5% of the pixels at each side. Keys tell whether a creature takes two cells.
MAX_HEIGHT = 104
MAX_WIDTH = {False: 80, True: 80}
MAX_BODY_WIDTH = {False: 58, True: 70}

# The number of creatures two rows behind this one: left, right, top, bottom. A creature may hide only a part of it.
COUNTER = (11, 31, -94, -84)
MAX_HIDDEN = 25


def measure(sprite):
    """Return measurements of a sprite. Positions are relative to the anchor point."""
    body = np.pad(sprite.transform == TRANSFORM_OPAQUE, 1)
    brightness = np.pad(palette.BRIGHTNESS[sprite.pixels], 1)
    inner = body & np.roll(body, 1, 0) & np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1)
    edge = brightness[body & ~inner]
    values = brightness[body]
    rows, columns = body.nonzero()

    result = {
        "outline 16": (edge < 16).mean() * 100,
        "outline 40": (edge < 40).mean() * 100,
        "5%": np.percentile(values, 5),
        "median": np.median(values),
        "95%": np.percentile(values, 95),
        "average": values.mean(),
        "dark": (brightness[inner] < 16).mean() * 100,
        "feet": rows.max() - 1 + sprite.y,
        "height": rows.max() - rows.min() + 1,
        "width": columns.max() - columns.min() + 1,
        "body width": np.percentile(columns, 95) - np.percentile(columns, 5) + 1,
    }
    left, right, top, bottom = COUNTER
    hidden = (columns - 1 + sprite.x >= left) & (columns - 1 + sprite.x < right) & (rows - 1 + sprite.y >= top) & (rows - 1 + sprite.y < bottom)
    result["hidden"] = hidden.sum() * 100 / ((right - left) * (bottom - top))
    rows, columns = (sprite.transform == TRANSFORM_SHADOW).nonzero()
    if rows.size:
        result["shadow"] = (columns.min() + sprite.x, columns.max() + sprite.x, rows.min() + sprite.y, rows.max() + sprite.y)
    return result


def problems(name, values):
    """Return the names of measurements which do not match the original creatures."""
    wide, hovers = name in WIDE, name in HOVERING
    shadow = values.get("shadow", (0, 0, 0, 0))
    center = 22 if wide else 0
    reach = 58 if wide else 38
    checks = {
        "outline": values["outline 16"] >= 75 and values["outline 40"] >= 90,
        "brightness": 38 <= values["average"] <= 110 and values["median"] <= 110 and values["95%"] >= 110 and values["5%"] <= 8,
        "feet": -8 <= values["feet"] <= -1 if hovers else -3 <= values["feet"] <= -1,
        "size": values["height"] <= MAX_HEIGHT and values["width"] <= MAX_WIDTH[wide] and values["body width"] <= MAX_BODY_WIDTH[wide],
        "counter": wide or values["hidden"] <= MAX_HIDDEN,
        "shadow": shadow[3] <= 0 and shadow[2] >= -30 and center - reach <= shadow[0] and shadow[1] <= center + reach,
    }
    return [key for key, passed in checks.items() if not passed]


def main():
    folder = os.path.join(FOLDER, "rendered")
    names = sys.argv[1:] or sorted(name[:-5] for name in os.listdir(folder) if name.endswith(".json"))
    failed = 0
    print("creature            <16 <40   5% med 95% avg dark feet  size   body hidden  shadow (left, right, top, bottom)")
    for name in names:
        images, _ = rendered.load(os.path.join(folder, name))
        if "battle" not in images:
            continue
        values = measure(images["battle"][0])
        wrong = problems(name, values)
        failed += bool(wrong)
        numbers = " ".join(f"{values[key]:3.0f}" for key in ("outline 16", "outline 40", "5%", "median", "95%", "average", "dark"))
        size = f"{values['height']}x{values['width']}"
        shadow = tuple(int(value) for value in values.get("shadow", ()))
        print(f"{name:19} {numbers}  {values['feet']:3} {size:>7} {values['body width']:4.0f} {values['hidden']:5.0f}%  {shadow} {'WRONG: ' + ', '.join(wrong) if wrong else ''}")
    print(f"{failed} of {len(names)} creatures do not match." if failed else "All creatures match.")
    sys.exit(failed > 0)


if __name__ == "__main__":
    main()
