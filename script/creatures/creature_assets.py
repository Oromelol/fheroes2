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


"""Common code to store creature images, animations and sounds in an H2D file."""

import struct
import zlib

import numpy as np

H2D_MAGIC = b"H2D\x03"

SOUND_SAMPLE_RATE = 22050

# Values of the transform layer. See Image class in src/engine/image.h.
TRANSFORM_OPAQUE = 0
TRANSFORM_SKIP = 1
TRANSFORM_SHADOW = 3

# The order must be the same as in Bin_Info::MonsterAnimInfo::ANIM_TYPE in src/fheroes2/agg/bin_info.h.
ANIMATION_TYPES = (
    "MOVE_START MOVE_TILE_START MOVE_MAIN MOVE_TILE_END MOVE_STOP MOVE_ONE TEMPORARY STATIC "
    "IDLE1 IDLE2 IDLE3 IDLE4 IDLE5 DEATH WINCE_UP WINCE_END "
    "ATTACK1 ATTACK1_END DOUBLEHEX1 DOUBLEHEX1_END ATTACK2 ATTACK2_END DOUBLEHEX2 DOUBLEHEX2_END "
    "ATTACK3 ATTACK3_END DOUBLEHEX3 DOUBLEHEX3_END "
    "SHOOT1 SHOOT1_END SHOOT2 SHOOT2_END SHOOT3 SHOOT3_END"
).split()

MAX_FRAMES_PER_ANIMATION = 16

MAX_MISSILE_ANGLES = 12


class Sprite:
    """Palette indices, transform layer and the position relative to the anchor point."""

    def __init__(self, pixels, transform, x, y):
        self.pixels = np.asarray(pixels, dtype=np.uint8)
        self.transform = np.asarray(transform, dtype=np.uint8)
        self.x = x
        self.y = y

        assert self.pixels.shape == self.transform.shape and self.pixels.size > 0

    def cropped(self):
        """Remove fully transparent borders."""
        ys, xs = np.nonzero(self.transform != TRANSFORM_SKIP)
        area = np.s_[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
        return Sprite(
            self.pixels[area],
            self.transform[area],
            self.x + int(xs.min()),
            self.y + int(ys.min()),
        )

    def mirrored(self):
        """Flip horizontally around the anchor point."""
        return Sprite(
            self.pixels[:, ::-1],
            self.transform[:, ::-1],
            -self.x - self.pixels.shape[1],
            self.y,
        )

    def encode(self):
        height, width = self.pixels.shape
        header = struct.pack("<iiiiB", width, height, self.x, self.y, 0)
        return header + self.pixels.tobytes() + self.transform.tobytes()


def sprite_from_png(png_path, palette_path, x, y):
    """Load hand-drawn art. Transparent pixels are skipped and semi-transparent black pixels become a shadow.

    The palette is KB.PAL extracted from HEROES2.AGG by the extractor tool.
    """
    from PIL import Image  # pylint: disable=import-outside-toplevel

    with open(palette_path, "rb") as file:
        palette = np.frombuffer(file.read(), dtype=np.uint8).reshape(256, 3).astype(int)

    # The engine expands 6-bit palette values in the same way.
    palette = palette * 4

    # Colors 214-241 are used by the game for color cycling, the rest of skipped colors are mostly duplicates of black.
    usable = np.arange(10, 214)

    image = np.asarray(Image.open(png_path).convert("RGBA")).astype(int)
    distance = ((image[:, :, None, :3] - palette[usable][None, None]) ** 2).sum(axis=3)
    pixels = usable[distance.argmin(axis=2)]

    alpha = image[:, :, 3]
    transform = np.where(alpha >= 192, TRANSFORM_OPAQUE, TRANSFORM_SKIP)
    transform[(alpha >= 32) & (alpha < 192)] = TRANSFORM_SHADOW
    pixels[transform != TRANSFORM_OPAQUE] = 0

    return Sprite(pixels, transform, x, y)


def missile_sprite(sprite, angle):
    """Prepare an image of a missile flying to the right at the given angle in degrees, positive angles are directed up.

    The sprite position must be relative to the front of the missile, for example, to the arrowhead.
    The game counts Y position from the bottom of the image for missiles flying up.
    """
    height = sprite.pixels.shape[0]
    y = -height - sprite.y if angle > 0 else sprite.y
    return Sprite(sprite.pixels, sprite.transform, sprite.x, y)


def build_animation(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    sequences,
    x_offsets,
    move_speed,
    idle_priorities,
    idle_delay,
    shoot_speed=0,
    missile_offsets=(),
    missile_angles=(),
    flight_speed=0,
):
    """Create the content of a BIN file. See Bin_Info::MonsterAnimInfo in src/fheroes2/agg/bin_info.cpp.

    sequences:       animation type -> list of battlefield frame IDs
    x_offsets:       animation type -> horizontal offset of each frame, only for MOVE_* animations
    move_speed:      time in milliseconds to move by one cell
    idle_priorities: probability of each IDLE animation
    idle_delay:      average time in milliseconds between idle animations

    The following values are only for shooting creatures, which also must have SHOOT1-SHOOT3 (up, forward, down) animations:

    shoot_speed:     duration of the shooting animation in milliseconds
    missile_offsets: 3 points (x, y) where the missile appears when shooting up, forward and down
    missile_angles:  angle of each missile image in degrees from the highest to the lowest, for example, 90, 45, 0, -45, -90

    flight_speed:    only for flying creatures, distance in pixels covered by one cycle of the MOVE_MAIN animation
    """
    data = bytearray(821)

    for name, offsets in x_offsets.items():
        assert len(offsets) == len(sequences[name])
        struct.pack_into(
            f"<{len(offsets)}b", data, 5 + ANIMATION_TYPES.index(name) * 16, *offsets
        )

    data[117] = len(idle_priorities)
    for i, priority in enumerate(idle_priorities):
        struct.pack_into("<f", data, 118 + i * 4, priority)
        struct.pack_into("<I", data, 138 + i * 4, idle_delay)

    struct.pack_into(
        "<IIII", data, 158, idle_delay, move_speed, shoot_speed, flight_speed
    )

    is_shooter = "SHOOT2" in sequences
    assert (
        is_shooter == bool(shoot_speed) == bool(missile_offsets) == bool(missile_angles)
    )

    if is_shooter:
        assert all(
            name + end in sequences
            for name in ("SHOOT1", "SHOOT2", "SHOOT3")
            for end in ("", "_END")
        )
        assert len(missile_offsets) == 3
        assert len(missile_angles) <= MAX_MISSILE_ANGLES
        assert list(missile_angles) == sorted(missile_angles, reverse=True)

        for i, (x, y) in enumerate(missile_offsets):
            struct.pack_into("<hh", data, 174 + i * 4, x, y)

        data[186] = len(missile_angles)
        struct.pack_into(f"<{len(missile_angles)}f", data, 187, *missile_angles)

    if not is_shooter:
        # The game uses these animations when an attack hits two cells, without them such an attack is not animated.
        sequences = dict(sequences)
        for number in "123":
            for end in ("", "_END"):
                if f"ATTACK{number}{end}" in sequences:
                    sequences.setdefault(f"DOUBLEHEX{number}{end}", sequences[f"ATTACK{number}{end}"])

    for name, frames in sequences.items():
        assert 0 < len(frames) <= MAX_FRAMES_PER_ANIMATION
        index = ANIMATION_TYPES.index(name)
        data[243 + index] = len(frames)
        data[277 + index * 16 : 277 + index * 16 + len(frames)] = bytes(frames)

    return bytes(data)


def encode_sound(samples):
    """Convert floating point samples (-1..1, 22050 Hz, mono) into the 82M format: unsigned 8-bit PCM without a header."""
    return (
        np.clip(np.round(np.asarray(samples) * 127 + 128), 0, 255)
        .astype(np.uint8)
        .tobytes()
    )


def write_h2d(path, files, extra_info):
    """Write an H2D file. The format is described by H2DWriter::write() in src/engine/h2d_file.cpp."""
    info = extra_info.encode()
    entries = [
        (name.encode(), zlib.compress(data, 9)) for name, data in sorted(files.items())
    ]

    offset = 8 + sum(16 + len(name) + len(info) for name, _ in entries)
    header = H2D_MAGIC + struct.pack("<I", len(entries))

    for name, data in entries:
        header += struct.pack("<II", offset, len(data))
        header += struct.pack("<I", len(name)) + name
        header += struct.pack("<I", len(info)) + info
        offset += len(data)

    with open(path, "wb") as file:
        file.write(header + b"".join(data for _, data in entries))
