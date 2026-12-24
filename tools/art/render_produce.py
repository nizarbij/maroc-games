"""Renders heaps of tomatoes, oranges and mint seen from above, for the stalls.

blender -b --factory-startup -P render_produce.py -- <folder for the pictures>
"""
import math
import pathlib
import random
import sys

import bpy
from mathutils import Vector

OUT = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
SIZES = {"tomatoes": (1024, 382), "oranges": (640, 370), "greens": (768, 372)}


def colour(name, rgb, rough, spots=0.0, second=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(q for q in n if q.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    noise, ramp = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    noise.inputs["Scale"].default_value = 3.0
    ramp.color_ramp.elements[0].color = (*rgb, 1)
    ramp.color_ramp.elements[1].color = (*(second or tuple(c * 0.75 for c in rgb)), 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.38, 0.68
    l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if spots:
        fine, bump = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
        fine.inputs["Scale"].default_value = 45.0
        bump.inputs["Strength"].default_value = spots
        l.new(fine.outputs["Fac"], bump.inputs["Height"])
        l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mesh(name, verts, faces, mats, index=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    for i, p in enumerate(me.polygons):
        p.use_smooth = True
        p.material_index = index[i] if index else 0
    return me


def fruit(ribs, squash, mats, leaves):
    """A round fruit seen from its stem."""
    verts, faces, index, n, k = [], [], [], 40, 20
    for j in range(k + 1):
        t = math.pi * j / k
        for i in range(n):
            a = 2 * math.pi * i / n
            r = math.sin(t) * (1 + ribs * math.cos(a * 5) * math.sin(t))
            dip = 0.22 * math.exp(-(t / 0.30) ** 2)
            verts.append((r * math.cos(a), r * math.sin(a), squash * math.cos(t) - dip))
    for j in range(k):
        for i in range(n):
            faces.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
            index.append(0)
    for i in range(leaves):
        a, base = 2 * math.pi * i / leaves, len(verts)
        for s in range(5):
            r, w = 0.08 + 0.13 * s, 0.075 * (1 - s / 4) + 0.004
            z = squash - 0.16 + 0.09 * math.sin(s * 0.9) + (0.05 if s < 3 else -0.02)
            for side in (-1, 1):
                verts.append((r * math.cos(a) - side * w * math.sin(a), r * math.sin(a) + side * w * math.cos(a), z))
        for s in range(4):
            faces.append((base + 2 * s, base + 2 * s + 1, base + 2 * s + 3, base + 2 * s + 2))
            index.append(1)
    return mesh("fruit", verts, faces, mats, index)


def leaf(mat):
    verts, faces = [], []
    for s in range(9):
        t = s / 8
        w = 0.30 * math.sin(math.pi * min(1, t * 1.04)) ** 0.8 * (1 + 0.12 * (s % 2))
        for q, side in enumerate((-1, -0.5, 0, 0.5, 1)):
            verts.append((side * w, t, 0.10 * abs(side) + 0.10 * math.sin(t * 3) - 0.22 * t * t + (0.018 if q % 2 else 0)))
    for s in range(8):
        for q in range(4):
            faces.append((s * 5 + q, s * 5 + q + 1, s * 5 + q + 6, s * 5 + q + 5))
    return mesh("leaf", verts, faces, [mat])


for name, (w, h) in SIZES.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rng = random.Random(name)
    put = lambda me, at, turn, size: (lambda o: (sc.collection.objects.link(o), setattr(o, "location", at), setattr(o, "rotation_euler", turn), setattr(o, "scale", (size,) * 3)))(bpy.data.objects.new("o", me))
    wide, tall = 10.0, 10.0 * h / w
    if name == "greens":
        kinds = [leaf(colour(f"leaf{i}", c, 0.55, 0.25, d)) for i, (c, d) in enumerate((((0.07, 0.24, 0.03), (0.16, 0.38, 0.06)), ((0.04, 0.17, 0.03), (0.10, 0.30, 0.05)), ((0.13, 0.33, 0.05), (0.24, 0.46, 0.10))))]
        for i in range(520):
            x, y = rng.uniform(-5.6, 5.6), rng.uniform(-tall / 2 - 0.6, tall / 2 + 0.6)
            centre = rng.random() * 6.28
            for k in range(6):
                put(rng.choice(kinds), (x, y, rng.uniform(-0.8, 0.5)), (rng.uniform(0.05, 0.75), rng.uniform(-0.35, 0.35), centre + k * 1.05 + rng.uniform(-0.2, 0.2)), rng.uniform(0.42, 0.72))
    else:
        if name == "tomatoes":
            kinds = [fruit(0.045, 0.80, [colour(f"t{i}", c, 0.22), colour("stem", (0.09, 0.22, 0.03), 0.7)], 6) for i, c in enumerate(((0.62, 0.030, 0.012), (0.72, 0.06, 0.015), (0.50, 0.018, 0.012)))]
            size, step = 0.62, 1.02
        else:
            kinds = [fruit(0.0, 0.95, [colour(f"o{i}", c, 0.38, 0.30), colour("stem", (0.12, 0.25, 0.04), 0.7)], 5 if i == 0 else 0) for i, c in enumerate(((0.80, 0.24, 0.012), (0.85, 0.30, 0.02), (0.74, 0.19, 0.01)))]
            size, step = 0.86, 1.46
        for layer in range(3):
            y = -tall / 2 - 1.5
            row = 0
            while y < tall / 2 + 1.5:
                x = -6.5 + (row % 2) * step / 2 + layer * step * 0.33
                while x < 6.5:
                    if layer < 2 or rng.random() < 0.40:
                        put(rng.choice(kinds), (x + rng.uniform(-0.09, 0.09), y + rng.uniform(-0.09, 0.09), layer * size * 0.95 + rng.uniform(-0.05, 0.05)),
                            (rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), rng.uniform(0, 6.28)), size * rng.uniform(0.92, 1.08))
                    x += step
                y += step * 0.87
                row += 1
    dark = bpy.data.objects.new("ground", mesh("ground", [(-9, -9, -1), (9, -9, -1), (9, 9, -1), (-9, 9, -1)], [(0, 1, 2, 3)], [colour("ground", (0.02, 0.025, 0.01), 0.9)]))
    sc.collection.objects.link(dark)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", wide
    cam.location = (0, 0, 20)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "AREA"))
    sun.data.energy, sun.data.size = 2000, 9
    sun.location = (-5, 7, 12)
    sun.rotation_euler = (Vector((0, 0, 0)) - sun.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.93, 1.0, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 28, True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
print("BUILT produce")
