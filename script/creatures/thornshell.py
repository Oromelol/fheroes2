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


"""Placeholder art, animation and sounds of Thornshell: a thorny beetle.

Everything is drawn and synthesized by this script. Images consist of palette indices so no game file is needed.
"""

import math

import numpy as np

from creature_assets import (
    SOUND_SAMPLE_RATE,
    Sprite,
    TRANSFORM_OPAQUE,
    TRANSFORM_SHADOW,
    TRANSFORM_SKIP,
    build_animation,
    encode_sound,
)

CELL_WIDTH = 44

# Every image is drawn in higher resolution and then reduced.
SCALE = 4

# The size of the creature on the battlefield.
BATTLE_ZOOM = 0.85

# Material: the lightest and the darkest palette indices.
MATERIALS = {
    "shell": (42, 62),
    "moss": (87, 106),
    "thorn": (109, 127),
    "body": (45, 62),
    "head": (43, 61),
    "eye": (198, 206),
}
MATERIAL_NAMES = list(MATERIALS)

LIGHT = np.array([-0.45, -0.70, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


class Canvas:
    """The anchor point (0, 0) is the center of the creature's feet, Y axis is directed down."""

    def __init__(self, zoom, angle=0.0, pivot=(0.0, 0.0), shift=(0.0, 0.0)):
        self.left, self.right = int(-62 * zoom), int(92 * zoom)
        self.top, self.bottom = int(-72 * zoom), int(16 * zoom)

        step = 1.0 / SCALE
        xs = np.arange(self.left, self.right, step, dtype=np.float32) + step / 2
        ys = np.arange(self.top, self.bottom, step, dtype=np.float32) + step / 2
        grid_x, grid_y = np.meshgrid(xs / zoom, ys / zoom)

        # Instead of rotating the creature rotate everything else, including the light.
        radians = math.radians(angle)
        cos, sin = math.cos(radians), math.sin(radians)
        dx, dy = grid_x - pivot[0] - shift[0], grid_y - pivot[1] - shift[1]
        self.x = dx * cos + dy * sin + pivot[0]
        self.y = -dx * sin + dy * cos + pivot[1]
        self.light = (
            float(LIGHT[0] * cos + LIGHT[1] * sin),
            float(-LIGHT[0] * sin + LIGHT[1] * cos),
            float(LIGHT[2]),
        )

        self.ground_x, self.ground_y = grid_x, grid_y
        self.material = np.full(grid_x.shape, -1, dtype=np.int8)
        self.shade = np.zeros(grid_x.shape, dtype=np.float32)

    def paint(self, mask, material, shade):
        self.material[mask] = MATERIAL_NAMES.index(material)
        self.shade[mask] = np.broadcast_to(shade, mask.shape)[mask]

    def lit(self, nx, ny):
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        value = nx * self.light[0] + ny * self.light[1] + nz * self.light[2]
        return 0.12 + 0.88 * np.clip(value, 0, 1)

    def ellipse(self, center, radius, material, gain=1.0):
        u = (self.x - center[0]) / radius[0]
        v = (self.y - center[1]) / radius[1]
        self.paint(u * u + v * v <= 1, material, self.lit(u, v) * gain)

    def limb(self, start, end, start_radius, end_radius, material, gain=1.0):
        """A cone with rounded ends. It is used for legs, thorns and the horn."""
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length

        along = (self.x - start[0]) * dx + (self.y - start[1]) * dy
        across = (self.y - start[1]) * dx - (self.x - start[0]) * dy
        position = np.clip(along / length, 0, 1)
        radius = start_radius + (end_radius - start_radius) * position
        beyond = along - position * length
        mask = across * across + beyond * beyond <= radius * radius

        side = np.clip(across / radius, -1, 1)
        self.paint(mask, material, self.lit(-dy * side, dx * side) * gain)

    def shell(self, center, radius):
        u = (self.x - center[0]) / radius[0]
        v = (self.y - center[1]) / radius[1]
        mask = (u * u + v * v <= 1) & (v <= 0.42)
        shade = self.lit(u, v)

        # Growth rings and a rim.
        rings = np.abs(np.sin((np.hypot(u * 0.9, v - 0.5) * 3.1 + 0.2) * math.pi))
        shade = shade * np.where(rings < 0.25, 0.62, 1.0)
        shade = np.where(v > 0.26, shade * 0.6 + 0.22, shade)
        self.paint(mask, "shell", shade)

        moss = (
            np.sin(u * 6.3 + 1.1) + np.sin(v * 7.9 + u * 3.7) + np.sin(u * 11 - v * 9)
        )
        self.paint(mask & (v < 0.2) & (moss - v * 1.4 > 0.75), "moss", shade * 1.1)

    def finish(self, has_body=True, has_shadow=True, shadow_x=0.0):
        height = (self.bottom - self.top) * SCALE
        width = (self.right - self.left) * SCALE
        blocks = (height // SCALE, SCALE, width // SCALE, SCALE)

        def reduce(values):
            return values.reshape(blocks).sum(axis=(1, 3))

        coverage = np.stack(
            [reduce(self.material == i) for i in range(len(MATERIAL_NAMES))]
        )
        light = np.stack(
            [
                reduce(np.where(self.material == i, self.shade, 0.0))
                for i in range(len(MATERIAL_NAMES))
            ]
        )

        opaque = coverage.sum(axis=0) * 2 >= SCALE * SCALE
        best = coverage.argmax(axis=0)[None]
        amount = np.maximum(np.take_along_axis(coverage, best, 0)[0], 1)
        shade = np.take_along_axis(light, best, 0)[0] / amount

        # Make a dark contour.
        padded = np.pad(opaque, 1)
        inner = (
            padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
        )
        shade = np.where(inner, shade, shade * 0.35)

        lightest = np.array([value[0] for value in MATERIALS.values()])[best[0]]
        darkest = np.array([value[1] for value in MATERIALS.values()])[best[0]]
        colors = np.round(darkest + (lightest - darkest) * np.clip(shade, 0, 1))

        if not has_body:
            opaque = np.zeros_like(opaque)

        transform = np.full(opaque.shape, TRANSFORM_SKIP)
        if has_shadow:
            distance = ((self.ground_x - shadow_x + 4) / 29) ** 2 + (
                self.ground_y / 6
            ) ** 2
            transform[reduce(distance <= 1) * 2 >= SCALE * SCALE] = TRANSFORM_SHADOW

        transform[opaque] = TRANSFORM_OPAQUE

        return Sprite(
            np.where(opaque, colors, 0), transform, self.left, self.top
        ).cropped()


def draw(  # pylint: disable=too-many-arguments,too-many-locals
    zoom=1.0,
    x=0.0,
    lift=0.0,
    tilt=0.0,
    head=(0.0, 0.0),
    horn=0.0,
    walk=None,
    curl=0.0,
    roll=0.0,
    blink=False,
    **finish_arguments,
):
    """Draw one frame.

    x, lift: position of the whole creature
    tilt:    rotation of the creature in degrees, negative values raise the head
    head:    offset of the head, horn: rotation of the horn in degrees
    walk:    phase of the walking cycle from 0 to 1
    curl:    how much legs are pulled to the body, from 0 to 1
    roll:    rotation around the center of the body, it is used when the creature falls on its back
    """
    pivot = (0.0, -17.0) if roll else (-10.0, -4.0)
    canvas = Canvas(zoom, roll or tilt, pivot, (x, -lift))

    def leg(index, is_near):
        base_x = -15 + index * 12 + (0 if is_near else 4)
        step, raised = 0.0, 0.0
        if walk is not None:
            phase = 2 * math.pi * (walk + (index % 2) * 0.5 + (0 if is_near else 0.5))
            step, raised = 5 * math.cos(phase), 4 * max(0.0, math.sin(phase))

        spread = (index - 1) * 5
        knee = (base_x + spread * 0.9 + step * 0.5, -10 - raised * 0.7 + curl * 2)
        foot = (
            (base_x + spread + step) * (1 - curl) + (base_x - 3) * curl,
            (-1 - raised) * (1 - curl) - 6 * curl + (0 if is_near else -2),
        )

        gain = 1.0 if is_near else 0.55
        canvas.limb((base_x, -13), knee, 2.6, 2.2, "body", gain)
        canvas.limb(knee, foot, 2.1, 1.1, "body", gain)

    for index in range(3):
        leg(index, False)

    canvas.ellipse((-1, -13), (20, 6), "body", 0.7)

    # Head with a horn and jaws.
    head_x, head_y = 20 + head[0], -15 + head[1]
    direction = math.radians(-52 + horn)
    middle = (
        head_x + 5 + 8 * math.cos(direction),
        head_y - 2 + 8 * math.sin(direction),
    )
    direction += math.radians(28)
    tip = (middle[0] + 9 * math.cos(direction), middle[1] + 9 * math.sin(direction))

    canvas.limb((14, -15), (head_x, head_y), 5.5, 5.5, "body", 0.8)
    canvas.limb(
        (head_x + 4, head_y + 3), (head_x + 11, head_y + 6), 1.8, 0.7, "thorn", 0.8
    )
    canvas.ellipse((head_x, head_y), (8, 6.8), "head")
    canvas.limb((head_x + 4, head_y - 3), middle, 3.0, 2.3, "thorn")
    canvas.limb(middle, tip, 2.3, 0.5, "thorn")
    if blink:
        canvas.limb(
            (head_x + 1.8, head_y - 0.6),
            (head_x + 4.8, head_y - 0.6),
            0.6,
            0.6,
            "body",
            0.2,
        )
    else:
        canvas.ellipse((head_x + 3.3, head_y - 0.8), (2.0, 2.0), "body", 0.1)
        canvas.ellipse((head_x + 3.5, head_y - 1.0), (1.4, 1.4), "eye", 1.3)

    # Thorns behind the shell, the shell itself and thorns in front of it.
    center, radius = (-4.0, -20.0), (23.0, 18.0)

    def thorn(degrees, distance, length, thickness):
        radians = math.radians(degrees)
        cos, sin = math.cos(radians), math.sin(radians)
        start = (
            center[0] + radius[0] * distance * cos,
            center[1] + radius[1] * distance * sin,
        )
        end = (start[0] + length * cos, start[1] + length * sin)
        canvas.limb(start, end, thickness, 0.4, "thorn")

    for degrees in (-172, -146, -120, -94, -68, -42, -16):
        thorn(degrees, 0.9, 11, 3.0)

    canvas.shell(center, radius)

    for degrees in (-155, -122, -88, -54, -24):
        thorn(degrees, 0.55, 7, 2.2)

    for index in range(3):
        leg(index, True)

    return canvas.finish(shadow_x=x, **finish_arguments)


def draw_battle_frames():
    """Return all battlefield frames, animation sequences and horizontal offsets of moving frames."""
    frames = []
    sequences = {}

    def add(name, poses, before=(), after=()):
        first = len(frames)
        frames.extend(draw(BATTLE_ZOOM, **pose) for pose in poses)
        sequences[name] = [*before, *range(first, len(frames)), *after]

    add("STATIC", [{}])
    add("IDLE1", [{"head": (0, 1), "blink": True}, {"head": (1, 2)}], after=(1,))
    add(
        "IDLE2",
        [{"tilt": -3, "head": (1, -2), "horn": -8}, {"tilt": 2, "head": (0, 1)}],
    )
    sequences["IDLE2"] *= 2

    # Moving to the next cell must be done by the frames themselves.
    count = 8
    offsets = [round((i + 0.5) * CELL_WIDTH / count) for i in range(count)]
    poses = [
        {
            "x": offset / BATTLE_ZOOM,
            "walk": i / count,
            "lift": 1 + math.sin(i * math.pi / 2),
        }
        for i, offset in enumerate(offsets)
    ]
    add("MOVE_MAIN", poses)
    sequences["MOVE_ONE"] = sequences["MOVE_MAIN"]

    # The last frame of ATTACK is the moment when the target gets hit.
    for name, tilt in (("ATTACK1", -24), ("ATTACK2", 0), ("ATTACK3", 16)):
        lift = 5 if tilt > 0 else 0
        prepare = {"x": -4, "tilt": tilt / 3 + 4, "head": (-3, 3), "horn": 22}
        strike = {"x": 11, "tilt": tilt, "head": (4, -1), "horn": 30, "lift": lift}
        add(name, [prepare, strike])
        add(name + "_END", [{"x": 4, "tilt": tilt / 2, "lift": lift / 2}], after=(0,))

    add("WINCE_UP", [{"x": -3, "tilt": -7, "head": (-6, 3), "horn": 14, "blink": True}])
    add(
        "WINCE_END", [{"x": -1, "tilt": -3, "head": (-3, 1), "blink": True}], after=(0,)
    )

    add(
        "DEATH",
        [
            {"x": -3, "tilt": -16, "head": (-2, -2), "blink": True},
            {"x": -4, "roll": -50, "lift": 6, "curl": 0.1, "blink": True},
            {"x": -5, "roll": -105, "lift": 8, "curl": 0.3, "blink": True},
            {"x": -6, "roll": -160, "lift": 5, "curl": 0.5, "blink": True},
            {"x": -7, "roll": -186, "lift": 1, "curl": 0.7, "blink": True},
            {
                "x": -7,
                "roll": -176,
                "lift": 0,
                "curl": 0.9,
                "head": (-3, 1),
                "blink": True,
            },
        ],
    )

    return frames, sequences, {"MOVE_MAIN": offsets, "MOVE_ONE": offsets}


def draw_map_frames():
    """Return 9 Adventure Map images.

    Image 0 is always drawn first and one of images 1-6 is drawn over it. Images 7 and 8 are attacks to the right and to the left.
    """
    zoom = 0.6
    poses = [
        {},
        {"head": (0, 1)},
        {"head": (1, 2), "blink": True},
        {"head": (0, -1), "horn": -5},
        {"tilt": -2, "head": (1, -2), "horn": -10},
        {"tilt": -3, "head": (1, -3), "horn": -14},
    ]
    attack = draw(zoom, x=4, tilt=-8, head=(4, -1), horn=30)

    return [
        draw(zoom, has_body=False),
        *(draw(zoom, has_shadow=False, **pose) for pose in poses),
        attack,
        attack.mirrored(),
    ]


def make_sounds():
    generator = np.random.default_rng(2026)

    def time(seconds):
        return np.arange(int(SOUND_SAMPLE_RATE * seconds)) / SOUND_SAMPLE_RATE

    def noise(count, smoothing):
        values = generator.uniform(-1, 1, count + smoothing - 1)
        values = np.convolve(values, np.ones(smoothing) / smoothing, "valid")
        return values / np.abs(values).max()

    def add(target, start, sound, volume=1.0):
        first = int(start * SOUND_SAMPLE_RATE)
        count = min(len(sound), len(target) - first)
        target[first : first + count] += sound[:count] * volume

    def tone(seconds, start_frequency, end_frequency, decay):
        t = time(seconds)
        frequency = np.linspace(start_frequency, end_frequency, len(t))
        phase = 2 * np.pi * np.cumsum(frequency) / SOUND_SAMPLE_RATE
        return (np.sin(phase) + 0.4 * np.sin(2.7 * phase)) * np.exp(-t * decay)

    def burst(seconds, smoothing, decay):
        t = time(seconds)
        return noise(len(t), smoothing) * np.exp(-t * decay)

    # A swing followed by a blow.
    attack = np.zeros(len(time(0.55)))
    swing = (
        noise(len(time(0.18)), 6) * np.sin(np.linspace(0, np.pi, len(time(0.18)))) ** 2
    )
    add(attack, 0.0, swing, 0.45)
    add(attack, 0.17, tone(0.3, 190, 70, 14))
    add(attack, 0.17, burst(0.2, 3, 28), 0.8)

    # Quick steps of six legs.
    move = np.zeros(len(time(0.42)))
    for step in range(6):
        add(move, 0.01 + step * 0.065, burst(0.05, 4, 90), 0.8)
        add(move, 0.01 + step * 0.065, tone(0.05, 420 - 40 * (step % 2), 260, 80), 0.6)

    # A short chitter.
    wince = np.zeros(len(time(0.4)))
    for pulse in range(7):
        add(wince, pulse * 0.045, tone(0.05, 1150 - pulse * 60, 800 - pulse * 40, 55))
    add(wince, 0.0, burst(0.1, 3, 40), 0.5)

    # The chitter goes down and the shell hits the ground.
    kill = np.zeros(len(time(1.1)))
    for pulse in range(12):
        add(
            kill, pulse * 0.05, tone(0.07, 1000 - pulse * 60, 600 - pulse * 35, 40), 0.7
        )
    add(kill, 0.62, tone(0.4, 130, 55, 10))
    add(kill, 0.62, burst(0.3, 8, 16), 0.9)
    add(kill, 0.78, burst(0.15, 5, 30), 0.4)

    sounds = {
        "THRNATTK.82M": attack,
        "THRNMOVE.82M": move,
        "THRNWNCE.82M": wince,
        "THRNKILL.82M": kill,
    }

    result = {}
    for name, samples in sounds.items():
        fade = np.minimum(1, np.arange(len(samples))[::-1] / 400)
        result[name] = encode_sound(samples / np.abs(samples).max() * 0.85 * fade)

    return result


def build():
    frames, sequences, offsets = draw_battle_frames()

    files = {
        f"thornshell_battle_{i:02}.image": frame.encode()
        for i, frame in enumerate(frames)
    }
    for i, frame in enumerate(draw_map_frames()):
        files[f"thornshell_map_{i:02}.image"] = frame.encode()

    icon = draw(0.46)
    icon.x = icon.y = 0
    files["thornshell_icon.image"] = icon.encode()

    # The area of a portrait is 101 x 93 pixels.
    portrait = draw(1.25, has_shadow=False)
    height, width = portrait.pixels.shape
    portrait.x, portrait.y = (101 - width) // 2, 86 - height
    files["thornshell_portrait.image"] = portrait.encode()

    files["THRN_FRM.BIN"] = build_animation(
        sequences, offsets, move_speed=520, idle_priorities=(0.7, 0.3), idle_delay=8000
    )
    files.update(make_sounds())

    return files
