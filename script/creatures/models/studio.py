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

"""Geometry, posing and rendering helpers for creatures modelled by script and rendered with Blender (the bpy package).

One unit is one pixel of the game. A creature stands at the origin and looks along +X, the camera is at -Y, Z is directed up.
Every frame is modelled from scratch out of the numbers in its pose, so there is no rig: a model is a function of a pose.
"""

import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

import palette
from creature_assets import (
    Sprite,
    TRANSFORM_OPAQUE,
    TRANSFORM_SHADOW,
    TRANSFORM_SKIP,
)

# Every image is rendered in higher resolution and then reduced.
SCALE = 4
SAMPLES = 8

# Number of threads for rendering, 0 is for all.
THREADS = 0

CAMERA_ELEVATION = math.radians(16)

# Direction to the main light. It is in front of a creature, so shadows fall behind it.
KEY_LIGHT = Vector((0.42, -0.62, 0.92)).normalized()
# The same on the battlefield, where shadows of the original creatures fall up and a bit to the right.
BATTLE_LIGHT = Vector((-0.24, -0.72, 0.92)).normalized()
RIM_LIGHT = Vector((-0.75, 0.55, 0.65)).normalized()


# ---------------------------------------------------------------- Transformations


def translate(x, y=0.0, z=0.0):
    return Matrix.Translation(Vector((x, y, z)))


def rotate(x=0.0, y=0.0, z=0.0):
    """Degrees. +Y leans forward, +Z turns away from the camera, +X rolls the top towards the camera."""
    return (
        Matrix.Rotation(math.radians(z), 4, "Z")
        @ Matrix.Rotation(math.radians(y), 4, "Y")
        @ Matrix.Rotation(math.radians(x), 4, "X")
    )


def frame(x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0):
    return translate(x, y, z) @ rotate(rx, ry, rz)


def along(start, end, up=(0, 0, 1)):
    """A frame at start with Z axis pointing to end and X axis as close to 'up' as possible."""
    start, end = Vector(start), Vector(end)
    z = (end - start).normalized()
    up = Vector(up)
    x = up - z * up.dot(z)
    if x.length < 1e-3:
        x = Vector((1, 0, 0)) - z * z.x
    x.normalize()
    y = z.cross(x)
    result = Matrix.Identity(4)
    for i in range(3):
        result[i][0], result[i][1], result[i][2], result[i][3] = (
            x[i],
            y[i],
            z[i],
            start[i],
        )
    return result


def bend(start, end, first, second, pole):
    """Position of the middle joint (knee, elbow) of a two-bone limb. Returns the joint and the reachable end."""
    start, end, pole = Vector(start), Vector(end), Vector(pole)
    delta = end - start
    length = min(max(delta.length, 1e-3), (first + second) * 0.999)
    direction = delta.normalized()
    end = start + direction * length
    cos = (first * first + length * length - second * second) / (2 * first * length)
    cos = max(-1.0, min(1.0, cos))
    side = pole - direction * pole.dot(direction)
    side.normalize()
    joint = (
        start + direction * (first * cos) + side * (first * math.sqrt(1 - cos * cos))
    )
    return joint, end


def mix(first, second, amount):
    """Blend two poses: numbers, tuples of numbers or dictionaries of them."""
    if first is None or second is None:
        return second if amount > 0.5 else first
    if isinstance(first, dict):
        return {
            key: mix(first.get(key, value), second.get(key, first.get(key)), amount)
            for key, value in {**second, **first}.items()
        }
    if isinstance(first, (tuple, list)):
        return tuple(mix(a, b, amount) for a, b in zip(first, second))
    if isinstance(first, (int, float)) and not isinstance(first, bool):
        return first + (second - first) * amount
    return second if amount > 0.5 else first


# ---------------------------------------------------------------- Geometry


class Model:
    """Collects surfaces. Hard parts are added as they are, soft parts are melted together into one skin."""

    def __init__(self):
        self.parts = []
        self.soft = {}

    def add(self, vertices, faces, material, sharp=40, soft=None, heat=1.0):
        """'heat' is a number or a value for every vertex, it is only for glowing materials."""
        if soft is not None:
            self.soft.setdefault(soft, []).append((vertices, faces, material))
        else:
            heat = np.broadcast_to(np.asarray(heat, float), len(vertices))
            self.parts.append((np.asarray(vertices, float), faces, material, sharp, heat))

    def grid(self, points, material, closed_u=True, caps=False, sharp=40, soft=None, heat=None):
        """A surface given by an array of points [rows, columns, 3]."""
        rows, columns = points.shape[:2]
        faces = []
        last = columns if closed_u else columns - 1
        for i in range(rows - 1):
            for j in range(last):
                k = (j + 1) % columns
                faces.append(
                    (
                        i * columns + j,
                        i * columns + k,
                        (i + 1) * columns + k,
                        (i + 1) * columns + j,
                    )
                )
        if caps:
            faces.append(tuple(range(columns))[::-1])
            faces.append(tuple(range((rows - 1) * columns, rows * columns)))
        # One value of heat for every row.
        heat = 1.0 if heat is None else np.repeat(np.asarray(heat, float), columns)
        self.add(points.reshape(-1, 3), faces, material, sharp, soft, heat)

    def blob(self, place, radii, material, square=(1.0, 1.0), soft=None, detail=20):
        """An ellipsoid. Values of 'square' below 1 make it closer to a box: (side view, top view)."""
        v = np.linspace(-math.pi / 2, math.pi / 2, detail // 2 + 1)[:, None]
        u = np.linspace(0, 2 * math.pi, detail, endpoint=False)[None]

        def power(value, exponent):
            return np.sign(value) * np.abs(value) ** exponent

        ring = power(np.cos(v), square[0])
        points = np.stack(
            [
                radii[0] * ring * power(np.cos(u), square[1]),
                radii[1] * ring * power(np.sin(u), square[1]),
                np.broadcast_to(
                    radii[2] * power(np.sin(v), square[0]), (v.shape[0], u.shape[1])
                ),
            ],
            axis=-1,
        )
        self.grid(
            self.place(place, points), material, sharp=50 if min(square) < 1 else 180,
            soft=soft,
        )

    @staticmethod
    def place(matrix, points):
        matrix = np.array(matrix)
        return points @ matrix[:3, :3].T + matrix[:3, 3]

    def lathe(self, place, profile, material, squash=1.0, sharp=40, detail=20, soft=None):
        """Revolve a profile [(radius, height), ...] around Z axis."""
        u = np.linspace(0, 2 * math.pi, detail, endpoint=False)
        points = np.array(
            [
                [(r * math.cos(a), r * squash * math.sin(a), z) for a in u]
                for r, z in profile
            ]
        )
        self.grid(self.place(place, points), material, caps=True, sharp=sharp, soft=soft)

    def ring(self, place, profile, material, squash=1.0, sharp=40, detail=20):
        """Revolve a closed profile around Z axis, there is a hole in the middle."""
        u = np.linspace(0, 2 * math.pi, detail, endpoint=False)
        points = np.array(
            [
                [(r * math.cos(a), r * squash * math.sin(a), z) for a in u]
                for r, z in [*profile, profile[0]]
            ]
        )
        self.grid(self.place(place, points), material, sharp=sharp)

    def tube(self, path, radii, material, sharp=60, detail=10, flat=1.0, soft=None, heat=None):
        """A tube along a smooth curve through the given points: horns, tails, ropes and handles."""
        path = np.array([tuple(p) for p in path], float)
        radii = np.broadcast_to(np.asarray(radii, float), len(path))
        if len(path) > 2:
            path, radii = smooth_path(path, radii)
        tangents = np.gradient(path, axis=0)
        tangents /= np.linalg.norm(tangents, axis=1)[:, None] + 1e-9
        normal = np.cross(tangents[0], (0.0, 1.0, 0.0))
        if np.linalg.norm(normal) < 1e-3:
            normal = np.array((1.0, 0.0, 0.0))
        rings = []
        for point, tangent, radius in zip(path, tangents, radii):
            normal = normal - tangent * normal.dot(tangent)
            normal /= np.linalg.norm(normal) + 1e-9
            other = np.cross(tangent, normal)
            angle = np.linspace(0, 2 * math.pi, detail, endpoint=False)[:, None]
            rings.append(
                point
                + radius
                * (np.cos(angle) * normal + np.sin(angle) * other * flat)
            )
        if heat is not None:
            heat = np.interp(np.linspace(0, 1, len(rings)), np.linspace(0, 1, len(heat)), heat)
        self.grid(np.array(rings), material, caps=True, sharp=sharp, soft=soft, heat=heat)

    def limb(self, start, end, first, second, material, bulge=0.0, soft=None):
        """A rounded cone between two joints, optionally thicker in the middle like a muscle."""
        start, end = np.array(tuple(start), float), np.array(tuple(end), float)
        length = np.linalg.norm(end - start)
        profile = []
        for angle in np.linspace(-math.pi / 2, 0, 5)[:-1]:
            profile.append((first * math.cos(angle), first * math.sin(angle)))
        for t in np.linspace(0, 1, 7):
            radius = first + (second - first) * t + bulge * math.sin(math.pi * t)
            profile.append((radius, t * length))
        for angle in np.linspace(0, math.pi / 2, 5)[1:]:
            profile.append(
                (second * math.cos(angle), length + second * math.sin(angle))
            )
        self.lathe(along(start, end), profile, material, sharp=180, detail=14, soft=soft)

    def plate(self, place, outline, thickness, material, bulge=0.0, sharp=35):
        """A flat shape: the outline is in XZ plane of the frame, thickness is along Y. 'bulge' curves it out."""
        outline = np.array(outline, float)
        center = outline.mean(axis=0)
        rings = []
        for side, inset in ((-1, 0.0), (-1, 0.12), (1, 0.12), (1, 0.0)):
            shape = outline + (center - outline) * (inset if side < 0 else 0.0)
            depth = side * thickness / 2 - (bulge if inset and side < 0 else 0.0)
            rings.append(np.column_stack([shape[:, 0], np.full(len(shape), depth), shape[:, 1]]))
        rings = np.array([rings[3], rings[0], rings[1]])
        middle = np.array([[center[0], rings[2][0][1] - bulge * 0.5, center[1]]])
        count = len(outline)
        points = np.concatenate([rings.reshape(-1, 3), middle])
        faces = []
        for i in range(2):
            for j in range(count):
                k = (j + 1) % count
                faces.append((i * count + j, i * count + k, (i + 1) * count + k, (i + 1) * count + j))
        for j in range(count):
            faces.append((2 * count + j, 2 * count + (j + 1) % count, 3 * count))
        faces.append(tuple(range(count))[::-1])
        self.add(self.place(place, points), faces, material, sharp)

    def rock(self, place, radii, material, seed=0, rough=0.16, square=(0.8, 0.8), detail=14):
        """A stone with flat facets."""
        v = np.linspace(-math.pi / 2, math.pi / 2, detail // 2 + 1)[:, None]
        u = np.linspace(0, 2 * math.pi, detail, endpoint=False)[None]
        ring = np.cos(v) ** square[0]
        around = [np.sign(f(u)) * np.abs(f(u)) ** square[1] for f in (np.cos, np.sin)]
        height = np.sign(np.sin(v)) * np.abs(np.sin(v)) ** square[0]
        generator = np.random.default_rng(seed)
        size = 1 + generator.uniform(-rough, rough, (v.shape[0], u.shape[1]))
        size[0], size[-1] = size[0, 0], size[-1, 0]
        points = np.stack(
            [
                radii[0] * ring * around[0] * size,
                radii[1] * ring * around[1] * size,
                radii[2] * np.broadcast_to(height, size.shape) * size,
            ],
            axis=-1,
        )
        self.grid(self.place(place, points), material, sharp=12)

    def chain(self, path, size, material):
        """Links of a chain along a curve."""
        path, _ = smooth_path(np.array([tuple(p) for p in path], float), np.ones(len(path)))
        steps = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        count = max(int(steps[-1] / (size * 1.75)), 1)
        for i in range(count):
            ends = [[np.interp((i + shift) / count * steps[-1], steps, path[:, axis]) for axis in range(3)] for shift in (0, 1)]
            if np.linalg.norm(np.subtract(*ends)) < 1e-3:
                continue
            link = along(*ends) @ rotate(0, 0, 90 * (i % 2))
            self.blob(link @ translate(0, 0, size * 0.9), (size, size * 0.42, size * 1.15), material, detail=8)

    def sheet(self, points, material):
        """A thin surface seen from both sides: cloth, wings. An array of points [rows, columns, 3]."""
        self.grid(np.asarray(points, float), material, closed_u=False, sharp=180)

    def transformed(self, matrix):
        """Move everything modelled so far."""
        self.parts = [
            (self.place(matrix, v), f, m, s, h) for v, f, m, s, h in self.parts
        ]
        self.soft = {
            key: [(self.place(matrix, np.asarray(v, float)), f, m) for v, f, m in items]
            for key, items in self.soft.items()
        }
        return self


def smooth_path(path, radii, steps=5):
    """Catmull-Rom spline."""
    extended = np.concatenate([[2 * path[0] - path[1]], path, [2 * path[-1] - path[-2]]])
    points, sizes = [], []
    for i in range(1, len(extended) - 2):
        a, b, c, d = extended[i - 1 : i + 3]
        for t in np.linspace(0, 1, steps, endpoint=False):
            points.append(
                0.5
                * (
                    2 * b
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t * t
                    + (3 * b - a - 3 * c + d) * t**3
                )
            )
            sizes.append(radii[i - 1] + (radii[i] - radii[i - 1]) * t)
    return np.array(points + [path[-1]]), np.array(sizes + [radii[-1]])


# ---------------------------------------------------------------- Rendering

_materials = {}


def _material(name):
    if name in _materials:
        return _materials[name]

    info = palette.MATERIALS[name]
    material = bpy.data.materials.new(name)
    material.pass_index = list(palette.MATERIALS).index(name) + 1
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")

    if info.glow:
        # The camera sees how hot the surface is, everything around gets red light which is used later to select warm colors.
        path = nodes.new("ShaderNodeLightPath")
        facing = nodes.new("ShaderNodeLayerWeight")
        facing.inputs["Blend"].default_value = 0.5
        heat = nodes.new("ShaderNodeMath")
        heat.operation = "SUBTRACT"
        heat.inputs[0].default_value = 1.0
        links.new(facing.outputs["Facing"], heat.inputs[1])
        given = nodes.new("ShaderNodeAttribute")
        given.attribute_name = "heat"
        product = nodes.new("ShaderNodeMath")
        product.operation = "MULTIPLY"
        links.new(heat.outputs[0], product.inputs[0])
        links.new(given.outputs["Fac"], product.inputs[1])
        seen = nodes.new("ShaderNodeEmission")
        links.new(product.outputs[0], seen.inputs["Color"])
        cast = nodes.new("ShaderNodeEmission")
        cast.inputs["Color"].default_value = (1, 0, 0, 1)
        cast.inputs["Strength"].default_value = info.glow
        choose = nodes.new("ShaderNodeMixShader")
        links.new(path.outputs["Is Camera Ray"], choose.inputs[0])
        links.new(cast.outputs[0], choose.inputs[1])
        links.new(seen.outputs[0], choose.inputs[2])
        links.new(choose.outputs[0], output.inputs["Surface"])
    else:
        surface = nodes.new("ShaderNodeBsdfPrincipled")
        surface.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
        surface.inputs["Roughness"].default_value = info.roughness
        surface.inputs["Specular IOR Level"].default_value = info.shine
        links.new(surface.outputs[0], output.inputs["Surface"])

    _materials[name] = material
    return material


def _light_matrix(direction):
    return Matrix(direction.to_track_quat("Z", "Y").to_matrix().to_4x4())


_key_light = []


def _setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.device = "CPU"
    cycles.samples = SAMPLES
    cycles.use_adaptive_sampling = False
    cycles.use_denoising = False
    cycles.max_bounces = 2
    cycles.diffuse_bounces = 1
    cycles.glossy_bounces = 1
    cycles.pixel_filter_type = "BOX"
    cycles.filter_width = 1.0
    if THREADS:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = THREADS
    scene.render.film_transparent = True
    scene.render.use_persistent_data = False
    scene.view_settings.view_transform = "Raw"

    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.2

    for direction, energy, angle in ((KEY_LIGHT, 2.9, 6), (RIM_LIGHT, 1.6, 12)):
        light = bpy.data.lights.new("light", "SUN")
        light.energy = energy
        light.angle = math.radians(angle)
        item = bpy.data.objects.new("light", light)
        item.matrix_world = _light_matrix(direction)
        if direction is KEY_LIGHT:
            _key_light[:] = [item]
        scene.collection.objects.link(item)

    layer = scene.view_layers[0]
    layer.use_pass_z = True
    layer.use_pass_material_index = True

    camera = bpy.data.cameras.new("camera")
    camera.type = "ORTHO"
    camera.clip_end = 5000
    item = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(item)
    scene.camera = item
    return scene


_scene = None


def _new_object(vertices, faces, materials, face_materials, heat, sharp):
    mesh = bpy.data.meshes.new("part")
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    for name in materials:
        mesh.materials.append(_material(name))
    mesh.polygons.foreach_set("material_index", face_materials)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.attributes.new("heat", "FLOAT", "POINT").data.foreach_set("value", heat)
    if sharp < 180:
        mesh.set_sharp_from_angle(angle=math.radians(sharp))
    item = bpy.data.objects.new("part", mesh)
    _scene.collection.objects.link(item)
    return item


def _merge(parts):
    vertices, faces, materials, face_materials, heats = [], [], [], [], []
    count = 0
    for part_vertices, part_faces, material, heat in parts:
        if material not in materials:
            materials.append(material)
        vertices.append(np.asarray(part_vertices, float))
        faces.extend(tuple(i + count for i in face) for face in part_faces)
        face_materials.extend([materials.index(material)] * len(part_faces))
        heats.append(np.broadcast_to(heat, len(part_vertices)))
        count += len(part_vertices)
    return np.concatenate(vertices), faces, materials, face_materials, np.concatenate(heats)


def _build_scene(model):
    objects = []
    by_sharpness = {}
    for vertices, faces, material, sharp, heat in model.parts:
        by_sharpness.setdefault(sharp, []).append((vertices, faces, material, heat))
    for sharp, parts in by_sharpness.items():
        objects.append(_new_object(*_merge(parts), sharp))

    for key, parts in model.soft.items():
        name, size, smooth = key if isinstance(key, tuple) else (key, 0.7, 6)
        del name
        skin = _new_object(*_merge([(v, f, parts[0][2], 1.0) for v, f, _ in parts]), 180)
        remesh = skin.modifiers.new("remesh", "REMESH")
        remesh.mode = "VOXEL"
        remesh.voxel_size = size
        remesh.use_smooth_shade = True
        smoothing = skin.modifiers.new("smooth", "SMOOTH")
        smoothing.iterations = smooth
        smoothing.factor = 0.5
        objects.append(skin)
    return objects


def _shorten(values, limit):
    """Bring far points closer, so that the result never exceeds the limit, but near points almost keep their places."""
    return limit * np.tanh(values / limit)


# Directions of shadows for one pixel of height. The original ones on the battlefield fall up and to the right, on the Adventure Map to the left.
BATTLE_SHADOW = (0.2, 0.85, 0)
MAP_SHADOW = (-0.95, 1.6, 0)


def _project(objects, rotation, shadow, battle=False, center=0.0, small=False):
    """Return outlines of all polygons on the screen, and of their shadows on the ground."""
    graph = bpy.context.evaluated_depsgraph_get()
    inverse = np.array(rotation.inverted())[:3, :3]
    light = np.array(KEY_LIGHT)
    seen, shadows = [], []
    for item in objects:
        mesh = item.evaluated_get(graph).to_mesh()
        points = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", points)
        points = points.reshape(-1, 3)
        seen.append((points @ inverse.T)[:, :2] * (1, -1))
        if shadow:
            # Shadows are shorter than the light suggests: tall creatures must not cover neighbour cells.
            if small:
                flat = points + np.maximum(points[:, 2:3], 0) * MAP_SHADOW
            elif battle:
                # They are about as wide as a cell.
                flat = points + np.maximum(points[:, 2:3], 0) * BATTLE_SHADOW
                flat[:, 0] = center + _shorten(flat[:, 0] - center, 30 + center * 0.8)
                flat[:, 1] = _shorten(flat[:, 1], 90)
            else:
                flat = points - np.maximum(points[:, 2:3], 0) * (light / light[2]) * 0.62
            flat[:, 2] = 0
            flat = (flat @ inverse.T)[:, :2] * (1, -1)
            shadows.append((flat, [tuple(polygon.vertices) for polygon in mesh.polygons]))
    return seen, shadows


def _shadow_mask(shadows, left, top, width, height):
    from PIL import Image, ImageDraw  # pylint: disable=import-outside-toplevel

    image = Image.new("1", (width * SCALE, height * SCALE))
    canvas = ImageDraw.Draw(image)
    for points, polygons in shadows:
        points = [tuple(p) for p in ((points - (left, top)) * SCALE).tolist()]
        for polygon in polygons:
            canvas.polygon([points[i] for i in polygon], fill=1)
    return np.array(image, dtype=bool)


def scaled(zoom):
    return Matrix.Scale(zoom, 4)


def extent(model, elevation=CAMERA_ELEVATION):
    """Return the upper and the lower edge of a model on the screen, and its width."""
    points = np.concatenate([np.asarray(part[0]) for part in model.parts])
    rows = -points[:, 1] * math.sin(elevation) - points[:, 2] * math.cos(elevation)
    return rows.min(), rows.max(), points[:, 0].max() - points[:, 0].min()


def lowest_row(model, elevation=CAMERA_ELEVATION):
    """Return the position of the lowest point of a model on the screen, positive ones are below the origin."""
    return max(
        (-np.asarray(part[0])[:, 1] * math.sin(elevation) - np.asarray(part[0])[:, 2] * math.cos(elevation)).max() for part in model.parts
    )


def render(  # pylint: disable=too-many-locals
    model, zoom=1.0, shadow=True, body=True, elevation=None, area=None, samples=SAMPLES, tone=None, outlined=True, battle=False, center=0.0, lift=0.0, grounded=False,
    small=False, measure=None,
):
    """Render a model into a sprite of the game, its position is relative to the origin of the model.

    'area' is what to render: left, top, right, bottom. Parts which look the same in several images get exactly the same colors only if
    their areas are the same too.

    'tone' is for creatures: how much darker middle tones are, together with it they get dark outlines, unless
    'outlined' is False. 'battle' is for images on the
    battlefield, where light comes from the left. 'center' is the middle of the occupied cells there. 'lift' moves a creature up by a number of
    pixels, and 'grounded' ones never sink into the ground. 'small' is for
    creatures on the Adventure Map. If 'measure' is set, it is called with a function which converts a tone to
    a sprite, and its result is returned instead of the sprite.
    """
    global _scene  # pylint: disable=global-statement
    if _scene is None:
        _scene = _setup()
    scene = _scene
    scene.cycles.samples = samples
    _key_light[0].matrix_world = _light_matrix(BATTLE_LIGHT if battle else KEY_LIGHT)

    if zoom != 1.0:
        model.transformed(Matrix.Translation((center * (1 - zoom), 0, 0)) @ Matrix.Scale(zoom, 4))
    elevation = CAMERA_ELEVATION if elevation is None else elevation
    if grounded:
        lift = max(lift, lowest_row(model, elevation) + 1)
    if lift:
        model.transformed(Matrix.Translation((0, 0, lift / math.cos(elevation))))
    objects = _build_scene(model)

    # Axes of the camera: X to the right, Y up, Z to the viewer. The anchor point is in the middle of its coordinate system.
    rotation = Matrix.Rotation(math.pi / 2 - elevation, 4, "X")
    seen, shadows = _project(objects, rotation, shadow, battle, center, small)

    # Render only the needed area.
    corners = np.concatenate([*seen, *(points for points, _ in shadows)])
    left, top = (int(value) - 2 for value in np.floor(corners.min(axis=0)))
    right, bottom = (int(value) + 2 for value in np.ceil(corners.max(axis=0)))
    if area is not None:
        left, top, right, bottom = area
    width, height = right - left, bottom - top

    offset = rotation @ Vector(((left + right) / 2, -(top + bottom) / 2, 1000))
    scene.camera.matrix_world = Matrix.Translation(offset) @ rotation
    scene.camera.data.ortho_scale = max(width, height)
    scene.render.resolution_x = width * SCALE
    scene.render.resolution_y = height * SCALE
    scene.render.resolution_percentage = 100

    shadow_mask = _shadow_mask(shadows, left, top, width, height)
    if battle:
        # Nothing on the battlefield falls below the line on which creatures stand.
        shadow_mask[max(-top * SCALE, 0) :] = False
    layers = _render_layers(scene) if body else None

    for item in objects:
        mesh = item.data
        bpy.data.objects.remove(item)
        bpy.data.meshes.remove(mesh)

    if measure is not None:
        return measure(lambda tone: Sprite(*compose(layers, shadow_mask, tone, outlined), left, top).cropped())
    return Sprite(*compose(layers, shadow_mask, tone, outlined), left, top).cropped()


def _render_layers(scene):
    import OpenEXR  # pylint: disable=import-outside-toplevel

    path = os.path.join(tempfile.gettempdir(), f"creature_{os.getpid()}.exr")
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "MULTI_LAYER_IMAGE"
    settings.file_format = "OPEN_EXR_MULTILAYER"
    settings.color_depth = "32"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

    with OpenEXR.File(path, separate_channels=True) as file:
        result = {}
        for part in file.parts:
            for name, channel in part.channels.items():
                # The name is layer.pass.channel
                result[name.split(".", 1)[1]] = np.array(channel.pixels, dtype=np.float32)
    os.remove(path)
    return result


def _blocks(values):
    height, width = values.shape
    return values.reshape(height // SCALE, SCALE, width // SCALE, SCALE)


def compose(layers, shadow_mask, tone=None, outlined=True):
    """Turn rendered layers into palette indices: each material has its own range of colors."""
    small_shadow = _blocks(shadow_mask.astype(np.float32)).mean(axis=(1, 3)) >= 0.5
    transform = np.where(small_shadow, TRANSFORM_SHADOW, TRANSFORM_SKIP)
    if layers is None:
        return np.zeros(transform.shape, np.uint8), transform

    index = np.round(layers["Material Index.X"]).astype(int)
    alpha = layers["Combined.A"]
    index[alpha < 0.5] = 0
    neutral = np.nan_to_num(layers["Combined.G"])
    warm = np.maximum(np.nan_to_num(layers["Combined.R"]) - neutral, 0)
    depth = np.where(index > 0, layers["Depth.Z"], 1e6)

    names = list(palette.MATERIALS)
    height, width = transform.shape
    coverage = np.zeros((len(names) + 1, height, width), np.float32)
    light = np.zeros_like(coverage)
    warmth = np.zeros_like(coverage)
    for i in np.unique(index):
        if i == 0:
            continue
        mask = index == i
        weight = palette.MATERIALS[names[i - 1]].weight
        coverage[i] = _blocks(mask.astype(np.float32)).sum(axis=(1, 3))
        divider = np.maximum(coverage[i], 1)
        light[i] = _blocks(np.where(mask, neutral, 0)).sum(axis=(1, 3)) / divider
        warmth[i] = _blocks(np.where(mask, warm, 0)).sum(axis=(1, 3)) / divider
        coverage[i] *= weight

    opaque = _blocks((index > 0).astype(np.float32)).mean(axis=(1, 3)) >= 0.45
    best = coverage.argmax(axis=0)[None]
    light = np.take_along_axis(light, best, 0)[0]
    warmth = np.take_along_axis(warmth, best, 0)[0]
    best = best[0]
    near = np.sort(_blocks(depth).transpose(0, 2, 1, 3).reshape(height, width, -1), axis=2)
    near = near[:, :, SCALE * SCALE // 3]

    pixels = palette.colorize(names, best, light, warmth, near, opaque, tone, 0.85 if outlined else 0.5)
    if tone is not None and outlined:
        pixels, opaque = palette.add_outline(np.where(opaque, pixels, 0), opaque)
    transform[opaque] = TRANSFORM_OPAQUE
    pixels[~opaque] = 0
    return pixels, transform
