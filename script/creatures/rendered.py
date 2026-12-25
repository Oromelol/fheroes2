"""Store rendered creatures as an image with all frames and a text file with their positions and animation.

Pixels of the image are not colors but numbers: 0 is for transparent pixels, 1 is for a shadow, the rest are indices in the game palette.
"""

import json
import os

import numpy as np

from creature_assets import (
    Sprite,
    TRANSFORM_OPAQUE,
    TRANSFORM_SHADOW,
    TRANSFORM_SKIP,
    build_animation,
)

SHEET_WIDTH = 1000

SHADOW = 1


def save(path, images, info):
    """Images are a dictionary: type of images -> list of sprites. The path must not have an extension."""
    from PIL import Image  # pylint: disable=import-outside-toplevel

    x, y, row_height = 0, 0, 0
    places = {}
    for name, sprites in images.items():
        places[name] = []
        for sprite in sprites:
            height, width = sprite.pixels.shape
            if x + width > SHEET_WIDTH:
                x, y, row_height = 0, y + row_height, 0
            places[name].append([x, y, width, height, int(sprite.x), int(sprite.y)])
            x, row_height = x + width, max(row_height, height)

    sheet = np.zeros((y + row_height, SHEET_WIDTH), np.uint8)
    for name, sprites in images.items():
        for sprite, (x, y, width, height, _, _) in zip(sprites, places[name]):
            values = np.where(sprite.transform == TRANSFORM_OPAQUE, sprite.pixels, 0)
            values[sprite.transform == TRANSFORM_SHADOW] = SHADOW
            sheet[y : y + height, x : x + width] = values

    Image.fromarray(sheet).save(path + ".png")

    lines = [f'  "{key}": {json.dumps(value)}' for key, value in {**info, "images": places}.items()]
    with open(path + ".json", "w", encoding="utf-8") as file:
        file.write("{\n" + ",\n".join(lines) + "\n}\n")


def load(path):
    """Return images in the same form as they are given to save(), and information about animation."""
    from PIL import Image  # pylint: disable=import-outside-toplevel

    with open(path + ".json", encoding="utf-8") as file:
        info = json.load(file)
    sheet = np.asarray(Image.open(path + ".png"))

    images = {}
    for name, places in info.pop("images").items():
        images[name] = []
        for x, y, width, height, left, top in places:
            values = sheet[y : y + height, x : x + width]
            transform = np.full(values.shape, TRANSFORM_OPAQUE)
            transform[values == 0] = TRANSFORM_SKIP
            transform[values == SHADOW] = TRANSFORM_SHADOW
            images[name].append(Sprite(np.where(values > SHADOW, values, 0), transform, left, top))
    return images, info


def build(path):
    """Return files of a creature for creatures.h2d."""
    images, info = load(path)
    asset = os.path.basename(path)

    files = {}
    for name, sprites in images.items():
        for i, sprite in enumerate(sprites):
            number = "" if name in ("icon", "portrait") else f"_{i:02}"
            files[f"{asset}_{name}{number}.image"] = sprite.encode()
    files[info["code"] + "_FRM.BIN"] = build_animation(info["sequences"], info["x_offsets"], **info["timing"])
    return files
