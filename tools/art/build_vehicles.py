"""Turns the "Generic passenger car pack" by Comrade1280 (CC BY 4.0) into Casablanca traffic.

blender -b --factory-startup -P build_vehicles.py -- <project folder> <generic.glb> [--preview <folder>] [car names]

Each car is repainted in its own texture, gets blank number plates, and taxis get a
roof rack and a sign. Forward is +y here, which is -z in Godot. Wheels of the player's
taxi stay separate so that they can turn.
"""
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else None
ROOT, PACK = pathlib.Path(ARGS[0]), ARGS[1]
OUT = ROOT / "props/vehicles"
OUT.mkdir(parents=True, exist_ok=True)

# name: body in the pack, paint (sRGB), length in metres, extras
CARS = {
    "petit_taxi": ("Hatchback", (0.74, 0.05, 0.05), 3.95, ("rack", "sign0")),
    "petit_taxi_b": ("Compact", (0.70, 0.045, 0.04), 3.75, ("rack", "sign0")),
    "grand_taxi": ("Sedan", (0.86, 0.85, 0.80), 4.65, ("rack", "sign1")),
    "wagon": ("Wagon", (0.42, 0.47, 0.50), 4.6, ()),
    "coupe": ("Coupe", (0.10, 0.17, 0.32), 4.4, ()),
    "van": ("minivan", (0.84, 0.85, 0.84), 5.0, ()),
    "pickup": ("Pickup", (0.80, 0.78, 0.72), 5.1, ()),
}
PLAYER = "petit_taxi"


def paint(image, colour, seed):
    """Only the painted panels are strongly coloured in the pack, so the rest keeps its look."""
    size = image.size[0]
    px = np.empty(size * size * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    top, low = px[:, :3].max(axis=1), px[:, :3].min(axis=1)
    mask = np.clip(((top - low) / np.maximum(top, 1e-3) - 0.25) * 6, 0, 1) * (top > 0.06)
    shade = np.clip(top / np.percentile(top[mask > 0.9], 80), 0, 1.08)
    rough = np.random.default_rng(seed).random((24, 24))
    grid = np.linspace(0, 23, size)
    i, f = np.minimum(grid.astype(int), 22), grid - np.minimum(grid.astype(int), 22)
    rows = rough[i] * (1 - f)[:, None] + rough[i + 1] * f[:, None]
    dust = (rows[:, i] * (1 - f) + rows[:, i + 1] * f).reshape(-1)
    goal = np.array(colour)[None] * shade[:, None]
    goal = goal * (0.93 + 0.07 * dust[:, None]) + 0.02 * dust[:, None]
    px[:, :3] = px[:, :3] * (1 - mask[:, None]) + goal * mask[:, None]
    image.pixels.foreach_set(px.ravel())
    image.pack()


def flat(name, colour, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    return m


def box(name, low, high, mat, uv=None):
    x0, y0, z0 = low
    x1, y1, z1 = high
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    # Back, front, left, right, top, bottom, as seen from outside.
    f = [(0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5), (4, 5, 6, 7), (3, 2, 1, 0)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    layer = me.uv_layers.new(name="UVMap")
    u0, v0, u1, v1 = uv or (0, 0, 1, 1)
    for p in me.polygons:
        for k, l in enumerate(p.loop_indices):
            # Narrow sides take the plain border of the sign.
            c = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))[k] if p.index < 2 else (u0 + 0.004, v0 + 0.004)
            layer.data[l].uv = c
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def build(name):
    body, colour, length, extras = CARS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=PACK)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    shell = [o for o in meshes if o.name.startswith(body + " ")]
    angle = shell[0].matrix_world.to_euler().z
    centre = sum((shell[0].matrix_world @ Vector(c) for c in shell[0].bound_box), Vector()) / 8
    around = lambda o: (sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8 - centre).length
    wheels = sorted((o for o in meshes if o.name.startswith("Wheel") and "_Body_" not in o.name), key=around)[:4]
    near = [w.matrix_world.translation.copy() for w in wheels]
    wheels += [o for o in meshes if "_Body_" in o.name and o.name.startswith("Wheel") and around(o) < 2.4]
    # Most bodies in the pack face the same way. The coupe was drawn sideways.
    angle += math.pi / 2 if name == "coupe" else 0
    turn = Matrix.Rotation(math.pi - angle, 4, "Z") @ Matrix.Translation((-centre.x, -centre.y, 0))
    for o in shell + wheels:
        o.data = o.data.copy()
        o.data.transform(turn @ o.matrix_world)
        o.parent, o.matrix_world = None, Matrix()
    for o in list(bpy.context.scene.objects):
        if o not in shell + wheels:
            bpy.data.objects.remove(o)
    points = [v.co for o in shell + wheels for v in o.data.vertices]
    low, high = Vector(map(min, zip(*points))), Vector(map(max, zip(*points)))
    scale = length / (high.y - low.y)
    fit = Matrix.Scale(scale, 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
    for o in shell + wheels:
        o.data.transform(fit)

    glass, lights = flat("car_glass", (0.02, 0.025, 0.03), 0, 0.05), flat("car_lights", (1, 1, 1), 0, 0.1)
    for o in shell:
        mat = o.data.materials[0]
        if "Glass" in o.name:
            o.data.materials[0] = glass
        elif "Optics" in o.name:
            o.data.materials[0] = lights
        else:
            mat.name = name + "_paint"
            base = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].links[0].from_node.image
            paint(base, colour, len(name))
    for o in wheels:
        o.data.materials[0].name = "wheel"
        for n in o.data.materials[0].node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image.size[0] > 512:
                n.image.scale(512, 512)
                n.image.pack()

    # Measure the finished shell to place the plates, the rack and the sign on it.
    tree = BVHTree.FromPolygons([v.co for v in shell[0].data.vertices], [tuple(p.vertices) for p in shell[0].data.polygons])
    metal, white = flat("car_metal", (0.09, 0.09, 0.10), 0.6, 0.45), flat("car_plate", (0.75, 0.75, 0.72), 0, 0.5)
    for way in (1, -1):
        hits = [(z, tree.ray_cast(Vector((0, way * 5, z)), Vector((0, -way, 0)))[0]) for z in (0.42, 0.5, 0.58)]
        reach = max(abs(h.y) for _, h in hits if h)
        z = next(z for z, h in hits if h and abs(h.y) == reach)
        y = sorted((way * (reach - 0.01), way * (reach + 0.018)))
        shell.append(box("plate", (-0.24, y[0], z - 0.055), (0.24, y[1], z + 0.055), white))
    roof = lambda x, y: (tree.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))[0] or Vector()).z
    top = max(roof(0, y / 10) for y in range(-15, 16))
    flat_part = [y / 20 for y in range(-36, 37) if roof(0.35, y / 20) > top - 0.075]
    back, front = min(flat_part) + 0.05, max(flat_part) - 0.05
    if "rack" in extras:
        z, half = top + 0.075, 0.50
        for x in (-half, half):
            shell.append(box("rail", (x - 0.014, back, z), (x + 0.014, front, z + 0.028), metal))
            shell.append(box("rail", (x - 0.011, back, z + 0.10), (x + 0.011, front, z + 0.122), metal))
            for i in range(3):
                y = back + (front - back) * i / 2
                shell.append(box("post", (x - 0.012, y - 0.012, roof(x, y) - 0.02), (x + 0.012, y + 0.012, z + 0.12), metal))
        for i in range(6):
            y = back + (front - back) * i / 5
            shell.append(box("bar", (-half, y - 0.013, z + 0.003), (half, y + 0.013, z + 0.025), metal))
        for y in (back, front):
            shell.append(box("bar", (-half, y - 0.011, z + 0.10), (half, y + 0.011, z + 0.122), metal))
    for e in extras:
        if e.startswith("sign"):
            u = int(e[4:]) * 0.5
            y = front - 0.12
            shell.append(box("sign", (-0.36, y - 0.07, top + 0.10), (0.36, y + 0.07, top + 0.28), flat("signs", (1, 1, 1)), (u, 0.875, u + 0.5, 1.0)))

    def join(objects, label):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]
        if len(objects) > 1:
            bpy.ops.object.join()
        o = bpy.context.object
        o.name = o.data.name = label
        o.data.validate()
        return o

    if name == PLAYER:
        join(shell, "Body")
        for i, w in enumerate(wheels):
            co = [v.co for v in w.data.vertices]
            middle = (Vector(map(min, zip(*co))) + Vector(map(max, zip(*co)))) / 2
            w.data.transform(Matrix.Translation(-middle))
            w.location, w.name = middle, ("Front" if middle.y > 0 else "Back") + ("Right" if middle.x > 0 else "Left")
    else:
        join(shell + wheels, "Body")
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    size = [round(v, 2) for v in (high - low) * scale]
    print("BUILT", name, sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons), "triangles", size, [o.name for o in parts], [m.name for m in parts[0].data.materials])
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", export_yup=True)
    if PREVIEW:
        preview(name)


def preview(name):
    sc = bpy.context.scene
    sc.render.engine, sc.render.resolution_x, sc.render.resolution_y = "BLENDER_EEVEE", 600, 400
    w = bpy.data.worlds.new("w")
    sc.world, w.use_nodes = w, True
    e = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(str(ROOT / "maps/shared/sky_day.hdr"))
    w.node_tree.links.new(e.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    for m in bpy.data.materials:
        if m.name in ("signs", "car_lights"):
            t = m.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(str(ROOT / f"props/materials/{m.name}.png"))
            m.node_tree.links.new(t.outputs[0], next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.lens = cam, 50
    sc.view_settings.view_transform = "AgX"
    for i, d in enumerate(((3.4, -5.6, 2.6), (-3.6, 5.4, 1.9))):
        cam.location = Vector(d)
        cam.rotation_euler = (Vector((0, 0, 0.7)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{PREVIEW}/veh_{name}_{i}.png"
        bpy.ops.render.render(write_still=True)


for car in [a for a in ARGS[2:] if a in CARS] or CARS:
    build(car)
