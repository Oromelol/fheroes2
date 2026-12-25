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

"""Exchange creatures with artists as Blender files.

    blend.py export FOLDER [--colors KB.PAL] [module ...]   writes FOLDER/<creature>.blend for every creature of the modules
    blend.py import FILE.blend ...                          renders the edited files into script/creatures/rendered

All frames of the creature are on the timeline, names of actions are markers on it. Every part is an object, it moves by itself.
The file KB.PAL of the original game only gives materials their real colors while they are edited, the result does not depend on it.
"""

import collections
import hashlib
import importlib
import json
import math
import os
import pickle
import sys
import tempfile

FOLDER = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    sys.path[:0] = [FOLDER, os.path.dirname(FOLDER)]

import bpy
import numpy as np
from mathutils import Matrix, Vector

import palette
import studio

SETTINGS = "creature"  # The name of the property of the scene with everything needed to render the file.
SKIN_PARTS = "melted into the skin"
HELP = """This is a creature of the game. All its frames are on the timeline, press space to see them.
Names of actions are the markers under the timeline. The last frame of an attack is the moment of the hit.

One unit is one pixel of the game, so details smaller than 1.5 units will not be seen.

You can
- change the shape of any part in Edit Mode or Sculpt Mode. The change is seen in all frames.
- move, turn or scale a part in one frame: go to the frame, change the part, press K and choose Location, Rotation & Scale.
  Every change is held until the next key of this part.
- add new objects. They stand still until they get keys. Parent them to a part (Ctrl+P) to let them move with it.
- delete parts.
- choose another material. Use only materials which are already in the file, each one is a range of colors of the game.

Please do not
- rename materials, move the camera, or add and remove frames.
- add or remove points of parts which bend (with Shape Keys), such as cloaks. Move their points instead.

Parts in the collection "melted into the skin" are seen as wires, they flow together into the object SKIN.
Change the wires, not the SKIN.
"""
TOLERANCE = 0.05  # Bends of a part which are smaller than this are not stored, in pixels of the game.


class Recorder:
    """Remembers which line of the source code has added every part, to give parts names and to find them again in other frames."""

    def __init__(self):
        self.sources = {}
        self.names = []
        self.counter = collections.Counter()
        self.original = studio.Model.add

    def __enter__(self):
        recorder = self

        def add(model, vertices, faces, material, sharp=40, soft=None, heat=1.0):  # pylint: disable=too-many-arguments,too-many-positional-arguments
            recorder.record(soft is not None, material, faces)
            recorder.original(model, vertices, faces, material, sharp, soft, heat)

        studio.Model.add = add
        return self

    def __exit__(self, *_):
        studio.Model.add = self.original

    def comment(self, path, line):
        """The text of the comment above the line."""
        if path not in self.sources:
            with open(path, encoding="utf-8") as file:
                self.sources[path] = file.read().split("\n")
        source = self.sources[path]
        for i in range(line - 1, -1, -1):
            text = source[i].strip()
            if text.startswith("def "):
                return text[4:].split("(")[0].replace("_", " ")
            if text.startswith("#") and len(source[i]) - len(source[i].lstrip()) <= len(source[line - 1]) - len(source[line - 1].lstrip()):
                words = text.strip("# ").split(". ")[0].split(":")[0].split(",")[0].rstrip(".").split()
                while len(" ".join(words)) > 40:
                    words.pop()
                return " ".join(words)
        return "part"

    def record(self, soft, material, faces):
        place, title = [], None
        caller = sys._getframe(2)  # pylint: disable=protected-access
        while caller and caller.f_code.co_filename != __file__:
            path, line = caller.f_code.co_filename, caller.f_lineno
            if path != studio.__file__:
                place.append((os.path.basename(path), line))
                if os.path.dirname(path) == FOLDER:
                    title = path, line
            caller = caller.f_back
        # The number of links in a chain can change, so the shape is a part of the key.
        shape = hashlib.md5(repr(faces).encode()).hexdigest()
        key = (tuple(place), material, shape)
        self.counter[key] += 1
        self.names.append((soft, self.comment(*title), (*key, self.counter[key])))

    def build(self, module, pose, arguments):
        """Returns {key: (name, vertices, faces, material, sharp, heat, key of the skin)}."""
        self.names, self.counter = [], collections.Counter()
        model = module.model(pose, **arguments)
        hard = [(name, key) for soft, name, key in self.names if not soft]
        result = {key: (name, *part, None) for (name, key), part in zip(hard, model.parts, strict=True)}
        # Parts of several skins can be added in turn, but the order within one skin is kept.
        melted = collections.defaultdict(list)
        for skin, parts in model.soft.items():
            for part in parts:
                melted[part[2], len(part[0]), len(part[1])].append((skin, part))
        for soft, name, key in self.names:
            if soft:
                found = next(k for k in melted if k[0] == key[1] and melted[k] and hashlib.md5(repr(melted[k][0][1][1]).encode()).hexdigest() == key[2])
                skin, (vertices, faces, material) = melted[found].pop(0)
                result[key] = (name, vertices, faces, material, 180, np.ones(len(vertices)), skin)
        return result


def fit(rest, points):
    """The best movement, turn and scale which put 'rest' (its center is zero) to the points, and what is left."""
    center = points.mean(axis=0)
    u, s, vt = np.linalg.svd((points - center).T @ rest)
    sign = np.diag([1, 1, np.sign(np.linalg.det(u @ vt)) or 1])
    turn = u @ sign @ vt
    size = max((s * np.diag(sign)).sum() / max((rest**2).sum(), 1e-9), 1e-3)
    local = (points - center) @ turn / size
    matrix = Matrix(np.block([[turn * size, center[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]).tolist())
    return matrix, local


def timeline(module):
    """Frames of the timeline: a list of poses, markers, and what is needed to render the file."""
    animation = module.animate()
    poses, markers, first = [], {}, {}
    for name, sequence in animation.sequences.items():
        if any(sequence == animation.sequences[other] for other in markers):
            continue
        markers[name] = len(poses) + 1
        for index in sequence:
            first.setdefault(index, len(poses) + 1)
            poses.append(animation.poses[index])
    for index, pose in enumerate(animation.poses):
        if index not in first:
            first[index] = len(poses) + 1
            poses.append(pose)
    markers["ADVENTURE MAP"] = len(poses) + 1
    map_frames = list(range(len(poses) + 1, len(poses) + 8))
    poses += module.map_poses()[:7]
    markers["STANDING"] = len(poses) + 1
    poses.append({})
    markers["PORTRAIT"] = len(poses) + 1
    poses.append(getattr(module, "PORTRAIT", {}))
    info = {"poses": [first[i] for i in range(len(animation.poses))], "map": map_frames, "stand": len(poses) - 1, "portrait": len(poses)}
    return poses, markers, info


def visible_material(name, colors):
    """An ordinary material with nearly the same look as in the game."""
    info = palette.MATERIALS[name]
    if colors is None:
        color = (0.6, 0.6, 0.6)
    else:
        value = colors[info.colors[int(len(info.colors) * 0.72)]] / 255
        color = tuple(((value + 0.055) / 1.055) ** 2.4)
    material = bpy.data.materials.new(name)
    material.use_fake_user = True
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = info.roughness
    if info.glow:
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = 0.7
    return material


def add_skin(name, skin, scene, parts, material):
    """An object which melts all parts of the collection together."""
    _, size, smooth = skin if isinstance(skin, tuple) else (skin, 0.7, 6)
    item = bpy.data.objects.new(f"SKIN {name}", bpy.data.meshes.new("skin"))
    scene.collection.objects.link(item)
    group = bpy.data.node_groups.new("melt together", "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = group.nodes, group.links
    source = nodes.new("GeometryNodeCollectionInfo")
    source.inputs["Collection"].default_value = parts
    source.transform_space = "RELATIVE"
    real = nodes.new("GeometryNodeRealizeInstances")
    paint = nodes.new("GeometryNodeSetMaterial")
    paint.inputs["Material"].default_value = material
    output = nodes.new("NodeGroupOutput")
    links.new(source.outputs[0], real.inputs[0])
    links.new(real.outputs[0], paint.inputs[0])
    links.new(paint.outputs[0], output.inputs[0])
    item.modifiers.new("melt together", "NODES").node_group = group
    remesh = item.modifiers.new("remesh", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.use_smooth_shade = "VOXEL", size, True
    smoothing = item.modifiers.new("smooth", "SMOOTH")
    smoothing.iterations, smoothing.factor = smooth, 0.5
    item["sharp"] = 180
    item.data.materials.append(material)
    return item


def set_stage(scene, frames, markers, points):
    """The camera and the light of the game. All points must be seen."""
    for direction, energy, angle in ((studio.BATTLE_LIGHT, 2.9, 6), (studio.RIM_LIGHT, 1.6, 12)):
        light = bpy.data.lights.new("light", "SUN")
        light.energy, light.angle = energy, math.radians(angle)
        item = bpy.data.objects.new("light", light)
        item.matrix_world = direction.to_track_quat("Z", "Y").to_matrix().to_4x4()
        scene.collection.objects.link(item)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs[0].default_value = (1, 1, 1, 1)
    background.inputs[1].default_value = 0.35

    rotation = Matrix.Rotation(math.pi / 2 - studio.CAMERA_ELEVATION, 4, "X")
    camera = bpy.data.cameras.new("camera of the game")
    camera.type, camera.clip_end, camera.ortho_scale = "ORTHO", 5000, 1
    item = bpy.data.objects.new("camera of the game", camera)
    seen = points @ np.array(rotation)[:3, :3]
    low, high = seen.min(axis=0) - 4, seen.max(axis=0) + 4
    width, height = high[0] - low[0], high[1] - low[1]
    camera.ortho_scale = max(width, height)
    item.matrix_world = Matrix.Translation(rotation @ Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, 1000))) @ rotation
    scene.collection.objects.link(item)
    scene.camera = item
    scene.render.resolution_x, scene.render.resolution_y = round(width * 8), round(height * 8)
    scene.render.film_transparent = True
    scene.render.fps = 10
    scene.view_settings.view_transform = "Standard"
    scene.frame_start, scene.frame_end = 1, frames
    for name, frame in markers.items():
        scene.timeline_markers.new(name, frame=frame)


def export(name, module, variant, folder, colors):  # pylint: disable=too-many-locals
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    materials = {key: visible_material(key, colors) for key in palette.MATERIALS}
    poses, markers, info = timeline(module)

    frames = []
    with Recorder() as recorder:
        for pose in poses:
            frames.append(recorder.build(module, pose, module.VARIANTS[variant][1]))
    order = {}
    for frame in frames:
        for key, part in frame.items():
            order.setdefault(key, part)

    groups, skins = {}, {}
    for key, (title, vertices, faces, material, sharp, heat, skin) in order.items():
        if skin is not None and skin not in skins:
            label = skin[0] if isinstance(skin, tuple) else skin
            parts = bpy.data.collections.new(f"{label}: {SKIN_PARTS}")
            parts["melted"] = True
            scene.collection.children.link(parts)
            skins[skin] = parts, add_skin(label, skin, scene, parts, materials[material])
        if skin is None and title not in groups:
            groups[title] = bpy.data.collections.new(title)
            scene.collection.children.link(groups[title])

        center = vertices.mean(axis=0)
        rest = vertices - center
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata(rest.tolist(), [], faces)
        mesh.materials.append(materials[material])
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.attributes.new("heat", "FLOAT", "POINT").data.foreach_set("value", heat)
        if sharp < 180:
            mesh.set_sharp_from_angle(angle=math.radians(sharp))
        item = bpy.data.objects.new(f"{title}, {material}", mesh)
        item["sharp"] = sharp
        item.rotation_mode = "QUATERNION"
        if skin is None:
            groups[title].objects.link(item)
        else:
            skins[skin][0].objects.link(item)
            item.display_type = "WIRE"
            item.hide_render = True
        animate_part(item, rest, [frame.get(key) for frame in frames], skin is not None)

    set_stage(scene, len(frames), markers, np.concatenate([part[1] for frame in frames for part in frame.values()]))
    bpy.data.texts.new("READ ME").write(HELP)
    scene[SETTINGS] = json.dumps({"module": name, "variant": variant, **info})
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, f"{variant}.blend"), compress=True)
    print(f"{variant}: {len(order)} parts, {len(frames)} frames", flush=True)


def animate_part(item, rest, frames, melted):
    """Keys are only at frames where something changes."""
    before, seen, shape, shapes = None, None, None, {}
    for number, part in enumerate(frames, 1):
        if (part is not None) != seen:
            seen = part is not None
            if None in frames:
                item.hide_viewport = not seen
                item.keyframe_insert("hide_viewport", frame=number)
                if not melted:
                    item.hide_render = not seen
                    item.keyframe_insert("hide_render", frame=number)
        if part is None:
            continue
        matrix, local = fit(rest, part[1])
        if before is None or max(abs(a - b) for row, other in zip(matrix, before) for a, b in zip(row, other)) > 1e-4:
            item.matrix_world = matrix
            for channel in ("location", "rotation_quaternion", "scale"):
                item.keyframe_insert(channel, frame=number)
            before = matrix

        bend = local - rest
        # Scale is not in the numbers above, so compare what is seen.
        wanted = None
        if np.abs(bend).max() * item.scale[0] > TOLERANCE:
            wanted = np.round(bend, 2).tobytes()
        if wanted != shape:
            if shape is not None:
                shapes[shape].value = 0.0
                shapes[shape].keyframe_insert("value", frame=number)
            if wanted is not None:
                if not item.data.shape_keys:
                    item.shape_key_add(name="Basis")
                if wanted not in shapes:
                    block = item.shape_key_add(name=f"frame {number}", from_mix=False)
                    block.data.foreach_set("co", local.ravel())
                    shapes[wanted] = block
                    block.value = 0.0
                    block.keyframe_insert("value", frame=0)
                shapes[wanted].value = 1.0
                shapes[wanted].keyframe_insert("value", frame=number)
            shape = wanted

    # Nothing moves between frames.
    for animated in (item, item.data.shape_keys):
        if animated and animated.animation_data and animated.animation_data.action:
            for layer in animated.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            for point in curve.keyframe_points:
                                point.interpolation = "CONSTANT"


def read_frame(scene, number):
    """All that is visible in a frame of the opened file, as parts of a model."""
    scene.frame_set(number)
    graph = bpy.context.evaluated_depsgraph_get()
    melted = {item.name for group in bpy.data.collections if group.get("melted") for item in group.objects}
    parts = []
    for item in scene.objects:
        if item.name in melted or item.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT") or item.hide_viewport or item.hide_render:
            continue
        ready = item.evaluated_get(graph)
        mesh = ready.to_mesh()
        if not mesh or not mesh.polygons:
            continue
        points = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", points)
        matrix = np.array(ready.matrix_world)
        points = points.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        heat = np.ones(len(points))
        if "heat" in mesh.attributes and mesh.attributes["heat"].domain == "POINT":
            mesh.attributes["heat"].data.foreach_get("value", heat)
        flip = np.linalg.det(matrix[:3, :3]) < 0
        faces = collections.defaultdict(list)
        for polygon in mesh.polygons:
            slot = mesh.materials[min(polygon.material_index, len(mesh.materials) - 1)] if len(mesh.materials) else None
            name = slot.name.split(".0")[0] if slot else None
            if name not in palette.MATERIALS:
                raise ValueError(f"The object '{item.name}' has the material '{name}'. Use one of these: {', '.join(palette.MATERIALS)}")
            faces[name].append(tuple(polygon.vertices)[::-1] if flip else tuple(polygon.vertices))
        for name, own in faces.items():
            used = sorted({i for face in own for i in face})
            new = {old: i for i, old in enumerate(used)}
            parts.append((points[used], [tuple(new[i] for i in face) for face in own], name, item.get("sharp", 40), heat[used]))
        ready.to_mesh_clear()
    return parts


_loaded = {}


def edited_model(pose, path, **_):
    """It is used instead of the function 'model' of the creature. The pose is only a number of a frame."""
    if path not in _loaded:
        with open(path, "rb") as file:
            _loaded[path] = pickle.load(file)
    frames, stand = _loaded[path]
    model = studio.Model()
    model.parts = list(frames[pose.get("frame", stand)])
    return model


class EditedCreature:  # pylint: disable=too-few-public-methods
    """Looks like a module of a creature for animation.render_creature()."""

    def __init__(self, module, info):
        self.module, self.info, self.model = module, info, edited_model
        self.PORTRAIT = {"frame": info["portrait"]}  # pylint: disable=invalid-name

    def __getattr__(self, name):
        return getattr(self.module, name)

    def animate(self):
        animation = self.module.animate()
        animation.poses = [{"frame": number} for number in self.info["poses"]]
        return animation

    def map_poses(self):
        return [{"frame": number} for number in self.info["map"]]


def render_file(path, output):
    import animation  # pylint: disable=import-outside-toplevel
    import rendered  # pylint: disable=import-outside-toplevel

    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    scene = bpy.context.scene
    if SETTINGS not in scene:
        raise ValueError(f"{path} was not made by 'blend.py export'")
    info = json.loads(scene[SETTINGS])
    module, variant = importlib.import_module(info["module"]), info["variant"]
    wanted = sorted({*info["poses"], *info["map"], info["stand"], info["portrait"]})
    frames = {number: read_frame(scene, number) for number in wanted}

    with tempfile.TemporaryDirectory() as folder:
        store = os.path.join(folder, "frames")
        with open(store, "wb") as file:
            pickle.dump((frames, info["stand"]), file)
        code, arguments = module.VARIANTS[variant]
        if hasattr(module, "missile"):
            module.missile = Missile(module.__name__)
        with animation.make_pool() as pool:
            zoom = animation.battle_zoom(module, variant)
            images, moves = animation.render_creature(pool, EditedCreature(module, info), {**arguments, "path": store}, zoom)
    timing = moves.timing({**module.TIMING, **arguments.get("timing", {})})
    os.makedirs(output, exist_ok=True)
    rendered.save(os.path.join(output, variant), images, {"code": code, "sequences": moves.sequences, "x_offsets": moves.x_offsets, "timing": timing})
    print(f"{variant}: {len(images['battle'])} battlefield frames", flush=True)


class Missile:  # pylint: disable=too-few-public-methods
    """Missiles are not in the file, they are made by the module."""

    def __init__(self, module):
        self.module = module

    def __call__(self, angle, path=None, **arguments):
        del path
        return importlib.import_module(self.module).missile(angle, **arguments)


def main():
    arguments = sys.argv[1:]
    if len(arguments) < 2 or arguments[0] not in ("export", "import"):
        sys.exit(__doc__)
    if arguments[0] == "import":
        output = os.path.join(os.path.dirname(FOLDER), "rendered")
        if "--output" in arguments:
            place = arguments.index("--output")
            output = arguments[place + 1]
            del arguments[place : place + 2]
        for path in arguments[1:]:
            render_file(path, output)
        return

    colors = None
    if "--colors" in arguments:
        place = arguments.index("--colors")
        colors = np.fromfile(arguments[place + 1], np.uint8).reshape(256, 3) * 4.0
        del arguments[place : place + 2]
    import render  # pylint: disable=import-outside-toplevel

    os.makedirs(arguments[1], exist_ok=True)
    for name in arguments[2:] or render.MODULES:
        module = importlib.import_module(name)
        for variant in module.VARIANTS:
            export(name, module, variant, os.path.abspath(arguments[1]), colors)


if __name__ == "__main__":
    # Other processes must find functions of this file by its name.
    importlib.import_module("blend").main()
