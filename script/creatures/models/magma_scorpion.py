"""Magma Scorpion: plates of black rock with lava in the joints. A level 5 creature of the Cinder Court, it takes two cells."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys, step
from studio import Model, bend, frame, rotate, translate

# The middle of the creature is between two cells, and the engine puts it at the middle of the rear one.
CENTER = 22

STAND = {
    "yaw": -32, "root": (0, 0, 13), "pitch": 0, "roll": 0,
    "tail": 0.0,  # -1 is pulled back, 1 is a strike forward
    "tail_down": 0.0, "limp": 0.0, "sway": 0.0,
    "claw_near": (22, -18, 2), "claw_far": (22, 18, 4), "open": 0.6,
    "feet": ((0, 0),) * 8, "splay": 1.0, "glow": 1.0,
}

LEGS = ((11, 34, 22), (3, 12, 27), (-6, -10, 27), (-14, -32, 23))  # hip, direction and reach


def claw(m, elbow, wrist, side, opened, lava):
    """A big pincer with pale edges."""
    direction = (wrist - elbow).normalized()
    turn = math.degrees(math.atan2(direction.y, direction.x)) * 0.35 - side * 8
    rise = -math.degrees(math.asin(max(-1, min(1, direction.z)))) * 0.5
    hand = frame(*wrist, ry=rise, rz=turn)
    m.blob(hand @ translate(3, 0, 0), (7.2, 6.2, 5.2), "coal", square=(0.8, 0.8))
    m.blob(hand @ translate(2, 0, 3.4), (4, 2.6, 2.6), lava, detail=12)
    angle = 26 * opened
    # The outer finger is fixed, the inner one moves.
    for sign, width in ((side, 1.0), (-side, 0.8)):
        finger = hand @ frame(7, sign * 3.2, 0, rz=sign * angle)
        path = [finger @ Vector((x, sign * y, 0)) for x, y in ((-2, 0), (4, 2.2), (10, 1.6), (15.5, -2.2))]
        m.tube(path, [3.9 * width, 3.6 * width, 2.4 * width, 0.4], "coal", sharp=180)
        path = [finger @ Vector((x, sign * y, 0.6)) for x, y in ((1, -2.4), (6, -1.2), (11, -0.9), (16.5, -3))]
        m.tube(path, [1.6, 1.7, 1.4, 0.3], "bone", sharp=180, detail=6)


def model(pose):  # pylint: disable=too-many-locals
    pose = {**STAND, **pose}
    m = Model()
    lit = pose["glow"] > 0.4
    lava = "lava" if lit else "dark"
    body = translate(*pose["root"]) @ rotate(pose["roll"], pose["pitch"], 0)

    # The core of lava is visible between the plates.
    m.blob(body @ translate(2, 0, 0), (19, 9.4, 5.6), lava)
    for i, (x, width, height) in enumerate(((-17, 7.0, 5.4), (-10.5, 9.2, 6.6), (-3.5, 10.8, 7.6), (3.5, 11.2, 8.0))):
        m.rock(body @ frame(x, 0, 1.6, ry=-14), (3.9, width, height), "coal", seed=30 + i, rough=0.07, detail=14)
        m.rock(body @ frame(x - 0.5, 0, 1.6 + height, ry=-28), (3.2, 2.6, 2.6), "coal", seed=50 + i, detail=10)
    # The head shield with four eyes and jaws.
    m.rock(body @ frame(13, 0, 1.6, ry=8), (8.4, 10.4, 6.6), "coal", seed=41, rough=0.06, detail=16)
    for side in (-1, 1):
        m.blob(body @ translate(18.6, side * 3, 5.0), (1.9, 1.9, 1.7), "eye" if lit else "dark", detail=10)
        m.blob(body @ translate(15, side * 6.6, 5.4), (1.6, 1.6, 1.5), "eye" if lit else "dark", detail=10)
        m.tube([body @ Vector((18, side * 3.2, -1)), body @ Vector((23, side * 3.6, -2.4)), body @ Vector((25, side * 1.2, -4))], [2.1, 1.6, 0.3], "bone", sharp=180, detail=7)
        m.tube([body @ Vector((8, side * 9.6, 4)), body @ Vector((13, side * 9.2, 5.6)), body @ Vector((18, side * 7, 3))], 0.9, lava, detail=6)

    # Legs.
    for i in range(8):
        x, angle, reach = LEGS[i // 2]
        side = -1 if i % 2 == 0 else 1
        forward, up = pose["feet"][i]
        angle = math.radians(angle)
        hip = body @ Vector((x, side * 7, -1))
        reach *= pose["splay"]
        foot = Vector((pose["root"][0] + x + reach * math.sin(angle) + forward, side * (5 + reach * math.cos(angle)), 0.6 + up))
        knee, foot = bend(hip, foot, 15, 20, (0, side * 0.4, 2))
        m.limb(hip, knee, 2.7, 2.4, "coal")
        m.blob(translate(*knee), (2.7, 2.7, 2.7), lava, detail=10)
        m.tube([knee, knee.lerp(foot, 0.5), foot], [2.5, 1.9, 0.4], "coal", sharp=180, detail=8)

    # Arms.
    for side, key in ((-1, "claw_near"), (1, "claw_far")):
        shoulder = body @ Vector((14, side * 9, 0))
        elbow, wrist = bend(shoulder, body @ (Vector((14, 0, 0)) + Vector(pose[key])), 13, 13, (0.2, side, 0.6))
        m.limb(shoulder, elbow, 3.2, 3.2, "coal")
        m.blob(translate(*elbow), (3.7, 3.7, 3.7), lava, detail=12)
        m.limb(elbow, wrist, 3.0, 3.4, "coal")
        claw(m, elbow, wrist, side, pose["open"], lava)

    # The tail: every joint is bent more than the previous one.
    count = 7
    strike, limp = pose["tail"], pose["limp"]
    angle = -168 + 6 * strike  # degrees, direction to the back and up
    point = Vector((-20, 0, 4))
    base_bend = 33 + 1.5 * strike
    points = [point]
    for i in range(count):
        length = 9.6 - 0.35 * i
        radians = math.radians(angle)
        point = point + Vector((math.cos(radians), pose["sway"] * 0.1 * i, -math.sin(radians))) * length
        points.append(point)
        curl = base_bend * (1.0 if i < 3 else 1.0 - 0.75 * max(strike, 0) if i < 6 else 1.0)
        if strike < 0:
            curl *= 1 + 0.12 * -strike
        angle += curl * (1 - limp * 0.93)
        angle += 9 * pose["tail_down"] * (i > 2)
    points = [body @ p for p in points]
    m.tube(points, [4.6 - 0.35 * i for i in range(count)] + [2], lava, sharp=180)
    for i in range(count):
        middle = points[i].lerp(points[i + 1], 0.52)
        direction = points[i + 1] - points[i]
        turn = -math.degrees(math.atan2(direction.z, direction.x))
        size = 1 - 0.055 * i
        m.rock(frame(*middle, ry=turn), (4.5 * size, 5.9 * size, 5.7 * size), "coal", seed=60 + i, rough=0.06, detail=12)
    # The stinger.
    direction = (points[-1] - points[-2]).normalized()
    side_way = Vector((-direction.z, 0, direction.x))
    if side_way.dot(Vector((points[-2] - points[-4]))) > 0:
        side_way = -side_way
    tip = points[-1]
    m.blob(translate(*tip), (5.8, 5.4, 5.8), "fire" if lit else "coal", detail=14)
    m.tube([tip, tip + direction * 7 - side_way * -1, tip + direction * 13 + side_way * 4, tip + direction * 15 + side_way * 9], [4.6, 3.6, 2.0, 0.2], "fire" if lit else "coal", sharp=180, heat=(0.85, 0.95, 1, 1))

    m.transformed(rotate(0, 0, pose["yaw"]))
    m.transformed(translate(CENTER, 0, 0))
    return m


def animate():
    a = Animation()
    a.add("STATIC", [STAND])
    # The tail swings, pincers click.
    a.add("IDLE1", [{**STAND, "tail": -0.5 * s, "sway": 6 * s, "open": o, "root": (0, 0, 13 + z)} for s, o, z in ((0.4, 0.3, 0), (0.9, 0.0, -1), (1, 0.6, -1), (0.6, 0.0, 0), (0.2, 0.5, 0))], after=(0,))
    a.add("IDLE2", [{**STAND, "claw_near": (22 + 2 * s, -18, 2 + 11 * s), "claw_far": (22, 18, 4 + 8 * s), "open": o, "pitch": -5 * s} for s, o in ((0.5, 0.8), (1, 1), (1, 0), (1, 1), (0.5, 0.3))], after=(0,))

    poses = []
    for i in range(8):
        p = (i + 0.5) / 4
        feet = tuple(step(p + ((leg // 2 + leg % 2) % 2) * 0.5, 16, 7) for leg in range(8))
        poses.append({**STAND, "yaw": -24, "feet": feet, "root": (0, 0, 13 + 1.2 * math.sin(4 * math.pi * p)), "roll": 2.5 * math.sin(2 * math.pi * p), "sway": 4 * math.sin(2 * math.pi * p), "tail": -0.3 + 0.2 * math.cos(2 * math.pi * p)})
    a.add_walk(poses)

    ready = {**STAND, "yaw": -28, "root": (-8, 0, 11), "pitch": -8, "tail": -1.0, "open": 1.0, "claw_near": (17, -20, 7), "claw_far": (17, 20, 9), "feet": ((8, 0),) * 8}
    hit = {"yaw": -20, "open": 1.0, "claw_near": (22, -20, 0), "claw_far": (22, 20, 2), "feet": ((-7, 0),) * 8}
    a.add_attack(STAND, ready, [
        {**hit, "root": (9, 0, 18), "pitch": -20, "tail": 0.9}, {**hit, "root": (12, 0, 14), "pitch": 4, "tail": 1.0}, {**hit, "root": (10, 0, 14), "pitch": 14, "tail": 0.9, "tail_down": 1.0}])
    hurt = {**STAND, "root": (-7, 0, 9), "pitch": -10, "roll": 6, "tail": -0.8, "sway": -10, "open": 1.0, "claw_near": (16, -21, 10), "claw_far": (16, 21, 12)}
    a.add_wince(STAND, hurt)
    a.add("DEATH", keys(
        STAND, (1, hurt), (2, {"root": (-2, 0, 8), "roll": -10, "tail": 0.0, "limp": 0.45, "splay": 1.2, "pitch": 4}),
        (2, {"root": (0, 0, 5), "roll": 7, "pitch": 0, "limp": 1.0, "splay": 1.25, "claw_near": (20, -20, -2), "claw_far": (20, 20, -2), "open": 0.4, "glow": 0.7}), (2, {"glow": 0.0, "roll": 4})))
    return a


def map_poses():
    a = animate()
    one, two = a.sequences["IDLE1"], a.sequences["IDLE2"]
    return [*(a.poses[i] for i in (0, *one[:3], *two[1:3])), a.poses[a.sequences["ATTACK2"][-1]]]


MAP_ZOOM = 0.5
TIMING = {"move_speed": 460, "idle_priorities": (0.6, 0.4), "idle_delay": 3000}
VARIANTS = {"magma_scorpion": ("MSCO", {})}
