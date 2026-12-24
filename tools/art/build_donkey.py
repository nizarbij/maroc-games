"""Rigs and animates the scanned donkey, and loads it with baskets and sacks.

blender -b --factory-startup -P build_donkey.py -- <project> <donkey.glb> [--preview folder]
Clips: act (stands, looks around, flicks its ears), idle (the same, calmer), walk, run (trots aside).
The donkey is never hit: it moves away before the slipper arrives.
"""
import math
import pathlib
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_medina as bm

ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT, SCAN = map(pathlib.Path, ARGS[:2])
PREVIEW = pathlib.Path(ARGS[ARGS.index("--preview") + 1]) if "--preview" in ARGS else None
OUT = ROOT / "props/animals"
OUT.mkdir(parents=True, exist_ok=True)
TRIANGLES = 9000
FPS = 30


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = FPS
bpy.ops.import_scene.gltf(filepath=str(SCAN))
parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects:
    o.select_set(o in parts)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
donkey = bpy.context.object
donkey.name = "donkey"
# The scan looks along +x and stands a little askew. Turn it to face -y.
donkey.data.transform(Matrix.Rotation(math.radians(-90 - 9), 4, "Z") @ donkey.matrix_world)
donkey.parent = None
donkey.matrix_world = Matrix()
w = donkey.modifiers.new("w", "WELD")
w.merge_threshold = 0.0004
d = donkey.modifiers.new("d", "DECIMATE")
d.ratio = TRIANGLES / sum(len(p.vertices) - 2 for p in donkey.data.polygons)
for m in list(donkey.modifiers):
    bpy.ops.object.modifier_apply(modifier=m.name)
for o in list(bpy.context.scene.objects):
    if o is not donkey:
        bpy.data.objects.remove(o)
# Drop the scraps of floor that the scan left under the hooves.
mesh = bmesh.new()
mesh.from_mesh(donkey.data)
seen = set()
for v in mesh.verts:
    if v in seen:
        continue
    island, todo = {v}, [v]
    while todo:
        for e in todo.pop().link_edges:
            for q in e.verts:
                if q not in island:
                    island.add(q)
                    todo.append(q)
    seen |= island
    if len(island) < 200:
        for q in island:
            q.tag = True
bmesh.ops.delete(mesh, geom=[v for v in mesh.verts if v.tag], context="VERTS")
mesh.to_mesh(donkey.data)
mesh.free()
co = np.array([v.co for v in donkey.data.vertices])
barrel = co[(co[:, 2] > 0.6) & (co[:, 2] < 0.85)]
co -= [(barrel[:, 0].min() + barrel[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, co[:, 2].min()]
for v, c in zip(donkey.data.vertices, co):
    v.co = c
donkey.data.polygons.foreach_set("use_smooth", [True] * len(donkey.data.polygons))

# Feet: the four groups of points near the ground.
low = co[co[:, 2] < 0.22][:, :2]
feet = np.array([[low[:, 0].min(), low[:, 1].min()], [low[:, 0].max(), low[:, 1].min()], [low[:, 0].min(), low[:, 1].max()], [low[:, 0].max(), low[:, 1].max()]])
for _ in range(30):
    near = np.argmin(((low[:, None] - feet[None]) ** 2).sum(-1), 1)
    feet = np.array([low[near == k].mean(0) if (near == k).any() else feet[k] for k in range(4)])
order = np.argsort(feet[:, 1])
front, back = sorted(order[:2], key=lambda k: feet[k, 0]), sorted(order[2:], key=lambda k: feet[k, 0])
LEGS = {"FrontRight": feet[front[0]], "FrontLeft": feet[front[1]], "BackRight": feet[back[0]], "BackLeft": feet[back[1]]}
print("FEET", {k: v.round(2).tolist() for k, v in LEGS.items()})

arm = bpy.data.armatures.new("donkey_rig")
rig = bpy.data.objects.new("donkey_rig", arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")


def bone(name, head, tail, parent=None):
    b = arm.edit_bones.new(name)
    b.head, b.tail, b.roll = head, tail, 0
    if parent:
        b.parent = arm.edit_bones[parent]


top = co[co[:, 2].argmax()]
bone("Body", (0, 0.35, 0.78), (0, -0.2, 0.82))
bone("Neck", (0, -0.26, 0.86), (0.0, -0.42, 1.12), "Body")
bone("Head", (0.0, -0.42, 1.12), (0.0, -0.64, 1.02), "Neck")
bone("Ears", (0.0, -0.42, 1.24), (0.0, -0.42, 1.48), "Head")
bone("Tail", (0, 0.62, 0.86), (0, 0.66, 0.5), "Body")
for n, (x, y) in LEGS.items():
    hip_y = -0.27 if "Front" in n else 0.47
    hip = Vector((x * 0.9, hip_y, 0.68))
    foot = Vector((x, y, 0.0))
    knee = hip.lerp(foot, 0.5) + Vector((0, -0.02 if "Front" in n else 0.05, 0))
    bone(n, hip, knee, "Body")
    bone(n + "Low", knee, foot, n)
bpy.ops.object.mode_set(mode="OBJECT")

# Weights from where each point is, blended across the joints.
x, y, z = co.T
weights = {"Body": np.ones(len(co))}


def take(name, share):
    for k in weights:
        weights[k] = weights[k] * (1 - share)
    weights[name] = share.copy()


along = (-(y + 0.26)) * 0.53 + (z - 0.86) * 0.85
take("Neck", smooth(-0.03, 0.17, along) * (z > 0.7))
snout = (-(y + 0.42)) * 0.9 + (z - 1.12) * 0.25
take("Head", np.maximum(smooth(-0.08, 0.04, snout), smooth(1.12, 1.2, z)) * smooth(0.9, 1.0, z) * (y < -0.2))
take("Ears", smooth(1.27, 1.33, z))
take("Tail", smooth(0.60, 0.66, y) * smooth(0.28, 0.34, z) * smooth(0.9, 0.84, z) * (np.abs(x) < 0.09))
is_front = y < 0.12
for n, (fx, fy) in LEGS.items():
    front_leg = "Front" in n
    hip_y = -0.27 if front_leg else 0.47
    t = np.clip((0.68 - z) / 0.68, 0, 1)
    cx, cy = fx * 0.9 + (fx - fx * 0.9) * t, hip_y + (fy - hip_y) * t
    others = [((x - (gx * 0.9 + gx * 0.1 * t)) ** 2 + (y - ((-0.27 if "Front" in m else 0.47) + (gy - (-0.27 if "Front" in m else 0.47)) * t)) ** 2) for m, (gx, gy) in LEGS.items() if m != n]
    mine = (x - cx) ** 2 + (y - cy) ** 2
    nearest = (mine < np.min(others, axis=0)).astype(float)
    share = nearest * smooth(0.66, 0.46, z) * (np.sqrt(mine) < 0.3)
    take(n, share)
    take(n + "Low", nearest * smooth(0.38, 0.28, z))
for k, share in weights.items():
    g = donkey.vertex_groups.new(name=k)
    for i in np.nonzero(share > 0.004)[0]:
        g.add([int(i)], float(share[i]), "REPLACE")

# Fur colour from the scan, slightly lighter and drier.
img = next(i for i in bpy.data.images if i.size[0] > 0)
px = np.empty(len(img.pixels), dtype=np.float32)
img.pixels.foreach_get(px)
px = px.reshape(-1, 4)
px[:, :3] = np.clip(px[:, :3] ** 0.86 * np.array([1.12, 1.08, 1.04]), 0, 1)
img.pixels.foreach_set(px.ravel())
img.name = "donkey_fur"
img.pack()
mat = donkey.data.materials[0]
mat.name = "donkey_fur"
while len(donkey.data.materials) > 1:
    donkey.data.materials.pop()
for p in donkey.data.polygons:
    p.material_index = 0
b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Roughness"].default_value = 0.95
b.inputs["Metallic"].default_value = 0.0


# --- The load: a woven blanket, two hanging baskets, sacks on top ----------------

def back(yy):
    s = co[(np.abs(y - yy) < 0.05) & (np.abs(x) < 0.1)]
    return s[:, 2].max()


c = bm.Chunk()
rows = []
for j in range(8):
    yy = -0.12 + 0.52 * j / 7
    crest, row = back(yy) + 0.015, []
    for i in range(13):
        a = -1.0 + 2.0 * i / 12
        side = math.copysign(1, a) * min(abs(a) / 0.55, 1) ** 0.8 * 0.225
        drop = 0.0 if abs(a) < 0.12 else (abs(a) - 0.12) ** 1.7 * 0.52
        row.append(Vector((side * (1 + 0.12 * max(0, abs(a) - 0.6)), yy, crest - drop)))
    rows.append(row)
c.cloth(2, rows, turned=True)
size = bm.LIBRARY.size("wicker_basket_02")
for s in (-1, 1):
    c.thing("wicker_basket_02", (s * 0.375, 0.14, 0.50), 90, (1.75, 1.35, 1.7), True)
    for i in range(12):
        a, r = i * 2.4, 0.03 + 0.011 * i
        c.thing(("lemon", "food_pomegranate_01")[s > 0], (s * 0.375 + math.cos(a) * r * 0.8, 0.14 + math.sin(a) * r * 1.2, 0.80 + 0.05 * (i < 5)), i * 50, 1.15, True)
    for yy in (0.04, 0.24):
        points = [Vector((s * k[0], yy, k[1])) for k in ((0.0, back(yy) + 0.035), (0.13, back(yy) + 0.02), (0.24, 0.86), (0.33, 0.80))]
        for p, q in zip(points, points[1:]):
            for flip in (1, -1):
                quad = [p + Vector((0, 0.02, 0)), p - Vector((0, 0.02, 0)), q - Vector((0, 0.02, 0)), q + Vector((0, 0.02, 0))]
                c.poly("paint", quad[::flip], [(0, 0)] * 4, "5b4028")
c.thing("cement_bag", (0.03, 0.17, back(0.17) + 0.03), 88, (0.92, 0.85, 0.95), True)
c.thing("cardboard_box_01", (-0.02, 0.15, back(0.17) + 0.19), 6, 0.85, True)

keep_mesh, keep_rig = donkey, rig
colours = bm.bake_soft_shadow(c)
me = bpy.data.meshes.new("load")
me.from_pydata(c.verts, [], c.faces)
names = sorted(set(c.mats))
for n in names:
    me.materials.append(bpy.data.materials.new(n))
uv = me.uv_layers.new(name="UVMap")
col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
corners = []
for poly, m, uvs, cols in zip(me.polygons, c.mats, c.uvs, colours):
    poly.material_index = names.index(m)
    poly.use_smooth = poly.index in c.normals
    for k, loop in enumerate(poly.loop_indices):
        uv.data[loop].uv = uvs[k]
        col.data[loop].color = cols[k]
me.update()
for poly in me.polygons:
    corners += c.normals.get(poly.index) or [poly.normal.copy()] * poly.loop_total
me.normals_split_custom_set(corners)
load = bpy.data.objects.new("load", me)
bpy.context.scene.collection.objects.link(load)
load.vertex_groups.new(name="Body").add(list(range(len(me.vertices))), 1.0, "REPLACE")
for o in (donkey, load):
    o.parent = rig
    o.modifiers.new("rig", "ARMATURE").object = rig


# --- Clips ------------------------------------------------------------------------

def clip(name, seconds, pose):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data_create().action = action
    count = int(seconds * FPS)
    for i in range(0, count + 1):
        turns, lift = pose(2 * math.pi * i / count)
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
            q = Quaternion()
            for axis, degrees in turns.get(pb.name, ()):
                rest = pb.bone.matrix_local.to_quaternion()
                q = (rest.inverted() @ Quaternion(Vector(axis), math.radians(degrees)) @ rest) @ q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i + 1)
        root = rig.pose.bones["Body"]
        root.location = root.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, lift))
        root.keyframe_insert("location", frame=i + 1)


XX, YY, ZZ = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def flick(p, at, width):
    d = (p - at + math.pi) % (2 * math.pi) - math.pi
    return math.exp(-(d / width) ** 2)


def standing(gaze):
    def pose(p):
        return {
            "Neck": [(XX, -4 + 7 * math.sin(p) * gaze), (ZZ, 13 * gaze * math.sin(p + 0.6))],
            "Head": [(XX, 6 * math.sin(p * 2 + 1) * gaze), (ZZ, 12 * gaze * math.sin(p + 0.3))],
            "Ears": [(XX, 24 * flick(p, 1.2, 0.18) - 18 * flick(p, 3.6, 0.2)), (YY, 14 * flick(p, 4.4, 0.16))],
            "Tail": [(YY, 26 * math.sin(p * 3) * (0.35 + gaze * 0.65))],
            "Body": [(XX, 0.6 * math.sin(p))],
        }, -0.004 + 0.004 * math.sin(p * 2)
    return pose


def trot(p):
    turns = {"Neck": [(XX, 5 * math.sin(2 * p))], "Head": [(XX, -5 * math.sin(2 * p))], "Ears": [(XX, -20 + 6 * math.sin(2 * p))],
             "Tail": [(XX, -20 + 10 * math.sin(2 * p))], "Body": [(YY, 1.5 * math.sin(p))]}
    for n, shift in (("FrontLeft", 0), ("BackRight", 0), ("FrontRight", math.pi), ("BackLeft", math.pi)):
        s = math.sin(p + shift)
        # The leg folds while it swings forwards, and is straight while it carries.
        bend = max(0.0, -math.cos(p + shift))
        turns[n] = [(XX, 24 * s)]
        turns[n + "Low"] = [(XX, (38 if "Front" in n else 26) * bend)]
    return turns, 0.025 * abs(math.sin(p))


def walk(p):
    """Four beats, like a real donkey under a load: each hoof stays on the ground two thirds of the time."""
    turns = {"Neck": [(XX, 4 + 4 * math.sin(2 * p))], "Head": [(XX, -3 * math.sin(2 * p + 0.5))], "Ears": [(XX, 5 * math.sin(2 * p + 1))],
             "Tail": [(YY, 9 * math.sin(p))], "Body": [(YY, 1.4 * math.sin(p))]}
    for n, start in (("BackLeft", 0.0), ("FrontLeft", 0.25), ("BackRight", 0.5), ("FrontRight", 0.75)):
        t = (p / (2 * math.pi) + start) % 1.0
        if t < 0.65:
            swing, bend = -21 + 42 * t / 0.65, 0.0
        else:
            k = (t - 0.65) / 0.35
            swing, bend = 21 * math.cos(math.pi * k), math.sin(math.pi * k)
        turns[n] = [(XX, swing - (12 if "Front" in n else 5) * bend)]
        turns[n + "Low"] = [(XX, (46 if "Front" in n else 34) * bend)]
    return turns, 0.008 * math.sin(2 * p)


clip("act", 5.0, standing(1.0))
clip("walk", 0.85, walk)
clip("idle", 4.0, standing(0.45))
clip("run", 0.6, trot)
print("BUILT donkey:", sum(len(p.vertices) - 2 for o in (donkey, load) for p in o.data.polygons), "triangles")

if PREVIEW:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 480, 460
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.65, 0.72, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3.2, (0.8, 0.2, -0.6)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(sun)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, (name, t, at) in enumerate((("walk", 0.1, (-3.0, 0, 1.0)), ("walk", 0.45, (-3.0, 0, 1.0)), ("walk", 0.75, (-3.0, 0, 1.0)), ("act", 0.6, (2.8, -0.6, 1.2)), ("run", 0.25, (-3.0, 0, 1.0)), ("run", 0.7, (-2.2, 2.0, 1.6)))):
        a = bpy.data.actions[name]
        rig.animation_data.action = a
        rig.animation_data.action_slot = a.slots[0]
        sc.frame_set(int(1 + (a.frame_range[1] - 1) * t))
        cam.location = at
        cam.rotation_euler = (Vector((0, 0, 0.75)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(PREVIEW / f"donkey_{i}.png")
        bpy.ops.render.render(write_still=True)
    for o in (sun, cam):
        bpy.data.objects.remove(o)

ad = rig.animation_data
ad.action = None
for a in list(bpy.data.actions):
    t = ad.nla_tracks.new()
    t.name = a.name
    t.strips.new(a.name, 1, a)
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix()
bpy.ops.export_scene.gltf(filepath=str(OUT / "donkey.glb"), export_format="GLB", export_yup=True, export_animation_mode="NLA_TRACKS",
                          export_optimize_animation_size=True, export_vertex_color="ACTIVE")
