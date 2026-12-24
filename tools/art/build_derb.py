"""Builds the place of the fifth round: the end of a derb, a bit of cement between a house and a garage.

blender -b --factory-startup -P build_derb.py -- <project folder>

x across, y away from Simo, z up. The stickers lie around the origin. The pieces are those of the
garage street (build_massa.py): cages, shutters, canopies, washing.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_massa as M
from build_massa import C, P, Frame, Chunk, Rect, X, Y, Z, cable, cylinder, kit

OUT = M.ROOT / "maps/derb/models"
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(9)
M.rng = rng
kit.TILE["cement"] = 2.4
LEFT, RIGHT, BACK, FRONT = -3.1, 2.9, 2.35, -4.6
CREAM, WHITE, PINK, SAND = "eadfc6", "f3efe5", "dcae98", "dccdae"


def ground(c):
    c.patch("cement", Vector((LEFT - 0.3, FRONT - 9, 0)), X * (RIGHT - LEFT + 0.6), Y * (BACK - FRONT + 9.3), "ffffff", 0.6)
    # The alley that leaves on the right, and the one behind the camera.
    c.patch("cement", Vector((RIGHT + 0.3, -3.4, 0)), X * 11, Y * 3.0, "e9e4da", 1.2)
    # A shallow gutter in the middle of the way, and its iron cover.
    for i in range(16):
        c.patch("cement", Vector((LEFT + 0.6, FRONT - 9 + i * 0.7, 0.004)), X * 0.16, Y * 0.69, "9a948a", 9)
    c.patch("metal", Vector((-2.1, -2.7, 0.006)), X * 0.5, Y * 0.5, "4b4843", 9)
    for i in range(5):
        c.patch("metal", Vector((-2.06, -2.65 + i * 0.09, 0.012)), X * 0.42, Y * 0.045, "77726a", 9)


def back_house(c):
    """The house: its blue door on two steps, a caged window, the green garage beside it."""
    w = RIGHT - LEFT
    f = Frame(c, (LEFT, BACK, 0), X)
    door, garage = 1.25, 4.15
    holes = [Rect(door, 0.52, 0.30, 2.45), Rect(garage, 1.15, 0, 2.35), Rect(2.35, 0.32, 1.25, 2.15)]
    f.wall("plaster", 0, w, 0, 3.3, CREAM, holes, 0.0, 0.7)
    M.dado(f, w, [Rect(door, 0.62, 0, 2.45), holes[1]], 1.05, "6f9aa6")
    # The painted frame of the door. Its two leaves turn: they are models of their own.
    for u, across, out in ((door - 0.52, -f.n, 0), (door + 0.52, f.n, -0.16)):
        c.patch("plaster", f.at(u, 0.30, out), across * 0.16, Z * 2.15, "f3efe5", 9)
    M.lintel(f, door, 1.04, 2.45, 0.16, "f3efe5")
    for a, b, z0, z1 in ((door - 0.66, door - 0.52, 0.0, 2.6), (door + 0.52, door + 0.66, 0.0, 2.6), (door - 0.66, door + 0.66, 2.45, 2.6)):
        f.box("plaster", a, b, z0, z1, 0, 0.05, "f3efe5", 9, True)
    for i, (out, high) in enumerate(((0.62, 0.15), (0.32, 0.30))):
        f.box("cement", door - 0.80 + 0.06 * i, door + 0.80 - 0.06 * i, 0, high, 0, out, "ddd6ca", 0.8, True)
    # A lamp over the door, its number plate without a number, the meter.
    f.box("metal", door - 0.09, door + 0.09, 2.78, 2.98, 0, 0.14, "3a332e", 9, True)
    f.box("paint", door - 0.07, door + 0.07, 2.72, 2.79, 0.02, 0.12, "fff0c8", 9, True)
    f.box("metal", 2.12, 2.42, 0.55, 0.95, 0, 0.10, "9a958a", 9, True)
    M.cage(f, 2.35, 0.70, 1.2, 2.2, 0.10, "2c4a55")
    C.pane(f, 2.35, 0.64, 1.25, 2.15, 0.14)
    f.box("plaster", 1.97, 2.73, 1.14, 1.22, 0, 0.10, "f3efe5", 9, True)
    M.roller(f, garage, 2.3, 2.35, "4f8a63", "3f7552", 0.14)
    f.box("cement", garage - 1.3, garage + 1.3, 0, 0.05, 0, 0.35, "cfc8bb", 0.8, True)
    plan = {0: ["balcony", None, "cage"], 1: ["cage", "blind", "balcony"]}
    high = M.upstairs(f, w, 3.3, 2, CREAM, 3, lambda k, b: plan[k][b])
    M.wires(f, w, 3.02, 3)
    M.sides(f, w, high, 7, "ddd0b4")


def left_house(c):
    """A long rough wall with a small wooden door and a bench of cement."""
    w = BACK - FRONT + 9
    f = Frame(c, (LEFT, FRONT - 9, 0), Y)
    door = 9 + 2.2
    holes = [Rect(door, 0.48, 0, 2.1), Rect(9 + 4.6, 0.42, 1.2, 2.2), Rect(4.0, 0.55, 0, 2.2)]
    f.wall("plaster", 0, w, 0, 3.6, WHITE, holes, 0.0, 0.8)
    M.dado(f, w, [holes[0], holes[2]], 1.15, "b06a4a")
    M.doorway(f, door, 0.96, 2.1, "7a4a2c")
    M.doorway(f, 4.0, 1.1, 2.2, "55705a")
    C.pane(f, 9 + 4.6, 0.84, 1.2, 2.2, 0.14)
    M.cage(f, 9 + 4.6, 0.92, 1.15, 2.25, 0.12)
    f.box("cement", 9 + 3.45, 9 + 6.6, 0, 0.40, 0, 0.42, "d6cfc2", 0.8, True)
    kinds = {0: ["cage", "balcony", None, "belly", "cage"], 1: ["blind", "cage", "balcony", None, "plain"]}
    high = M.upstairs(f, w, 3.6, 2, WHITE, 5, lambda k, b: kinds[k][b])
    M.wires(f, w, 3.3, 2)
    M.sides(f, w, high, 7, "ddd4c1")


def right_house(c):
    """The corner where the alley leaves: a wall with a buttress and the washing above."""
    f = Frame(c, (RIGHT, BACK, 0), -Y)
    w = 2.75
    f.wall("plaster", 0, w, 0, 3.4, PINK, [Rect(1.5, 0.40, 1.3, 2.2)], 0.0, 0.8)
    M.dado(f, w, [], 1.1, "8f5a4a")
    C.pane(f, 1.5, 0.8, 1.3, 2.2, 0.14)
    M.cage(f, 1.5, 0.88, 1.25, 2.25, 0.12)
    high = M.upstairs(f, w, 3.4, 2, PINK, 1, lambda k, b: ("balcony", "cage")[k])
    side = Frame(c, (RIGHT, BACK - w, 0), X)
    side.wall("plaster", 0, 11, 0, high, PINK, [Rect(3.0, 0.5, 0, 2.1), Rect(6.5, 0.5, 1.2, 2.3)], 0.0, 2)
    M.doorway(side, 3.0, 1.0, 2.1, "5a4030")
    C.pane(side, 6.5, 1.0, 1.2, 2.3, 0.14)
    M.dado(side, 11, [Rect(3.0, 0.5, 0, 2.1)], 1.1, "8f5a4a")
    # Across the alley.
    g = Frame(c, (RIGHT + 11, -3.4, 0), -X)
    g.wall("plaster", 0, 11, 0, 3.4, SAND, [Rect(4.0, 0.9, 0, 2.3), Rect(8.4, 0.5, 0, 2.1)], 0.0, 1.5)
    M.doorway(g, 4.0, 1.8, 2.3, "9a8f7c", mat="shutter")
    M.doorway(g, 8.4, 1.0, 2.1, "6b4a34")
    M.dado(g, 11, [Rect(4.0, 0.9, 0, 2.3), Rect(8.4, 0.5, 0, 2.1)], 1.1)
    top = M.upstairs(g, 11, 3.4, 2, SAND, 4, lambda k, b: ("cage", "balcony", "blind", "cage")[(b + k) % 4])
    h = Frame(c, (RIGHT, -3.4, 0), -Y)
    h.wall("plaster", 0, 10, 0, 3.4, SAND, [Rect(2.2, 0.5, 0, 2.1)], 0.0, 1.0)
    M.doorway(h, 2.2, 1.0, 2.1, "2f6b66")
    M.dado(h, 10, [Rect(2.2, 0.5, 0, 2.1)], 1.1)
    M.upstairs(h, 10, 3.4, 2, SAND, 3, lambda k, b: ("blind", "cage", "balcony")[(b + k) % 3])
    end = Frame(c, (RIGHT + 11, -0.4, 0), -Y)
    end.wall("plaster", 0, 3.0, 0, 9, WHITE, (), 0, 3)
    # The far end behind the camera.
    e = Frame(c, (RIGHT, FRONT - 9, 0), -X)
    e.wall("plaster", 0, RIGHT - LEFT, 0, 9, CREAM, [Rect(3.0, 0.6, 0, 2.3)], 0, 2)
    M.doorway(e, 3.0, 1.2, 2.3, "5a4030")


def life(c):
    """What stands around, along the walls."""
    f = Frame(c, (LEFT, BACK, 0), X)
    # The washing hangs behind the camera: no shade over the stickers.
    cable(c, Vector((LEFT + 0.1, -5.6, 3.9)), Vector((RIGHT - 0.1, -5.6, 3.9)), 0.1, "e0ddd4", 0.006, 10)
    C.clothes(Frame(c, (LEFT, -5.6, 0), X), 0.9, 5.2, 3.85, 0.0, rng)
    cable(c, Vector((LEFT, -3.0, 4.6)), Vector((RIGHT, -3.5, 4.4)), 0.35, "26231f", 0.012, 12)
    for x, y, s in ((0.02, 1.95, 0.55), (-2.78, 1.98, 0.6), (2.62, 1.95, 0.7)):
        kit.plant(c, Vector((x, y, 0)), s)
    M.tyre(c, (2.55, 0.75, 0))
    M.tyre(c, (2.55, 0.75, 0.2), None, 0.30)
    M.tyre(c, (-2.86, -1.6, 0), (-1, 0, 0), 0.31)
    for x, y, z, name, turn in ((2.35, 1.35, 0, "plastic_crate_02", 14), (2.35, 1.35, 0.29, "plastic_crate_01", 4), (-2.72, -3.1, 0, "plastic_crate_01", 80), (-2.55, 1.25, 0.40, "wooden_bucket_01", 30)):
        c.thing(name, (x, y, z), turn, 0.95, True)
    c.thing("cardboard_box_01", (2.5, -4.2, 0), 25, 0.9)
    c.thing("trashbag", (2.45, -5.0, 0), 10, 0.9)
    # Papers of the chewing gum, thrown away by everybody.
    for _ in range(34):
        a, r = rng.uniform(0, 6.28), rng.uniform(1.15, 2.7)
        p, s, t = Vector((r * math.cos(a), r * math.sin(a) * 0.8 - 0.2, 0.008)), rng.uniform(0.008, 0.017), rng.uniform(0, 3)
        u, v = Vector((math.cos(t), math.sin(t), 0.12)) * s, Vector((-math.sin(t), math.cos(t), 0.2)) * s * 0.8
        c.poly("paint", [p - u - v, p + u - v, p + u + v, p - u + v], [(0, 0)] * 4, rng.choice(["ec4678", "f6d24a", "46bee6", "f3efe5", "e7e2d6"]))


made = Chunk()
for part in (ground, back_house, left_house, right_house, life):
    part(made)
kit.export("derb", made, OUT)


def leaf(c, side):
    """Half of the blue door, on its hinge. Seen from the street: 1 on the left, -1 on the right."""
    f = Frame(c, (0 if side > 0 else -0.52, 0, 0), X)
    f.box("wood", 0, 0.52, 0, 2.15, -0.045, 0, "2f6f8a", 9, True)
    Frame(c, (f.o.x + 0.52, 0.045, 0), -X).rect("wood", 0, 0.52, 0, 2.15, "2a6079")
    seam = 0.505 if side > 0 else 0
    f.box("wood", seam, seam + 0.015, 0, 2.15, 0, 0.03, "1d4658")
    for z0, z1 in ((0.15, 0.90), (1.02, 2.00)):
        f.box("wood", 0.08, 0.42, z0, z1, 0, 0.025, "387f9c", 9, True)
    cylinder(c, f.at(0.44 if side > 0 else 0.08, 1.05, 0.03), 0.03, 0.03, 0.05, "d9a441", 10, "metal")


def hall(c):
    """What is seen of the house when the door opens: from the threshold, a corridor with a lamp."""
    wide, deep, high = 0.75, 3.0, 2.55
    c.patch("cement", Vector((-wide, 0, 0)), X * wide * 2, Y * deep, "d8b79a", 0.6)
    c.patch("plaster", Vector((-wide, 0, high)), Y * deep, X * wide * 2, "f3efe5", 9)
    for origin, along, w in (((-wide, 0, 0), Y, deep), ((wide, deep, 0), -Y, deep), ((-wide, deep, 0), X, wide * 2)):
        f = Frame(c, origin, along)
        f.rect("plaster", 0, w, 0, high, CREAM)
        f.rect("plaster", 0, w, 0, 1.05, "4d8791", 0.006)
        f.box("wood", 0, w, 1.05, 1.10, 0, 0.02, "7a4a2c", 9, True)
    end = Frame(c, (-wide, deep, 0), X)
    # A curtain at the end: the rest of the house is theirs.
    for i in range(12):
        end.box("cloth" if "cloth" in kit.TILE else "plaster", 0.27 + i * 0.08, 0.35 + i * 0.08, 0.04, 2.1, 0.02, 0.05 + 0.03 * (i % 2), ("a8322b", "8f2822")[i % 2], 9, True)
    end.box("metal", 0.2, 1.3, 2.1, 2.13, 0.02, 0.07, "d9a441", 9, True)


for name, build in (("door_left", lambda c: leaf(c, 1)), ("door_right", lambda c: leaf(c, -1)), ("hall", hall)):
    made = Chunk()
    build(made)
    kit.export(name, made, OUT)
