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

"""Make animated previews of rendered creatures: preview.py KB.PAL output_folder name=asset[,asset] ...

KB.PAL is the palette of the original game, see docs/GRAPHICAL_ASSETS.md. The battlefield is drawn by this script.
"""

import os
import sys

import numpy as np
from PIL import Image

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(FOLDER))

import rendered  # pylint: disable=wrong-import-position

CELL = 44
WIDTH, HEIGHT = CELL * 7, 160
GROUND = 138  # position of the feet
ENLARGED = 3
FRAME_TIME = 90


def battlefield(width, height, seed=5):
    """Grass with a grid of cells, in indices of the palette."""
    generator = np.random.default_rng(seed)
    value = generator.normal(size=(height, width)) * 0.9
    for size, amount in ((3, 0.6), (9, 0.6), (28, 0.7)):
        coarse = generator.normal(size=(height // size + 2, width // size + 2)).astype(np.float32)
        smooth = Image.fromarray(coarse).resize(((width // size + 2) * size, (height // size + 2) * size), Image.Resampling.BICUBIC)
        value += np.asarray(smooth)[:height, :width] * amount
    ground = np.clip(np.round(97 + value * 1.1), 93, 102).astype(np.uint8)

    ys, xs = np.mgrid[0:height, 0:width]
    row = np.floor((ys - GROUND % 42 - 12) / 42).astype(int)
    inside = (ys - GROUND % 42 - 12) % 42
    shift = np.where(row % 2 == 0, 0, CELL // 2)
    across = (xs + shift) % CELL
    # Upper corners of cells are slanted.
    corner = inside < 11
    slope = np.abs(across - CELL / 2) / 2
    line = np.where(corner, np.abs(inside - slope) < 0.5, across == 0)
    ground[line] = np.minimum(ground[line] + 4, 104)
    return ground


def paste(target, sprite, x, y, shadow):
    height, width = sprite.pixels.shape
    left, top = x + sprite.x, y + sprite.y
    x0, y0 = max(left, 0), max(top, 0)
    x1, y1 = min(left + width, target.shape[1]), min(top + height, target.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    area = np.s_[y0:y1, x0:x1]
    source = np.s_[y0 - top : y1 - top, x0 - left : x1 - left]
    transform, pixels = sprite.transform[source], sprite.pixels[source]
    target[area] = np.where(transform == 0, pixels, np.where(transform == 3, shadow[target[area]], target[area]))


def timeline(info):
    """List of (frame, position) which shows every action."""
    moves = info["sequences"]
    result = []
    x = 0

    def play(*names, repeat=1):
        for _ in range(repeat):
            for name in names:
                result.extend((frame, x) for frame in moves.get(name, ()))

    def hold(count):
        result.extend([(0, x)] * count)

    constantly = info["timing"]["idle_delay"] < 1000
    if constantly:
        play("IDLE1", repeat=2)
    else:
        hold(3)
        play("IDLE1")
        hold(2)
        play("IDLE2")
    if "MOVE_ONE" in moves:
        for _ in range(2):
            play("MOVE_MAIN")
            x += CELL
    else:
        play("MOVE_START")
        count = len(moves["MOVE_MAIN"]) * 2
        for i in range(count):
            result.append((moves["MOVE_MAIN"][i % (count // 2)], round((i + 1) * 2 * CELL / count)))
        x = 2 * CELL
        play("MOVE_STOP")
    hold(2)
    if "SHOOT2" in moves:
        play("SHOOT2")
        shot = len(result)
        play("SHOOT2_END")
        play("IDLE1")
    else:
        shot = None
    for number in "213":
        play(f"ATTACK{number}")
        result.append(result[-1])
        play(f"ATTACK{number}_END")
        hold(1)
    play("WINCE_UP", "WINCE_END")
    hold(2)
    play("DEATH")
    result.extend([result[-1]] * 9)
    return result, shot


def lane(asset, background, shadow):
    images, info = rendered.load(os.path.join(os.path.dirname(FOLDER), "rendered", asset))
    steps, shot = timeline(info)
    frames = []
    for i, (frame, x) in enumerate(steps):
        picture = background.copy()
        start = 62
        paste(picture, images["battle"][frame], start + x, GROUND, shadow)
        if shot is not None and shot <= i < shot + 5:
            missile_x, missile_y = info["timing"]["missile_offsets"][1]
            middle = info["timing"]["missile_angles"].index(0)
            paste(picture, images["missile"][middle], start + x + missile_x + 30 + (i - shot) * 38, GROUND + missile_y, shadow)
        frames.append(picture)
    return frames


def save(path, frames, palette, scale):
    images = []
    for frame in frames:
        image = Image.fromarray(np.repeat(np.repeat(frame, scale, 0), scale, 1)).convert("P")
        image.putpalette(palette.tobytes())
        images.append(image)
    images[0].save(path, save_all=True, append_images=images[1:], duration=FRAME_TIME, loop=0, optimize=False, disposal=1)


def main():
    palette = np.fromfile(sys.argv[1], np.uint8).reshape(256, 3) * 4
    output = sys.argv[2]
    os.makedirs(output, exist_ok=True)

    usable = np.arange(10, 214)
    dark = palette.astype(int) * 0.62
    shadow = usable[((dark[:, None] - palette[usable].astype(int)[None]) ** 2).sum(axis=2).argmin(axis=1)].astype(np.uint8)
    background = battlefield(WIDTH, HEIGHT)

    everything = []
    for item in sys.argv[3:]:
        name, assets = item.split("=")
        lanes = [lane(asset, background, shadow) for asset in assets.split(",")]
        frames = [np.concatenate(rows) for rows in zip(*lanes)]
        save(os.path.join(output, name + ".gif"), frames, palette, ENLARGED)
        everything.append(frames)

    count = max(len(frames) for frames in everything)
    everything = [frames + [frames[-1]] * (count - len(frames)) for frames in everything]
    rows = []
    for i in range(0, len(everything), 2):
        pair = everything[i : i + 2]
        if len(pair) == 1:
            pair.append([np.zeros_like(pair[0][0])] * count)
        rows.append([np.concatenate(parts, axis=1) for parts in zip(*pair)])
    save(os.path.join(output, "game-size.gif"), [np.concatenate(parts) for parts in zip(*rows)], palette, 1)


if __name__ == "__main__":
    main()
