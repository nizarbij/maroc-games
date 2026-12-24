"""Models the two tops of the roof game: turned wood, iron tip, and the cotton string wound on the cone.

blender -b --factory-startup -P build_trombia.py -- <project folder> [preview folder]
The origin is the point of the tip, so that the game can lean the top on it. About 0.25 m tall:
twice the real thing, to stay readable. `String/Coil01`... are the turns of the string: the
game shows as many as have been wound.
"""
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = pathlib.Path(ARGS[0]) / "props/trombia"
OUT.mkdir(parents=True, exist_ok=True)
#           radius, height: a pear with its tail in the air
BODY = [(0.021, 0.026), (0.034, 0.040), (0.052, 0.062), (0.071, 0.087), (0.088, 0.112), (0.101, 0.137), (0.108, 0.160), (0.108, 0.182), (0.099, 0.204),
        (0.080, 0.223), (0.055, 0.236), (0.030, 0.241)]
KNOB = [(0.030, 0.241), (0.024, 0.246), (0.021, 0.252), (0.024, 0.258), (0.029, 0.264), (0.029, 0.271), (0.022, 0.277), (0.0, 0.279)]
TIP = [(0.0, 0.0), (0.006, 0.003), (0.012, 0.012), (0.019, 0.024), (0.0215, 0.027), (0.0215, 0.031), (0.018, 0.034)]
SIDES, TURNS, COIL_STEPS = 40, 11, 30
W, H = 1024, 512


def noise(rng, w, h, sx, sy):
    small = rng.random((h // sy + 2, w // sx + 1))
    small[:, -1] = small[:, 0]
    y, x = np.mgrid[0:h, 0:w]
    fx, fy = x / sx, y / sy
    i, j = fx.astype(int) % (small.shape[1] - 1), fy.astype(int)
    u, v = fx - fx.astype(int), fy - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (small[j, i] * (1 - u) + small[j, i + 1] * u) * (1 - v) + (small[j + 1, i] * (1 - u) + small[j + 1, i + 1] * u) * v


def wood_picture(kind):
    """Colour around (x) and up (y) the body. `red` is old paint worn to the wood; `striped` is varnish and burnt rings."""
    rng = np.random.default_rng(3 if kind == "red" else 8)
    y, x = np.mgrid[0:H, 0:W]
    up = y / H
    grain = noise(rng, W, H, 256, 4) * 0.6 + noise(rng, W, H, 64, 2) * 0.4
    wood = np.array((0.60, 0.40, 0.22)) * (0.72 + 0.5 * grain)[..., None]
    turned = 0.94 + 0.06 * np.sin(up * 420 + noise(rng, W, H, 128, 16) * 3)
    if kind == "red":
        worn = noise(rng, W, H, 128, 32) * 0.45 + noise(rng, W, H, 64, 8) * 0.35 + noise(rng, W, H, 16, 4) * 0.20 + 0.10 * np.exp(-((up - 0.62) / 0.12) ** 2)
        paint = np.clip((0.56 - worn) * 14, 0, 1)[..., None]
        dirt = np.clip((noise(rng, W, H, 128, 64) - 0.62) * 4, 0, 0.55)[..., None]
        out = wood * 0.80 * (1 - paint) + np.array((0.66, 0.045, 0.055)) * (0.85 + 0.25 * grain)[..., None] * paint
        # One cream ring and one green ring, so that the turning shows a little.
        for at, half, colour in ((0.80, 0.018, (0.88, 0.80, 0.62)), (0.855, 0.010, (0.10, 0.36, 0.24))):
            ring = (np.abs(up - at) < half)[..., None] * np.clip(paint + 0.25, 0, 1)
            out = out * (1 - ring) + np.array(colour) * ring
        out = out * (1 - dirt) + np.array((0.12, 0.08, 0.06)) * dirt
    else:
        out = np.array((0.80, 0.48, 0.22)) * (0.80 + 0.36 * grain)[..., None]
        for at, half in ((0.50, 0.007), (0.535, 0.007), (0.57, 0.007), (0.84, 0.010)):
            ring = np.clip((half - np.abs(up - at)) * 400, 0, 1)[..., None]
            out = out * (1 - ring * 0.9) + np.array((0.05, 0.03, 0.02)) * ring * 0.9
        blue = (np.abs(up - 0.70) < 0.075)[..., None] * (0.92 + 0.08 * grain)[..., None]
        zig = np.abs(((x / W * 12) % 1) - 0.5) * 2
        out = np.where(blue > 0, np.array((0.05, 0.20, 0.45)) * blue, out)
        out = np.where((np.abs(up - 0.655 - zig * 0.09) < 0.012)[..., None], np.array((0.92, 0.84, 0.62)), out)
    # Two nicks from old fights, which make the turning visible.
    for cx, cy, r in ((0.20, 0.66, 0.020), (0.24, 0.60, 0.012), (0.71, 0.74, 0.015)):
        d = np.hypot((x / W - cx) * 2, (up - cy)) / r
        out = out * (1 - np.clip(1.3 - d, 0, 1) * 0.65)[..., None]
    return np.clip(out * turned[..., None], 0, 1)


def picture(name, rgb):
    im = bpy.data.images.new(name, W if rgb.shape[1] == W else rgb.shape[1], rgb.shape[0])
    im.pixels.foreach_set(np.concatenate([rgb, np.ones(rgb.shape[:2] + (1,))], 2).astype(np.float32).ravel())
    im.pack()
    return im


def material(name, roughness, colour=None, image=None, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = roughness, metallic
    if colour:
        b.inputs["Base Color"].default_value = colour + (1,)
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    return m


def smooth_profile(points, n):
    """A soft curve through the profile (Catmull-Rom)."""
    out = []
    for i in range(len(points) - 1):
        p = [Vector(points[max(0, min(len(points) - 1, k))]) for k in (i - 1, i, i + 1, i + 2)]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3))
    return out + [Vector(points[-1])]


def add(name, verts, faces, uvs, mat, parent):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new()
    for poly in me.polygons:
        poly.use_smooth = True
        for k, loop in enumerate(poly.loop_indices):
            layer.data[loop].uv = uvs[poly.index][k]
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.parent = parent
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lathe(name, profile, mat, parent, low=None, high=None):
    verts, faces, uvs = [], [], []
    low = profile[0][1] if low is None else low
    high = profile[-1][1] if high is None else high
    for r, z in profile:
        verts += [(max(r, 0.0002) * math.cos(2 * math.pi * i / SIDES), max(r, 0.0002) * math.sin(2 * math.pi * i / SIDES), z) for i in range(SIDES)]
    for j in range(len(profile) - 1):
        for i in range(SIDES):
            k = (i + 1) % SIDES
            faces.append((j * SIDES + i, j * SIDES + k, (j + 1) * SIDES + k, (j + 1) * SIDES + i))
            v0, v1 = ((profile[q][1] - low) / (high - low) for q in (j, j + 1))
            uvs.append([(i / SIDES, v0), ((i + 1) / SIDES, v0), ((i + 1) / SIDES, v1), (i / SIDES, v1)])
    return add(name, verts, faces, uvs, mat, parent)


def radius_at(z):
    for (r0, z0), (r1, z1) in zip(BODY, BODY[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return BODY[-1][0]


def tube(points, r, mat, name, parent, around=8):
    verts, faces, uvs, along = [], [], [], 0.0
    for i, p in enumerate(points):
        ahead = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = ahead.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(ahead)
        verts += [p + (side * math.cos(2 * math.pi * k / around) + up * math.sin(2 * math.pi * k / around)) * r for k in range(around)]
        step = (points[min(i + 1, len(points) - 1)] - p).length / (r * 9)
        if i < len(points) - 1:
            for k in range(around):
                q = (k + 1) % around
                faces.append((i * around + q, i * around + k, (i + 1) * around + k, (i + 1) * around + q))
                uvs.append([(along, (k + 1) / around), (along, k / around), (along + step, k / around), (along + step, (k + 1) / around)])
        along += step
    return add(name, verts, faces, uvs, mat, parent)


def cord_picture():
    """Twisted cotton: slanted strands."""
    y, x = np.mgrid[0:64, 0:128]
    strand = np.abs(((x / 128 * 3 + y / 64) % 1) - 0.5) * 2
    fibre = np.random.default_rng(2).normal(0, 0.03, (64, 128))
    light = 0.50 + 0.50 * np.sqrt(np.clip(1 - strand ** 2.2, 0, 1)) + fibre
    return np.clip(np.array((0.93, 0.89, 0.79)) * light[..., None], 0, 1)


def build(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = bpy.data.objects.new("Top", None)
    bpy.context.scene.collection.objects.link(root)
    wood = material("top_" + kind, 0.62 if kind == "red" else 0.26, image=picture("top_" + kind, wood_picture(kind)))
    iron = material("top_iron", 0.34, (0.16, 0.15, 0.15), metallic=0.85)
    cord = material("top_cord", 0.95, image=picture("top_cord", cord_picture()))
    lathe("Body", smooth_profile(BODY, 3) + smooth_profile(KNOB, 2)[1:], wood, root, BODY[0][1], KNOB[-1][1])
    lathe("Tip", smooth_profile(TIP, 2), iron, root)
    string = bpy.data.objects.new("String", None)
    string.parent = root
    bpy.context.scene.collection.objects.link(string)
    r, first, last = 0.0050, 0.038, 0.138
    for turn in range(TURNS):
        points = []
        for i in range(COIL_STEPS + 1):
            t = turn + i / COIL_STEPS
            z = first + (last - first) * t / TURNS
            a = 2 * math.pi * t
            out = radius_at(z) + r * 0.75
            points.append(Vector((math.cos(a) * out, math.sin(a) * out, z)))
        tube(points, r, cord, f"Coil{turn + 1:02d}", string)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"trombia_{kind}.glb"), export_format="GLB", export_yup=True)
    print("BUILT", kind, sum(len(o.data.polygons) * 2 for o in bpy.data.objects if o.type == "MESH"), "triangles")
    if len(ARGS) > 1:
        preview(kind, root)
        for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]:
            bpy.data.objects.remove(o)
    broken(kind)


def broken(kind):
    """The same top in pieces, pale wood inside. Every piece has its origin in its middle."""
    import bmesh
    for o in [o for o in bpy.data.objects if o.name.startswith(("Coil", "String"))]:
        bpy.data.objects.remove(o)
    root, body, tip = (bpy.data.objects[n] for n in ("Top", "Body", "Tip"))
    rng = np.random.default_rng(4)
    y, x = np.mgrid[0:128, 0:128]
    fibre = noise(rng, 128, 128, 64, 3) * 0.7 + noise(rng, 128, 128, 16, 2) * 0.3
    raw = material("top_raw", 0.95, image=picture("top_raw", np.array((0.86, 0.66, 0.42)) * (0.62 + 0.55 * fibre)[..., None]))
    body.data.materials.append(raw)
    whole = bmesh.new()
    whole.from_mesh(body.data)
    bmesh.ops.remove_doubles(whole, verts=whole.verts, dist=0.0008)
    bmesh.ops.holes_fill(whole, edges=[e for e in whole.edges if e.is_boundary])
    parts, middle = [whole], Vector((0, 0, 0.15))
    for normal, at in (((1, 0.25, 0.18), 0.004), ((0.2, 1, -0.35), -0.006), ((0.25, -0.3, 1), 0.012)):
        after = []
        for part in parts:
            for sign in (1, -1):
                half = part.copy()
                n = Vector(normal).normalized() * sign
                # Broken wood is not flat: each cut leans its own way.
                n = (n + Vector(rng.normal(0, 0.10, 3)) * 0).normalized()
                r = bmesh.ops.bisect_plane(half, geom=half.verts[:] + half.edges[:] + half.faces[:], plane_co=middle + Vector(normal).normalized() * at, plane_no=n, clear_inner=True)
                edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
                if edges:
                    filled = bmesh.ops.triangle_fill(half, edges=edges, use_beauty=True)
                    faces = [f for f in filled["geom"] if isinstance(f, bmesh.types.BMFace)]
                    cut = bmesh.ops.subdivide_edges(half, edges=list({e for f in faces for e in f.edges if len(e.link_faces) == 2 and all(q in faces for q in e.link_faces)}), cuts=2, use_grid_fill=True)
                    uv = half.loops.layers.uv.active
                    inside = [f for f in half.faces if abs((f.calc_center_median() - middle - Vector(normal).normalized() * at).dot(n)) < 1e-4]
                    for f in inside:
                        f.material_index, f.smooth = 1, False
                        for l in f.loops:
                            l[uv].uv = (l.vert.co.x * 7 + l.vert.co.y * 5, l.vert.co.z * 5)
                    rim = {v for f in half.faces if f not in inside for v in f.verts}
                    for v in {v for f in inside for v in f.verts} - rim:
                        # Long fibres stand up along the grain. The two halves do not match exactly: some wood is dust.
                        v.co += n * (0.006 * math.sin(v.co.z * 260 + v.co.x * 90) - 0.003)
                if len(half.faces) > 6:
                    after.append(half)
        parts = after
    for i, part in enumerate(parts):
        bmesh.ops.recalc_face_normals(part, faces=part.faces)
        at = sum((v.co for v in part.verts), Vector()) / len(part.verts)
        for v in part.verts:
            v.co -= at
        me = bpy.data.meshes.new(f"Piece{i + 1}")
        part.to_mesh(me)
        for m in body.data.materials:
            me.materials.append(m)
        o = bpy.data.objects.new(f"Piece{i + 1}", me)
        o.location, o.parent = at, root
        bpy.context.scene.collection.objects.link(o)
    me = tip.data
    at = Vector((0, 0, 0.02))
    for v in me.vertices:
        v.co -= at
    tip.name, tip.location = "PieceTip", at
    bpy.data.objects.remove(body)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"trombia_{kind}_broken.glb"), export_format="GLB", export_yup=True)
    print("BROKEN", kind, len(parts) + 1, "pieces", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"), "faces")
    if len(ARGS) > 1:
        for o in bpy.data.objects:
            if o.name.startswith("Piece"):
                o.location += (o.location - middle) * 0.7
        preview(kind + "_broken", root)


def preview(kind, root):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.render.resolution_x, sc.render.resolution_y = 500, 500
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.9, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3, (0.7, 0.3, 0.4)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(sun), sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (0.35, -0.55, 0.32)
    cam.rotation_euler = (Vector((0, 0, 0.135)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(pathlib.Path(ARGS[1]) / f"top_{kind}.png")
    bpy.ops.render.render(write_still=True)


for each in ("red", "striped"):
    build(each)
