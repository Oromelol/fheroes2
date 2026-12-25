"""Dawnwarden: a winged guardian in white plate with a tower shield and a lantern-headed mace. Level 6 of the angelic Knight."""

import math

import bpy  # pylint: disable=unused-import  # must be the first, it makes mathutils available
from mathutils import Vector

from animation import Animation, keys
from humanoid import Build, fallen, skeleton
from studio import Model, along, frame, rotate, translate

BUILD = Build(
    hip_height=38, hip_width=6, thigh=20, shin=18, waist=9, chest=18, shoulder_width=13, shoulder_height=16,
    upper_arm=15, forearm=15, neck=(1.5, 0, 24),
)

YAW = -40

STAND = {
    "root": (0, 0, -1), "bow": 0, "turn": 4, "nod": 0, "look": 0,
    "near_foot": (-3, -3, 0, 0), "far_foot": (5, 3, 0, 0),
    "near_hand": (8, -21, -6), "near_elbow": (-1, -0.8, 0), "far_hand": (17, 14, 2), "far_elbow": (-0.4, 1, -0.7),
    "haft": (0.25, -0.35, -0.9), "yaw": YAW, "sway": 0, "fall": 0, "fall_lift": 0, "fall_slide": 0, "lit": 1.0,
    "shield_turn": 12, "shield_lean": 0,
    # Wings: how high they are, how much they are open and how far they are turned back.
    "wing": (34, 0.66, 28), "wing_turn": 50,
}


def wing(m, chest, side, pose, herald):  # pylint: disable=too-many-locals
    lift, spread, sweep = pose["wing"]
    if side > 0:
        # The far wing would be seen from its edge otherwise.
        sweep -= pose["wing_turn"]
    size = 56 if herald else 50
    root = chest @ Vector((-7, side * 4, 14))
    out = chest.to_3x3() @ Vector((-math.sin(math.radians(sweep)), side * math.cos(math.radians(sweep)), 0))
    up = chest.to_3x3() @ Vector((-0.12, 0, 1)).normalized()
    normal = out.cross(up).normalized() * -side

    def direction(angle):
        return out * math.cos(math.radians(angle)) + up * math.sin(math.radians(angle))

    elbow = root + direction(lift + 32) * size * 0.36
    wrist = elbow + direction(lift + 6 + 18 * (1 - spread)) * size * 0.34 * (0.55 + 0.45 * spread)

    count = 11
    for row, (length_scale, width, depth, first) in enumerate(((1.0, 3.6, 0.0, 0), (0.58, 3.8, 1.6, 0), (0.3, 3.8, 3.0, 0))):
        for i in range(first, count):
            t = i / (count - 1)
            base = root.lerp(elbow, t / 0.45) if t < 0.45 else elbow.lerp(wrist, (t - 0.45) / 0.55)
            angle = -84 + (lift + 78) * spread * t**1.25
            length = size * (0.42 + 0.5 * t - 0.1 * t**6) * length_scale
            ray = direction(angle)
            shift = normal * (depth + i * 0.25)
            place = along(base + shift, base + shift + ray, up=normal)
            tip = "gilded" if herald and row == 0 else "feather"
            m.blob(place @ translate(0, 0, length * 0.48), (0.9, width * (0.8 + 0.3 * t), length * 0.54), tip, detail=12)
    m.tube([root + normal * 3, elbow + normal * 4, wrist + normal * 3.5], [3.4, 3.2, 2.2], "feather", sharp=180)
    m.blob(translate(*(elbow + normal * 4.5)), (3, 3, 3), "gold", detail=10)


def lantern_mace(m, hand, haft, herald, lit):
    haft = Vector(haft).normalized()
    place = along(hand, hand + haft, up=(1, 0, 0))
    m.tube([place @ Vector((0, 0, -9)), place @ Vector((0, 0, 17))], 1.3, "gold", detail=8)
    lamp = place @ translate(0, 0, 22)
    m.lathe(lamp, [(1.5, -6), (4.6, -4.5), (4.6, -3.2), (1, -3.2)], "steel", detail=6)
    m.blob(lamp, (3.6, 3.6, 4.2), "holy" if lit > 0.3 else "dark", detail=12)
    for i in range(6):
        flange = lamp @ rotate(0, 0, 60 * i)
        m.tube([flange @ Vector((4, 0, -4)), flange @ Vector((6.4, 0, 0)), flange @ Vector((3.6, 0, 5))], 0.8, "gold", detail=6)
    m.lathe(lamp, [(1, 3.6), (4.8, 3.8), (3.2, 6), (1, 8.5), (0.2, 11)], "gold" if herald else "steel", detail=8)


def shield(m, chest, hand, pose, herald):
    place = translate(*hand) @ chest.to_3x3().to_4x4() @ rotate(0, pose["shield_lean"], pose["shield_turn"] - 90)
    # The plate frame looks along -Y, so it has to be turned to look forward.
    place = place @ rotate(0, 0, 180) @ translate(0, -3, -3)
    outline = [(-10, 17), (0, 20), (10, 17), (11.5, 2), (8, -14), (0, -23), (-8, -14), (-11.5, 2)]
    m.plate(place, outline, 2.4, "gold", bulge=2)
    inner = [(x * 0.8, z * 0.86) for x, z in outline]
    m.plate(place @ translate(0, -1.6, 0), inner, 2.0, "white" if herald else "blue", bulge=2.5)
    sun = place @ translate(0, -5.2, 1)
    m.blob(sun, (4, 1.4, 4), "gold", detail=14)
    for i in range(8):
        ray = sun @ rotate(0, i * 45, 0)
        m.tube([ray @ Vector((0, 0, 3)), ray @ Vector((0, 0, 8.5 if i % 2 == 0 else 6.5))], [1.3, 0.2], "gold", detail=6)


def model(pose, herald=False):  # pylint: disable=too-many-locals,too-many-statements
    pose = {**STAND, **pose}
    m = Model()
    s = skeleton(BUILD, pose)
    chest, up = s.chest, s.chest.to_3x3().to_4x4()

    for arm in (s.near, s.far):
        wing(m, chest, arm.side, pose, herald)

    # Torso.
    m.blob(chest @ translate(0.5, 0, 8), (9, 11.5, 10.5), "white", square=(0.85, 0.9), detail=26)
    m.blob(chest @ translate(0, 0, -3), (6.5, 8.5, 6), "steel", square=(0.9, 0.9))
    m.lathe(chest @ translate(0.5, 0, 16.5), [(3, -1), (7, -1), (5.5, 2.5), (3, 2.5)], "gold", squash=1.1, detail=14)
    m.blob(chest @ translate(9, 0, 9), (1.6, 3, 4.5), "gold", detail=10)
    m.lathe(s.hips @ translate(0, 0, 4.5), [(6, -1.6), (8, -1.6), (8, 1.6), (6, 1.6)], "gold", squash=1.1)

    # Long blue tabard under white tassets.
    for angle in range(-160, 181, 20):
        front = abs(angle) < 30 or abs(angle) > 150
        sway = pose["sway"] * (1 if abs(angle) < 90 else 1.6)
        place = s.hips @ rotate(0, 0, angle) @ frame(7, 0, 4, ry=-12)
        length = 11 if front else 8
        m.blob(place @ rotate(0, sway * math.cos(math.radians(angle))) @ translate(0, 0, -length), (1.2, 2.9, length), "blue", square=(0.6, 0.6), detail=10)
    for angle in (-90, -50, 50, 90, 130, -130):
        place = s.hips @ rotate(0, 0, angle) @ frame(8.4, 0, 4, ry=-20)
        m.blob(place @ translate(0, 0, -5), (1.4, 4.2, 6), "white", square=(0.6, 0.6), detail=12)

    for arm in (s.near, s.far):
        side = arm.side
        m.limb(arm.shoulder, arm.elbow, 4.2, 3.6, "steel")
        m.lathe(along(arm.elbow, arm.hand), [(3, 1), (4.6, 1), (3.8, 13), (2.6, 13)], "white", detail=12)
        m.blob(translate(*arm.elbow), (4, 4, 4), "gold", detail=12)
        m.blob(translate(*arm.hand), (3.4, 3.4, 3.4), "steel", detail=12)
        place = translate(*(arm.shoulder + up.to_3x3() @ Vector((0, side * 2, 1)))) @ up @ rotate(side * -25)
        m.blob(place @ translate(0, 0, 0.5), (7.6, 7, 6), "white", square=(0.9, 0.95), detail=20)
        m.ring(place @ translate(0, 0, -2.5), [(6.6, -1), (8.4, -1), (8.2, 1), (6.6, 1)], "gold", squash=0.93)

        m.limb(arm.hip, arm.knee, 5.2, 4.2, "steel")
        shin = along(arm.knee, arm.ankle, up=(1, 0, 0))
        m.lathe(shin, [(3, 0), (5.2, 0), (5.4, 6), (3.8, 17), (3, 17)], "white", detail=12)
        m.blob(translate(*arm.knee) @ translate(2, 0, 0), (3.4, 4, 4.4), "gold", detail=12)
        m.blob(arm.foot @ translate(3, 0, -1.8), (7.2, 3.8, 3.2), "white", square=(0.7, 0.7), detail=16)

    # Closed helm.
    head = s.head
    m.blob(head @ translate(0, 0, 2.5), (6.2, 5.6, 7.4), "white", square=(0.8, 0.9), detail=24)
    m.blob(head @ translate(4.9, 0, 3.4), (1.8, 4.6, 1.0), "holy" if pose["lit"] > 0.3 else "dark", square=(0.5, 0.6), detail=12)
    m.blob(head @ translate(5.4, 0, -0.6), (1.6, 0.9, 3.8), "dark", square=(0.6, 0.6), detail=10)
    m.tube([head @ Vector((5.6, 0, 6)), head @ Vector((1, 0, 10.4)), head @ Vector((-5.4, 0, 7))], [1, 1.6, 1], "gold", detail=8)
    if herald:
        # A sun behind the helm.
        halo = head @ frame(-5, 0, 6, ry=82)
        m.ring(halo, [(10, -1), (13, -1), (13, 1), (10, 1)], "holy" if pose["lit"] > 0.3 else "gold", detail=28)
        for i in range(8):
            ray = halo @ rotate(0, 0, i * 45)
            m.tube([ray @ Vector((12, 0, 0)), ray @ Vector((21, 0, 0))], [2.2, 0.2], "gold", detail=6)
    else:
        for side in (-1, 1):
            m.plate(head @ frame(-1, side * 5.4, 6, ry=-30, rz=side * 14), [(-1.5, -3), (2.5, -1), (-1, 9), (-4, 5)], 1.0, "gold")

    lantern_mace(m, s.near.hand, chest.to_3x3() @ Vector(pose["haft"]), herald, pose["lit"])
    shield(m, chest, s.far.hand, pose, herald)

    m.transformed(fallen(pose))
    m.transformed(rotate(0, 0, pose["yaw"]))
    return m


MAP_ZOOM = 0.52


def animate():
    a = Animation()
    a.add("STATIC", [STAND])

    # Settles the wings.
    open_wings = {**STAND, "wing": (42, 0.8, 24), "root": (0, 0, 0), "nod": -4, "sway": 4}
    a.add("IDLE1", keys(STAND, (3, open_wings), (2, {"wing": (30, 0.58, 30), "root": (0, 0, -2), "nod": 2, "sway": -3})), after=(0,))
    # Raises the lantern to look around.
    light = {**STAND, "near_hand": (9, -27, 14), "haft": (0.2, -0.45, 0.85), "look": -18, "nod": -4, "wing": (36, 0.68, 28), "near_elbow": (-0.6, -1, -0.6)}
    a.add("IDLE2", keys(STAND, (3, light)))
    look = keys(light, (2, {"look": 14}))
    a.add("IDLE2", look, before=a.sequences["IDLE2"], after=(*a.sequences["IDLE2"][::-1], 0))

    # Flying: the game moves the creature, so it stays in place.
    fly = {
        **STAND, "yaw": -30, "root": (0, 0, 24), "lean": 24, "bow": 8, "nod": -26, "near_foot": (-22, 0, 14, 55), "far_foot": (-15, 0, 18, 45),
        "near_hand": (10, -19, -4), "haft": (0.75, -0.2, -0.6), "far_hand": (17, 12, 4), "sway": 26, "wing_turn": 40,
    }
    crouch = {**STAND, "root": (0, 0, -9), "bow": 14, "wing": (58, 0.95, 24), "near_foot": (-8, -3, 0, 8), "yaw": -36}
    leap = {**fly, "root": (0, 0, 12), "wing": (-6, 1.0, 14), "near_foot": (-12, 0, 6, 35), "far_foot": (-4, 0, 9, 25), "sway": 10}
    a.add("MOVE_START", [crouch, leap])
    flap = []
    for i in range(8):
        # The wings go down faster than up.
        t = i / 8
        angle = 2 * math.pi * (t + 0.1 * math.sin(2 * math.pi * t))
        up = math.cos(angle)
        flap.append({**fly, "root": (0, 0, 24 - 4 * math.sin(angle)), "wing": (16 + 32 * up, 0.92 - 0.14 * math.sin(angle), 16 + 12 * up), "sway": 26 + 5 * math.sin(angle)})
    a.add("MOVE_MAIN", flap)
    a.add("MOVE_STOP", [{**leap, "wing": (52, 1.0, 14), "lean": 4, "nod": -8, "near_foot": (6, 0, 6, -10), "far_foot": (12, 0, 9, -10)}, {**crouch, "wing": (44, 0.85, 24)}])

    raised = {
        **STAND, "yaw": -36, "root": (-3, 0, -3), "bow": -8, "turn": 26, "near_hand": (-8, -20, 28), "near_elbow": (-0.3, -1, 0.2), "haft": (-0.55, -0.1, 0.85),
        "near_foot": (-9, -3, 0, 0), "far_foot": (8, 3, 0, 0), "far_hand": (18, 12, 6), "wing": (48, 0.85, 34), "look": -18,
    }
    first = None
    for name, hand, haft, bow, z, wings in (
        ("ATTACK1", (24, -6, 24), (0.8, 0.1, 0.6), 2, 0, 20),
        ("ATTACK2", (26, -6, 14), (0.98, 0.1, -0.1), 14, -4, 14),
        ("ATTACK3", (24, -6, 2), (0.75, 0.1, -0.65), 26, -8, 30)):
        hit = {
            **raised, "yaw": -24, "root": (9, 0, z), "bow": bow, "turn": -22, "look": 20, "near_hand": hand, "haft": haft, "near_foot": (-13, -3, 0, 14),
            "far_foot": (17, 3, 0, 0), "far_hand": (13, 17, 2), "wing": (wings, 1.0, 40),
        }
        middle = {**raised, "yaw": -28, "root": (3, 0, -2), "turn": 4, "near_hand": (12, -14, 30), "haft": (0.25, 0, 0.95), "wing": (34, 0.95, 36), "bow": bow / 2}
        start = keys(STAND, (2, raised))
        if first is None:
            a.add(name, [*start, middle, hit])
            first = a.sequences[name][:2]
        else:
            a.add(name, [middle, hit], before=first)
        a.add(name + "_END", keys(hit, (3, STAND))[:2], after=(0,))

    hurt = {**STAND, "root": (-6, 0, -4), "bow": -12, "nod": -12, "look": 16, "turn": 12, "wing": (12, 0.45, 40), "near_hand": (12, -20, 4), "haft": (0.7, -0.3, 0.3),
            "far_foot": (-6, 3, 0, 0), "shield_lean": -10, "sway": 8}
    a.add("WINCE_UP", keys(STAND, (2, hurt)))
    a.add("WINCE_END", keys(hurt, (2, STAND))[:1], after=(0,))

    kneel = {**hurt, "root": (-4, 0, -19), "bow": 20, "nod": 26, "near_foot": (-16, -3, 0, 45), "far_foot": (8, 3, 0, 0), "wing": (-6, 0.6, 30), "near_hand": (14, -16, -10),
             "haft": (0.6, -0.2, -0.6), "shield_lean": 6}
    lie = {**STAND, "yaw": -26, "root": (0, 0, -1), "nod": -4, "near_foot": (2, -4, 0, 25), "far_foot": (1, 4, 0, 30), "near_hand": (1, -27, 4), "haft": (0, -0.35, 0.9),
           "far_hand": (15, 6, 0), "shield_turn": 40, "wing": (10, 0.9, 4), "wing_turn": 0, "fall": -88, "fall_lift": 9, "fall_slide": 38, "lit": 0.0}
    a.add("DEATH", keys(STAND, (1, hurt), (2, kneel), (1, {"root": (-8, 0, -12), "bow": -8, "nod": -20, "fall": -16, "near_hand": (12, -26, 12), "wing": (30, 0.8, 24), "lit": 0.8}), (3, lie)))
    return a


def map_poses():
    a = animate()
    wings, light, hit = (a.sequences[n] for n in ("IDLE1", "IDLE2", "ATTACK2"))
    return [a.poses[i] for i in (0, wings[1], wings[2], light[1], light[2], light[3], hit[-1])]


TIMING = {"move_speed": 200, "idle_priorities": (0.6, 0.4), "idle_delay": 7000, "flight_speed": 90}
# Asset name: (the first letters of the animation file, arguments of the model).
VARIANTS = {"dawnwarden": ("DWRD", {}), "dawn_herald": ("DHLD", {"herald": True})}
