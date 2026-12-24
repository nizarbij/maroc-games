"""Builds the three dirham coins, standing on their edge, and the pair of lost babouches.

blender -b --factory-startup -P build_coins.py -- <project folder>

The real sizes are kept between them (24, 25 and 27 mm), many times larger so that a runner sees them.
"""
import math
import pathlib
import sys

import bpy

OUT = pathlib.Path(sys.argv[sys.argv.index("--") + 1]) / "props/coins"
SCALE, SIDES = 16.5, 56

for value, millimetres, thick in ((1, 24, 1.9), (5, 25, 2.0), (10, 27, 2.1)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    r, half = millimetres / 2000 * SCALE, thick / 2000 * SCALE * 1.5
    verts, faces, uvs, smooth = [], [], [], []

    def add(points, uv, soft):
        start = len(verts)
        verts.extend(points)
        faces.append(tuple(range(start, start + len(points))))
        uvs.append(uv)
        smooth.append(soft)

    ring = [(math.cos(2 * math.pi * k / SIDES), math.sin(2 * math.pi * k / SIDES)) for k in range(SIDES)]
    for way in (1, -1):
        # The same value side on both faces. y is the axis of the coin, z is up.
        face = [(x * r * 0.985, -half * way, z * r * 0.985) for x, z in ring]
        uv = [(0.5 + 0.4925 * x * way, 0.5 + 0.4925 * z) for x, z in ring]
        add(face if way > 0 else face[::-1], uv if way > 0 else uv[::-1], False)
    for k in range(SIDES):
        (x0, z0), (x1, z1) = ring[k], ring[(k + 1) % SIDES]
        for a, b, y0, y1 in ((0.985, 1.0, -half, -half * 0.86), (1.0, 1.0, -half * 0.86, half * 0.86), (1.0, 0.985, half * 0.86, half)):
            quad = [(x0 * r * a, y0, z0 * r * a), (x0 * r * b, y1, z0 * r * b), (x1 * r * b, y1, z1 * r * b), (x1 * r * a, y0, z1 * r * a)]
            # The milled edge borrows the polished rim of the picture.
            u = [(0.5 + 0.47 * x0, 0.5 + 0.47 * z0)] * 2 + [(0.5 + 0.47 * x1, 0.5 + 0.47 * z1)] * 2
            add(quad, u, True)
    mesh = bpy.data.meshes.new(f"coin_{value}")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(bpy.data.materials.new(f"coin_{value}"))
    layer = mesh.uv_layers.new(name="UVMap")
    for poly, uv, soft in zip(mesh.polygons, uvs, smooth):
        poly.use_smooth = soft
        for k, loop in enumerate(poly.loop_indices):
            layer.data[loop].uv = uv[k]
    mesh.update()
    obj = bpy.data.objects.new(f"coin_{value}", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"coin_{value}.glb"), export_format="GLB", export_yup=True, export_tangents=True)
    print("BUILT", value, "dirham,", sum(len(f) - 2 for f in faces), "triangles, radius", round(r, 3))
