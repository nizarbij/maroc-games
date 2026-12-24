"""Renders eight small shop interiors, painted later behind the shop windows of Casablanca.

blender -b --factory-startup -P render_shops.py -- <project folder> <output folder>
"""
import pathlib
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_medina as kit
from build_medina import Chunk, Frame, ROOT, X, Y, Z, cylinder

OUT = pathlib.Path(sys.argv[sys.argv.index("--") + 2])
OUT.mkdir(parents=True, exist_ok=True)
W, H, D = 3.2, 3.0, 3.0
PACKS = ["c8452e", "e0a02a", "2f6f8f", "f0ece0", "3f7d5a", "d98f3c", "7a2f5a", "e6d24f", "ffffff", "355f9a"]


def room(wall, floor):
    c = Chunk()
    c.patch("paint", Vector((0, D, 0)), X * W, Z * H, wall, 9)
    c.patch("paint", Vector((0, 0, 0)), Y * D, Z * H, wall, 9)
    c.patch("paint", Vector((W, D, 0)), -Y * D, Z * H, wall, 9)
    c.patch("paint", Vector((0, 0, 0)), X * W, Y * D, floor, 9)
    c.patch("paint", Vector((0, D, H)), X * W, -Y * D, "f4f1ea", 9)
    for x in (0.6, 2.0):
        c.patch("light", Vector((x, 2.2, H - 0.01)), X * 0.6, -Y * 1.4, "ffffff", 9)
    return c, Frame(c, (0, D, 0), X)


def shelves(f, u0, u1, rng, tints, rows=4, tall=0.4, wood="e8e2d4", round_=False):
    for i in range(rows):
        z = 0.7 + i * 0.52
        f.box("paint", u0, u1, z - 0.04, z, 0, 0.36, wood, bottom=True)
        u = u0 + 0.05
        while u < u1 - 0.14:
            w, h = rng.uniform(0.08, 0.2), rng.uniform(0.16, tall)
            if round_:
                cylinder(f.c, f.at(u + 0.07, z, 0.2), 0.06, 0.055, h, rng.choice(tints), 12)
                u += 0.15
            else:
                f.box("paint", u, u + w, z, z + h, 0.06, 0.32, rng.choice(tints))
                u += w + 0.015


def counter(f, u0, u1, tint, top="f2eee6", out=1.7):
    f.box("paint", u0, u1, 0, 0.92, out - 0.5, out, tint)
    f.box("paint", u0 - 0.04, u1 + 0.04, 0.92, 0.97, out - 0.54, out + 0.04, top)


def clothes(f, u0, u1, z, out, rng, tints, long):
    f.box("paint", u0, u1, z, z + 0.03, out, out + 0.03, "3a3a3c", bottom=True)
    u = u0 + 0.05
    while u < u1:
        h = long * rng.uniform(0.85, 1.05)
        f.box("paint", u, u + 0.05, z - h, z - 0.04, out - 0.2, out + 0.24, rng.choice(tints), bottom=True)
        u += rng.uniform(0.07, 0.12)


def shop(i):
    rng = random.Random(i + 20)
    if i == 0:      # clothes
        c, f = room("e9e2d6", "a98a66")
        clothes(f, 0.2, 3.0, 2.3, 0.4, rng, ["7a2f5a", "23344f", "d9c7a4", "a33b2f", "f0ece2", "3f6a5a"], 1.25)
        clothes(f, 0.15, 1.3, 1.45, 1.9, rng, ["e6b85c", "f0ece2", "2f6f8f", "c96f5a"], 0.95)
        counter(f, 2.0, 3.0, "6d4a33", out=1.6)
    elif i == 1:    # pharmacy
        c, f = room("f4f8f5", "cfd6d2")
        shelves(f, 0.05, 3.15, rng, ["ffffff", "d8ecdf", "bfe0f0", "f7f2d8", "7fc4a0", "f2d0d0"], 4, 0.3, "ffffff")
        counter(f, 0.5, 2.7, "2f9a68")
        f.box("paint", 1.5, 1.7, 2.68, 2.98, 0.1, 0.14, "1e9a5a"); f.box("paint", 1.45, 1.75, 2.78, 2.88, 0.1, 0.15, "1e9a5a")
    elif i == 2:    # bakery
        c, f = room("f0dcb4", "b99b72")
        for k in range(4):
            z = 0.75 + k * 0.5
            f.box("paint", 0.1, 3.1, z - 0.04, z, 0, 0.45, "7a5230", bottom=True)
            for n in range(12):
                cylinder(c, f.at(0.24 + n * 0.25, z, 0.22), 0.11, 0.07, 0.09, rng.choice(["c98a42", "b87434", "d9a25a"]), 14)
        counter(f, 0.3, 2.9, "8a5a34", "f2eee6")
        for n in range(7):
            c.thing("wicker_basket_02" if n % 2 else "wooden_bowl_02", f.at(0.5 + n * 0.36, 0.97, 1.45), n * 40, 0.9)
    elif i == 3:    # cafe
        c, f = room("d8b98a", "8f8578")
        shelves(f, 0.4, 2.8, rng, ["7a2f1f", "c9862f", "35624f", "e9e2d0"], 3, 0.32, "5a3820", True)
        counter(f, 0.2, 3.0, "5a2f1c", "d9d4ca", 1.2)
        for x, y in ((0.7, 0.8), (2.4, 0.9)):
            c.thing("small_wooden_table_01", (x, y, 0), 20, 1.0)
            c.thing("plastic_monobloc_chair_01", (x + 0.6, y + 0.2, 0), 80, 1.0)
            c.thing("plastic_monobloc_chair_01", (x - 0.5, y + 0.3, 0), 260, 1.0)
    elif i == 4:    # telephones
        c, f = room("dfe9f4", "b9c0c8")
        for a in range(8):
            for b in range(4):
                f.box("paint", 0.2 + a * 0.36, 0.38 + a * 0.36, 1.1 + b * 0.42, 1.42 + b * 0.42, 0, 0.03, rng.choice(["1a1c22", "2b5fae", "c43b5a", "d9dde2", "1a1c22"]))
        counter(f, 0.2, 3.0, "2b5fae", "eef4fa", 1.3)
        counter(f, 0.0, 0.7, "e8eef4", "eef4fa", 2.4)
    elif i == 5:    # hardware
        c, f = room("cfc6b4", "8a857c")
        shelves(f, 0.05, 1.7, rng, ["d8402f", "2f6f8f", "e6b83c", "8f8f8f", "3f7d5a"], 4, 0.42, "6a655c", True)
        shelves(f, 1.75, 3.15, rng, PACKS, 4, 0.34, "6a655c")
        counter(f, 0.8, 2.9, "57524a")
        for n in range(3):
            c.thing("wooden_bucket_01", (0.45 + n * 0.5, 0.6, 0), n * 60, 0.9)
    elif i == 6:    # hairdresser
        c, f = room("e6d9e0", "3f3d42")
        for a in range(3):
            f.box("paint", 0.25 + a, 0.95 + a, 1.05, 2.25, 0, 0.04, "3a2a30"); f.box("mirror", 0.3 + a, 0.9 + a, 1.1, 2.2, 0.03, 0.05, "c9d6de")
            f.box("paint", 0.2 + a, 1.0 + a, 0.8, 0.86, 0, 0.35, "f4f1ec", bottom=True)
            o = f.at(0.6 + a, 0, 1.2)
            cylinder(c, o, 0.24, 0.22, 0.05, "9da2a6", 16); cylinder(c, o + Z * 0.05, 0.05, 0.05, 0.4, "9da2a6", 10)
            f.box("paint", 0.35 + a, 0.85 + a, 0.45, 0.58, 0.95, 1.45, "a02a3a", bottom=True); f.box("paint", 0.35 + a, 0.85 + a, 0.58, 1.1, 1.38, 1.48, "a02a3a")
    else:           # fabrics
        c, f = room("efe4d0", "9a7a58")
        for k in range(5):
            f.box("paint", 0.05, 3.15, 0.42 + k * 0.5, 0.46 + k * 0.5, 0, 0.5, "6d4a33", bottom=True)
            for n in range(17):
                cylinder(c, f.at(0.15 + n * 0.18, 0.46 + k * 0.5, 0.28), 0.075, 0.075, 0.4, rng.choice(["a33b2f", "e0a02a", "2f6f8f", "7a2f5a", "3f7d5a", "e9dcc0", "c96f8f"]), 14)
        counter(f, 0.5, 2.8, "6d4a33", "d9b27c")
    return c


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = nodes["Principled BSDF"]
    colour = nodes.new("ShaderNodeVertexColor")
    colour.layer_name = "Color"
    out = colour.outputs[0]
    if name == "goods":
        t = nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(ROOT / "props/materials/goods_diffuse.png"))
        out = t.outputs[0]
    links.new(out, shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.05 if name == "mirror" else 0.55
    if name == "mirror":
        shader.inputs["Metallic"].default_value = 1.0
    if name == "light":
        shader.inputs["Emission Color"].default_value = (1, 0.93, 0.82, 1)
        shader.inputs["Emission Strength"].default_value = 9.0
    return m


for i in range(8):
    c = shop(i)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new("shop")
    mesh.from_pydata(c.verts, [], c.faces)
    names = sorted(set(c.mats))
    for n in names:
        mesh.materials.append(material(n))
    uv, col = mesh.uv_layers.new(name="UVMap"), mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for poly, mat, uvs, tint in zip(mesh.polygons, c.mats, c.uvs, c.tints):
        poly.material_index = names.index(mat)
        for k, loop in enumerate(poly.loop_indices):
            uv.data[loop].uv, col.data[loop].color = uvs[k], (*tint, 1)
    scene = bpy.context.scene
    scene.collection.objects.link(bpy.data.objects.new("shop", mesh))
    cam = bpy.data.cameras.new("cam")
    cam.angle = 1.05
    eye = bpy.data.objects.new("cam", cam)
    eye.location = (W / 2, -2.55, 1.55)
    eye.rotation_euler = (1.5708, 0, 0)
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.75, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y = "CYCLES", 512, 512
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 24, True, 4
    scene.view_settings.view_transform = "Standard"
    r.filepath = str(OUT / f"shop{i}.png")
    bpy.ops.render.render(write_still=True)
