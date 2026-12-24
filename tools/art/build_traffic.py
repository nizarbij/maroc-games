"""Turns downloaded models into light game assets: moped, triporteur, truck, bus, horse and
cart, cat, hen and pigeon. Authors and licences are in CREDITS.md (all CC BY 4.0).

blender -b --factory-startup -P build_traffic.py -- <project folder> <models folder> [--preview <folder>] [names]

Vehicles face +y here, which is -z in Godot, the way the player drives. Animals face -y.
Each model ends as one mesh with one picture. Interiors, badges, slogans and number plates go.
"""
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import crowd

ARGS = sys.argv[sys.argv.index("--") + 1:]
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else None
if PREVIEW:
    del ARGS[ARGS.index("--preview"):ARGS.index("--preview") + 2]
ROOT, MODELS = map(pathlib.Path, ARGS[:2])
ONLY = ARGS[2:]


def load(name, drop=(), keep_rig=False):
    """Imports a model as loose meshes in world space, without the parts that match `drop`."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / name / f"{name}.glb"))
    deps = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        names = [o.name] + [m.name for m in o.data.materials]
        if any(d in n for d in drop + ("Icosphere",) for n in names):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
        me.transform(o.matrix_world)
        out.append(bpy.data.objects.new(o.name, me))
    for o in list(bpy.context.scene.objects):
        bpy.data.objects.remove(o)
    for o in out:
        bpy.context.scene.collection.objects.link(o)
    return out


def only(objects):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def bounds(objects):
    p = [v.co for o in objects for v in o.data.vertices]
    return Vector(map(min, zip(*p))), Vector(map(max, zip(*p)))


def fit(objects, turn, length, axis=1):
    """Turns around z, scales to `length` along y (or another axis) and stands it on the ground."""
    for o in objects:
        o.data.transform(turn)
    low, high = bounds(objects)
    k = length / (high[axis] - low[axis])
    m = Matrix.Scale(k, 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
    for o in objects:
        o.data.transform(m)
    low, high = bounds(objects)
    print("SIZE", [round(v, 2) for v in high - low])


def lighten(o, triangles):
    only([o])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0008)
    bpy.ops.object.mode_set(mode="OBJECT")
    count = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if count > triangles:
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = triangles / count
        bpy.ops.object.modifier_apply(modifier="d")


def flat(name, colour, roughness=0.5):
    return crowd.plain(name, colour, roughness)


def recolour(objects, changes):
    """Replaces whole materials by plain colours."""
    for o in objects:
        for s in o.material_slots:
            for part, colour in changes.items():
                if s.material and s.material.name.split(".")[0] == part:
                    s.material = flat("prop_" + part, colour, 0.15 if "lass" in part else 0.5)


def one_picture(objects, title, size=(1024, 1024), cells=None):
    """One mesh, one picture. `cells` gives each textured material its place, biggest first."""
    materials = []
    for o in objects:
        if not o.data.materials:
            o.data.materials.append(flat("prop_grey", (0.4, 0.4, 0.4)))
        for s in o.material_slots:
            if s.material not in materials:
                materials.append(s.material)
    W, H = size
    colour = np.ones((H, W, 4), dtype=np.float32)
    colour[..., :3] = 0.3
    pictures = [m for m in materials if crowd.looks(m)[0]]
    cells = cells or {1: [(0, 0, W - 64, H)], 2: [(0, 0, W - 64, H // 2), (0, H // 2, W - 64, H // 2)]}.get(len(pictures)) or [(k % 2 * (W // 2 - 32), k // 2 * (H // 2), W // 2 - 32, H // 2) for k in range(4)]
    where = {}
    for m, (x, y, w, h) in zip(pictures, cells):
        colour[y:y + h, x:x + w, :3] = crowd.pixels(crowd.looks(m)[0], w, h)[..., :3]
        where[m] = (x + 1, y + 1, w - 2, h - 2)
    for k, m in enumerate(m for m in materials if m not in where):
        x, y = W - 32 - 32 * (k // (H // 32)), (k % (H // 32)) * 32
        c = np.array(crowd.looks(m)[1])
        colour[y:y + 32, x:x + 32, :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)
        where[m] = (x + 12, y + 12, 8, 8)
    for o in objects:
        me = o.data
        n = len(me.loops)
        uv = np.zeros(n * 2, dtype=np.float32)
        if me.uv_layers.active:
            me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        for p in me.polygons:
            x, y, w, h = where[o.material_slots[p.material_index].material]
            l = list(p.loop_indices)
            t = uv[l] - np.floor(uv[l].mean(axis=0))
            uv[l] = (np.clip(t, 0, 1) * (w, h) + (x, y)) / (W, H)
        for layer in list(me.uv_layers):
            me.uv_layers.remove(layer)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
    im = bpy.data.images.new(title, W, H)
    im.pixels.foreach_set(colour.ravel())
    im.pack()
    m = crowd.pictured_material(title, [im], False, False)
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.5
    for o in objects:
        o.data.materials.clear()
        o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    only(objects)
    if len(objects) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = title
    bpy.ops.object.shade_smooth_by_angle(angle=0.7)
    return o


def save(name, folder):
    out = ROOT / folder
    out.mkdir(parents=True, exist_ok=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    print("BUILT", name, sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons), "triangles")
    if PREVIEW:
        preview(name, meshes)
    bpy.ops.export_scene.gltf(filepath=str(out / f"{name}.glb"), export_format="GLB", export_yup=True, export_animation_mode="NLA_TRACKS")


def preview(name, meshes):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 480, 320
    low, high = bounds(meshes)
    c, r = (low + high) / 2, (high - low).length
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.65, 0.72, 1)
    sun, cam = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")), bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sun.data.energy, sun.rotation_euler = 3, (0.8, 0.2, -0.6)
    for o in (sun, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    for i, d in enumerate(((-0.8, -1.2, 0.5), (0.9, 1.0, 0.45))):
        cam.location = c + Vector(d) * r
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{PREVIEW}/tr_{name}_{i}.png"
        bpy.ops.render.render(write_still=True)
    for o in (sun, cam):
        bpy.data.objects.remove(o)


FROM_X = Matrix.Rotation(math.pi / 2, 4, "Z")     # models that face +x


def repaint_moped(objects, colour):
    """New paint, and the small maker's labels go: bright specks inside dark panels."""
    for m in {s.material for o in objects for s in o.material_slots}:
        im = crowd.looks(m)[0]
        if im is None or not m.name.startswith("Piaggio"):
            continue
        w, h = im.size
        px = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        blue = (px[..., 2] > px[..., 0] * 1.35) & (px[..., 2] > 0.12)
        k = 24
        wide = blue.astype(np.float32)
        for axis in (0, 1):
            wide = np.cumsum(np.pad(wide, [(k + 1, k) if a == axis else (0, 0) for a in (0, 1)]), axis=axis)
            wide = (np.take(wide, range(2 * k + 1, wide.shape[axis]), axis) - np.take(wide, range(0, wide.shape[axis] - 2 * k - 1), axis)) / (2 * k + 1)
        light = px[..., :3].mean(axis=2)
        panel = blue | ((wide[:h, :w] > 0.55) & (light > 0.35))
        shade = np.where(blue, px[..., 2] / max(np.percentile(px[..., 2][blue], 70), 0.01), 1.0)
        px[..., :3] = np.where(panel[..., None], np.array(colour) * np.clip(shade, 0.4, 1.2)[..., None], px[..., :3])
        im.pixels.foreach_set(px.ravel())
        im.pack()


def moped(name, colour, budget=5200, extra=None):
    parts = load("moped2")
    fit(parts, FROM_X, 1.72)
    repaint_moped(parts, colour)
    for o in parts:
        lighten(o, 900 if "Wheels" in o.name else budget)
    if extra:
        parts.append(extra())
    one_picture(parts, name, (1024, 512), [(0, 0, 640, 512), (640, 0, 320, 512)])
    save(name, "props/vehicles")


def cargo_bed():
    """The open box and the two wheels of a triporteur, behind the seat."""
    s = crowd.Shape()
    red, dark, steel, tyre = flat("prop_bed", (0.05, 0.16, 0.34)), flat("prop_floor", (0.10, 0.09, 0.08)), flat("prop_steel", (0.32, 0.33, 0.34)), flat("prop_tyre", (0.02, 0.02, 0.02))
    y0, y1, half = -2.15, -0.52, 0.60
    middle = (y0 + y1) / 2
    s.box((0, middle, 0.60), (2 * half, y1 - y0, 0.05), dark)
    for x in (-half, half):
        s.box((x, middle, 0.80), (0.035, y1 - y0, 0.36), red)
        for k in range(4):
            s.box((x * 1.03, y0 + 0.1 + k * (y1 - y0 - 0.2) / 3, 0.80), (0.03, 0.04, 0.38), steel)
    for y in (y0, y1):
        s.box((0, y, 0.80), (2 * half, 0.035, 0.36), red)
    for x in (-0.3, 0.3):
        s.box((x, middle + 0.25, 0.50), (0.06, y1 - y0 + 0.4, 0.09), steel)
    s.box((0, -1.40, 0.31), (1.1, 0.06, 0.06), steel)
    for x in (-0.60, 0.48):
        s.lathe((x, -1.40, 0.31), [(0.17, 0.02), (0.31, 0.0), (0.31, 0.12), (0.17, 0.10)], tyre, 20, Vector((1, 0, 0)))
        s.lathe((x, -1.40, 0.31), [(0.001, 0.045), (0.05, 0.03), (0.17, 0.04), (0.17, 0.08), (0.05, 0.10), (0.001, 0.10)], steel, 14, Vector((1, 0, 0)))
    for x in (-0.45, 0.45):
        s.box((x, y0 - 0.02, 0.66), (0.12, 0.02, 0.07), flat("prop_tail", (0.55, 0.03, 0.02), 0.2))
    return s.object("bed")


def truck():
    parts = load("truck", ("INTERIOR", "GENERIC_BADGES", "Numberplate", "Door_inner", "Cargobox_inner", "door_left_inner", "door_right_inner", "Steering", "Gearknob"))
    fit(parts, FROM_X, 6.3)
    recolour(parts, {"UCB_GLASS_CLEAN": (0.012, 0.016, 0.02), "bodycolor": (0.62, 0.60, 0.54)})
    for o in parts:
        count = sum(len(p.vertices) - 2 for p in o.data.polygons)
        lighten(o, max(60, int(count * 0.62)))
    one_picture(parts, "truck", (1024, 1024), [(0, 0, 512, 512), (0, 512, 512, 512), (512, 512, 400, 256), (512, 0, 400, 256), (512, 256, 400, 256)])
    save("truck", "props/vehicles")


def bus():
    parts = load("bus", ("seat", "wood", "light", "1616862037160", "chrome.interior"))
    fit(parts, FROM_X, 10.6)
    # An invented livery: white and green, no name.
    recolour(parts, {"standard": (0.60, 0.60, 0.56), "standard21": (0.03, 0.22, 0.12), "standard111": (0.03, 0.22, 0.12), "standard2": (0.60, 0.42, 0.06), "glass": (0.015, 0.02, 0.025),
                     "chrome": (0.35, 0.36, 0.37), "standard1111": (0.45, 0.03, 0.02)})
    for m in bpy.data.materials:
        im = crowd.looks(m)[0] if m.node_tree else None
        if im and im.size[0] == 1024 and im.size[1] == 1024 and not im.get("grey"):
            px = np.empty(1024 * 1024 * 4, dtype=np.float32)
            im.pixels.foreach_get(px)
            px = px.reshape(-1, 4)
            px[:, :3] = px[:, :3].mean(axis=1, keepdims=True) * 0.8
            im.pixels.foreach_set(px.ravel())
            im.pack()
            im["grey"] = True
    for o in parts:
        count = sum(len(p.vertices) - 2 for p in o.data.polygons)
        lighten(o, 420 if count > 4000 else max(60, int(count * 0.55)))
    one_picture(parts, "bus", (512, 512), [(0, 0, 220, 512), (220, 0, 220, 512)])
    save("bus", "props/vehicles")


def horse_cart():
    """A flat cart for the horse. The horse is a separate, moving model."""
    parts = load("cart_big")
    fit(parts, Matrix.Rotation(-math.pi / 2, 4, "Z"), 4.4)
    low, _ = bounds(parts)
    one_picture(parts, "horse_cart", (1024, 512))
    save("horse_cart", "props/vehicles")


def horse():
    """Keeps the rig and its walking clip, under the four names the game uses."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / "horse/horse.glb"))
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    names = {"Material": "drop", "Material.008": "drop", "Material.007": "drop"}
    keep = []
    for o in meshes:
        if not o.data.materials or names.get(o.data.materials[0].name) == "drop":
            bpy.data.objects.remove(o)
            continue
        body = len(o.data.polygons) > 10000
        only([o])
        count = sum(len(p.vertices) - 2 for p in o.data.polygons)
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = min(1.0, (6500 if body else 260) / count)
        bpy.ops.object.modifier_move_to_index(modifier="d", index=0)
        bpy.ops.object.modifier_apply(modifier="d")
        b = next(n for n in o.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for l in list(b.inputs["Base Color"].links):
            o.data.materials[0].node_tree.links.remove(l)
        b.inputs["Base Color"].default_value = (0.085, 0.042, 0.022, 1) if body else (0.02, 0.012, 0.01, 1)
        b.inputs["Roughness"].default_value = 0.65
        for p in o.data.polygons:
            p.use_smooth = True
        keep.append(o)
    clip = rig.animation_data.action if rig.animation_data and rig.animation_data.action else bpy.data.actions[0]
    a, b = clip.frame_range
    print("CLIP", clip.name, a, b, bpy.context.scene.render.fps)
    top = rig
    while top.parent:
        top = top.parent
    low = Vector(map(min, zip(*[o.matrix_world @ Vector(c) for o in keep for c in o.bound_box])))
    high = Vector(map(max, zip(*[o.matrix_world @ Vector(c) for o in keep for c in o.bound_box])))
    k = 2.12 / (high.z - low.z)
    holder = bpy.data.objects.new("Horse", None)
    bpy.context.scene.collection.objects.link(holder)
    top.parent = holder
    turn = Matrix.Rotation(-math.pi / 2, 4, "Z")
    c = turn @ Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    holder.matrix_world = Matrix.Translation(-c * k) @ turn @ Matrix.Scale(k, 4)
    rig.animation_data_create()
    rig.animation_data.action = None
    for t in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(t)
    for name in ("act", "walk", "run", "idle"):
        copy = clip.copy()
        copy.name = name
        if name != "run":
            # The recording is a gallop. Drawn in towards its middle pose, it becomes a walk.
            calm = {"act": 0.42, "walk": 0.42, "idle": 0.03}[name]
            for curve in copy.layers[0].strips[0].channelbags[0].fcurves:
                keys = curve.keyframe_points
                middle = sum(k.co.y for k in keys) / len(keys)
                for k in keys:
                    for point in (k, ):
                        for part in ("handle_left", "handle_right", "co"):
                            v = getattr(point, part)
                            v.y = middle + (v.y - middle) * calm
        t = rig.animation_data.nla_tracks.new()
        t.name = name
        t.strips.new(name, 1, copy)
    print("BUILT horse", sum(len(p.vertices) - 2 for o in keep for p in o.data.polygons), "triangles", k)
    if PREVIEW:
        bpy.context.view_layer.update()
        rig.animation_data.nla_tracks[0].is_solo = True
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"
        sc.render.resolution_x, sc.render.resolution_y = 480, 320
        sun, cam = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")), bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sun.data.energy, sun.rotation_euler = 3, (0.8, 0.2, -0.6)
        sc.collection.objects.link(sun)
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.location = (4.2, -1.0, 1.4)
        cam.rotation_euler = (Vector((0, 0, 1)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        for i, f in enumerate((0.05, 0.3, 0.55, 0.8)):
            sc.frame_set(int(1 + (b - a) * f))
            sc.render.filepath = f"{PREVIEW}/tr_horse_{i}.png"
            bpy.ops.render.render(write_still=True)
        rig.animation_data.nla_tracks[0].is_solo = False
        for o in (sun, cam):
            bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=str(ROOT / "props/animals/horse.glb"), export_format="GLB", export_yup=True, export_animation_mode="NLA_TRACKS", export_optimize_animation_size=True)


def small_animal(name, source, turn, height, triangles, drop=()):
    parts = load(source, drop)
    fit(parts, turn, height, 2)
    for o in parts:
        lighten(o, triangles)
    one_picture(parts, name, (512, 512))
    save(name, "props/animals")


JOBS = {
    "moped": lambda: moped("moped", (0.10, 0.17, 0.42)),
    "moped_red": lambda: moped("moped_red", (0.45, 0.05, 0.04)),
    "triporteur": lambda: moped("triporteur", (0.42, 0.06, 0.05), 3600, cargo_bed),
    "truck": truck, "bus": bus, "horse_cart": horse_cart, "horse": horse,
    "cat": lambda: small_animal("cat", "cat", Matrix.Rotation(math.pi, 4, "X"), 0.36, 2600, ("whiskers",)),
    "hen": lambda: small_animal("hen", "chicken", Matrix.Rotation(-math.pi / 2, 4, "Z"), 0.40, 2200),
    "pigeon": lambda: small_animal("pigeon", "pigeon", Matrix.Identity(4), 0.24, 1500),
}
for job in ONLY or JOBS:
    JOBS[job]()
