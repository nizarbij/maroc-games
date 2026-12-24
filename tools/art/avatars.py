"""Realistic bodies and heads from the Microsoft Rocketbox library (MIT licence), put on the
skeleton names used by motion.py, so that every clip and every prop of the game fits them.

Folder layout: <avatars>/<name>/<name>.fbx and its .tga textures, as in the library.
Characters face -y, their left hand is at +x, z is up, metres.
"""
import colorsys

import bpy
import numpy as np
from mathutils import Matrix, Vector

import motion as mo

JOINTS = {"Pelvis": "Hips", "Spine": "LowerBack", "Spine1": "Spine", "Spine2": "Spine1", "Neck": "Neck", "Head": "Head"}
for side, l in (("Left", "L"), ("Right", "R")):
    JOINTS |= {f"{l} Clavicle": side + "Shoulder", f"{l} UpperArm": side + "Arm", f"{l} Forearm": side + "ForeArm", f"{l} Hand": side + "Hand",
               f"{l} Thigh": side + "UpLeg", f"{l} Calf": side + "Leg", f"{l} Foot": side + "Foot", f"{l} Toe0": side + "ToeBase"}
PARENTS = {"Hips": None, "LowerBack": "Hips", "Spine": "LowerBack", "Spine1": "Spine", "Neck": "Spine1", "Head": "Neck"}
for side in ("Left", "Right"):
    PARENTS |= {side + "Shoulder": "Spine1", side + "Arm": side + "Shoulder", side + "ForeArm": side + "Arm", side + "Hand": side + "ForeArm",
                side + "UpLeg": "Hips", side + "Leg": side + "UpLeg", side + "Foot": side + "Leg", side + "ToeBase": side + "Foot"}
# The recordings put the hips above the hip joints, by this share of the length of a leg.
HIPS_UP = 1.858 / 15.26


def load(folder, name):
    """(mesh object in metres, joints, texture folder). Weights already carry our bone names."""
    before = set(bpy.data.objects)
    where = folder / name
    bpy.ops.import_scene.fbx(filepath=str(next(where.glob("*.fbx"))))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    mesh = next(o for o in new if o.type == "MESH")
    joints, owner = {}, {}
    for b in arm.data.bones:
        short = b.name.split(" ", 1)[-1]
        k = b
        while k and k.name.split(" ", 1)[-1] not in JOINTS:
            k = k.parent
        owner[b.name] = JOINTS[k.name.split(" ", 1)[-1]] if k else "Hips"
        if short in JOINTS:
            joints[JOINTS[short]] = arm.matrix_world @ b.head_local
    mesh.data.transform(mesh.matrix_world)
    mesh.parent = None
    mesh.matrix_world = Matrix()
    mesh.modifiers.clear()
    names = {g.index: owner.get(g.name, "Hips") for g in mesh.vertex_groups}
    weights = [{} for _ in mesh.data.vertices]
    for v in mesh.data.vertices:
        for g in v.groups:
            n = names[g.group]
            weights[v.index][n] = weights[v.index].get(n, 0.0) + g.weight
    mesh.vertex_groups.clear()
    groups = {n: mesh.vertex_groups.new(name=n) for n in PARENTS}
    for i, w in enumerate(weights):
        whole = sum(w.values()) or 1.0
        for n, x in w.items():
            if x / whole > 0.01:
                groups[n].add([i], x / whole, "REPLACE")
    for o in new:
        if o is not mesh:
            bpy.data.objects.remove(o)
    leg = (joints["LeftUpLeg"] - joints["LeftLeg"]).length + (joints["LeftLeg"] - joints["LeftFoot"]).length
    joints["Hips"] = Vector((0, joints["LeftUpLeg"].y, joints["LeftUpLeg"].z + HIPS_UP * leg))
    return mesh, joints, where


def resize(mesh, joints, factor):
    mesh.data.transform(Matrix.Scale(factor, 4))
    for n in joints:
        joints[n] = joints[n] * factor


def armature(joints, meshes):
    """A skeleton with our names, each bone towards the next joint."""
    data = bpy.data.armatures.new("rig")
    rig = bpy.data.objects.new("rig", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    towards = {"Hips": "LowerBack", "LowerBack": "Spine", "Spine": "Spine1", "Spine1": "Neck", "Neck": "Head"}
    for s in ("Left", "Right"):
        towards |= {s + "Shoulder": s + "Arm", s + "Arm": s + "ForeArm", s + "ForeArm": s + "Hand", s + "UpLeg": s + "Leg", s + "Leg": s + "Foot", s + "Foot": s + "ToeBase"}
    top = max(v.co.z for m in meshes for v in m.data.vertices)
    for n, parent in PARENTS.items():
        b = data.edit_bones.new(n)
        b.head = joints[n]
        if n in towards:
            b.tail = joints[towards[n]]
        elif n == "Head":
            b.tail = (joints[n].x, joints[n].y, top)
        elif n.endswith("Hand"):
            along = (joints[n] - joints[n.replace("Hand", "ForeArm")]).normalized()
            b.tail = joints[n] + along * 0.17 * top / 1.8
        else:
            b.tail = joints[n] + Vector((0, -0.07, 0))
        if (b.tail - b.head).length < 0.01:
            b.tail = b.head + Vector((0, 0, 0.05))
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for m in meshes:
        m.parent = rig
        m.modifiers.new("rig", "ARMATURE").object = rig
    return rig


def keep(mesh, parts):
    """Keeps only the faces of some materials: "head", "body", "opacity"."""
    import bmesh
    wanted = {i for i, m in enumerate(mesh.data.materials) if any(m.name.split(".")[0].endswith("_" + p) for p in parts)}
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in wanted], context="FACES")
    bm.to_mesh(mesh.data)
    bm.free()


def read(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)


def write(name, px, colour=True):
    im = bpy.data.images.new(name, px.shape[1], px.shape[0], alpha=True)
    if not colour:
        im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(px.astype(np.float32).ravel())
    im.pack()
    return im


def painted(mesh, material_index, wanted, size):
    """Which texels belong to the faces chosen by `wanted(polygon)`."""
    out = np.zeros((size, size), dtype=bool)
    uv = mesh.data.uv_layers.active.data
    for p in mesh.data.polygons:
        if p.material_index != material_index or not wanted(p):
            continue
        c = [np.array(uv[l].uv) % 1.0001 * size for l in p.loop_indices]
        for k in range(1, len(c) - 1):
            a, b, d = c[0], c[k], c[k + 1]
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), d)).astype(int) - 1
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), d)).astype(int) + 1
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(size, x1), min(size, y1)
            y, x = np.mgrid[y0:y1, x0:x1]
            edge = lambda p, q: (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])
            e = edge(a, b), edge(b, d), edge(d, a)
            m = size * 0.6
            out[y0:y1, x0:x1] |= ((e[0] >= -m / 20) & (e[1] >= -m / 20) & (e[2] >= -m / 20)) | ((e[0] <= m / 20) & (e[1] <= m / 20) & (e[2] <= m / 20))
    return out


def dye(px, where, hue, width, colour, least=0.18):
    """Gives a new colour to the cloth of one hue. The folds and the weave stay."""
    r, g, b = (px[..., i] for i in range(3))
    high, low = px[..., :3].max(-1), px[..., :3].min(-1)
    span = np.maximum(high - low, 1e-5)
    h = np.where(high == r, ((g - b) / span) % 6, np.where(high == g, (b - r) / span + 2, (r - g) / span + 4)) / 6
    off = np.abs((h - (hue or 0) + 0.5) % 1 - 0.5)
    m = np.clip((width - off) / max(width * 0.3, 1e-3), 0, 1) * np.clip((span / np.maximum(high, 1e-5) - least) / 0.12, 0, 1) * where
    if hue is None:
        # White or grey cloth: bright, and without a colour of its own.
        m = np.clip((0.22 - span / np.maximum(high, 1e-5)) / 0.08, 0, 1) * np.clip((high - 0.30) / 0.15, 0, 1) * where
    light = (px[..., :3] @ np.array((0.30, 0.50, 0.20)))
    usual = np.median(light[m > 0.5]) if (m > 0.5).any() else 0.4
    goal = np.clip(np.array(colour) * (light / max(usual, 1e-3))[..., None] ** 0.85, 0, 1)
    px[..., :3] = px[..., :3] * (1 - m[..., None]) + goal * m[..., None]


def dress(mesh, where, tone=(1, 1, 1), dyes=(), hands=None, size=2048):
    """Makes the materials. `tone` tans the skin; `hands` is the colour that bare skin of the
    body must take, when the head comes from somebody else. Returns the mean colour of the face."""
    face = None
    order = sorted(range(len(mesh.data.materials)), key=lambda i: "_head" not in mesh.data.materials[i].name)
    made = {}
    for i in order:
        kind = mesh.data.materials[i].name.split(".")[0].split("_")[-1]
        found = next(where.glob(f"*_{kind}_color.tga"), None)
        if found is None:
            continue
        px = read(found)
        n = px.shape[0]
        if kind == "head":
            groups = {g.index: g.name for g in mesh.vertex_groups}
            px[..., :3] = np.clip(px[..., :3] * np.array(tone), 0, 1)
            middle = [v for v in mesh.data.vertices if v.co.y < np.percentile([w.co.y for w in mesh.data.vertices], 12)]
            ids = {v.index for v in middle}
            m = painted(mesh, i, lambda p: all(v in ids for v in p.vertices), n)
            face = np.median(px[m][:, :3], axis=0) if m.any() else np.array((0.6, 0.42, 0.32))
        elif kind == "body":
            named = {g.index: g.name for g in mesh.vertex_groups}
            main = [max(v.groups, key=lambda g: g.weight).group if v.groups else -1 for v in mesh.data.vertices]
            hand = painted(mesh, i, lambda p: all(named.get(main[v], "").endswith("Hand") for v in p.vertices), n)
            skin = np.median(px[hand][:, :3], axis=0) if hand.any() else np.array((0.6, 0.42, 0.32))
            # Bare arms and necks have the hue of the hands.
            tint = px[..., :3] / np.maximum(px[..., :3].sum(-1, keepdims=True), 1e-3)
            near = np.linalg.norm(tint - skin / skin.sum(), axis=-1) < 0.035
            light = px[..., :3].sum(-1) / skin.sum()
            limbs = painted(mesh, i, lambda p: any(named.get(main[v], "").endswith(("ForeArm", "Arm", "Neck", "Hand")) for v in p.vertices), n)
            m = hand | (near & limbs & (light > 0.45) & (light < 1.7))
            change = np.clip(np.array(hands) / np.maximum(skin, 0.02), 0.3, 2.5) if hands is not None else np.array(tone)
            for args in dyes:
                dye(px, ~m, *args[:4])
            px[..., :3] = np.where(m[..., None], np.clip(px[..., :3] * change, 0, 1), px[..., :3])
        else:
            px[..., :3] = np.clip(px[..., :3] * np.array(tone) ** 1.5, 0, 1)
        if kind in ("head", "opacity"):
            for args in dyes:
                if len(args) > 4 and args[4]:
                    # Never the eyes and the teeth.
                    top, front = max(v.co.z for v in mesh.data.vertices), min(v.co.y for v in mesh.data.vertices)
                    look = {v.index for v in mesh.data.vertices if abs(v.co.x) < 0.058 and top - 0.21 < v.co.z < top - 0.055 and v.co.y < front + 0.085}
                    eyes = painted(mesh, i, lambda p: all(v in look for v in p.vertices), n) if kind == "head" else np.zeros(px.shape[:2], dtype=bool)
                    dye(px, ~eyes, *args[:4])
        bumps = next(where.glob(f"*_{kind}_normal.tga"), None)
        cut = kind == "opacity"
        if not cut:
            px[..., 3] = 1
        im = write(f"rb_{kind}", px)
        nm = write(f"rb_{kind}_normal", read(bumps), False) if bumps else None
        if size < n:
            for q in (im, nm):
                if q:
                    q.scale(size, size)
        made[i] = surface(("hair_" if cut else "skin_" if kind == "head" else "suit_") + "rb", im, nm, cut, 0.55 if kind == "head" else 0.85)
    for i, m in made.items():
        mesh.data.materials[i] = m
    return face


def surface(name, picture, bumps, cutout, roughness):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = roughness
    t = nodes.new("ShaderNodeTexImage")
    t.image = picture
    links.new(t.outputs["Color"], b.inputs["Base Color"])
    if cutout:
        r = nodes.new("ShaderNodeMath")
        r.operation = "ROUND"
        links.new(t.outputs["Alpha"], r.inputs[0])
        links.new(r.outputs[0], b.inputs["Alpha"])
    if bumps:
        t, n = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
        t.image = bumps
        links.new(t.outputs["Color"], n.inputs["Color"])
        links.new(n.outputs["Normal"], b.inputs["Normal"])
    m.use_backface_culling = not cutout
    return m


def head_for(rig, folder, name, tone, dyes=()):
    """The head of somebody on one of our own bodies. Returns (object, colour of the face)."""
    mesh, joints, where = load(folder, name)
    keep(mesh, ("head", "opacity"))
    b = rig.data.bones
    mesh.data.transform(Matrix.Translation(b["Neck"].head_local - joints["Neck"]))
    for old, new in (("LeftShoulder", "Spine1"), ("RightShoulder", "Spine1"), ("LeftArm", "Spine1"), ("RightArm", "Spine1"), ("Spine", "Spine1")):
        a, c = mesh.vertex_groups[old].index, mesh.vertex_groups[new]
        for v in mesh.data.vertices:
            for g in v.groups:
                if g.group == a and g.weight > 0:
                    c.add([v.index], g.weight, "ADD")
        mesh.vertex_groups.remove(mesh.vertex_groups[old])
    face = dress(mesh, where, tone, dyes)
    mesh.parent = rig
    mesh.modifiers.new("rig", "ARMATURE").object = rig
    return mesh, face


def in_slippers(mesh, joints):
    """Shrinks the shoes to feet in white socks, to put slippers over them."""
    for s in ("Left", "Right"):
        a, t = joints[s + "Foot"], joints[s + "ToeBase"]
        ids = {mesh.vertex_groups[s + "Foot"].index, mesh.vertex_groups[s + "ToeBase"].index}
        way = Vector((t.x - a.x, t.y - a.y, 0)).normalized()
        middle = Vector((a.x, a.y, 0)) + way * 0.07
        for v in mesh.data.vertices:
            w = sum(g.weight for g in v.groups if g.group in ids)
            if w > 0.3 and v.co.z < a.z + 0.02:
                d = Vector((v.co.x, v.co.y, 0)) - middle
                along = d.dot(way)
                across = d - way * along
                goal = middle + way * along * 0.80 + across * 0.70
                k = min(1.0, w) * min(1.0, max(0.0, (a.z + 0.02 - v.co.z) / 0.05))
                v.co.x += (goal.x - v.co.x) * k
                v.co.y += (goal.y - v.co.y) * k
                v.co.z += (0.012 + v.co.z * 0.75 - v.co.z) * k
