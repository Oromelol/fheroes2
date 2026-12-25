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

"""Describes frames of a creature as a list of poses and renders them."""

import math
import multiprocessing
import os
import sys

import creature_assets
import numpy as np
import palette
import studio
from studio import mix

CELL_WIDTH = 44


class Animation:
    """Poses of all battlefield frames, the order of frames for every action and offsets of moving frames."""

    def __init__(self):
        self.poses = []
        self.offsets = []
        self.sequences = {}
        self.x_offsets = {}
        # How frames were changed to have the right size and to stand at the right place on the battlefield.
        self.battle_zoom, self.battle_lift, self.battle_center = 1.0, 0.0, 0

    def add(self, name, poses, before=(), after=(), offsets=None):
        first = len(self.poses)
        self.poses.extend(poses)
        self.offsets.extend(offsets or [0] * len(poses))
        self.sequences[name] = [*before, *range(first, len(self.poses)), *after]
        if name.startswith("MOVE_"):
            self.x_offsets[name] = [*(0 for _ in before), *(offsets or [0] * len(poses)), *(0 for _ in after)]

    def reuse(self, name, other):
        self.sequences[name] = list(self.sequences[other])
        if other in self.x_offsets:
            self.x_offsets[name] = list(self.x_offsets[other])

    def timing(self, timing):
        """Move points where missiles appear together with the creature."""
        if "missile_offsets" not in timing:
            return timing
        zoom, center = self.battle_zoom, self.battle_center
        points = [(round(center + (x - center) * zoom), round(y * zoom - self.battle_lift)) for x, y in timing["missile_offsets"]]
        return {**timing, "missile_offsets": points}

    def add_attack(self, stand, ready, hits, middle=None, name="ATTACK", ready_frames=2, hit_frames=2, back=2):
        """The same for attacks up, forward and down. The last frame of an attack is the moment when the target gets hit."""
        first = None
        for number, hit in enumerate(hits, 1):
            hit = {**ready, **hit}
            strike = keys(ready, (hit_frames, hit))
            if middle is not None:
                strike[:-1] = [{**pose, **middle} for pose in strike[:-1]]
            if first is None:
                self.add(f"{name}{number}", [*keys(stand, (ready_frames, ready)), *strike])
                first = self.sequences[f"{name}{number}"][:ready_frames]
            else:
                self.add(f"{name}{number}", strike, before=first)
            self.add(f"{name}{number}_END", keys(hit, (back + 1, stand))[:back], after=(0,))

    def add_wince(self, stand, hurt):
        self.add("WINCE_UP", keys(stand, (2, hurt)))
        self.add("WINCE_END", keys(hurt, (2, stand))[:1], after=(0,))

    def add_walk(self, poses):
        """Frames of moving to the next cell. They must move the creature themselves."""
        count = len(poses)
        self.add("MOVE_MAIN", poses, offsets=[round((i + 0.5) * CELL_WIDTH / count) for i in range(count)])
        self.reuse("MOVE_ONE", "MOVE_MAIN")


def keys(*items):
    """In-between frames. Items are (number of frames to get to the pose, pose), the first pose is not a frame itself."""
    result = []
    previous = items[0]
    for count, pose in items[1:]:
        # Every next pose contains only changes.
        full = {**previous, **pose}
        result.extend(mix(previous, full, (i + 1) / count) for i in range(count))
        previous = full
    return result


def step(phase, stride, lift):
    """A foot during walking: (forward, up) for a phase from 0 to 1. The first half of the cycle the foot is on the ground."""
    phase %= 1
    if phase < 0.5:
        return stride * (0.5 - phase * 2), 0.0
    t = phase * 2 - 1
    return stride * (t - 0.5 - math.sin(2 * math.pi * t) * 0.08), math.sin(math.pi * t) * lift


def _render_job(job):
    build, pose, arguments, settings, offset = job
    settings = dict(settings)
    if "fit" in settings:
        # The size of the image is not known before the first try.
        limits = settings.pop("fit")
        settings["zoom"] = fitted_zoom(studio.render(build(pose, **arguments), shadow=False), *limits)
    model = build(pose, **arguments)
    sprite = studio.render(model, **settings)
    sprite.x += offset
    return sprite


def fitted_zoom(sprite, width, height, limit):
    rows, columns = (sprite.transform == creature_assets.TRANSFORM_OPAQUE).nonzero()
    return min(limit, width / (columns.max() - columns.min() + 3), height / (rows.max() - rows.min() + 3))


def _brightness(sprite):
    return palette.BRIGHTNESS[sprite.pixels[sprite.transform == creature_assets.TRANSFORM_OPAQUE]].mean()


def find_tone(convert):
    """Find how much a creature must be darkened to be as dark as original creatures. Bright creatures stay brighter than the others."""
    wanted = min(max(66 + (_brightness(convert(1.0)) - 90) * 0.45, 62), 112)
    low, high = 1.0, 2.4
    for _ in range(8):
        tone = (low + high) / 2
        if _brightness(convert(tone)) > wanted:
            low = tone
        else:
            high = tone
    return (low + high) / 2


def _battle_settings(job):
    """Find the brightness and the height above the ground from the pose of standing. They must be the same in all frames."""
    build, pose, arguments, settings, hover = job
    model = build(pose, **arguments)
    zoom = settings["zoom"]
    settings = {**settings, "lift": studio.lowest_row(model) * zoom + 1 + hover, "grounded": hover > 0}
    settings["tone"] = studio.render(build(pose, **arguments), **settings, shadow=False, measure=find_tone)
    model = build(pose, **arguments)
    model.transformed(studio.scaled(zoom))
    return settings, _map_settings(model, settings["tone"], hover)


# Heights of the original creatures on the battlefield and on the Adventure Map. Wide ones are not wider than 40 pixels there.
BATTLE_HEIGHTS = (48, 64, 84, 104)
MAP_HEIGHTS = (21, 28, 33, 38)
MAP_WIDTH = 40


def _map_settings(model, tone, hover):
    """Find the size on the Adventure Map for a model which has its size on the battlefield."""
    top, bottom, width = studio.extent(model)
    height = np.interp(bottom - top + 2, BATTLE_HEIGHTS, MAP_HEIGHTS)
    zoom = min((height - 2) / (bottom - top), (MAP_WIDTH - 2) / width)
    return {"tone": tone, "small": True, "zoom": zoom, "lift": bottom * zoom + hover * zoom}


def battle_zoom(module, asset):
    """How much a creature is scaled on the battlefield to have the same size as the original ones."""
    return getattr(module, "BATTLE_ZOOM", {}).get(asset, 1.0)


def render_creature(pool, module, arguments, scale=1.0, kind=None):
    """Return a dictionary with all images of a creature: battlefield, Adventure Map, portrait, icon and missiles.

    'kind' is "battle" for the battlefield only, or "map" for everything else.
    """
    build, animation = module.model, module.animate()
    settings = {"battle": True, "zoom": scale, "center": getattr(module, "CENTER", 0)}
    settings, small = pool.apply(_battle_settings, [(build, animation.poses[0], arguments, settings, getattr(module, "HOVER", 0))])
    animation.battle_zoom, animation.battle_lift, animation.battle_center = scale, settings["lift"], settings["center"]
    look = {"tone": settings["tone"]}
    jobs = [
        (build, pose, arguments, settings, offset) for pose, offset in zip(animation.poses, animation.offsets)
    ]
    images = {"battle": pool.map(_render_job, jobs, chunksize=1)} if kind != "map" else {}
    if kind == "battle":
        return images, animation

    # The size on the battlefield is a part of the size on the Adventure Map.
    small["zoom"] *= scale
    zoom = small["zoom"]
    poses = module.map_poses()
    jobs = [(build, {}, arguments, {**small, "body": False}, 0)]
    jobs += [(build, pose, arguments, {**small, "shadow": False}, 0) for pose in poses[:6]]
    jobs += [(build, poses[6], arguments, small, 0)]
    jobs += [(build, {}, arguments, {**look, "fit": (34, 34, 0.5), "shadow": False}, 0)]
    portrait = getattr(module, "PORTRAIT", {})
    jobs += [(build, portrait, arguments, {**look, "fit": (98, 89, 1.35), "shadow": False}, 0)]
    if hasattr(module, "missile"):
        for angle in module.MISSILE_ANGLES:
            jobs.append((module.missile, angle, arguments, {**look, "zoom": scale, "shadow": False, "elevation": 0.0}, 0))
    done = pool.map(_render_job, jobs)

    if hasattr(module, "CENTER"):
        # Creatures which take two cells stand in the middle of a single cell on the Adventure Map.
        for sprite in done[:8]:
            sprite.x -= round(module.CENTER * zoom)

    images["map"] = [*done[:8], done[7].mirrored()]
    icon = done[8]
    icon.x = icon.y = 0
    images["icon"] = [icon]
    portrait = done[9]
    height, width = portrait.pixels.shape
    portrait.x, portrait.y = (101 - width) // 2, 92 - height
    images["portrait"] = [portrait]
    if len(done) > 10:
        images["missile"] = [
            creature_assets.missile_sprite(sprite, angle) for sprite, angle in zip(done[10:], module.MISSILE_ANGLES)
        ]
    return images, animation


def worker_setup():
    # Several frames are rendered at the same time, so one thread for each of them is enough.
    os.environ["OMP_NUM_THREADS"] = "1"
    studio.THREADS = 1


def make_pool(processes=None):
    """Blender can render only one image per process, so frames are distributed between several processes."""
    # Blender adds its own folders to the list. A new process would find an incomplete module there.
    sys.path[:] = [path for path in sys.path if f"{os.sep}scripts{os.sep}" not in path]
    context = multiprocessing.get_context("spawn")
    return context.Pool(processes or os.cpu_count(), initializer=worker_setup)
