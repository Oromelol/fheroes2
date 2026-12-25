"""Cinderling: a knee-high demon of cracked coal with stub horns. Level 1 of the Cinder Court."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Matrix, Vector

from animation import Animation, keys, step
from humanoid import Build, fallen, skeleton
from studio import Model, frame, rotate, translate

BUILD = Build(
    hip_height=11, hip_width=5, thigh=7, shin=6, waist=4, chest=10, shoulder_width=8.5, shoulder_height=7,
    upper_arm=8, forearm=8, neck=(3, 0, 12),
)

STAND = {
    "yaw": -42, "root": (0, 0, -1), "bow": 12, "turn": 0, "nod": -10, "look": 0, "lean": 0, "twist": 0,
    "near_foot": (3, -2, 0, 0), "far_foot": (-2, 2, 0, 0), "near_hand": (9, -14, -1), "far_hand": (10, 13, 3),
    "jaw": 0.3, "tail": 0, "phase": 0.0, "fire": 1.0, "fall": 0, "fall_lift": 0, "fall_slide": 0,
}


def model(pose):
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    fire = "lava" if pose["fire"] > 0.4 else "dark"

    # Fire inside, pieces of coal outside with gaps between them.
    m.blob(s.chest @ translate(0, 0, 3), (7.6, 8.2, 8.4), fire)
    for i, (angle, z, size) in enumerate((
        (-150, 4, 5.4), (-88, 6, 5.0), (-28, 7.5, 4.9), (30, 7, 4.8), (95, 5, 5), (165, 5, 5.5),
        (-115, -3, 4.8), (-52, -2, 4.6), (4, -1.5, 4.4), (62, -3, 4.6), (140, -3, 5))):
        place = s.chest @ translate(0, 0, z) @ rotate(0, 0, angle) @ translate(5.2, 0, 0)
        m.rock(place, (3.4, size * 0.86, size * 0.9), "coal", seed=i, detail=10)

    head = s.head
    m.blob(head @ translate(0, 0, 3), (7.4, 7.2, 6.4), fire)
    m.rock(head @ translate(1.6, 0, 3.4), (6.6, 7.4, 3.0), "dark", seed=23, rough=0.05)
    m.rock(head @ translate(-1, 0, 6.6), (8.6, 8.4, 4.8), "coal", seed=20, rough=0.1)
    m.rock(head @ translate(-4, 0, 1), (5, 7.8, 5.4), "coal", seed=21, rough=0.1)
    m.rock(head @ frame(3.4, 0, -2.6 - 3 * pose["jaw"], ry=22 * pose["jaw"]), (6, 6.6, 2.4), "coal", seed=22, rough=0.1)
    for i in (-1.5, -0.5, 0.5, 1.5):
        m.tube([head @ Vector((7.6 - abs(i), i * 2.8, 2.4)), head @ Vector((7.8 - abs(i), i * 2.8, -1.4))], [1.1, 0.2], "bone", detail=6)
    for side in (-1, 1):
        m.blob(head @ translate(7.2, side * 3.4, 3.6), (1.7, 2.0, 1.5), "eye" if pose["fire"] > 0.4 else "dark", detail=10)
        m.tube([head @ Vector((0, side * 5, 9)), head @ Vector((0.5, side * 8, 13)), head @ Vector((3, side * 8.4, 17))], [2.8, 2.2, 0.4], "bone", sharp=180)

    for arm in (s.near, s.far):
        for i, (start, end, thick) in enumerate((
            (arm.shoulder, arm.elbow, 3.0), (arm.elbow, arm.hand, 3.4), (arm.hip, arm.knee, 3.8), (arm.knee, arm.ankle, 3.2))):
            m.limb(start, end, 1.9, 1.7, fire)
            middle = Vector(start).lerp(Vector(end), 0.52)
            m.rock(translate(*middle), (thick, thick, thick * 1.1), "coal", seed=30 + i, detail=10)
        m.blob(translate(*arm.hand), (2.9, 2.9, 2.9), "coal", detail=10)
        reach = (arm.hand - arm.elbow).normalized()
        for i in (-1, 0, 1):
            m.tube([arm.hand + Vector((0, i * 1.8, 0)), arm.hand + reach * 6 + Vector((0, i * 2.6, -1))], [1.3, 0.2], "bone", detail=6)
        m.rock(arm.foot @ translate(2.4, 0, -2.6), (5, 3.6, 2.6), "coal", seed=40, detail=10)

    # The tail ends with a small flame.
    if pose["fire"] > 0.4:
        sway = pose["tail"]
        path = [s.hips @ Vector(p) for p in ((-5, 0, 1), (-11, sway * 3, 0), (-16, sway * 6, 6), (-15, sway * 8, 14))]
        m.tube(path, [2.6, 2.2, 1.7, 1.3], "coal", detail=8)
        lick = math.sin(pose["phase"] * 2 * math.pi) * 2
        tip = path[-1]
        m.tube([tip - Vector((0, 0, 2)), tip + Vector((lick * 0.4, 0, 4)), tip + Vector((lick, 0, 11))], [2.4, 2.8, 0.2], "fire", sharp=180, heat=(1, 0.7, 0.25))

    m.transformed(Matrix.Scale(1.15, 4))
    m.transformed(fallen(pose))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    a.add("IDLE1", [{**STAND, "root": (0, 0, -1 + (i % 2) * 1.2), "tail": math.sin(i * 1.6), "phase": i / 4, "jaw": 0.3 + 0.25 * (i % 2)} for i in range(1, 5)], after=(0,))
    # Jumps on the spot.
    a.add("IDLE2", [
        {**STAND, "root": (0, 0, -4), "bow": 20, "phase": 0.2},
        {**STAND, "root": (0, 0, 8), "near_foot": (0, -3, 7, 20), "far_foot": (0, 3, 7, 20), "near_hand": (4, -14, 15), "far_hand": (4, 14, 15), "jaw": 1.0, "bow": 0, "phase": 0.5},
        {**STAND, "root": (0, 0, -3), "bow": 16, "phase": 0.8}], after=(0,))

    poses = []
    for i in range(8):
        # Two short steps for every cell.
        p = (i + 0.5) / 4
        near, far = step(p, 12, 5), step(p + 0.5, 12, 5)
        swing = math.cos(2 * math.pi * p)
        poses.append({**STAND, "yaw": -26, "bow": 20, "nod": -20, "root": (1, 0, -1 + 1.6 * abs(math.sin(2 * math.pi * p))), "twist": 8 * swing,
                      "near_foot": (near[0], 0, near[1], near[1] * 4), "far_foot": (far[0], 0, far[1], far[1] * 4),
                      "near_hand": (6 - 7 * swing, -13, 1), "far_hand": (6 + 7 * swing, 13, 1), "tail": swing, "phase": i / 4})
    a.add_walk(poses)

    ready = {**STAND, "yaw": -34, "root": (-3, 0, -3), "bow": 4, "near_hand": (-5, -13, 13), "far_hand": (4, 12, 14), "jaw": 1.0, "phase": 0.3}
    jump = {"yaw": -22, "near_foot": (-8, -1, 1, 30), "far_foot": (9, 1, 1, 0), "nod": -16, "phase": 0.7}
    a.add_attack(STAND, ready, [
        {**jump, "root": (9, 0, 9), "bow": 6, "near_hand": (17, -6, 13), "far_hand": (17, 6, 15), "near_foot": (0, -1, 9, 40), "far_foot": (6, 1, 10, 20)},
        {**jump, "root": (11, 0, 1), "bow": 22, "near_hand": (17, -6, 6), "far_hand": (17, 6, 8)},
        {**jump, "root": (9, 0, -2), "bow": 38, "near_hand": (16, -6, 0), "far_hand": (16, 6, 2)}])
    hurt = {**STAND, "root": (-5, 0, -1), "bow": -14, "nod": -18, "near_hand": (6, -15, 10), "far_hand": (6, 15, 10), "jaw": 1.0, "tail": 1, "phase": 0.6}
    a.add_wince(STAND, hurt)
    lie = {"root": (0, 0, 0), "bow": 0, "near_hand": (0, -16, 6), "far_hand": (0, 16, 8), "near_foot": (3, -3, 1, 20), "far_foot": (3, 3, 2, 20), "fall": -86, "fall_lift": 7, "fall_slide": 14}
    a.add("DEATH", keys(STAND, (1, hurt), (3, lie), (2, {"fire": 0.0, "jaw": 0.6})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [a.poses[i] for i in (0, one[0], one[1], one[2], two[0], two[1], a.sequences["ATTACK2"][-1])]


MAP_ZOOM = 0.74
TIMING = {"move_speed": 460, "idle_priorities": (0.7, 0.3), "idle_delay": 5000}
VARIANTS = {"cinderling": ("CNDR", {})}
