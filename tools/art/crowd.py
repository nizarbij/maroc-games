"""What the people of the street do, what they carry, and how each becomes cheap to draw.

Used by build_people.py. Characters face -y, their left hand is at +x, z is up.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import motion as mo

UPPER = {"Spine", "Spine1", "Neck", "Neck1", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftFingerBase", "LeftHandFinger1", "LThumb",
         "RightShoulder", "RightArm", "RightForeArm", "RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"}
WALKING = ("walk", "carry_front", "carry_head", "carry_shoulder", "lead", "phoning", "bags")
STANDING = ("explain", "listen", "photo", "selfie", "beckon", "offer", "ring", "kick", "texting", "ride", "hammer", "craft", "sip")
# The children who watch the tops.
WATCHING = ("look", "squat", "knees", "clap", "top")
ACTS = WALKING + STANDING + WATCHING


def act(sk, kind, walk, idle, walk_scale, scale):
    """Bakes the clip "act", and "walk" again when the hands are busy."""
    if kind in WALKING:
        aims = {"carry_front": {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                                (("Arm", (0.32, -0.30, -0.90)), ("ForeArm", (0.10, -0.98, -0.08)), ("Hand", (-0.1, -0.98, 0.1)))} | {"Head": (0, 0.06, 1)},
                "carry_head": {"RightArm": (-0.55, -0.15, 0.80), "RightForeArm": (0.30, -0.10, 0.95), "RightHand": (0.30, 0.0, 0.9), "Neck": (0, -0.12, 1), "Neck1": (0, -0.12, 1), "Head": (0, -0.06, 1)},
                "carry_shoulder": {"RightArm": (-0.45, -0.72, -0.10), "RightForeArm": (0.55, -0.05, 0.85), "RightHand": (0.55, 0.45, 0.6)},
                # Full bags pull both arms straight down and keep them quiet.
                "bags": {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                         (("Arm", (0.27, 0.04, -0.96)), ("ForeArm", (0.10, -0.05, -0.99)), ("Hand", (0.02, 0.0, -1.0)))},
                "lead": {"RightArm": (-0.30, 0.35, -0.90), "RightForeArm": (-0.15, 0.50, -0.80), "RightHand": (-0.1, 0.6, -0.7)},
                "phoning": {"RightArm": (-0.42, -0.42, -0.80), "RightForeArm": (0.42, -0.25, 0.92), "RightHand": (0.30, 0.10, 0.95), "Head": (-0.10, -0.06, 1)}}.get(kind)
        if aims:
            walk = [mo.aimed(sk, f, aims) for f in walk]
            bpy.data.actions.remove(bpy.data.actions["walk"])
            sk.bake("walk", walk, walk_scale)
            # Standing still with the same load: they breathe and look around.
            bpy.data.actions.remove(bpy.data.actions["idle"])
            sk.bake("idle", [mo.aimed(sk, f, {n: d for n, d in aims.items() if n != "Head"}) for f in idle], scale)
        sk.bake("act", walk, walk_scale)
        return
    frames, count = [], {"kick": 40, "explain": 210, "listen": 180}.get(kind, 72)
    base = idle[0]
    for i in range(count + 1):
        p = 2 * math.pi * i / count
        w, w2 = math.sin(p), math.sin(2 * p)
        low = 0.0
        if kind == "explain":
            # The guide shows a wall high up, then turns to his group with both hands open.
            show = 0.5 + 0.5 * math.tanh(3.2 * math.sin(p))
            beat = math.sin(7 * p)
            way = 26 * show - 12
            f = mo.turned(base, UPPER, (0, 0, 1), way)
            tell = {"RightArm": (-0.34, -0.36, -0.84), "RightForeArm": (-0.10 + 0.14 * beat, -0.86, 0.32 + 0.16 * beat), "RightHand": (-0.2, -0.8, 0.35 + 0.2 * beat),
                    "LeftArm": (0.36, -0.34, -0.84), "LeftForeArm": (0.12 - 0.14 * beat, -0.88, 0.28 - 0.14 * beat), "LeftHand": (0.2, -0.8, 0.3), "Head": (0.12 * w2, -0.10, 1)}
            point = {"RightArm": (-0.86, -0.20, 0.42), "RightForeArm": (-0.84, -0.14, 0.58 + 0.06 * beat), "RightHand": (-0.85, -0.1, 0.6),
                     "LeftArm": (0.30, -0.22, -0.92), "LeftForeArm": (-0.05, -0.84, 0.10 + 0.10 * beat), "LeftHand": (0.0, -0.9, 0.2), "Head": (-0.32, 0.02, 1)}
            f = facing(sk, f, way, {n: Vector(tell[n]).lerp(Vector(point[n]), show) for n in tell})
        elif kind == "listen":
            # Camera held ready at the chest; the eyes wander over the houses.
            look = 34 * math.sin(p) * abs(math.sin(p))
            f = mo.turned(base, UPPER, (0, 0, 1), look * 0.35)
            f = facing(sk, f, look * 0.35, {"RightArm": (-0.34, -0.12, -0.92), "RightForeArm": (0.50, -0.80, 0.18), "RightHand": (0.6, -0.7, 0.2),
                                            "LeftArm": (0.34, -0.12, -0.92), "LeftForeArm": (-0.50, -0.80, 0.14), "LeftHand": (-0.6, -0.7, 0.1), "Neck": (0, 0.0, 1), "Head": (0, 0.10 + 0.12 * w2, 1)})
            f = mo.turned(f, {"Head"}, (0, 0, 1), look * 0.8)
        elif kind == "photo":
            # Elbows out, camera at the eye, turning slowly to frame the picture.
            f = mo.turned(base, UPPER, (0, 0, 1), 16 * w)
            f = mo.turned(f, UPPER, (1, 0, 0), 6 + 3 * w2)
            f = mo.turned(f, set(), (0, 0, 1), 0)
            f = facing(sk, f, 16 * w, {"RightArm": (-0.60, -0.62, -0.42), "RightForeArm": (0.72, -0.10, 0.68), "RightHand": (0.72, -0.20, 0.62),
                                       "LeftArm": (0.55, -0.66, -0.48), "LeftForeArm": (-0.70, -0.14, 0.66), "LeftHand": (-0.80, -0.20, 0.50)})
        elif kind == "selfie":
            f = mo.turned(base, UPPER, (0, 0, 1), 10 * w)
            f = facing(sk, f, 10 * w, {"RightArm": (-0.45, -0.85, 0.22), "RightForeArm": (-0.05, -0.92, 0.42), "RightHand": (0.0, -0.4, 0.9),
                                       "LeftArm": (0.62, -0.25, -0.55), "LeftForeArm": (0.12, -0.30, 0.95), "LeftHand": (0.2 * w2, -0.2, 1), "Head": (-0.18, -0.02, 1)})
        elif kind == "beckon":
            # "My friend, my friend, come and see!" One hand waves in, the other shows the way.
            f = mo.turned(base, UPPER, (1, 0, 0), 8 + 3 * w2)
            wave = 0.5 + 0.5 * math.sin(4 * p)
            f = mo.aimed(sk, f, {"RightArm": (-0.55, -0.60, -0.25), "RightForeArm": (-0.10 + 0.35 * wave, -0.65 + 0.35 * wave, 0.35 + 0.55 * wave), "RightHand": (0.2 * wave, -0.8 + 0.8 * wave, 0.4 + 0.5 * wave),
                                 "LeftArm": (0.80, -0.25, -0.30 + 0.1 * w), "LeftForeArm": (0.75, -0.55, 0.25), "LeftHand": (0.8, -0.5, 0.3), "Head": (0.10 * w, -0.08, 1),
                                 "RightUpLeg": (-0.12, -0.10 - 0.05 * w2, -1), "LeftUpLeg": (0.14, 0.06, -1)})
        elif kind == "offer":
            f = mo.turned(base, UPPER, (1, 0, 0), 4 + 2 * w2)
            f = mo.aimed(sk, f, {side + bone: (x * k[0], k[1], k[2] + 0.05 * w2) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                                 (("Arm", (0.62, -0.62, 0.12)), ("ForeArm", (0.10, -0.80, 0.45)), ("Hand", (0.0, -0.8, 0.4)))})
        elif kind == "ring":
            ring = math.sin(8 * p)
            f = mo.turned(base, UPPER, (0, 0, 1), 12 * w)
            f = mo.aimed(sk, f, {"RightArm": (-0.70, -0.35, -0.10), "RightForeArm": (-0.10 + 0.14 * ring, -0.30, 0.95), "RightHand": (0.25 * ring, -0.25, 0.9),
                                 "LeftArm": (0.42, -0.50, -0.75), "LeftForeArm": (0.05, -0.95, 0.20), "LeftHand": (0, -0.95, 0.25)})
        elif kind == "kick":
            swing = max(0.0, math.sin(p)) ** 2
            f = mo.turned(base, UPPER, (0, 0, 1), -14 * swing)
            f = mo.aimed(sk, f, {"RightUpLeg": (-0.08, 0.35 - 1.05 * swing, -0.92), "RightLeg": (-0.04, 0.75 - 1.05 * swing, -0.75), "RightFoot": (-0.05, -0.7 - 0.2 * swing, -0.4 + 0.3 * swing),
                                 "LeftArm": (0.75, -0.35 * swing, -0.50), "RightArm": (-0.75, 0.40 * swing, -0.50), "LeftUpLeg": (0.10, 0.05, -1), "LeftLeg": (0.05, 0.16, -1)})
            low = -0.012
        elif kind == "texting":
            f = mo.turned(base, UPPER, (1, 0, 0), 9)
            f = mo.aimed(sk, f, {"RightArm": (-0.28, -0.25, -0.92), "RightForeArm": (0.35, -0.85, 0.32), "RightHand": (0.35, -0.8, 0.40),
                                 "LeftArm": (0.28, -0.25, -0.92), "LeftForeArm": (-0.35, -0.85, 0.30 + 0.03 * w2), "LeftHand": (-0.4, -0.8, 0.35), "Head": (0.03 * w, -0.52, 0.85)})
        elif kind in ("hammer", "craft", "sip"):
            # Seated on a low stool.
            low = 0.50 - sk.hips.z
            lean = {"hammer": 20, "craft": 22, "sip": 3}[kind]
            f = mo.turned(base, UPPER, (1, 0, 0), lean + 1.5 * w)
            seat = {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                    (("UpLeg", (0.30, -0.95, -0.02)), ("Leg", (0.05, -0.04, -1)), ("Foot", (0.10, -0.95, -0.30)))}
            if kind == "hammer":
                beat = max(0.0, math.sin(6 * p)) ** 0.7
                seat |= {"RightArm": (-0.45, -0.35, -0.80 + 0.45 * beat), "RightForeArm": (0.25, -0.75 + 0.35 * beat, -0.30 + 1.0 * beat), "RightHand": (0.25, -0.8 + 0.4 * beat, -0.35 + 0.9 * beat),
                         "LeftArm": (0.35, -0.35, -0.86), "LeftForeArm": (-0.30, -0.92, -0.05), "LeftHand": (-0.35, -0.9, -0.1), "Head": (-0.03, -0.45, 0.90)}
            elif kind == "craft":
                seat |= {"RightArm": (-0.30, -0.35, -0.88), "RightForeArm": (0.35 + 0.10 * math.sin(3 * p), -0.90, 0.02 + 0.06 * math.cos(3 * p)), "RightHand": (0.4, -0.85, -0.1),
                         "LeftArm": (0.32, -0.32, -0.88), "LeftForeArm": (-0.30, -0.92, 0.0), "LeftHand": (-0.35, -0.9, 0.0), "Head": (0.02 * w, -0.48, 0.88)}
            else:
                sip = max(0.0, math.sin(p)) ** 3
                seat |= {"RightArm": (-0.30, -0.35 - 0.25 * sip, -0.88 + 0.35 * sip), "RightForeArm": (0.25 + 0.15 * sip, -0.90 + 0.45 * sip, 0.10 + 0.80 * sip), "RightHand": (0.3, -0.8 + 0.3 * sip, 0.15 + 0.6 * sip),
                         "LeftArm": (0.28, -0.20, -0.93), "LeftForeArm": (-0.12, -0.92, -0.22), "LeftHand": (-0.2, -0.9, -0.3), "Head": (0.16 * math.sin(p + 2.5), -0.02 + 0.08 * sip, 1)}
            f = mo.aimed(sk, f, seat)
        elif kind in WATCHING:
            follow = 0.16 * w
            both = lambda **k: {side + bone: (x * v[0], v[1], v[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, v in k.items()}
            eyes = {"Neck": (follow * 0.4, -0.35, 1), "Head": (follow, -0.55, 0.9)}
            if kind == "squat":
                low = -0.665 * sk.hips.z
                f = mo.turned(base, UPPER, (1, 0, 0), 24 + 2 * w2)
                f = mo.aimed(sk, f, both(UpLeg=(0.42, -0.88, 0.26), Leg=(-0.04, 0.55, -0.83), Foot=(0.22, -0.95, -0.28), Arm=(0.16, -0.88, -0.42), ForeArm=(-0.46, -0.80, -0.10 + 0.05 * w), Hand=(-0.6, -0.7, -0.2)) | {"Neck": (follow * 0.4, -0.30, 1), "Head": (follow, -0.34, 1)})
            elif kind == "knees":
                # Leaning over the circle, hands on the knees.
                f = mo.turned(base, UPPER, (1, 0, 0), 40 + 2 * w2)
                f = mo.aimed(sk, f, both(UpLeg=(0.16, -0.26, -0.96), Leg=(0.02, 0.24, -0.97), Arm=(0.30, -0.42, -0.86), ForeArm=(-0.10, -0.12, -0.98), Hand=(-0.05, -0.45, -0.88)) | {"Neck": (follow * 0.4, -0.75, 0.75), "Head": (follow, -0.62, 0.85)})
                low = -0.030 * sk.hips.z
            elif kind == "clap":
                k = max(0.0, math.sin(8 * p)) ** 0.6
                f = mo.turned(base, UPPER, (1, 0, 0), 6 + 2 * w2)
                f = mo.aimed(sk, f, both(Arm=(0.36, -0.42, -0.82), ForeArm=(-0.12 - 0.36 * k, -0.86, 0.42), Hand=(-0.05 - 0.30 * k, -0.85, 0.50)) | eyes)
            elif kind == "top":
                # Holds their own top and turns it while watching.
                f = mo.turned(base, UPPER, (1, 0, 0), 5 + w2)
                f = mo.aimed(sk, f, both(Arm=(0.26, -0.24, -0.92)) | {"LeftForeArm": (-0.36, -0.88, 0.16), "LeftHand": (-0.45, -0.86, 0.12), "RightForeArm": (0.34 + 0.05 * math.sin(3 * p), -0.86, 0.30 + 0.05 * math.cos(3 * p)), "RightHand": (0.5, -0.8, 0.1)} | eyes)
            else:
                f = mo.turned(base, UPPER, (1, 0, 0), 9 + w2)
                f = mo.aimed(sk, f, both(Arm=(0.24, -0.02, -0.95), ForeArm=(0.02, -0.26 + 0.03 * w2, -0.95), Hand=(-0.05, -0.32, -0.93)) | eyes)
        else:  # ride: seated on a moped, hands on the bars, feet on the board
            f = mo.turned(base, UPPER, (1, 0, 0), 10 + 1.5 * w2)
            f = mo.aimed(sk, f, {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                                 (("UpLeg", (0.30, -0.92, -0.18)), ("Leg", (0.02, -0.16, -0.98)), ("Foot", (0.10, -0.95, -0.30)),
                                  ("Arm", (0.36, -0.62, -0.68)), ("ForeArm", (0.10, -0.92, -0.16)), ("Hand", (0.0, -0.95, -0.2)))} | {"Head": (0.12 * w, -0.04, 1)})
        frames.append((Vector((0.012 * w, 0, sk.hips.z - 0.015 + low)) / scale, f[1]))
    sk.bake("act", frames, scale)
    if kind in ("ride", "hammer", "craft", "sip") or kind in WATCHING:
        for clip in ("walk", "run", "idle"):
            bpy.data.actions.remove(bpy.data.actions[clip])
            sk.bake(clip, frames, scale)


def cards(sk, idle, scale, floor=False):
    """At the card table, on a low stool, both hands on the table: thinking, joy and despair.
    `floor`: kneeling on the ground instead, sitting on the heels, the knees apart.
    In the game HandReach puts the hands exactly where they belong and lets one play a card."""
    base = idle[0]
    legs = {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
            (("UpLeg", (0.42, -0.90, 0.02)), ("Leg", (0.02, 0.10, -1)), ("Foot", (0.20, -0.95, -0.25)))}
    low = 0.50 - sk.hips.z
    if floor:
        legs = {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                (("UpLeg", (0.46, -0.86, -0.24)), ("Leg", (-0.20, 0.97, -0.05)), ("Foot", (-0.10, 0.90, -0.42)))}
        low = -0.735 * sk.hips.z

    def pose(lean, aims, flat=True):
        f = mo.aimed(sk, mo.turned(base, UPPER, (1, 0, 0), lean), legs | aims, {side: (0.0, 0.1, -1) for side in ("Left", "Right")} if flat else None)
        for side in ("Left", "Right"):
            f = mo.folded(sk, f, side, 8, 12, 0)
        return f[0] + Vector((0, 0, low / scale)), f[1]

    def think(p):
        w, look = math.sin(p), max(0.0, math.sin(p - 1.2)) ** 4
        arms = {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                (("Arm", (0.36, -0.10, -0.92)), ("ForeArm", (-0.30, -0.94, -0.12)), ("Hand", (-0.28, -0.95, -0.08)))}
        return pose(9 + 1.5 * w, arms | {"Neck": (0, -0.30 + 0.2 * look, 1), "Head": (0.10 * w, -0.46 + 0.42 * look, 0.92)})
    count = 150
    sk.bake("idle", [think(2 * math.pi * i / count) for i in range(count + 1)], scale)

    def joy(k):
        return pose(-4 - 3 * k, {"LeftArm": (0.62, -0.30, 0.05 + 0.45 * k), "LeftForeArm": (0.02, -0.25, 1), "LeftHand": (-0.05, -0.2, 1), "RightArm": (-0.62, -0.30, 0.05 + 0.45 * k),
                                 "RightForeArm": (-0.02, -0.25, 1), "RightHand": (0.05, -0.2, 1), "Neck": (0, 0, 1), "Head": (0, 0.10 * k, 1)}, flat=False)
    sk.bake("cheer", [mo.blend(joy(-0.3), joy(1.0), 0.5 - 0.5 * math.cos(2 * math.pi * i / 18)) for i in range(19)], scale)

    def sorrow(p):
        w = math.sin(p)
        return pose(24 + 2 * w, {"RightArm": (-0.30, -0.80, -0.35), "RightForeArm": (0.34, -0.10, 0.92), "RightHand": (0.42, 0.20, 0.85), "LeftArm": (0.30, -0.34, -0.88), "LeftForeArm": (-0.30, -0.80, -0.45), "LeftHand": (-0.3, -0.7, -0.6),
                                 "Neck": (0, -0.50, 0.9), "Head": (0.10 * w, -0.72, 0.72)}, flat=False)
    sk.bake("grief", [sorrow(2 * math.pi * i / 60) for i in range(61)], scale)


def facing(sk, frame, degrees, aims):
    """Aims given relative to a body that has turned by `degrees`."""
    q = Quaternion((0, 0, 1), math.radians(degrees))
    return mo.aimed(sk, frame, {n: q @ Vector(d) for n, d in aims.items()})


# --- Things in their hands --------------------------------------------------------

def plain(name, colour, roughness=0.7):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = roughness
    return m


def pictured(name, pixels):
    h, w = pixels.shape[:2]
    im = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = np.clip(pixels, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.pack()
    m = plain(name, (1, 1, 1))
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = im
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    m.use_backface_culling = False
    return m


class Shape:
    """A few primitives in one mesh, in metres."""

    def __init__(self):
        self.v, self.f, self.uv, self.m, self.mats = [], [], [], [], []

    def mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, pts, m, uv=None):
        k = len(self.v)
        self.v += [Vector(p) for p in pts]
        self.f.append(tuple(range(k, k + len(pts))))
        self.uv.append(uv or [(0.5, 0.5)] * len(pts))
        self.m.append(self.mat(m))

    def box(self, at, size, m):
        x, y, z = (s / 2 for s in size)
        c = [Vector(at) + Vector((sx * x, sy * y, sz * z)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([c[i] for i in q], m, [(0, 0), (1, 0), (1, 1), (0, 1)])

    def lathe(self, at, profile, m, n=12, axis=Vector((0, 0, 1))):
        """`profile` is [(radius, height)] around `axis`."""
        turn = axis.to_track_quat("Z", "Y")
        p = [[Vector(at) + turn @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in profile]
        for a, b, va, vb in zip(p, p[1:], np.linspace(0, 1, len(p)), np.linspace(0, 1, len(p))[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.face([a[i], a[j], b[j], b[i]], m, [(i / n, va), ((i + 1) / n, va), ((i + 1) / n, vb), (i / n, vb)])

    def oval(self, at, profile, m, n=16):
        """`profile` is [(half width, half depth, height)]."""
        p = [[Vector(at) + Vector((a * math.cos(2 * math.pi * i / n), b * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for a, b, z in profile]
        for a, b, va, vb in zip(p, p[1:], np.linspace(0, 1, len(p)), np.linspace(0, 1, len(p))[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.face([a[i], a[j], b[j], b[i]], m, [(i / n, va), ((i + 1) / n, va), ((i + 1) / n, vb), (i / n, vb)])

    def sheet(self, point, nu, nv, m):
        """`point(u, v)` gives a position for u and v from 0 to 1."""
        g = [[Vector(point(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                self.face([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]], m, [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)])

    def object(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        layer = me.uv_layers.new(name="UVMap")
        for poly, uv, m in zip(me.polygons, self.uv, self.m):
            poly.material_index = m
            poly.use_smooth = len(poly.vertices) == 4
            for l, t in zip(poly.loop_indices, uv):
                layer.data[l].uv = t
        for m in self.mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        for s in bpy.context.selected_objects:
            s.select_set(False)
        o.select_set(True)
        w = o.modifiers.new("w", "WELD")
        w.merge_threshold = 0.0005
        bpy.ops.object.modifier_apply(modifier="w")
        bpy.ops.object.shade_smooth_by_angle(angle=0.8)
        return o


def rug_pattern(seed, w=128, h=192):
    """A small Middle Atlas style rug: borders, diamonds and zigzags."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    red, cream, blue, ochre = np.array((0.52, 0.10, 0.09)), np.array((0.86, 0.79, 0.64)), np.array((0.12, 0.17, 0.30)), np.array((0.80, 0.50, 0.16))
    out = np.tile(red, (h, w, 1))
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    diamond = (np.abs((x - w / 2)) + np.abs((y % 48) - 24)) 
    out[diamond < 22] = cream
    out[diamond < 15] = blue
    out[diamond < 8] = ochre
    zig = np.abs(((x + np.abs((y % 16) - 8)) % 32) - 16) < 2
    out[zig & (np.abs(x - w / 2) > 28)] = ochre
    out[edge < 14] = blue
    out[(edge < 11) & (((x + y) % 10) < 5)] = cream
    out[edge < 4] = red * 0.7
    return out * (0.9 + 0.1 * ((y % 3) == 0)[..., None]) + rng.normal(0, 0.015, (h, w, 1))


def attach(kind, rig, scans):
    """Builds a prop where it is on the first frame of "act" and hangs it on a bone."""
    a = bpy.data.actions["act"]
    rig.animation_data.action = a
    rig.animation_data.action_slot = a.slots[0]
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    head, right, left = (rig.pose.bones[n] for n in ("Head", "RightHand", "LeftHand"))
    R, L = right.head.lerp(right.tail, 0.7), left.head.lerp(left.tail, 0.7)
    crown = max((rig.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices)
    top = Vector((head.head.x, head.head.y - 0.02, crown))
    s, bone = Shape(), "RightHand"
    spine = rig.pose.bones["Spine1"]
    chest = spine.head.lerp(spine.tail, 0.55)
    black, brass, wood = plain("prop_black", (0.02, 0.02, 0.025), 0.3), plain("prop_brass", (0.72, 0.48, 0.16), 0.3), plain("prop_wood", (0.45, 0.29, 0.16))
    if kind == "phone":
        s.box(R + Vector((0.02, -0.03, 0.06)), (0.075, 0.010, 0.155), black)
        s.box(R + Vector((0.02, -0.024, 0.06)), (0.068, 0.003, 0.145), plain("prop_screen", (0.35, 0.52, 0.70), 0.2))
    elif kind == "phone_low":
        s.box(R.lerp(L, 0.5) + Vector((0, -0.03, 0.04)), (0.075, 0.12, 0.10), black)
    elif kind == "phone_ear":
        s.box(R + Vector((0.035, 0.0, 0.0)), (0.012, 0.075, 0.155), black)
    elif kind == "camera":
        c = R.lerp(L, 0.5) + Vector((0, -0.02, 0.05))
        s.box(c, (0.135, 0.055, 0.092), black)
        s.box(c + Vector((0, 0, 0.055)), (0.055, 0.05, 0.03), black)
        s.lathe(c + Vector((0, -0.025, 0)), [(0.036, 0), (0.036, 0.045), (0.040, 0.05), (0.040, 0.085), (0.032, 0.085), (0.030, 0.075), (0.001, 0.07)], plain("prop_lens", (0.05, 0.05, 0.06), 0.15), 14, Vector((0, -1, 0)))
    elif kind == "hammer":
        s.box(R + Vector((0.0, -0.02, 0.0)), (0.022, 0.022, 0.24), wood)
        s.box(R + Vector((0.0, -0.05, 0.11)), (0.04, 0.12, 0.04), plain("prop_iron", (0.12, 0.12, 0.13), 0.4))
    elif kind in ("tray", "dish"):
        # On the knees: a copper tray being beaten, or a blue dish being painted.
        copper = plain("prop_copper", (0.70, 0.30, 0.13), 0.28) if kind == "tray" else pictured("prop_dish", dish_pattern())
        r = 0.33 if kind == "tray" else 0.24
        c = rig.pose.bones["LeftUpLeg"].tail.lerp(rig.pose.bones["RightUpLeg"].tail, 0.5) + Vector((0, 0.10, 0.10))
        if kind == "tray":
            s.lathe(c, [(0.001, 0.035), (0.05, 0.035), (0.07, 0.012), (r * 0.8, 0.0), (r * 0.9, 0.018), (r, 0.030), (r * 0.98, 0.022), (r * 0.8, -0.008), (0.001, -0.008)], copper, 28)
        else:
            s.sheet(lambda u, v: c + Vector(((u - 0.5) * 2 * r * squash(v), (v - 0.5) * 2 * r * squash(u), 0.05 * ((u - 0.5) ** 2 + (v - 0.5) ** 2) * 4)), 10, 10, copper)
        bone = "Hips"
    elif kind == "glass":
        s.lathe(R + Vector((0.0, -0.02, 0.02)), [(0.001, 0), (0.022, 0.0), (0.026, 0.05), (0.001, 0.05)], plain("prop_tea", (0.45, 0.24, 0.04), 0.2), 8)
        s.lathe(R + Vector((0.0, -0.02, 0.07)), [(0.0265, 0), (0.029, 0.035), (0.027, 0.035), (0.025, 0.0)], plain("prop_glass", (0.70, 0.75, 0.68), 0.1), 8)
    elif kind == "boxes":
        c = R.lerp(L, 0.5) + Vector((0, -0.08, 0.0))
        card, tape = plain("prop_card", (0.52, 0.34, 0.18), 0.9), plain("prop_tape", (0.62, 0.50, 0.34), 0.5)
        for size, at in (((0.62, 0.44, 0.36), (0, 0, 0.19)), ((0.50, 0.40, 0.30), (0.03, 0.01, 0.52)), ((0.40, 0.34, 0.24), (-0.05, 0.0, 0.79))):
            s.box(c + Vector(at), size, card)
            s.box(c + Vector(at), (size[0] + 0.004, 0.05, size[2] + 0.004), tape)
        bone = "Spine1"
    elif kind == "stick":
        s.lathe(R + Vector((0, 0, -0.55)), [(0.011, 0), (0.012, 0.95)], wood, 6)
    elif kind == "helmet":
        c = head.head.lerp(head.tail, 0.62)
        s.lathe(Vector((c.x, c.y - 0.005, crown - 0.165)), [(0.112, 0), (0.122, 0.03), (0.124, 0.08), (0.108, 0.135), (0.066, 0.175), (0.001, 0.19)], plain("prop_helmet", (0.62, 0.62, 0.60), 0.25), 16)
        s.box(Vector((c.x, c.y - 0.135, crown - 0.118)), (0.16, 0.07, 0.010), black)
        bone = "Head"
    elif kind == "bread_board":
        top = top - Vector((0, 0, 0.045))
        s.lathe(top + Vector((0, 0, -0.010)), [(0.075, 0.0), (0.095, 0.012), (0.075, 0.030)], plain("prop_pad", (0.75, 0.72, 0.66)), 12)
        s.box(top + Vector((0, 0, 0.030)), (0.55, 1.05, 0.022), wood)
        s.box(top + Vector((0, 0, 0.043)), (0.52, 1.02, 0.006), plain("prop_cloth", (0.80, 0.76, 0.66)))
        crust = pictured("prop_bread", bread_crust())
        for j in range(4):
            for i in range(2):
                for k in range(2 if (i + j) % 2 else 1):
                    s.lathe(top + Vector((-0.13 + i * 0.26, -0.375 + j * 0.25, 0.046 + k * 0.038)), [(0.105, 0), (0.120, 0.014), (0.112, 0.030), (0.07, 0.040), (0.001, 0.042)], crust, 14)
        bone = "Head"
    elif kind == "hides":
        colours = [(0.78, 0.55, 0.12), (0.72, 0.50, 0.14), (0.55, 0.13, 0.08), (0.80, 0.60, 0.20)]
        c = rig.pose.bones["RightShoulder"].tail + Vector((0.01, 0.0, 0.03))
        for k, colour in enumerate(colours):
            def skin(u, v, k=k):
                # Hangs over the shoulder, front and back, with a wavy edge.
                along = (u - 0.5) * (1.30 - 0.08 * k)
                wide = (v - 0.5) * (0.30 + 0.03 * math.sin(u * 9 + k))
                bend = min(1.0, abs(along) / 0.16)
                y = math.copysign(min(abs(along), 0.16) * 0.85, along)
                z = 0.055 * (1 - bend * bend) - max(0.0, abs(along) - 0.13)
                return c + Vector((wide - 0.03 + 0.015 * math.sin(along * 8 + k * 2), y * (1 + 0.10 * k), z + 0.022 * k + 0.012 * math.sin(v * 7 + k)))
            m = plain(f"prop_hide{k}", colour, 0.6)
            m.use_backface_culling = False
            s.sheet(skin, 14, 4, m)
        bone = "Spine1"
    elif kind == "rug":
        m = pictured("prop_rug", rug_pattern(4))
        c = L.lerp(R, 0.5)
        wide = (L - R).length + 0.16
        s.sheet(lambda u, v: c + Vector(((u - 0.5) * wide, -0.03 - 0.025 * math.sin(u * 14) * (1.2 - v), 0.03 - (1 - v) * 1.02 - 0.05 * math.sin(math.pi * u) * v)), 14, 10, m)
        bone = "Spine1"
    elif kind == "basket":
        weave = pictured("prop_basket", basket_weave())
        c = L + Vector((0.03, 0.0, -0.44))
        s.lathe(c, [(0.001, 0), (0.12, 0.0), (0.155, 0.10), (0.175, 0.24)], weave, 14)
        for x in (-0.05, 0.05):
            s.sheet(lambda u, v, x=x: c + Vector((x * (1 - 0.6 * math.sin(math.pi * u)) + (v - 0.5) * 0.018, (u - 0.5) * 0.28, 0.22 + 0.24 * math.sin(math.pi * u))), 8, 1, plain("prop_strap", (0.40, 0.18, 0.08)))
        green, orange = plain("prop_mint", (0.16, 0.34, 0.08), 0.9), plain("prop_orange", (0.85, 0.40, 0.05), 0.5)
        for k in range(11):
            a = k * 2.4
            tip = c + Vector((0.07 * math.cos(a) - 0.03, 0.09 * math.sin(a), 0.36 + 0.03 * math.sin(k * 5)))
            foot = c + Vector((-0.02, 0.0, 0.18))
            side = Vector((math.sin(a), -math.cos(a), 0)) * 0.028
            s.face([foot - side, foot + side, tip + side, tip - side], green)
            s.face([tip - side, tip + side, foot + side, foot - side], green)
        for k in range(4):
            s.lathe(c + Vector((0.06, -0.09 + 0.055 * k, 0.20 + 0.012 * (k % 2))), [(0.001, 0), (0.034, 0.012), (0.040, 0.038), (0.026, 0.068), (0.001, 0.078)], orange, 8)
        bone = "LeftHand"
    elif kind.startswith("bag_"):
        # bag_<hand>_<kind>: a full shopping bag, with what was bought sticking out.
        _, hand, sort = kind.split("_")
        at = L if hand == "left" else R
        bone = "LeftHand" if hand == "left" else "RightHand"
        cloth = {"plaid": lambda: pictured("prop_plaid", plaid()), "straw": lambda: pictured("prop_basket", basket_weave()),
                 "blue": lambda: pictured("prop_blue_bag", plaid((0.10, 0.22, 0.48), (0.13, 0.27, 0.56), (0.08, 0.17, 0.40))),
                 "cream": lambda: pictured("prop_cream_bag", plaid((0.80, 0.74, 0.62), (0.76, 0.69, 0.56), (0.84, 0.79, 0.68)))}[sort]()
        c = at + Vector((0.035 if hand == "left" else -0.035, 0.0, -0.50))
        full = [(0.02, 0.0), (0.80, 0.0), (0.94, 0.03), (1.04, 0.11), (1.03, 0.20), (0.94, 0.28), (0.90, 0.33)]
        s.oval(c, [(r * 0.088, r * 0.170, z) for r, z in full], cloth, 18)
        strap = plain("prop_strap", (0.30, 0.16, 0.08)) if sort in ("straw", "cream") else plain("prop_strap_dark", (0.05, 0.07, 0.14))
        for x in (-0.055, 0.055):
            s.sheet(lambda u, v, x=x: c + Vector((x * (1 - 0.75 * math.sin(math.pi * u)) + (v - 0.5) * 0.020, (u - 0.5) * 0.17 * (1 - 0.35 * math.sin(math.pi * u)), 0.30 + 0.19 * math.sin(math.pi * u))), 8, 1, strap)
        groceries(s, c + Vector((0, 0, 0.29)), sort)
    elif kind == "sack":
        # A jute sack of grain across the shoulder and the back of the neck.
        jute = pictured("prop_jute", basket_weave((0.62, 0.48, 0.30), (0.54, 0.41, 0.25)))
        c = rig.pose.bones["RightShoulder"].tail + Vector((0.03, 0.05, 0.13))
        way = Vector((0.20, 0.95, 0.10)).normalized()
        s.lathe(c - way * 0.40, [(0.02, 0.0), (0.09, 0.015), (0.145, 0.08), (0.165, 0.22), (0.160, 0.42), (0.165, 0.60), (0.135, 0.73), (0.06, 0.78), (0.045, 0.80), (0.075, 0.85), (0.001, 0.84)], jute, 16, way)
        bone = "Spine1"
    elif kind.startswith("backpack"):
        colour = {"backpack": (0.10, 0.24, 0.22), "backpack_red": (0.48, 0.09, 0.07)}[kind]
        canvas, dark = pictured("prop_canvas_" + kind, plaid(colour, tuple(q * 0.92 for q in colour), tuple(q * 1.08 for q in colour))), plain("prop_straps", (0.03, 0.035, 0.04), 0.9)
        back = max(v.y for v in (rig.matrix_world @ q.co for o in bpy.data.objects if o.type == "MESH" and o.parent == rig for q in o.data.vertices) if abs(v.z - chest.z) < 0.12 and abs(v.x) < 0.10)
        c = Vector((0, back + 0.060, chest.z - 0.30))
        s.oval(c, [(0.10, 0.05, 0.0), (0.150, 0.085, 0.02), (0.165, 0.105, 0.12), (0.160, 0.100, 0.30), (0.135, 0.080, 0.42), (0.08, 0.045, 0.47), (0.001, 0.001, 0.475)], canvas, 18)
        s.oval(c + Vector((0, 0.075, 0.05)), [(0.05, 0.02, 0.0), (0.115, 0.050, 0.02), (0.120, 0.055, 0.12), (0.105, 0.045, 0.19), (0.001, 0.001, 0.20)], canvas, 14)
        s.box(c + Vector((0, 0.126, 0.235)), (0.20, 0.012, 0.012), dark)
        for x in (-0.105, 0.105):
            s.sheet(lambda u, v, x=x: Vector((x * (1 + 0.10 * math.sin(math.pi * u)) + (v - 0.5) * 0.045, chest.y + 0.145 * math.cos(math.pi * u) * (1 if u < 0.5 else 1.12) - 0.012, chest.z + 0.20 * math.sin(math.pi * u) ** 0.7 - 0.22 * u + (0.02 if u < 0.5 else 0))), 12, 1, dark)
        bone = "Spine1"
    elif kind == "camera_neck":
        front = min(v.y for v in (rig.matrix_world @ q.co for o in bpy.data.objects if o.type == "MESH" and o.parent == rig for q in o.data.vertices) if abs(v.z - chest.z + 0.10) < 0.08 and abs(v.x) < 0.08)
        c = Vector((0, front - 0.040, chest.z - 0.13))
        s.box(c, (0.135, 0.050, 0.090), black)
        s.box(c + Vector((0, 0, 0.054)), (0.055, 0.045, 0.028), black)
        s.lathe(c + Vector((0, -0.022, 0)), [(0.036, 0), (0.036, 0.045), (0.040, 0.05), (0.040, 0.080), (0.032, 0.080), (0.030, 0.07), (0.001, 0.065)], plain("prop_lens", (0.05, 0.05, 0.06), 0.15), 14, Vector((0, -1, 0)))
        for x in (-1, 1):
            a, b = c + Vector((0.066 * x, 0.0, 0.03)), Vector((0.075 * x, chest.y - 0.02, rig.pose.bones["Neck"].head.z + 0.02))
            s.sheet(lambda u, v, a=a, b=b: a.lerp(b, u) + Vector(((v - 0.5) * 0.020, -0.028 * math.sin(math.pi * u), 0)), 5, 1, black)
        bone = "Spine1"
    elif kind == "sun_hat":
        straw = pictured("prop_straw", basket_weave((0.84, 0.74, 0.52), (0.76, 0.65, 0.42)))
        c = top + Vector((0, 0.01, -0.072))
        s.oval(c, [(0.215, 0.240, -0.030), (0.16, 0.19, -0.002), (0.108, 0.128, 0.008), (0.106, 0.126, 0.065), (0.092, 0.112, 0.112), (0.05, 0.065, 0.128), (0.001, 0.001, 0.126)], straw, 22)
        s.oval(c, [(0.110, 0.130, 0.012), (0.110, 0.130, 0.036)], plain("prop_ribbon", (0.12, 0.08, 0.06)), 22)
        bone = "Head"
    elif kind == "tarbouche":
        # The red felt hat of the feast days, with its black tassel.
        c = top + Vector((0, 0.004, -0.085))
        felt = plain("prop_felt", (0.40, 0.03, 0.035), 0.95)
        s.oval(c, [(0.098, 0.116, 0.0), (0.094, 0.111, 0.05), (0.083, 0.096, 0.128), (0.078, 0.090, 0.134), (0.001, 0.001, 0.136)], felt, 22)
        s.lathe(c + Vector((0, 0, 0.134)), [(0.006, 0), (0.005, 0.014), (0.001, 0.015)], black, 6)
        s.sheet(lambda u, v: c + Vector((0.004 * (v - 0.5) + 0.050 * min(1, u * 2.0), 0.080 * min(1, u * 2.0), 0.142 - 0.10 * max(0, u - 0.45) / 0.55)), 6, 1, black)
        s.lathe(c + Vector((0.052, 0.090, -0.005)), [(0.014, 0.0), (0.012, 0.04), (0.005, 0.055)], black, 8)
        bone = "Head"
    elif kind == "water_hat":
        # The wide woven hat of the water sellers, with its bright pompons.
        weave = pictured("prop_hat", basket_weave((0.80, 0.62, 0.30), (0.55, 0.12, 0.10)))
        c = top + Vector((0, 0, -0.030))
        s.lathe(c, [(0.30, -0.035), (0.20, 0.0), (0.105, 0.02), (0.085, 0.10), (0.035, 0.19), (0.001, 0.21)], weave, 18)
        s.lathe(c + Vector((0, 0, -0.006)), [(0.30, -0.035), (0.10, 0.012)], plain("prop_red", (0.6, 0.07, 0.07)), 18)
        for k in range(12):
            a = 2 * math.pi * k / 12
            ball(s, c + Vector((0.30 * math.cos(a), 0.30 * math.sin(a), -0.055)), 0.026, plain(f"prop_pompon{k % 4}", ((0.72, 0.08, 0.10), (0.10, 0.42, 0.20), (0.85, 0.62, 0.08), (0.10, 0.22, 0.58))[k % 4], 0.95))
        ball(s, c + Vector((0, 0, 0.225)), 0.03, plain("prop_pompon0", (0.72, 0.08, 0.10)))
        bone = "Head"
    elif kind == "cups":
        for k in range(7):
            x = -0.15 + 0.05 * k
            s.lathe(chest + Vector((x, -0.235 - 0.02 * math.cos(x * 9), -0.10 - 0.10 * math.cos(x * 8))), [(0.001, 0), (0.026, 0.004), (0.034, 0.045), (0.031, 0.045), (0.02, 0.012)], brass, 10)
        # The black goatskin on the hip, with its brass tap.
        s.lathe(chest + Vector((0.20, -0.03, -0.46)), [(0.001, 0), (0.09, 0.03), (0.125, 0.16), (0.10, 0.32), (0.04, 0.40), (0.001, 0.41)], plain("prop_goatskin", (0.05, 0.035, 0.03), 0.8), 12)
        s.lathe(chest + Vector((0.20, -0.15, -0.36)), [(0.012, 0), (0.012, 0.09)], brass, 6, Vector((0, -1, -0.3)))
        bone = "Spine1"
    elif kind == "bell":
        s.lathe(R + Vector((0, -0.01, 0.02)), [(0.012, -0.10), (0.012, 0.0), (0.03, 0.02), (0.042, 0.06), (0.062, 0.12), (0.055, 0.12), (0.001, 0.08)], brass, 12)
    o = s.object("prop_" + kind)
    pb, rest = rig.pose.bones[bone].matrix, rig.data.bones[bone].matrix_local
    o.data.transform((pb @ rest.inverted()).inverted())
    o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    o.parent = rig
    o.modifiers.new("rig", "ARMATURE").object = rig


def plaid(a=(0.62, 0.10, 0.10), b=(0.12, 0.20, 0.46), c=(0.86, 0.84, 0.80), n=128):
    """The woven plastic of market bags."""
    y, x = np.mgrid[0:n, 0:n]
    out = np.tile(np.array(c), (n, n, 1))
    for t in (x, y):
        band = (t % 32)[..., None]
        out = np.where(band < 9, out * 0.45 + np.array(a) * 0.55, np.where((band > 14) & (band < 20), out * 0.45 + np.array(b) * 0.55, out))
    crease = 0.90 + 0.10 * np.sin(x / n * 2 * math.pi * 3 + 2.0 * np.sin(y / n * 5))
    return out * crease[..., None] * (0.94 + 0.06 * (((x + y) % 4) < 2))[..., None]


def groceries(s, at, sort):
    """What sticks out of a full bag."""
    green, crust = plain("prop_mint", (0.16, 0.34, 0.08), 0.9), pictured("prop_bread", bread_crust())
    if sort in ("plaid", "straw"):
        for k in range(16):
            a = k * 2.4
            tip = at + Vector((0.05 * math.cos(a), 0.03 + 0.11 * math.sin(a), 0.13 + 0.035 * math.sin(k * 5)))
            foot = at + Vector((0.02 * math.cos(a), 0.02 + 0.05 * math.sin(a), -0.03))
            side = Vector((math.sin(a), -math.cos(a), 0)) * 0.024
            s.face([foot - side, foot + side, tip + side * 1.4, tip - side * 1.4], green)
            s.face([tip - side * 1.4, tip + side * 1.4, foot + side, foot - side], green)
        for k in range(4):
            ball(s, at + Vector((0.030 * (-1) ** k, -0.10 + 0.035 * k, 0.012)), 0.036, plain("prop_tomato", (0.62, 0.07, 0.03), 0.4))
    elif sort == "blue":
        for k, z in enumerate((0.0, 0.03)):
            s.lathe(at + Vector((0.0, -0.05 + 0.04 * k, z)), [(0.085, 0), (0.095, 0.012), (0.088, 0.026), (0.05, 0.034), (0.001, 0.036)], crust, 14, Vector((0.25, 0.1, 1)).normalized())
        for k in range(4):
            ball(s, at + Vector((0.03 * (-1) ** k, 0.04 + 0.028 * k, 0.014)), 0.036, plain("prop_orange", (0.85, 0.40, 0.05), 0.5))
    else:
        # A folded cloth and two rolls of fabric.
        for k, colour in enumerate(((0.55, 0.10, 0.22), (0.10, 0.36, 0.38), (0.78, 0.56, 0.16))):
            s.lathe(at + Vector((-0.03 + 0.03 * k, -0.08 + 0.075 * k, -0.06)), [(0.032, 0), (0.032, 0.20 + 0.03 * k), (0.012, 0.202 + 0.03 * k), (0.001, 0.195 + 0.03 * k)], plain(f"prop_roll{k}", colour, 0.9), 10, Vector((0.10 * (k - 1), 0.12 * (k - 1), 1)).normalized())


def squash(t):
    """Turns a square sheet into a disc."""
    return math.sqrt(max(0.0, 1 - 2 * (t - 0.5) ** 2))


def dish_pattern(n=128):
    """Blue painting on white glaze, in rings and petals, as on Fez pottery."""
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    out = np.tile(np.array((0.88, 0.89, 0.86)), (n, n, 1))
    blue, deep = np.array((0.16, 0.30, 0.62)), np.array((0.08, 0.14, 0.40))
    out[np.abs(r - 0.55 - 0.12 * np.cos(a * 8)) < 0.045] = blue
    out[(np.abs(np.cos(a * 8)) > 0.86) & (r > 0.62) & (r < 0.84)] = blue
    out[r < 0.12 + 0.12 * np.abs(np.cos(a * 4))] = deep
    out[(r > 0.86) & (r < 0.90) | (r > 0.94)] = deep
    return out


def ball(s, at, r, m, n=8):
    s.lathe(at, [(r * math.sin(math.pi * k / 5) + 0.0005, -r * math.cos(math.pi * k / 5)) for k in range(6)], m, n)


def bread_crust(n=64):
    y, x = np.mgrid[0:n, 0:n] / n
    rng = np.random.default_rng(2)
    base = np.array((0.78, 0.50, 0.24))[None, None] * (0.72 + 0.42 * y[..., None]) 
    return np.clip(base + rng.normal(0, 0.035, (n, n, 1)), 0, 1)


def basket_weave(a=(0.72, 0.55, 0.32), b=(0.50, 0.35, 0.18), n=128):
    y, x = np.mgrid[0:n, 0:n]
    check = ((x // 4 + y // 6) % 2)[..., None]
    band = ((y // 22) % 3 == 1)[..., None]
    out = np.where(band & (check == 1), np.array(b), np.array(a)) * (0.80 + 0.20 * check)
    return out * (0.85 + 0.15 * np.abs(np.sin(x * math.pi / 4))[..., None])


# --- One picture for the whole person -----------------------------------------------

def merge(rig, name):
    """Packs every texture of a person in one picture, so that they cost two draws, not seven."""
    solid, cut = [], []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        (cut if any(looks(s.material)[3] for s in o.material_slots) else solid).append(o)
    for objects, title, size in ((solid, "body", (2560, 1536)), (cut, "hair", (1024, 512))):
        if objects:
            pack(objects, rig, f"{name}_{title}", size, title == "hair")


def looks(m):
    """(picture or None, plain colour, normal map or None, has holes) of a material."""
    if m is None:
        return None, (0.5, 0.5, 0.5), None, False
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, normal = b.inputs["Base Color"], b.inputs["Normal"]
    picture = None
    if colour.is_linked:
        source = colour.links[0].from_node
        while source.type != "TEX_IMAGE":
            linked = next((i for i in source.inputs if i.is_linked and i.type == "RGBA"), None)
            if linked is None:
                break
            source = linked.links[0].from_node
        picture = getattr(source, "image", None)
    bumps = None
    if normal.is_linked:
        n = normal.links[0].from_node
        if n.type == "NORMAL_MAP" and n.inputs["Color"].is_linked:
            bumps = getattr(n.inputs["Color"].links[0].from_node, "image", None)
    return picture, tuple(colour.default_value[:3]), bumps, b.inputs["Alpha"].is_linked


def pixels(im, w, h):
    copy = im.copy()
    copy.scale(w, h)
    out = np.empty(w * h * 4, dtype=np.float32)
    copy.pixels.foreach_get(out)
    bpy.data.images.remove(copy)
    return out.reshape(h, w, 4)


def pack(objects, rig, title, size, holes):
    W, H = size
    materials = []
    for o in objects:
        for s in o.material_slots:
            if s.material not in materials:
                materials.append(s.material)
    pictures = [m for m in materials if looks(m)[0]]
    if holes:
        cells = [(0, 0, 512, 512), (512, 0, 256, 256), (768, 0, 256, 256)]
        order = sorted(pictures, key=lambda m: -looks(m)[0].size[0])
    else:
        # The face keeps the most pixels, then the clothes.
        cells = [(0, 0, 1280, 1536), (1280, 0, 896, 1536)] + [(2176, 256 * k, 384, 256) for k in range(4)]
        real = any(m.name.startswith("skin_rb") for m in pictures)
        rank = lambda m: (0 if m.name.startswith("skin_rb" if real else "skin") else 1 if m.name.startswith("robe") or "suit" in m.name else 2)
        order = sorted(pictures, key=rank)
        if not any(rank(m) == 1 for m in order):
            cells.pop(1)
        elif not any(m.name.startswith("robe") for m in order):
            # The clothes show most: the camera is behind and beside, rarely in front of a face.
            order.sort(key=lambda m: (1, 0, 2)[rank(m)])
            cells = [(0, 0, 1536, 1536), (1536, 0, 1024, 1024)] + [(1536, 1024, 512, 512), (2048, 1024, 300, 256), (2048, 1280, 300, 256)]
    if len(order) > len(cells):
        raise ValueError(f"{title}: {[m.name for m in order]} do not fit")
    colour = np.zeros((H, W, 4), dtype=np.float32)
    colour[..., 3] = 0.0 if holes else 1.0
    bumps = np.zeros((H, W, 4), dtype=np.float32)
    bumps[...] = (0.5, 0.5, 1.0, 1.0)
    where, any_bumps = {}, False
    for m, (x, y, w, h) in zip(order, cells):
        picture, _, normal, _ = looks(m)
        colour[y:y + h, x:x + w] = pixels(picture, w, h)
        if not holes:
            colour[y:y + h, x:x + w, 3] = 1.0
        if normal:
            bumps[y:y + h, x:x + w] = pixels(normal, w, h)
            any_bumps = True
        where[m] = (x + 1, y + 1, w - 2, h - 2)
    # Plain colours are small squares at the right edge.
    for k, m in enumerate(m for m in materials if m not in where):
        x, y = W - 160 + (k % 5) * 32, H - 32 - (k // 5) * 32
        # Blender stores colours linear in the material but this picture is sRGB.
        c = np.array(looks(m)[1])
        srgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055) if m and m.name.startswith("prop_") else c
        colour[y:y + 32, x:x + 32] = (*srgb, 1)
        where[m] = (x + 12, y + 12, 8, 8)
    for o in objects:
        me = o.data
        old = me.uv_layers.active or me.uv_layers.new(name="UVMap")
        uv = np.empty(len(me.loops) * 2, dtype=np.float32)
        old.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        for p in me.polygons:
            x, y, w, h = where[o.material_slots[p.material_index].material if o.material_slots else None]
            for l in p.loop_indices:
                u, v = uv[l]
                uv[l] = ((x + min(1, max(0, u)) * w) / W, (y + min(1, max(0, v)) * h) / H)
        for layer in list(me.uv_layers):
            me.uv_layers.remove(layer)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
    images = []
    for data, suffix in ((colour, ""), (bumps, "_normal")):
        if suffix and not any_bumps:
            continue
        im = bpy.data.images.new(title + suffix, data.shape[1], data.shape[0], alpha=True)
        im.pixels.foreach_set(data.ravel())
        im.pack()
        images.append(im)
    both_sides = any(m and not m.use_backface_culling for m in materials)
    m = pictured_material(title, images, holes, both_sides or holes)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objects:
        o.data.materials.clear()
        o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    objects[0].name = title.split("_")[-1]


def pictured_material(title, images, holes, both_sides):
    m = bpy.data.materials.new(title)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.6 if holes else 0.82
    t = nodes.new("ShaderNodeTexImage")
    t.image = images[0]
    links.new(t.outputs["Color"], b.inputs["Base Color"])
    if holes:
        r = nodes.new("ShaderNodeMath")
        r.operation = "ROUND"
        links.new(t.outputs["Alpha"], r.inputs[0])
        links.new(r.outputs[0], b.inputs["Alpha"])
    if len(images) > 1:
        images[1].colorspace_settings.name = "Non-Color"
        t, n = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
        t.image = images[1]
        links.new(t.outputs["Color"], n.inputs["Color"])
        links.new(n.outputs["Normal"], b.inputs["Normal"])
    m.use_backface_culling = not both_sides
    return m
