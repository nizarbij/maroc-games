"""Builds realistic, rigged and animated people, one .glb each.

BLENDER_USER_RESOURCES=<folder with the MPFB extension installed>
blender -b -P build_people.py -- <project> <MakeHuman data> <CMU .bvh folder> [name ...] [--preview folder] [--scans Poly Haven folder] [--avatars Rocketbox folder]

Faces, and people in modern clothes: Microsoft Rocketbox (MIT). Djellabas, jabador and their bodies: MakeHuman (CC0). Motion: CMU motion capture (free to use).
Slide and throw are hand-posed, because nobody recorded them.
"""
import math
import pathlib
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import avatars
import crowd
import football_kit
import motion as mo

ARGS = sys.argv[sys.argv.index("--") + 1:]
PREVIEW = pathlib.Path(ARGS[ARGS.index("--preview") + 1]) if "--preview" in ARGS else None
if PREVIEW:
    del ARGS[ARGS.index("--preview"):ARGS.index("--preview") + 2]
SCANS = pathlib.Path(ARGS[ARGS.index("--scans") + 1]) if "--scans" in ARGS else None
if SCANS:
    del ARGS[ARGS.index("--scans"):ARGS.index("--scans") + 2]
AVATARS = pathlib.Path(ARGS[ARGS.index("--avatars") + 1]) if "--avatars" in ARGS else None
if AVATARS:
    del ARGS[ARGS.index("--avatars"):ARGS.index("--avatars") + 2]
ROOT, DATA, MOCAP = map(pathlib.Path, ARGS[:3])
ONLY = [a for a in ARGS[3:] if a != "--close"]
OUT = ROOT / "characters/people"
OUT.mkdir(parents=True, exist_ok=True)

TAN, OLIVE, BROWN = (0.90, 0.78, 0.68), (0.84, 0.70, 0.58), (0.74, 0.58, 0.46)

# clothes: folder -> optional colour change of its light areas
PEOPLE = {
    "simo": dict(age=0.42, muscle=0.6, weight=0.42, height=0.58, skin="young_caucasian_male", tone=(0.93, 0.86, 0.78), hair=None, clothes={}, face="Male_Adult_08",
                 jabador=((0.80, 0.76, 0.66), (0.74, 0.58, 0.34), 0.15), selham=((0.80, 0.67, 0.48), (0.56, 0.45, 0.30)), clips="player"),
    "simo_jabador": dict(age=0.42, muscle=0.6, weight=0.42, height=0.58, skin="young_caucasian_male", tone=(0.93, 0.86, 0.78), hair=None, clothes={}, face="Male_Adult_08", jabador=((0.012, 0.012, 0.014), (0.80, 0.64, 0.36), 0.0), clips="player"),
    # The two at the card table of the fourth round.
    "simo_cards": dict(age=0.42, muscle=0.6, weight=0.42, height=0.58, skin="young_caucasian_male", tone=(0.93, 0.86, 0.78), hair=None, clothes={}, face="Male_Adult_08", jabador=((0.012, 0.012, 0.014), (0.80, 0.64, 0.36), 0.0), clips="player", cards=True),
    "haj_cards": dict(face="Male_Adult_05", age=0.8, muscle=0.4, weight=0.6, height=0.45, skin="old_caucasian_male", tone=(0.86, 0.78, 0.70), hair=None, cap=(0.92, 0.90, 0.85), clothes={"shoes04": ("leather", (0.84, 0.80, 0.70))},
                      robe=((0.80, 0.76, 0.66), (0.46, 0.36, 0.22)), clips="player", cards=True),
    # The other player of the sixth round, draughts in the riad: a striped djellaba and a fez.
    "driss_cards": dict(face="Male_Adult_13", age=0.72, muscle=0.45, weight=0.58, height=0.48, skin="middleage_caucasian_male", tone=(0.88, 0.78, 0.68), hair=None, cap=(0.50, 0.37, 0.25), fez=True, clothes={"shoes04": ("leather", (0.50, 0.24, 0.12))},
                        robe=((0.82, 0.72, 0.58), (0.44, 0.22, 0.13)), clips="player", cards=True),
    # The three who kneel around the stickers of the fifth round.
    "simo_floor": dict(age=0.42, muscle=0.6, weight=0.42, height=0.58, skin="young_caucasian_male", tone=(0.93, 0.86, 0.78), hair=None, clothes={}, face="Male_Adult_08", jabador=((0.012, 0.012, 0.014), (0.80, 0.64, 0.36), 0.0), clips="player", cards=True, floor=True),
    "hamza_floor": dict(avatar="Male_Adult_17", tone=(1, 0.97, 0.93), clips="player", cards=True, floor=True),
    "yassine_floor": dict(avatar="Male_Child_02", tone=(1.35, 1.2, 1.08), dye=[], size=1.0, clips="player", cards=True, floor=True),
    # The grocer: blue T-shirt, grey hair, behind his counter.
    "grocer": dict(avatar="Male_Adult_06", face="Male_Adult_03", tone=(0.86, 0.80, 0.70), dye=[(0.985, 0.045, (0.36, 0.56, 0.68), 0.55)], clips="player"),
    # The other player of the second round.
    "hamza": dict(avatar="Male_Adult_17", tone=(1, 0.97, 0.93), clips="player", tops=True),
    # The third round: two in the red shirt, two in the white one.
    "simo_kit": dict(age=0.42, muscle=0.6, weight=0.42, height=0.58, skin="young_caucasian_male", tone=(0.93, 0.86, 0.78), hair=None, clothes={"shoes02": ("leather", (0.74, 0.07, 0.06))}, face="Male_Adult_08", kit="home", clips="player"),
    "hamza_kit": dict(age=0.40, muscle=0.55, weight=0.40, height=0.55, skin="young_caucasian_male", tone=(1, 0.97, 0.93), hair=None, clothes={"shoes02": ("leather", (0.10, 0.10, 0.11))}, face="Male_Adult_17", kit="home", clips="player"),
    "mehdi_kit": dict(age=0.42, muscle=0.62, weight=0.46, height=0.60, skin="young_caucasian_male", tone=(0.98, 0.94, 0.90), hair=None, clothes={"shoes02": ("leather", (0.92, 0.90, 0.86))}, face="Male_Adult_07", kit="away", clips="player"),
    "anas_kit": dict(age=0.40, muscle=0.5, weight=0.44, height=0.54, skin="young_caucasian_male", tone=(0.86, 0.76, 0.66), hair=None, clothes={"shoes02": ("leather", (0.85, 0.45, 0.08))}, face="Male_Adult_02", kit="away", clips="player"),
    "quarrel_a": dict(avatar="Male_Adult_13", tone=(0.92, 0.84, 0.76), clips=[("18_10", 7.0)]),
    "quarrel_b": dict(avatar="Male_Adult_11", tone=(0.86, 0.76, 0.66), clips=[("19_10", 7.0)]),
    "seller": dict(avatar="Wood_Male_01", tone=(1, 1, 1), clips="shout"),
    "elder": dict(face="Male_Adult_03", age=0.86, muscle=0.4, weight=0.55, height=0.42, skin="old_caucasian_male", tone=(0.88, 0.80, 0.72), hair=None, cap=(0.85, 0.83, 0.78), clothes={"shoes04": ("leather", (0.80, 0.62, 0.18))},
                  robe=((0.62, 0.52, 0.38), (0.36, 0.27, 0.18)), clips=[("18_08", 7.0)]),
    "gossip": dict(face="Medical_Male_03", age=0.72, muscle=0.45, weight=0.7, height=0.5, skin="middleage_caucasian_male", tone=(0.88, 0.80, 0.72), hair=None, cap=(0.33, 0.07, 0.07), clothes={"shoes04": ("leather", (0.84, 0.64, 0.16))},
                   robe=((0.86, 0.84, 0.78), (0.55, 0.58, 0.62)), clips=[("19_08", 7.0)]),
    "porter": dict(avatar="Delivery_Male_01", tone=(1, 1, 1), clips="pull"),
    "sweeper": dict(avatar="Male_Adult_20", tone=(0.88, 0.78, 0.68), clips="sweep"),
    # The crowd. "act" is what they do in the way; everybody can also walk, stand and run.
    "lady_a": dict(avatar="Female_Adult_06", tone=(0.96, 0.92, 0.86), dye=[(0.13, 0.09, (0.42, 0.12, 0.24), 0.18)], props=["basket"], clips="walk"),
    "lady_b": dict(avatar="Female_Adult_06", tone=(0.96, 0.92, 0.86), clips=[("18_08", 7.0)]),
    "lady_c": dict(avatar="Female_Adult_10", tone=(1, 1, 1), clips="walk"),
    # Not every Moroccan wears a djellaba or a scarf: these women dress as most do in town.
    "woman_a": dict(avatar="Female_Adult_14", tone=(0.93, 0.84, 0.75), clips=[("18_08", 7.0)]),
    "woman_b": dict(avatar="Female_Adult_05", tone=(0.92, 0.82, 0.72), dye=[(0.97, 0.07, (0.08, 0.34, 0.38), 0.08)], clips="clap"),
    "woman_c": dict(avatar="Female_Adult_08", tone=(0.92, 0.82, 0.72), clips="walk"),
    "walker": dict(avatar="Male_Adult_07", tone=(1, 1, 1), clips=[("18_08", 7.0)]),
    # Back from the market, with full bags.
    "shopper_a": dict(avatar="Female_Adult_06", tone=(0.93, 0.86, 0.78), dye=[(0.13, 0.09, (0.10, 0.34, 0.36), 0.18), (None, 0, (0.80, 0.50, 0.46), 0, True)], props=["bag_right_plaid", "bag_left_blue"], clips="bags"),
    "shopper_b": dict(avatar="Male_Adult_03", tone=(0.90, 0.80, 0.70), props=["bag_right_straw", "bag_left_blue"], clips="bags"),
    "shopper_c": dict(face="Male_Adult_13", age=0.72, muscle=0.45, weight=0.6, height=0.48, skin="middleage_caucasian_male", tone=(0.86, 0.76, 0.66), hair=None, cap=(0.20, 0.22, 0.24), clothes={"shoes04": ("leather", (0.72, 0.52, 0.16))},
                      robe=((0.72, 0.68, 0.60), (0.50, 0.44, 0.36)), props=["bag_right_plaid", "bag_left_plaid"], clips="bags"),
    "shopper_d": dict(avatar="Female_Adult_05", tone=(0.94, 0.86, 0.78), props=["bag_right_cream"], clips="bags"),
    "sackman": dict(avatar="Construction_Male_02", tone=(0.84, 0.72, 0.62), props=["sack"], clips="carry_shoulder"),
    # Two more neighbours who talk with their hands.
    "chat_a": dict(avatar="Female_Adult_06", tone=(0.90, 0.80, 0.70), dye=[(0.13, 0.09, (0.46, 0.20, 0.30), 0.18), (None, 0, (0.36, 0.42, 0.56), 0, True)], clips=[("19_08", 7.0)]),
    "chat_b": dict(face="Male_Adult_14", age=0.7, muscle=0.5, weight=0.6, height=0.5, skin="middleage_caucasian_male", tone=(0.86, 0.76, 0.66), hair=None, cap=(0.86, 0.84, 0.78), clothes={"shoes04": ("leather", (0.80, 0.62, 0.18))},
                   robe=((0.20, 0.30, 0.24), (0.14, 0.22, 0.17)), clips=[("18_08", 7.0)]),
    "youth": dict(avatar="Male_Adult_18", tone=(1, 1, 1), props=["phone_low"], clips="texting"),
    "haj": dict(face="Male_Adult_05", age=0.8, muscle=0.4, weight=0.6, height=0.45, skin="old_caucasian_male", tone=(0.86, 0.78, 0.70), hair=None, cap=(0.92, 0.90, 0.85), clothes={"shoes04": ("leather", (0.84, 0.80, 0.70))},
                robe=((0.30, 0.36, 0.44), (0.20, 0.24, 0.30)), clips="walk"),
    "tourist": dict(avatar="Male_Adult_16", tone=(1, 1, 1), props=["camera", "backpack"], clips="photo"),
    "tourist_b": dict(avatar="Female_Adult_08", tone=(1, 1, 1), props=["camera_neck", "backpack_red"], clips="listen"),
    "tourist_c": dict(avatar="Male_Adult_05", tone=(1, 1, 1), props=["camera_neck", "sun_hat"], clips="listen"),
    "tourist_d": dict(avatar="Female_Adult_14", tone=(1, 1, 1), props=["camera"], clips="photo"),
    "selfie": dict(avatar="Female_Adult_13", tone=(1, 1, 1), props=["phone"], clips="selfie"),
    # In his best clothes: white djellaba with braid, red tarbouche, yellow babouches.
    "guide": dict(face="Male_Adult_02", age=0.6, muscle=0.5, weight=0.5, height=0.55, skin="middleage_caucasian_male", tone=(0.88, 0.76, 0.65), hair=None, clothes={"shoes04": ("leather", (0.86, 0.64, 0.12))},
                  robe=((0.88, 0.85, 0.77), (0.83, 0.79, 0.70), (0.66, 0.50, 0.20)), props=["tarbouche"], clips="explain"),
    "rugman": dict(avatar="Male_Adult_14", tone=(0.88, 0.80, 0.72), cap=(0.55, 0.10, 0.10), props=["rug"], clips="offer"),
    "donkeyman": dict(face="Delivery_Male_01", age=0.7, muscle=0.55, weight=0.45, height=0.45, skin="old_caucasian_male", tone=(1, 1, 1), hair=None, clothes={"shoes02": None},
                      robe=((0.45, 0.36, 0.26), (0.30, 0.22, 0.15)), props=["stick"], clips="lead"),
    "guerrab": dict(face="Male_Adult_15", age=0.66, muscle=0.5, weight=0.5, height=0.5, skin="middleage_caucasian_male", tone=(1, 1, 1), hair=None, clothes={"shoes04": None},
                    robe=((0.66, 0.07, 0.07), (0.66, 0.07, 0.07), (0.86, 0.70, 0.25)), props=["water_hat", "cups", "bell"], clips="ring"),
    "breadman": dict(avatar="Male_Adult_06", tone=(0.90, 0.80, 0.70), props=["bread_board"], clips="carry_head"),
    "tanner": dict(avatar="Gardener_Male_01", tone=(0.90, 0.80, 0.70), props=["hides"], clips="carry_shoulder"),
    "kid_a": dict(avatar="Male_Child_01", tone=(0.92, 0.84, 0.76), dye=[(0.58, 0.14, (0.62, 0.10, 0.08), 0.42)], size=1.0, clips="kick"),
    "kid_b": dict(avatar="Male_Child_02", tone=(1.55, 1.38, 1.25), dye=[], size=1.0, clips="kick"),
    # The children around the circle of the second round. They only watch.
    "kid_c": dict(avatar="Female_Child_01", tone=(0.74, 0.60, 0.50), dye=[(0.83, 0.10, (0.80, 0.14, 0.34), 0.18)], size=0.8, clips="look"),
    "kid_d": dict(avatar="Male_Child_02", tone=(1.25, 1.12, 1.0), dye=[], size=0.96, clips="squat"),
    "kid_e": dict(avatar="Female_Child_01", tone=(0.70, 0.55, 0.46), dye=[(0.83, 0.10, (0.86, 0.62, 0.08), 0.18)], size=1.0, clips="clap"),
    "kid_f": dict(avatar="Male_Child_01", tone=(0.90, 0.80, 0.70), dye=[(0.58, 0.14, (0.07, 0.42, 0.20), 0.42)], size=0.84, clips="top"),
    "kid_g": dict(avatar="Female_Child_02", tone=(1, 1, 1), dye=[], size=0.98, clips="look"),
    "kid_h": dict(avatar="Male_Child_01", tone=(0.86, 0.74, 0.64), dye=[(0.58, 0.14, (0.36, 0.38, 0.42), 0.42)], size=1.04, clips="knees"),
    "kid_i": dict(avatar="Male_Child_01", tone=(0.94, 0.86, 0.78), dye=[], size=0.88, clips="squat"),
    "kid_j": dict(avatar="Female_Child_01", tone=(0.78, 0.64, 0.54), dye=[(0.83, 0.10, (0.16, 0.44, 0.52), 0.18)], size=0.92, clips="top"),
    "kid_k": dict(avatar="Male_Child_02", tone=(1.7, 1.5, 1.35), dye=[], size=0.9, clips="clap"),
    "kid_l": dict(avatar="Female_Child_02", tone=(1.02, 0.98, 0.94), dye=[(0.40, 0.12, (0.66, 0.34, 0.16), 0.08), (0.95, 0.07, (0.86, 0.78, 0.64), 0.20, True)], size=0.86, clips="knees"),
    "rider": dict(avatar="Male_Adult_10", tone=(1, 1, 1), props=["helmet"], clips="ride"),
    "office": dict(avatar="Business_Male_05", tone=(1, 1, 1), props=["phone_ear"], clips="phoning"),
    "smith": dict(avatar="Business_Male_04", tone=(0.86, 0.78, 0.70), props=["hammer", "tray"], clips="hammer"),
    "potter": dict(avatar="Male_Adult_14", tone=(0.86, 0.74, 0.62), props=["dish"], clips="craft"),
    "tea_a": dict(face="Business_Male_04", age=0.82, muscle=0.4, weight=0.65, height=0.45, skin="old_caucasian_male", tone=(0.86, 0.78, 0.70), hair=None, cap=(0.55, 0.05, 0.05), clothes={"shoes04": None},
                  robe=((0.40, 0.27, 0.17), (0.34, 0.22, 0.13)), props=["glass"], clips="sip"),
    "tea_b": dict(avatar="Male_Adult_15", tone=(1, 1, 1), props=["glass"], clips="sip"),
    "boxman": dict(avatar="Male_Adult_12", tone=(1, 1, 1), props=["boxes"], clips="carry_front"),
    "worker_f": dict(avatar="Business_Female_04", tone=(0.94, 0.88, 0.80), props=["phone_ear"], clips="phoning"),
}


KITS = {
    "home": dict(shirt=(0.62, 0.030, 0.045), shirt2=(0.62, 0.035, 0.05), pattern=(0.38, 0.01, 0.025), trim=(0.015, 0.33, 0.19), shorts=(0.01, 0.29, 0.17), socks=(0.60, 0.03, 0.045), white=(0.90, 0.88, 0.80), gold=(0.86, 0.66, 0.32), sole=(0.02, 0.36, 0.20)),
    "away": dict(shirt=(0.86, 0.85, 0.81), shirt2=(0.05, 0.38, 0.24), pattern=(0.66, 0.70, 0.66), trim=(0.03, 0.38, 0.22), shorts=(0.86, 0.85, 0.81), socks=(0.86, 0.85, 0.81), white=(0.75, 0.10, 0.10), gold=(0.78, 0.58, 0.26), sole=(0.05, 0.38, 0.24)),
}


def reset():
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    bpy.context.scene.render.fps = mo.FPS


def mhmat(path):
    """Texture files named by a MakeHuman material."""
    out = {}
    for line in open(path, encoding="utf-8", errors="ignore"):
        w = line.split()
        if len(w) >= 2 and w[0].endswith("Texture"):
            f = path.parent / " ".join(w[1:])
            if f.exists():
                out[w[0]] = f
    return out


def image(path, size, change=None, name=None):
    im = bpy.data.images.load(str(path), check_existing=False)
    if max(im.size) > size:
        im.scale(int(im.size[0] * size / max(im.size)), int(im.size[1] * size / max(im.size)))
    if change:
        import numpy as np
        px = np.empty(len(im.pixels), dtype=np.float32)
        im.pixels.foreach_get(px)
        px = change(px.reshape(-1, 4))
        im.pixels.foreach_set(px.ravel())
    im.name = name or path.stem
    im.pack()
    return im


def material(name, diffuse, normal=None, roughness=0.8, cutout=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    if isinstance(diffuse, tuple):
        bsdf.inputs["Base Color"].default_value = (*diffuse, 1)
    else:
        t = nodes.new("ShaderNodeTexImage")
        t.image = diffuse
        links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if cutout:
            r = nodes.new("ShaderNodeMath")
            r.operation = "ROUND"
            links.new(t.outputs["Alpha"], r.inputs[0])
            links.new(r.outputs[0], bsdf.inputs["Alpha"])
    if normal:
        normal.colorspace_settings.name = "Non-Color"
        t, n = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
        t.image = normal
        links.new(t.outputs["Color"], n.inputs["Color"])
        links.new(n.outputs["Normal"], bsdf.inputs["Normal"])
    m.use_backface_culling = not cutout
    return m


def finish(obj, mat, triangles=None):
    """Applies shape and masks, keeps the skin weights, and sets one material."""
    bpy.context.view_layer.objects.active = obj
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj.hide_set(False)
    obj.select_set(True)
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(obj.modifiers):
        if mod.type == "ARMATURE":
            continue
        if mod.type == "SUBSURF":
            obj.modifiers.remove(mod)
        else:
            bpy.ops.object.modifier_apply(modifier=mod.name)
    if triangles:
        count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        if count > triangles:
            d = obj.modifiers.new("d", "DECIMATE")
            d.ratio = triangles / count
            bpy.ops.object.modifier_move_to_index(modifier="d", index=0)
            bpy.ops.object.modifier_apply(modifier="d")
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
        p.use_smooth = True


def robe(body, colours, rig, narrow=False):
    """A djellaba: the generator's hidden "tights" and "skirt" shells, puffed out. `narrow`: the
    sleeves close around the wrist."""
    wanted = {body.vertex_groups[n].index for n in ("helper-tights", "helper-skirt") if n in body.vertex_groups}
    new = body.copy()
    new.data = body.data.copy()
    new.name = "robe"
    bpy.context.scene.collection.objects.link(new)
    if new.data.shape_keys:
        bpy.context.view_layer.objects.active = new
        for o in bpy.context.selected_objects:
            o.select_set(False)
        new.select_set(True)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(new.modifiers):
        if mod.type != "ARMATURE":
            new.modifiers.remove(mod)
    tights = new.vertex_groups["helper-tights"].index
    skirt = new.vertex_groups["helper-skirt"].index
    b = rig.data.bones
    neck, crotch = b["Neck"].head_local.z, b["LeftUpLeg"].head_local.z
    wrist = abs(b["LeftHand"].head_local.x)
    bm = bmesh.new()
    bm.from_mesh(new.data)
    layer = bm.verts.layers.deform.active
    keep = []
    for v in bm.verts:
        z, x = v.co.z, abs(v.co.x)
        if tights in v[layer]:
            keep.append(v) if z > crotch - 0.02 and x < wrist + 0.01 else None
        elif skirt in v[layer]:
            keep.append(v)
    keep = set(keep)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
    bm.normal_update()
    floor = 0.07
    if narrow:
        # The cuff goes with the forearm: a hand that bends must not tear it open.
        for side in ("Left", "Right"):
            fore = new.vertex_groups[side + "ForeArm"].index
            hand = [new.vertex_groups[n].index for n in (side + "Hand", side + "FingerBase", side + "HandFinger1", side[0] + "Thumb") if n in new.vertex_groups]
            for v in bm.verts:
                moved = sum(v[layer][g] for g in hand if g in v[layer])
                if moved:
                    for g in hand:
                        if g in v[layer]:
                            del v[layer][g]
                    v[layer][fore] = v[layer].get(fore, 0.0) + moved
    for v in bm.verts:
        arm = abs(v.co.x) > abs(b["LeftArm"].head_local.x)
        loose = 0.035 if arm else 0.028
        if arm and narrow:
            loose = 0.013 + 0.022 * min(1.0, max(0.0, (wrist - abs(v.co.x)) / 0.16))
        n = v.normal.copy()
        if skirt in v[layer]:
            n.z = 0
            loose = 0.045
        v.co += n * loose
    if narrow:
        # Cut square to the forearm, a little before the hand.
        for side in ("Left", "Right"):
            hand, elbow = b[side + "Hand"].head_local, b[side + "ForeArm"].head_local
            fore = (hand - elbow).normalized()
            sleeve = [f for f in bm.faces if f.calc_center_median().x * hand.x > 0 and abs(f.calc_center_median().x) > abs(elbow.x)]
            geom = sleeve + list({e for f in sleeve for e in f.edges}) + list({v for f in sleeve for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=hand - fore * 0.022, plane_no=fore, clear_outer=True)
    # Stretch the skirt shell down to the ankles.
    low = min((v.co.z for v in bm.verts if skirt in v[layer]), default=floor)
    top = max((v.co.z for v in bm.verts if skirt in v[layer]), default=1)
    for v in bm.verts:
        if skirt in v[layer]:
            t = (top - v.co.z) / max(top - low, 1e-4)
            v.co.z = top - t * (top - floor)
    # Soft folds: the cloth hangs in waves that deepen towards the hem.
    for v in bm.verts:
        if skirt in v[layer]:
            t = (top - v.co.z) / max(top - floor, 1e-4)
            a = math.atan2(v.co.x, -v.co.y)
            v.co += Vector((math.sin(a), -math.cos(a), 0)) * (0.014 * t * math.sin(a * 11 + 0.8))
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    for f in bm.faces:
        us = []
        for l in f.loops:
            c = l.vert.co
            us.append(math.atan2(c.x, -c.y) / math.pi * 1.6 if abs(c.x) < 0.3 else 0.8 + c.y * 3)
        if max(us) - min(us) > 1.6:
            us = [u + 3.2 if u < 0 else u for u in us]
        for l, u in zip(f.loops, us):
            l[uv].uv = (min(1, max(0, (u + 1.7) / 3.7)), min(1, max(0, l.vert.co.z / 1.75)))
    bm.to_mesh(new.data)
    bm.free()
    import numpy as np
    w, h = 640, 768
    im = bpy.data.images.new("robe_stripes", w, h)
    rng = np.random.default_rng(3)
    u = np.arange(w) / w * 3.7 - 1.7
    x, y = np.arange(w), np.arange(h)
    phase = (u * 256) % 32
    stripe = (phase < 5) | (phase > 12) & (phase < 14)
    base = np.where(stripe[None, :, None], np.array(colours[1]), np.array(colours[0]))
    base = np.repeat(base, h, axis=0)
    if len(colours) > 2:
        # Embroidery down the front (sfifa) with its row of knots, and at the hem.
        front = np.abs(u) < 0.045
        knots = (np.abs(u) < 0.075)[None, :] & ((y % 14) < 5)[:, None]
        base[:, front] = np.array(colours[2])
        base[knots] = np.array(colours[2]) * 0.8
        base[(y > 42) & (y < 54)] = np.array(colours[2])
    folds = 0.88 + 0.12 * np.sin(u[None, :] / 1.6 * math.pi * 11 + 0.8) * np.linspace(1.0, 0.2, h)[:, None]
    weave = (0.93 + 0.07 * ((np.add.outer(y, x) % 4) < 2) + rng.normal(0, 0.02, (h, w))) * folds
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = np.clip(base * weave[..., None], 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.pack()
    m = material("robe", im, roughness=0.95)
    m.use_backface_culling = False
    finish(new, m, 4200)
    hood(new, rig, m)
    return new


BLACK_SATIN, SFIFA = 0, 1
# Height of the standing collar.
COLLAR = 0.036
# Width of the embroidery.
LACE = 0.046
# Height of its points under the collar.
NECKLACE = 0.020


def iron(bm, only, times):
    """Cloth does not show the muscles under it."""
    for _ in range(times):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if only(v) and not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()


def soften(bm, layer, obj, b):
    """The arms do not pull the chest up with them, and the cloth bends over a wide area at the shoulder."""
    names = {g.index: g.name for g in obj.vertex_groups}
    bones = {i for i, n in names.items() if n in b}
    spine = next(i for i, n in names.items() if n == "Spine1")
    arms = {i for i, n in names.items() if n in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm")}
    pit = b["LeftArm"].head_local
    for v in bm.verts:
        # 0 on the side of the chest, 1 on the sleeve.
        free = max(0.0, min(1.0, (abs(v.co.x) - pit.x + 0.035 + (v.co.z - pit.z) * 0.5) / 0.07))
        taken = 0.0
        for g in [g for g in v[layer].keys() if g in arms]:
            taken += v[layer][g] * (1 - free)
            v[layer][g] *= free
        if taken:
            v[layer][spine] = v[layer].get(spine, 0.0) + taken
    for _ in range(5):
        after = {}
        for v in bm.verts:
            near = [e.other_vert(v) for e in v.link_edges]
            total = {}
            for other, share in [(v, 0.5)] + [(o, 0.5 / len(near)) for o in near]:
                for g, w in other[layer].items():
                    if g in bones:
                        total[g] = total.get(g, 0.0) + w * share
            after[v] = total
        for v, total in after.items():
            full = sum(total.values()) or 1.0
            for g in [g for g in v[layer].keys() if g in bones]:
                del v[layer][g]
            for g, w in sorted(total.items(), key=lambda q: -q[1])[:4]:
                v[layer][g] = w / full


def drape(top, layer, skirt, b, high, hem, tight=0.22, flare=0.24, fold=(7, 0.007)):
    """A long garment made of two shells, the chest and the skirt, becomes one cloth that hangs
    from the chest and does not follow the waist. `tight` and `flare`: how fast it may close in or
    open, in metres for each metre down. `fold`: how many folds go round, and how deep."""
    joint, shoulder = b["LeftArm"].head_local.copy(), abs(b["LeftArm"].head_local.x)
    # For each direction round the body: how far out the cloth is, never less than just above.
    chest, turns, steps = joint.z - 0.13, 48, 40
    centre = sum(v.co.y for v in top.verts if abs(v.co.z - chest) < 0.03 and abs(v.co.x) < 0.1) / max(1, sum(1 for v in top.verts if abs(v.co.z - chest) < 0.03 and abs(v.co.x) < 0.1))
    # The sleeves hang beside the hips, and do not count.
    top.verts.index_update()
    no_sleeve = [[v.index for v in f.verts] for f in top.faces if all(skirt in v[layer] or abs(v.co.x) < shoulder + 0.05 for v in f.verts)]
    outline = BVHTree.FromPolygons([v.co[:] for v in top.verts], no_sleeve)
    reach, step = [], (chest - hem + 0.03) / steps
    for row in range(steps + 1):
        z = chest + (hem - 0.03 - chest) * row / steps
        line = []
        for i in range(turns):
            a = 2 * math.pi * i / turns
            way = Vector((math.sin(a), -math.cos(a), 0))
            far, start = 0.0, Vector((0, centre, z))
            for _ in range(6):
                hit, _, _, _ = outline.ray_cast(start, way, 0.45)
                if hit is None:
                    break
                far, start = (hit - Vector((0, centre, z))).length, hit + way * 0.002
            line.append(max(far, reach[-1][i] - tight * step) if reach else far)
        reach.append([(line[i - 1] + 2 * line[i] + line[(i + 1) % turns]) / 4 for i in range(turns)])
    # It widens little by little before the hips, without a step.
    for row in range(steps - 1, -1, -1):
        reach[row] = [max(a, c - flare * step) for a, c in zip(reach[row], reach[row + 1])]
    for v in top.verts:
        if v.co.z > chest or (skirt not in v[layer] and abs(v.co.x) > shoulder + 0.05):
            continue
        out = Vector((v.co.x, v.co.y - centre, 0))
        a = math.atan2(out.x, -out.y) % (2 * math.pi)
        column, row = a / (2 * math.pi) * turns, min(steps - 0.001, max(0.0, (v.co.z - chest) / (hem - 0.03 - chest) * steps))
        i, j = int(column) % turns, int(row)
        hang = lambda r: reach[r][i] + (reach[r][(i + 1) % turns] - reach[r][i]) * (column - int(column))
        wide = hang(j) + (hang(j + 1) - hang(j)) * (row - j)
        down = max(0.0, min(1.0, (chest - v.co.z) / 0.16))
        fall = max(0.0, (chest - v.co.z) / (chest - hem))
        # Deep soft folds, that grow towards the hem.
        wide += 0.010 * fall + fold[1] * fall * math.sin(a * fold[0] + 0.8)
        far = out.length + (wide - out.length) * (1.0 if skirt in v[layer] else down * down * (3 - 2 * down))
        v.co = Vector((0, centre, v.co.z)) + out.normalized() * far
    # One cloth, not two: the upper part stops where the skirt begins.
    lost = [f for f in top.faces if f.calc_center_median().z < high + 0.008 and abs(f.calc_center_median().x) < shoulder + 0.03 and not any(skirt in v[layer] for v in f.verts)]
    bmesh.ops.delete(top, geom=lost, context="FACES")
    waist = [e for e in top.edges if e.is_boundary and all(abs(v.co.z - high) < 0.06 and abs(v.co.x) < shoulder + 0.05 for v in e.verts)]
    bmesh.ops.bridge_loops(top, edges=waist)
    bmesh.ops.recalc_face_normals(top, faces=top.faces)
    top.normal_update()
    return chest


def jabador(body, rig, satin_colour=(0.014, 0.013, 0.016), braid_colour=(0.86, 0.64, 0.24), shine=0.55):
    """The prize of the wedding: a straight tunic to the middle of the thigh and its trousers, in
    plain cloth, with a standing collar and golden embroidery (sfifa and its points) down the
    front, round the neck, on the cuffs and at the ankles, and a row of small knots (aakad)."""
    new = body.copy()
    new.data = body.data.copy()
    new.name = "jabador"
    bpy.context.scene.collection.objects.link(new)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = new
    new.select_set(True)
    if new.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(new.modifiers):
        if mod.type != "ARMATURE":
            new.modifiers.remove(mod)
    tights, skirt = (new.vertex_groups[n].index for n in ("helper-tights", "helper-skirt"))
    b = rig.data.bones
    crotch, neck = b["LeftUpLeg"].head_local.z, b["Neck"].head_local.z
    wrist, shoulder = abs(b["LeftHand"].head_local.x), abs(b["LeftArm"].head_local.x)
    hem, ankle = b["LeftLeg"].head_local.z + 0.13, 0.095

    def shell(wanted):
        bm = bmesh.new()
        bm.from_mesh(new.data)
        layer = bm.verts.layers.deform.active
        kept = {v for v in bm.verts if wanted(v, v[layer])}
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in kept], context="VERTS")
        bm.normal_update()
        return bm

    def cut(bm, at, normal, only=lambda f: True):
        geometry = [f for f in bm.faces if only(f)]
        geometry += list({e for f in geometry for e in f.edges}) + list({v for f in geometry for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geometry, plane_co=at, plane_no=normal, dist=1e-5)

    def braid(bm, test):
        for f in bm.faces:
            if test(f.calc_center_median()):
                f.material_index = SFIFA

    # Trousers, straight and loose.
    legs = shell(lambda v, g: tights in g and v.co.z < crotch + 0.12 and abs(v.co.x) < 0.4)
    iron(legs, lambda v: True, 10)
    for v in legs.verts:
        low = max(0.0, min(1.0, (crotch - v.co.z) / (crotch - 0.1)))
        n = v.normal.copy()
        n.z *= 0.2
        v.co += n * (0.022 + 0.016 * low)
    cut(legs, (0, 0, ankle), (0, 0, 1))
    bmesh.ops.delete(legs, geom=[f for f in legs.faces if f.calc_center_median().z < ankle], context="FACES")
    cut(legs, (0, 0, ankle + LACE), (0, 0, 1))
    braid(legs, lambda c: c.z < ankle + LACE)

    # The tunic: the top of the tights and the skirt shell, cut above the knee.
    hand, elbow, joint = (b["Left" + n].head_local.copy() for n in ("Hand", "ForeArm", "Arm"))
    mirror = lambda p: Vector((abs(p.x), p.y, p.z))
    fore, upper = (hand - elbow).normalized(), (elbow - joint).normalized()
    # Metres left to the wrist, along the forearm.
    to_wrist = lambda p: (hand - mirror(p)).dot(fore)
    top = shell(lambda v, g: (tights in g and v.co.z > crotch - 0.02 and (abs(v.co.x) < shoulder or to_wrist(v.co) > -0.02)) or skirt in g)
    layer = top.verts.layers.deform.active
    high = max(v.co.z for v in top.verts if skirt in v[layer])
    neckline = neck - 0.02
    iron(top, lambda v: v.co.z < neckline, 9)
    for v in top.verts:
        n = v.normal.copy()
        loose = 0.018
        if skirt in v[layer]:
            n.z, loose = 0, 0.030
        elif abs(v.co.x) > shoulder:
            # The sleeve widens evenly from the shoulder to the wrist.
            loose = 0.018 + 0.006 * max(0.0, min(1.0, 1.0 - to_wrist(v.co) / ((hand - elbow).length + (elbow - joint).length)))
        elif v.co.z > neckline:
            loose = 0.008
        v.co += n * loose

    chest = drape(top, layer, skirt, b, high, hem)
    iron(top, lambda v: chest - 0.12 < v.co.z < joint.z - 0.02 and abs(v.co.x) > 0.09 and to_wrist(v.co) > 0.2, 6)
    soften(top, layer, new, b)
    cut(top, (0, 0, hem), (0, 0, 1))
    bmesh.ops.delete(top, geom=[f for f in top.faces if f.calc_center_median().z < hem], context="FACES")
    slit, opening = hem + 0.06, crotch + 0.10
    front = lambda f: f.calc_center_median().y < 0.0 and abs(f.calc_center_median().x) < shoulder * 0.8
    for x in (-0.0035 - LACE, -0.0035, 0.0035, 0.0035 + LACE):
        cut(top, (x, 0, 0), (1, 0, 0), front)
    # The cuffs are cut square to the forearm.
    cuff = LACE
    for x in (-1, 1):
        sleeve = lambda f: f.calc_center_median().x * x > shoulder + 0.05
        for before in (cuff, 0.0):
            at, way = hand - fore * before, Vector((fore.x * x, fore.y, fore.z))
            cut(top, (at.x * x, at.y, at.z), way, sleeve)
    in_sleeve = lambda c: abs(c.x) > shoulder + 0.05
    bmesh.ops.delete(top, geom=[f for f in top.faces if in_sleeve(f.calc_center_median()) and to_wrist(f.calc_center_median()) < 0], context="FACES")
    # The collar stands round the neck, higher behind than in front.
    tilt, foot = Vector((0, -0.42, 1)).normalized(), Vector((0, b["Neck"].head_local.y, neck + 0.004))
    above = lambda c: (c - foot).dot(tilt) if abs(c.x) < 0.16 and c.z > neck - 0.14 else -1.0
    near_neck = lambda f: above(f.calc_center_median()) > -0.12
    for up in (-NECKLACE, 0.0, COLLAR):
        cut(top, foot + tilt * up, tilt, near_neck)
    print("COLLAR", round(max(above(v.co) for v in top.verts), 3))
    bmesh.ops.delete(top, geom=[f for f in top.faces if above(f.calc_center_median()) > COLLAR], context="FACES")
    for v in top.verts:
        if above(v.co) > 0.001:
            v.co += Vector((v.co.x, v.co.y - foot.y, 0)).normalized() * 0.004
    middle = sum(v.co.y for v in top.verts if abs(v.co.z - hem) < 0.02) / max(1, sum(1 for v in top.verts if abs(v.co.z - hem) < 0.02))
    low = lambda f: f.calc_center_median().z < slit
    cut(top, (0, 0, slit), (0, 0, 1), lambda f: f.calc_center_median().z < slit + 0.1)
    for x in (-1, 1):
        beside = lambda f: low(f) and f.calc_center_median().x * x > 0.08
        for y in (-0.004, 0.004):
            cut(top, (0, middle + y, 0), (0, 1, 0), beside)
    bmesh.ops.delete(top, geom=[f for f in top.faces if low(f) and abs(f.calc_center_median().x) > 0.08 and abs(f.calc_center_median().y - middle) < 0.004], context="FACES")
    # Open in front below the waist, and at the collar.
    cut(top, (0, 0, opening), (0, 0, 1), lambda f: front(f) and abs(f.calc_center_median().x) < 0.0035)
    bmesh.ops.delete(top, geom=[f for f in top.faces if front(f) and abs(f.calc_center_median().x) < 0.0035 and (f.calc_center_median().z < opening or above(f.calc_center_median()) > 0)], context="FACES")
    for v in top.verts:
        if v.co.y < 0 and v.co.z < opening and 0.001 < abs(v.co.x) < 0.16:
            v.co.x += math.copysign(0.012 * (opening - v.co.z) / (opening - hem) * (1 - abs(v.co.x) / 0.16), v.co.x)

    def from_opening(c):
        """Metres from the edge of the front, before it was opened."""
        wide = 0.012 * max(0.0, (opening - c.z) / (opening - hem))
        return (abs(c.x) - wide) / (1 - wide / 0.16) - 0.0035

    def lace(c):
        """Where a point of the embroidery is: metres along it, and across from its edge (0) to its points (1)."""
        plain = 0.36
        if c.z < hem - 0.1:
            return math.atan2(abs(c.x) - b["LeftFoot"].head_local.x, -c.y) * 0.065, (c.z - ankle) / LACE
        if in_sleeve(c):
            p = mirror(c) - hand
            side = fore.cross(Vector((0, 0, 1))).normalized()
            return math.atan2(p.dot(side), p.dot(side.cross(fore))) * 0.045, to_wrist(c) / LACE
        if above(c) > 1e-4:
            return math.atan2(c.x, foot.y - c.y) * 0.07, plain * (1 - above(c) / COLLAR)
        if c.y < 0 and from_opening(c) < LACE + 1e-4:
            return c.z, from_opening(c) / LACE
        return math.atan2(c.x, foot.y - c.y) * 0.09, plain + (1 - plain) * -above(c) / NECKLACE

    braid(top, lambda c: (in_sleeve(c) and to_wrist(c) < cuff)
          or above(c) > -NECKLACE
          or (c.y < 0.0 and 0.0 < from_opening(c) < LACE and c.z < neck + 0.05))

    # Where a line drawn from the front meets the cloth.
    from mathutils.kdtree import KDTree
    tree = BVHTree.FromBMesh(top)
    near = KDTree(len(top.verts))
    for i, v in enumerate(top.verts):
        near.insert(v.co, i)
    near.balance()
    cloth = list(top.verts)

    def on_chest(x, z, out):
        hit, normal, _, _ = tree.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
        return hit + normal * out if hit and hit.y < foot.y - 0.02 else None

    extras = set()

    def add(points, faces, mat):
        made = []
        for p in points:
            v = top.verts.new(p)
            # It moves like the cloth around it.
            around = [(cloth[i], 1.0 / (0.002 + d) ** 2) for _, i, d in near.find_n(p, 5)]
            full = sum(k for _, k in around)
            for c, k in around:
                for g, w in list(c[layer].items()):
                    v[layer][g] = v[layer].get(g, 0.0) + w * k / full
            made.append(v)
        for f in faces:
            try:
                face = top.faces.new([made[i] for i in f])
                face.material_index = mat
                extras.add(face)
            except ValueError:
                pass

    def cord(line, radius, closed=False):
        points, faces, n = [], [], 6
        count = len(line)
        for i, p in enumerate(line):
            a, c = line[(i - 1) % count if closed else max(0, i - 1)], line[(i + 1) % count if closed else min(count - 1, i + 1)]
            d = (c - a).normalized()
            side = d.cross(Vector((0, -1, 0.01))).normalized()
            up = side.cross(d)
            points += [p + radius * (math.cos(t) * side + math.sin(t) * up) for t in (2 * math.pi * k / n for k in range(n))]
        for i in range(count if closed else count - 1):
            j = (i + 1) % count
            faces += [(i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k) for k in range(n)]
        add(points, faces, SFIFA)

    def knot(p, r):
        points, faces = [p + Vector((0, -r, 0))], []
        for ring, (k, d) in enumerate(((0.8, 0.6), (1.0, 0.0))):
            points += [p + r * Vector((k * math.cos(2 * math.pi * i / 6), -d, k * math.sin(2 * math.pi * i / 6))) for i in range(6)]
        for i in range(6):
            j = (i + 1) % 6
            faces += [(0, 1 + i, 1 + j), (1 + i, 7 + i, 7 + j, 1 + j)]
        add(points, faces, SFIFA)

    # Knots down to the opening, and a cord on the seams of the sleeves.
    z = neck - 0.03
    while z > opening + 0.01:
        p = on_chest(0.0, z, 0.004)
        if p:
            knot(p, 0.0058)
        z -= 0.016
    for x in (-1, 1):
        ring = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            centre = Vector((x * (shoulder + 0.012), b["LeftArm"].head_local.y, b["LeftArm"].head_local.z - 0.02))
            way = Vector((x * -0.25 * math.sin(a), math.cos(a), math.sin(a))).normalized()
            hit, normal, _, _ = tree.ray_cast(centre + way * 0.4, -way)
            if hit and (hit - centre).length < 0.16:
                ring.append(hit + normal * 0.001)
        if len(ring) > 12:
            cord(ring, 0.0022, len(ring) == 24)

    # One mesh for both.
    other = bpy.data.meshes.new("legs")
    legs.to_mesh(other)
    legs.free()
    top.from_mesh(other)
    uv = top.loops.layers.uv.active or top.loops.layers.uv.new()
    for f in top.faces:
        if f.material_index != SFIFA:
            for l in f.loops:
                l[uv].uv = ((l.vert.co.x + l.vert.co.y * 0.7) * 1.6, l.vert.co.z * 1.6)
        elif f in extras:
            for l in f.loops:
                l[uv].uv = (0.5, 0.1)
        else:
            at = [lace(l.vert.co) for l in f.loops]
            # A face across the seam behind the neck or the arm must not run round the wrong way.
            if max(a[0] for a in at) - min(a[0] for a in at) > 0.12:
                turn = 2 * math.pi * (0.065 if f.calc_center_median().z < hem - 0.1 else 0.045 if in_sleeve(f.calc_center_median()) else 0.07 if above(f.calc_center_median()) > 0 else 0.09)
                at = [(a[0] + turn if a[0] < 0 else a[0], a[1]) for a in at]
            for l, a in zip(f.loops, at):
                l[uv].uv = (a[0] / 0.044, min(0.985, max(0.015, a[1])))
    top.to_mesh(new.data)
    top.free()
    mats = [q.material_index for q in new.data.polygons]
    import numpy as np
    # The embroidery: a plain braid, a row of small rings, then points, long and short in turn.
    n, fine = 256, 3
    v, u = (np.mgrid[0:n * fine, 0:n * fine] + 0.5) / (n * fine)
    gold = v < 0.36
    dark = (np.abs(v - 0.045) < 0.010) | (np.abs(v - 0.315) < 0.010) | (((u * 32 + np.abs(v - 0.18) * 40) % 1) < 0.22) & (v > 0.06) & (v < 0.30)
    ring = np.hypot((u * 8 % 1 - 0.5) / 8, (v - 0.44) * 1.05)
    gold |= (ring < 0.055) & (ring > 0.022) | (np.abs(v - 0.525) < 0.016)
    for middle_u, half, tip in ((0.25, 0.20, 0.97), (0.75, 0.20, 0.97), (0.0, 0.10, 0.74), (0.5, 0.10, 0.74), (1.0, 0.10, 0.74)):
        t = np.clip((v - 0.53) / (tip - 0.53), 0, 1)
        shape = half * (1 - t) * (0.72 + 0.28 * np.cos(t * 6 * math.pi))
        d = np.abs(u - middle_u)
        inside = (v > 0.53) & (v < tip) & (d < shape)
        hole = (d < shape * 0.55) & (d > shape * 0.22) & (t > 0.08) & (t < 0.55)
        gold |= inside & ~hole
    cover = (gold.astype(np.float32) * np.where(dark & (v < 0.36), 0.55, 1.0)).reshape(n, fine, n, fine).mean((1, 3))
    y, x = np.mgrid[0:n, 0:n]
    thread = 0.90 + 0.10 * (((x + y) // 3) % 2)
    im = bpy.data.images.new("sfifa", n, n)
    px = np.ones((n, n, 4), dtype=np.float32)
    encoded = np.array([(12.92 * c if c < 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055) for c in satin_colour])
    px[..., :3] = encoded * (1 - cover[..., None]) + np.array(braid_colour) * (cover * thread)[..., None]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    # Long soft folds, that catch a little light.
    n = 256
    rng = np.random.default_rng(8)
    fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
    spectrum = np.exp(-((np.abs(fx) - 5) / 3.0) ** 2) * np.exp(-(fy / 1.6) ** 2) * np.exp(2j * math.pi * rng.random((n, n)))
    height = np.real(np.fft.ifft2(spectrum))
    height /= np.abs(height).max()
    dx, dy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 3, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 3
    size = np.sqrt(dx ** 2 + dy ** 2 + 1)
    folds = bpy.data.images.new("satin_folds", n, n)
    folds.colorspace_settings.name = "Non-Color"
    px = np.ones((n, n, 4), dtype=np.float32)
    px[..., 0], px[..., 1], px[..., 2] = (0.5 - dx / size / 2), (0.5 - dy / size / 2), (0.5 + 0.5 / size)
    folds.pixels.foreach_set(px.ravel())
    folds.pack()
    satin = material("satin", tuple(satin_colour), folds, roughness=0.82)
    gold = material("sfifa", im, roughness=0.55)
    next(q for q in gold.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = shine
    for m in (satin, gold):
        m.use_backface_culling = False
    finish(new, satin)
    new.data.materials.append(gold)
    for q, m in zip(new.data.polygons, mats):
        q.material_index = m
    return new


# The library of faces brings actions of its own: only these are ours.
CLIPS = ("run", "idle", "play", "act", "walk", "jump", "slide", "throw", "wind", "cast", "watch", "cheer", "grief", "kick", "pass", "guard", "dive_left", "dive_right")


def coat_bones(rig):
    """The skirt of a coat has bones of its own: one panel behind, and one on each side of the front opening."""
    b = rig.data.bones
    hip = {side: b[side + "UpLeg"].head_local.copy() for side in ("Left", "Right")}
    middle = (hip["Left"] + hip["Right"]) / 2
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    e = rig.data.edit_bones
    for name, at in (("CoatBack", middle), ("CoatFrontLeft", hip["Left"]), ("CoatFrontRight", hip["Right"])):
        n = e.new(name)
        n.head, n.tail = at, at - Vector((0, 0, 0.35))
        n.parent = e["Hips"]
    bpy.ops.object.mode_set(mode="OBJECT")


def weigh_skirt(bm, layer, obj, hip, skirt):
    """Below the hips the coat follows its own bones only: the cloth stays in one piece."""
    group = {n: (obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)).index for n in ("Hips", "CoatBack", "CoatFrontLeft", "CoatFrontRight")}
    smooth = lambda t: (lambda c: c * c * (3 - 2 * c))(max(0.0, min(1.0, t)))
    for v in bm.verts:
        if v.co.z > hip.z + 0.06 or skirt not in v[layer] and abs(v.co.x) > 0.22:
            continue
        down = smooth((hip.z + 0.06 - v.co.z) / 0.20)
        back = smooth((math.degrees(math.atan2(abs(v.co.x), -(v.co.y - hip.y))) - 62) / 62)
        left = smooth(0.5 + v.co.x / 0.06)
        for g in list(v[layer].keys()):
            del v[layer][g]
        for name, w in (("Hips", 1 - down), ("CoatBack", down * back), ("CoatFrontLeft", down * (1 - back) * left), ("CoatFrontRight", down * (1 - back) * (1 - left))):
            if w > 0.002:
                v[layer][group[name]] = w


def swing_coat(rig):
    """In every clip, each panel is pushed by the leg that goes furthest its way, and falls back softly."""
    b = rig.data.bones
    hips, scene = b["Hips"].matrix_local.inverted(), bpy.context.scene
    for action in [a for a in bpy.data.actions if a.name.split(".")[0] in CLIPS]:
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        first, last = (int(round(q)) for q in action.frame_range)
        behind, before = [], {"Left": [], "Right": []}
        for f in range(first, last + 1):
            scene.frame_set(f)
            to_rest = (rig.pose.bones["Hips"].matrix @ hips).inverted()
            far = []
            for side in ("Left", "Right"):
                top = b[side + "UpLeg"].head_local
                angles = []
                for joint in (side + "Leg", side + "Foot"):
                    at = to_rest @ rig.pose.bones[joint].head - top
                    a = math.degrees(math.atan2(at.y, max(0.02, -at.z)))
                    # A foot close to the hip stays above the hem.
                    angles.append(a * min(1.0, at.length / 0.45))
                    far.append(angles[-1])
                before[side].append(max(0.0, min(70.0, -min(angles) - 4)))
            behind.append(max(0.0, min(62.0, max(far) - 6)))
        loop = action.name.split(".")[0] in ("run", "idle", "walk", "watch", "cheer", "grief", "guard")

        def soft(q):
            n, get = len(q), (lambda k: q[k % (len(q) - 1)] if loop and len(q) > 1 else q[max(0, min(len(q) - 1, k))])
            wide = [max(get(k + d) for d in (-2, -1, 0, 1, 2)) for k in range(n)]
            pick = lambda k: wide[k % (n - 1)] if loop and n > 1 else wide[max(0, min(n - 1, k))]
            return [sum(pick(k + d) for d in (-2, -1, 0, 1, 2)) / 5 for k in range(n)]
        for name, angles, sign in (("CoatBack", soft(behind), 1), ("CoatFrontLeft", soft(before["Left"]), -1), ("CoatFrontRight", soft(before["Right"]), -1)):
            pb = rig.pose.bones[name]
            axis = b[name].matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))
            for i, a in enumerate(angles):
                pb.rotation_quaternion = Quaternion(axis, math.radians(a * sign))
                pb.keyframe_insert("rotation_quaternion", frame=first + i)


def hide_under_coat():
    """Nobody sees the back of the jabador under the coat, nor its sleeves above the elbow."""
    o, b = bpy.data.objects["jabador"], next(q for q in bpy.context.scene.objects if q.type == "ARMATURE").data.bones
    hem, neck, hip = b["LeftLeg"].head_local.z + 0.02, b["Neck"].head_local.z, b["LeftUpLeg"].head_local
    shoulder, elbow = abs(b["LeftArm"].head_local.x), abs(b["LeftForeArm"].head_local.x)
    bm = bmesh.new()
    bm.from_mesh(o.data)

    def hidden(c):
        if abs(c.x) > shoulder * 0.95 and c.z > b["LeftHand"].head_local.z - 0.08:
            return abs(c.x) < elbow
        return abs(c.x) > 0.115 and hip.z < c.z < neck or hem < c.z < neck - 0.06 and c.y > hip.y + 0.01
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if hidden(f.calc_center_median())], context="FACES")
    bm.to_mesh(o.data)
    bm.free()


def selham(body, rig, linen=(0.80, 0.68, 0.50), braid_colour=(0.60, 0.50, 0.34)):
    """The long open coat over the jabador: linen, wide sleeves to the forearm, braid on every edge, a hood."""
    import numpy as np
    new = body.copy()
    new.data = body.data.copy()
    new.name = "selham"
    bpy.context.scene.collection.objects.link(new)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = new
    new.select_set(True)
    if new.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(new.modifiers):
        if mod.type != "ARMATURE":
            new.modifiers.remove(mod)
    tights, skirt = (new.vertex_groups[n].index for n in ("helper-tights", "helper-skirt"))
    b = rig.data.bones
    neck, crotch = b["Neck"].head_local.z, b["LeftUpLeg"].head_local.z
    shoulder = abs(b["LeftArm"].head_local.x)
    floor, gap, band = 0.27, 0.062, 0.036
    joint, bend, hand = (b["Left" + n].head_local.copy() for n in ("Arm", "ForeArm", "Hand"))
    fore, mirror = (hand - bend).normalized(), lambda p: Vector((abs(p.x), p.y, p.z))
    # The sleeve stops in the middle of the forearm, square to it: metres left, along the forearm.
    to_end = lambda p: (bend.lerp(hand, 0.55) - mirror(p)).dot(fore)
    in_sleeve = lambda c: abs(c.x) > shoulder + 0.05 and c.z > hand.z - 0.08
    bm = bmesh.new()
    bm.from_mesh(new.data)
    layer = bm.verts.layers.deform.active
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not (tights in v[layer] and v.co.z > crotch - 0.02 and (abs(v.co.x) < shoulder or to_end(v.co) > -0.05) or skirt in v[layer])], context="VERTS")
    bm.normal_update()
    iron(bm, lambda v: v.co.z < neck - 0.02, 14)
    top = max(v.co.z for v in bm.verts if skirt in v[layer])
    low = min(v.co.z for v in bm.verts if skirt in v[layer])
    for v in bm.verts:
        arm = abs(v.co.x) > shoulder
        n = v.normal.copy()
        if skirt in v[layer]:
            n.z = 0
            v.co += n.normalized() * (0.056 + 0.034 * (top - v.co.z) / (top - low))
            v.co.z = top - (top - v.co.z) / (top - low) * (top - floor + 0.02)
        elif arm:
            out = max(0.0, min(1.0, 1.0 - to_end(v.co) / 0.42))
            v.co += n * (0.032 + 0.026 * out)
            # The sleeve hangs from the arm.
            v.co.z -= 0.022 * out * (1 - n.z)
        else:
            v.co += Vector((n.x, n.y, n.z * 0.8)) * 0.032
    chest = drape(bm, layer, skirt, b, top, floor, 0.02, 0.30, (6, 0.010))
    iron(bm, lambda v: chest - 0.15 < v.co.z < joint.z + 0.02 and abs(v.co.x) > 0.09 and to_end(v.co) > 0.12, 6)
    coat_bones(rig)
    b = rig.data.bones
    soften(bm, layer, new, b)
    weigh_skirt(bm, layer, new, rig.data.bones["LeftUpLeg"].head_local * 1.0, skirt)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=0.6)
    # Long folds that open towards the hem, deeper at the sides and at the back.
    for v in bm.verts:
        if abs(v.co.x) < shoulder * 1.3:
            t = max(0.0, min(1.0, (neck - 0.25 - v.co.z) / (neck - 0.25 - floor)))
            a = math.atan2(v.co.x, -v.co.y)
            wave = math.sin(a * 13 + 1.7 * math.sin(a * 3 + 1)) + 0.5 * math.sin(a * 23 + 2 + 2.0 * v.co.z)
            v.co += Vector((math.sin(a), -math.cos(a), 0)) * 0.021 * t ** 1.2 * wave

    def cut(at, normal, only=lambda f: True):
        geometry = [f for f in bm.faces if only(f)]
        geometry += list({e for f in geometry for e in f.edges}) + list({v for f in geometry for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geometry, plane_co=at, plane_no=normal, dist=1e-5)
    front = lambda f: f.calc_center_median().y < 0.02 and abs(f.calc_center_median().x) < shoulder * 0.9
    for x in (-gap - band, -gap, gap, gap + band):
        cut((x, 0, 0), (1, 0, 0), front)
    for z in (floor, floor + 0.034):
        cut((0, 0, z), (0, 0, 1))
    for x in (-1, 1):
        for before in (0.034, 0.0):
            at = bend.lerp(hand, 0.55) - fore * before
            cut((at.x * x, at.y, at.z), (fore.x * x, fore.y, fore.z), lambda f: f.calc_center_median().x * x > 0 and in_sleeve(f.calc_center_median()))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: c.z < floor or in_sleeve(c) and to_end(c) < 0 or (c.y < 0.02 and abs(c.x) < gap) or c.z > neck + 0.02)(f.calc_center_median())], context="FACES")
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if c.z < floor + 0.034 or in_sleeve(c) and to_end(c) < 0.034 or (c.y < 0.02 and abs(c.x) < gap + band) else 0
        for l in f.loops:
            q = l.vert.co
            size = 9 if f.material_index else 1.5
            l[uv].uv = ((q.x + q.y * 0.7) * size, q.z * size)
    bm.to_mesh(new.data)
    bm.free()
    mats = [q.material_index for q in new.data.polygons]
    n = 512
    y, x = np.mgrid[0:n, 0:n]
    rng = np.random.default_rng(5)
    thread = 0.90 + 0.10 * np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2)
    slub = np.repeat(rng.normal(0, 0.016, (n, 1)), n, 1) + np.repeat(rng.normal(0, 0.016, (1, n)), n, 0) + rng.normal(0, 0.02, (n, n))
    px = np.ones((n, n, 4), dtype=np.float32)
    px[..., :3] = np.clip((thread + slub)[..., None] * np.array(linen), 0, 1)
    woven = bpy.data.images.new("linen", n, n)
    woven.pixels.foreach_set(px.ravel())
    woven.pack()
    # Geometric braid: small lozenges between two cords.
    m = 128
    y, x = np.mgrid[0:m, 0:m]
    pattern = 0.62 + 0.38 * ((np.abs((x % 32) - 16) + np.abs((y % 32) - 16)) % 12 > 5)
    px = np.ones((m, m, 4), dtype=np.float32)
    px[..., :3] = pattern[..., None] * np.array(braid_colour)
    edge = bpy.data.images.new("selham_braid", m, m)
    edge.pixels.foreach_set(px.ravel())
    edge.pack()
    cloth, braid = material("linen", woven, soft_folds(), roughness=0.95), material("selham_braid", edge, roughness=0.75)
    for q in (cloth, braid):
        q.use_backface_culling = False
    finish(new, cloth)
    new.data.materials.append(braid)
    for q, k in zip(new.data.polygons, mats):
        q.material_index = k
    hood(new, rig, cloth)
    return new


def soft_folds(n=512, strength=2.2):
    """Relief of heavy cloth: a few wide, crossing creases and the grain of the thread."""
    import numpy as np
    rng = np.random.default_rng(12)
    fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
    wide = np.exp(-((np.abs(fx) - 4) / 3.5) ** 2) * np.exp(-(fy / 2.5) ** 2)
    height = np.real(np.fft.ifft2(wide * np.exp(2j * math.pi * rng.random((n, n)))))
    height /= np.abs(height).max()
    y, x = np.mgrid[0:n, 0:n]
    height = height * strength + 0.05 * (np.sin(x * math.pi / 2) + np.sin(y * math.pi / 2)) + rng.normal(0, 0.03, (n, n))
    dx, dy = np.roll(height, -1, 1) - np.roll(height, 1, 1), np.roll(height, -1, 0) - np.roll(height, 1, 0)
    size = np.sqrt(dx ** 2 + dy ** 2 + 1)
    px = np.ones((n, n, 4), dtype=np.float32)
    px[..., 0], px[..., 1], px[..., 2] = 0.5 - dx / size / 2, 0.5 - dy / size / 2, 0.5 + 0.5 / size
    im = bpy.data.images.new("cloth_folds", n, n)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def hood(obj, rig, mat):
    """The pointed hood (qob), resting on the back."""
    b = rig.data.bones
    c = b["Neck"].head_local.copy()
    rings = [(0.105, 0.0, 0.035), (0.135, 0.02, 0.03), (0.13, 0.085, -0.04), (0.10, 0.125, -0.13), (0.06, 0.14, -0.22), (0.012, 0.135, -0.33)]
    verts, faces, n = [], [], 12
    for k, (r, back, up) in enumerate(rings):
        for i in range(n):
            a = 2 * math.pi * i / n
            flat = 0.5 if k > 2 else 0.95
            verts.append(c + Vector((r * math.sin(a), back + 0.03 - r * flat * math.cos(a) * (1 if k < 2 else 0.55), up + (0.03 * math.cos(a) * -1 if k < 2 else 0))))
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    me = bpy.data.meshes.new("hood")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name=obj.data.uv_layers.active.name)
    for l in me.loops:
        v = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (0.72 + v.x * 0.5, min(1, v.z / 1.75))
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    h = bpy.data.objects.new("hood", me)
    bpy.context.scene.collection.objects.link(h)
    g = h.vertex_groups.new(name="Spine1")
    g.add(list(range(len(verts))), 1.0, "REPLACE")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    h.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()


def cap(body, rig, colour, fez=False):
    """A close-fitting knitted cap, or a stiff fez, shaped by the skull under it."""
    b = rig.data.bones["Head"]
    skull = [v.co for v in body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices if v.co.z > b.head_local.z + 0.05 and abs(v.co.x) < 0.12]
    top = max(v.z for v in skull)
    band = [v for v in skull if abs(v.z - (top - 0.075)) < 0.012]
    cx, cy = 0.0, (max(v.y for v in band) + min(v.y for v in band)) / 2
    rx, ry = max(v.x for v in band) + 0.008, (max(v.y for v in band) - min(v.y for v in band)) / 2 + 0.008
    rings = [(1.0, top - 0.085), (1.02, top - 0.05), (0.98, top - 0.015), (0.82, top + 0.012), (0.45, top + 0.022), (0.02, top + 0.024)]
    if fez:
        rings = [(1.0, top - 0.085), (1.01, top - 0.05), (0.95, top + 0.0), (0.89, top + 0.050), (0.87, top + 0.056), (0.80, top + 0.058), (0.02, top + 0.058)]
    n = 20
    verts = [(cx + rx * r * math.sin(2 * math.pi * i / n), cy - ry * r * math.cos(2 * math.pi * i / n), z) for r, z in rings for i in range(n)]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    me = bpy.data.meshes.new("cap")
    me.from_pydata(verts, [], faces)
    me.materials.append(material("cap", colour, roughness=0.95))
    for q in me.polygons:
        q.use_smooth = True
    o = bpy.data.objects.new("cap", me)
    bpy.context.scene.collection.objects.link(o)
    o.vertex_groups.new(name="Head").add(list(range(len(verts))), 1.0, "REPLACE")
    m = o.modifiers.new("rig", "ARMATURE")
    m.object = rig


def scarf(body, rig, colour):
    """A headscarf: a cloth shell around the skull and neck, open at the face, resting on the shoulders."""
    mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [q.vertices for q in mesh.polygons])
    b = rig.data.bones
    top = max(v.co.z for v in mesh.vertices)
    tall = top
    base = b["Neck"].head_local.z
    ring = [v.co for v in mesh.vertices if abs(v.co.z - (top - 0.05 * tall)) < 0.012 and abs(v.co.x) < 0.12]
    cy = (max(v.y for v in ring) + min(v.y for v in ring)) / 2
    chin, brow = top - 0.132 * tall, top - 0.040 * tall
    n = 32
    heights = [top - tall * k for k in (0.006, 0.014, 0.028, 0.041, 0.06, 0.08, 0.1, 0.118, 0.134)] + [base + 0.045, base + 0.02, base - 0.005, base - 0.03]
    radii = []
    for z in heights:
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            out = Vector((math.sin(a), -math.cos(a), 0))
            hit = tree.ray_cast(Vector((0, cy, z)) + out * 0.3, -out, 0.3)
            row.append((0.3 - hit[3] if hit[0] else 0.02) + 0.013)
        radii.append(row)
    for k in range(9, len(heights)):
        for i in range(n):
            a = 2 * math.pi * i / n
            front = max(0.0, math.cos(a))
            wide = math.hypot(0.080 * math.sin(a), 0.086 * math.cos(a)) + (0.0, 0.006, 0.014, 0.018)[k - 9] - (0.042, 0.040, 0.030, 0.016)[k - 9] * front
            radii[k][i] = min(max(radii[k][i], wide), wide + 0.012 * (1 - front))
    for _ in range(2):
        radii = [[(r[i - 1] + 2 * r[i] + r[(i + 1) % n]) / 4 for i in range(n)] for r in radii]
    verts = [(math.sin(2 * math.pi * i / n) * radii[k][i], cy - math.cos(2 * math.pi * i / n) * radii[k][i], z - (0.012 * math.cos(6 * math.pi * i / n) if k > 10 else 0)) for k, z in enumerate(heights) for i in range(n)]
    pole = len(verts)
    verts.append((0, cy, top + 0.013))
    faces = [(pole, i, (i + 1) % n) for i in range(n)]
    for k in range(len(heights) - 1):
        middle = (heights[k] + heights[k + 1]) / 2
        for i in range(n):
            a = abs(((i + 0.5) / n * 360 + 180) % 360 - 180)
            if chin < middle < brow and a < 52 - 14 * abs((middle - (chin + brow) / 2) / (brow - chin)) * 2:
                continue
            j = (i + 1) % n
            faces.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j))
    me = bpy.data.meshes.new("scarf")
    me.from_pydata(verts, [], faces)
    m = material("scarf", colour, roughness=0.9)
    m.use_backface_culling = False
    me.materials.append(m)
    for q in me.polygons:
        q.use_smooth = True
    o = bpy.data.objects.new("scarf", me)
    bpy.context.scene.collection.objects.link(o)
    for bone, rows in (("Head", range(0, 9)), ("Neck", (9, 10)), ("Spine1", (11, 12))):
        o.vertex_groups.new(name=bone).add([k * n + i for k in rows for i in range(n)] + ([pole] if bone == "Head" else []), 1.0, "REPLACE")
    o.modifiers.new("rig", "ARMATURE").object = rig


def build_avatar(name, p):
    """Somebody of the Rocketbox library: "avatar" gives the clothes, "face" another head."""
    body, joints, where = avatars.load(AVATARS, p["avatar"])
    meshes, face = [body], None
    dyes = p.get("dye", ())
    size = 2048 if p["clips"] == "player" else 1536
    if p.get("face"):
        avatars.keep(body, ("body",))
        head, other, there = avatars.load(AVATARS, p["face"])
        avatars.keep(head, ("head", "opacity"))
        head.data.transform(Matrix.Translation(joints["Neck"] - other["Neck"]))
        joints["Head"] = joints["Neck"] + other["Head"] - other["Neck"]
        face = avatars.dress(head, there, p["tone"], (), None, size)
        meshes.append(head)
    avatars.dress(body, where, p["tone"], dyes, face, size)
    if p.get("slippers"):
        avatars.in_slippers(body, joints)
    if p.get("size"):
        for m in meshes:
            avatars.resize(m, {}, p["size"])
        for n in joints:
            joints[n] = joints[n] * p["size"]
    rig = avatars.armature(joints, meshes)
    if p.get("cap"):
        cap(meshes[-1], rig, p["cap"], bool(p.get("fez")))
    if p["clips"] != "player":
        for m in meshes:
            decimate_body(m, 9500)
    return rig


def build(name, p):
    reset()
    if p.get("avatar"):
        finish_person(name, p, build_avatar(name, p))
        return
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    info = TargetService.get_default_macro_info_dict()
    info.update(gender=0.0 if p.get("female") else 1.0, age=p["age"], muscle=p["muscle"], weight=p["weight"], height=p["height"], proportions=0.65)
    info["race"] = {"asian": 0.05, "caucasian": 0.75, "african": 0.20}
    body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=0.1, macro_detail_dict=info)
    rig = HumanService.add_builtin_rig(body, "cmu_mb")
    parts = []

    def add(kind, folder, change=None, size=1024, roughness=0.85, cutout=False, triangles=None):
        d = DATA / kind / folder
        f = next(d.glob("*.mhclo"))
        o = HumanService.add_mhclo_asset(str(f), body, asset_type=kind.capitalize(), subdiv_levels=0, material_type="MAKESKIN")
        tex = {}
        for m in sorted(d.glob("*.mhmat")):
            tex = tex or mhmat(m)
        if kind == "eyes":
            tex = mhmat(DATA / "eyes/materials/brown.mhmat")
        normal = tex.get("normalmapTexture")
        # Made later: loading the next asset would delete an unused material.
        mat = lambda: material(folder, image(tex["diffuseTexture"], size, change, folder), image(normal, size, None, folder + "_normal") if normal and not cutout else None, roughness, cutout)
        parts.append((o, mat, triangles))
        return o

    def recolour(target, long_sleeves=False):
        def change(px):
            import numpy as np
            rgb = px[:, :3]
            light = rgb.mean(axis=1)
            # The shirt fills the top of the texture. Lifting its darks hides the printed logo.
            side = int(len(px) ** 0.5)
            row, column = np.arange(len(px)) // side / side, np.arange(len(px)) % side / side
            white = ((row > 0.58) | (long_sleeves & (row < 0.4) & (column > 0.75))).astype(np.float32)
            goal = np.clip(light, 0.79, 0.83)[:, None] ** 0.9 * np.array(target)
            px[:, :3] = rgb * (1 - white[:, None]) + goal * white[:, None]
            return px
        return change

    def tinted(target):
        def change(px):
            import numpy as np
            px[:, :3] = np.clip(px[:, :3] * np.array(target), 0, 1)
            return px
        return change

    def leather(target):
        """Gives dark shoes the colour of babouches. The seams and the wear stay."""
        def change(px):
            import numpy as np
            light = px[:, :3].mean(axis=1)
            px[:, :3] = np.clip(np.array(target) * (0.72 + 0.28 * light / max(float(np.median(light)), 1e-3))[:, None], 0, 1)
            return px
        return change

    def shirt(target, stripe=None, jeans=None):
        """Paints the shirt, and its printed logo, in one plain colour, or striped. The jeans stay, or take a tint."""
        def change(px):
            import numpy as np
            side = int(len(px) ** 0.5)
            row, column = np.arange(len(px)) // side / side, np.arange(len(px)) % side / side
            cloth = (row > 0.585) | ((column > 0.725) & (row > 0.12))
            weave = 0.93 + 0.07 * (((np.arange(len(px)) // side) + (np.arange(len(px)) % side)) % 4 < 2)
            goal = np.array(target)[None, :] * weave[:, None]
            if stripe:
                goal = np.where(((row * 34) % 1 < 0.42)[:, None], np.array(stripe)[None, :] * weave[:, None], goal)
            legs = np.clip(px[:, :3] * np.array(jeans), 0, 1) if jeans else px[:, :3]
            px[:, :3] = np.where(cloth[:, None], goal, legs)
            return px
        return change

    for c, colour in p.get("clothes", {}).items():
        if colour and colour[0] in ("shirt", "tint", "leather"):
            add("clothes", c, {"shirt": shirt, "tint": tinted, "leather": leather}[colour[0]](*colour[1:]), triangles=2500 if "suit" in c else 500)
            continue
        add("clothes", c, recolour(colour, c.endswith("02")) if colour else None, triangles=(4200 if "suit" in c else 1400) if p["clips"] == "player" else (2500 if "suit" in c else 500))
    if p["hair"] and not p.get("face"):
        def darker(px):
            px[:, :3] *= 0.55
            return px
        add("hair", p["hair"], darker, 512, 0.6, True, 1800 if p["clips"] == "player" else 800)
    if not p.get("face"):
        add("eyebrows", "eyebrow001", None, 256, 0.9, True)
        add("eyes", "low-poly", None, 256, 0.25)
    if p.get("robe"):
        parts.append((robe(body, p["robe"], rig, narrow=bool(p.get("cards"))), None, None))
    if p.get("jabador"):
        jabador(body, rig, *p["jabador"])
    if p.get("selham"):
        selham(body, rig, *p["selham"])
        hide_under_coat()
    if p.get("kit"):
        _, worn = football_kit.wear(body, rig, KITS[p["kit"]])
    head, face = avatars.head_for(rig, AVATARS, p["face"], p["tone"]) if p.get("face") else (body, None)
    if p.get("cap"):
        cap(head, rig, p["cap"], bool(p.get("fez")))
    if p.get("scarf"):
        scarf(body, rig, p["scarf"])

    tone = p["tone"]

    def tanned(px):
        import numpy as np
        # Hands and feet of the same colour as the face.
        px[:, :3] = np.clip(px[:, :3] * (np.array(tone) if face is None else face / np.median(px[:, :3], axis=0)), 0, 1)
        return px
    skin = next((DATA / "skins" / p["skin"]).glob("*.mhmat"))
    skin_mat = material("skin", image(mhmat(skin)["diffuseTexture"], 1024, tanned, "skin"), roughness=0.55)
    for o, mat, triangles in parts:
        if mat:
            finish(o, mat(), triangles)
    finish(body, skin_mat, None)
    if p.get("face"):
        behead(body, rig, 0.02 if p.get("kit") else -0.01)
    if p.get("robe") or p.get("jabador"):
        drop_hidden(body, rig, 0.17 if p.get("cards") else 0.035)
    if p.get("kit"):
        football_kit.drop_hidden(body, rig, worn)
        football_kit.soles(KITS[p["kit"]])
    decimate_body(body, 5500 if p["clips"] == "player" else 3000)
    finish_person(name, p, rig)


def behead(body, rig, more=-0.01):
    """Our own head makes room for the one of the library. The neck of the new one goes down to the collar."""
    neck = rig.data.bones["Neck"].head_local.z
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > neck + more and abs(v.co.x) < 0.14], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()


def finish_person(name, p, rig):
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH":
            o.parent = rig
    ground(rig)
    clips(name, p, rig)
    if p.get("selham"):
        swing_coat(rig)
    if p["clips"] != "player":
        for prop in p.get("props", []):
            crowd.attach(prop, rig, SCANS)
        crowd.merge(rig, name)
    total = sum(len(q.vertices) - 2 for o in bpy.context.scene.objects if o.type == "MESH" for q in o.data.polygons)
    if PREVIEW:
        preview(name, rig)
    export(name, rig)
    size = max((o.matrix_world @ Vector(c)).z for o in bpy.context.scene.objects if o.type == "MESH" for c in o.bound_box)
    print(f"BUILT {name}: {total} triangles, {size:.2f} m, clips {[a.name for a in bpy.data.actions]}")


def drop_hidden(body, rig, bare=0.035):
    """Removes skin that the robe covers completely. `bare` is how much of the forearm stays, for
    those who are seen from above, into their sleeves."""
    b = rig.data.bones
    high, low = b["Neck"].head_local.z - 0.03, 0.16
    hand, elbow = b["LeftHand"].head_local, b["LeftForeArm"].head_local
    fore = (hand - elbow).normalized()
    # The arm rests at a slant: what the sleeve hides is measured along the forearm.
    covered = lambda p: abs(p.x) < elbow.x or (hand - Vector((abs(p.x), p.y, p.z))).dot(fore) > bare
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if low < v.co.z < high and covered(v.co)], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()


def decimate_body(body, triangles):
    count = sum(len(q.vertices) - 2 for q in body.data.polygons)
    if count > triangles:
        bpy.context.view_layer.objects.active = body
        d = body.modifiers.new("d", "DECIMATE")
        d.ratio = triangles / count
        bpy.ops.object.modifier_move_to_index(modifier="d", index=0)
        bpy.ops.object.modifier_apply(modifier="d")


def ground(rig):
    for o in [rig] + [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        for q in bpy.context.selected_objects:
            q.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


# --- Animation ----------------------------------------------------------------

def clips(name, p, rig):
    run = mo.Bvh(MOCAP / "09_01.bvh")
    sk = mo.Skeleton(rig, run)
    scale = sk.leg / run.leg
    cycle = mo.make_loop(mo.in_place(mo.face_forward(mo.sample(run, 0.05, run.seconds() - 0.05)), 0.4), 0.55, 0.85, 0.13)
    sk.bake("run", cycle, scale)
    idle = standing(sk, scale, cycle[0][1])
    sk.bake("idle", idle, scale)
    if p.get("cards"):
        for unused in ("run", "idle"):
            bpy.data.actions.remove(bpy.data.actions[unused])
        crowd.cards(sk, idle, scale, bool(p.get("floor")))
        return
    if p["clips"] == "player":
        player_clips(sk, scale, cycle, idle)
        if p.get("jabador"):
            proud_clip(sk, scale, idle)
        if p.get("jabador") or p.get("tops") or p.get("kit"):
            top_clips(sk, scale, idle)
        if p.get("kit"):
            football_kit.kick_clips(mo, sk, MOCAP, idle[0], cycle)
            for unused in ("wind", "cast", "slide", "throw", "cheer", "grief"):
                bpy.data.actions.remove(bpy.data.actions[unused])
            football_kit.keeper_clips(mo, sk, idle[0], scale)
        return
    bpy.data.actions.remove(bpy.data.actions["idle"])
    sk.bake("idle", waiting(sk, scale, cycle[0][1], name), scale)
    stroll = mo.Bvh(MOCAP / "35_01.bvh")
    walk = mo.make_loop(mo.in_place(mo.face_forward(mo.sample(stroll, 0.3, stroll.seconds() - 0.2)), 0.4), 0.85, 1.35, 0.2)
    sk.bake("walk", walk, sk.leg / stroll.leg)
    if p["clips"] in crowd.ACTS:
        crowd.act(sk, p["clips"], walk, waiting(sk, scale, cycle[0][1], name) if p["clips"] in crowd.WALKING else idle, sk.leg / stroll.leg, scale)
        return
    if p["clips"] == "pull":
        # Leaning into the load, both hands on the shafts of the cart behind, and really walking.
        arms = {side + bone: (x * k[0], k[1], k[2]) for side, x in (("Left", 1), ("Right", -1)) for bone, k in
                (("Arm", (0.42, 0.30, -0.86)), ("ForeArm", (0.12, 0.22, -0.97)), ("Hand", (0.0, 0.10, -1.0)))} | {"Head": (0, -0.10, 1)}
        sk.bake("act", [mo.aimed(sk, mo.turned(f, set(UPPER), (1, 0, 0), 14), arms) for f in walk], sk.leg / stroll.leg)
        return
    if p["clips"] in ("shout", "sweep"):
        worker_clip(sk, scale, idle, p["clips"])
        return
    for file, length in p["clips"]:
        src = mo.Bvh(MOCAP / f"{file}.bvh")
        frames = mo.sample(src, 0.5, min(src.seconds() - 0.3, 15.0))[::1]
        frames = mo.in_place(mo.face_forward(frames), 0.35)
        sk.bake("act", mo.make_loop(frames[::2], length * 0.35, length * 0.5, 0.2) if False else mo.make_loop(frames, length * 0.6, length, 0.35), scale)


def waiting(sk, scale, bones, name):
    """How people of the street stand: the weight goes from one leg to the other, the head follows
    what passes, a hand moves. Eight seconds, and everybody has their own rhythm."""
    import random
    rng = random.Random(name)
    base = (Vector((0, 0, 0)), {n: Quaternion() for n in bones})
    count, frames = 8 * mo.FPS, []
    a, b, c, d = (rng.uniform(0, 2 * math.pi) for _ in range(4))
    side = rng.choice((-1, 1))
    for i in range(count + 1):
        p = 2 * math.pi * i / count
        breath = math.sin(4 * p)
        # Stays on one leg for a while, then changes.
        shift = math.tanh(2.6 * math.sin(p + a)) * 0.034
        look = 26 * math.tanh(1.8 * math.sin(p + b)) + 14 * math.sin(2 * p + c)
        hand = max(0.0, math.sin(p + d)) ** 4
        aims = {"Spine": (-shift * 0.9, 0.02, 1), "Spine1": (shift * 0.6 + 0.01 * breath, 0.05 + 0.02 * breath, 1), "Head": (-shift, -0.06, 1)}
        for s, x in (("Left", 1), ("Right", -1)):
            rest = max(0.0, -x * shift / 0.034)
            aims[s + "UpLeg"] = (0.10 * x - shift / 0.86, -0.04 - 0.12 * rest, -1)
            aims[s + "Leg"] = (0.05 * x - shift / 0.86, 0.06 + 0.14 * rest, -1)
            k = hand if x == side else 0.0
            aims[s + "Arm"] = (0.24 * x, 0.06 + 0.02 * breath - 0.22 * k, -0.97)
            aims[s + "ForeArm"] = ((0.06 - 0.42 * k) * x, -0.28 + 0.02 * breath - 0.62 * k, -0.95 + 0.95 * k)
            aims[s + "Hand"] = ((-0.02 - 0.5 * k) * x, -0.30 - 0.5 * k, -0.95 + 1.0 * k)
        f = mo.turned(mo.aimed(sk, base, aims), {"Head"}, (0, 0, 1), look)
        f = mo.turned(f, {"Neck", "Neck1"}, (0, 0, 1), look * 0.4)
        frames.append((Vector((shift, 0, sk.hips.z - 0.014 - abs(shift) * 0.1)) / scale, f[1]))
    return frames


def standing(sk, scale, bones):
    """Relaxed standing with breathing, hand-posed, 2 seconds."""
    base = (Vector((0, 0, 0)), {n: Quaternion() for n in bones})
    frames = []
    for i in range(2 * mo.FPS + 1):
        w = math.sin(2 * math.pi * i / (2 * mo.FPS))
        aims = {"Spine1": (0.015 * w, 0.05 + 0.02 * w, 1), "Head": (0.02 * w, -0.06, 1)}
        for side, x in (("Left", 1), ("Right", -1)):
            aims[side + "UpLeg"] = (0.10 * x, -0.04, -1)
            aims[side + "Leg"] = (0.05 * x, 0.06, -1)
            aims[side + "Arm"] = (0.24 * x, 0.06 + 0.02 * w, -0.97)
            aims[side + "ForeArm"] = (0.06 * x, -0.28 + 0.02 * w, -0.95)
            aims[side + "Hand"] = (-0.02 * x, -0.30, -0.95)
        f = mo.aimed(sk, base, aims)
        frames.append((Vector((0.01 * w, 0, sk.hips.z - 0.012)) / scale, f[1]))
    return frames


UPPER = ("Spine", "Spine1", "Neck", "Neck1", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftFingerBase", "LeftHandFinger1", "LThumb",
         "RightShoulder", "RightArm", "RightForeArm", "RightHand", "RightFingerBase", "RightHandFinger1", "RThumb")


def worker_clip(sk, scale, idle, kind):
    """Hand-posed loops for people holding a tool in the right hand."""
    frames, count = [], 48
    base = idle[0]
    for i in range(count + 1):
        w, w2 = math.sin(2 * math.pi * i / count), math.sin(4 * math.pi * i / count)
        if kind == "shout":
            f = mo.turned(base, set(UPPER), (0, 0, 1), 14 * w)
            f = mo.turned(f, set(UPPER), (1, 0, 0), -5 + 3 * w2)
            f = mo.aimed(sk, f, {"RightArm": (-0.70, -0.45, -0.35), "RightForeArm": (0.62, -0.55, 0.42), "RightHand": (0.55, -0.6, 0.55),
                                 "LeftArm": (0.62, -0.25, 0.55 + 0.12 * w2), "LeftForeArm": (0.05 + 0.45 * w2, -0.25, 0.9), "LeftHand": (0.6 * w2, -0.2, 0.9)})
        else:
            f = mo.turned(base, set(UPPER), (1, 0, 0), 20)
            f = mo.aimed(sk, f, {"RightArm": (-0.15, -0.45, -0.88), "RightForeArm": (0.28, -0.88, -0.38), "RightHand": (0.35, -0.8, -0.45),
                                 "LeftArm": (0.22, -0.22, -0.95), "LeftForeArm": (-0.72, -0.62, 0.32), "LeftHand": (-0.8, -0.55, 0.1)})
            f = mo.turned(f, set(UPPER), (0, 0, 1), 24 * w)
        frames.append((Vector((0.02 * w, 0, sk.hips.z - 0.015)) / scale, f[1]))
    sk.bake("act", frames, scale)
    if not SCANS:
        return
    rig = sk.obj
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    hand = {n: rig.pose.bones[n].tail.copy() for n in ("RightHand", "LeftHand")}
    if kind == "shout":
        mouth = rig.pose.bones["Head"].head.lerp(rig.pose.bones["Head"].tail, 0.15) + Vector((-0.01, -0.13, 0.0))
        at = Matrix.Translation(mouth + Vector((0, -0.20, -0.17))) @ Matrix.Rotation(math.pi / 2, 4, "Z")
        held(rig, "Megaphone_01", at, 900)
    else:
        axis = (hand["LeftHand"] - hand["RightHand"]).normalized()
        foot = hand["RightHand"] - axis * ((hand["RightHand"].z - 0.03) / axis.z)
        held(rig, "wooden_broom", Matrix.Translation(foot) @ axis.to_track_quat("Z", "Y").to_matrix().to_4x4(), 2600, (hand["LeftHand"] - foot).length + 0.12)


def held(rig, name, at, triangles, length=None):
    """Puts a scanned tool in the right hand, given where it is on the first frame of "act".
    `length` stretches a handle, so that both hands reach it."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SCANS / name / f"{name}.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    w = o.modifiers.new("w", "WELD")
    w.merge_threshold = 0.0002
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, triangles / sum(len(q.vertices) - 2 for q in o.data.polygons))
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    for m in o.data.materials:
        for link in [l for l in m.node_tree.links if l.to_socket.name == "Alpha"]:
            m.node_tree.links.remove(link)
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and max(n.image.size) > 256:
                n.image.scale(256, 256)
                n.image.pack()
    o.data.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    if length:
        o.data.transform(Matrix.Diagonal((1, 1, length / max(v.co.z for v in o.data.vertices), 1)))
    pose, rest = rig.pose.bones["RightHand"].matrix, rig.data.bones["RightHand"].matrix_local
    o.data.transform((pose @ rest.inverted()).inverted() @ at)
    o.name = name
    o.vertex_groups.clear()
    o.vertex_groups.new(name="RightHand").add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    o.parent = rig
    o.modifiers.new("rig", "ARMATURE").object = rig


SLIDE_TURN = 52


def player_clips(sk, scale, cycle, idle):
    # Jump: a real running leap. The game moves the body up, so its height is flattened here.
    leap = mo.Bvh(MOCAP / "49_04.bvh")
    frames = mo.face_forward(mo.sample(leap, 0, leap.seconds()))
    stand = sorted(f[0].z for f in frames)[len(frames) // 3]
    peak = max(range(len(frames)), key=lambda i: frames[i][0].z)
    half = 9
    air = frames[max(0, peak - half):peak + half + 2]
    air = [(Vector((0, 0, stand)), f[1]) for f in air]
    sk.bake("jump", air, scale)

    # Slide: hip on the ground, one leg stretched in front, the other folded, one hand behind.
    base = (Vector((0, 0, 0)), {n: Quaternion() for n in cycle[0][1]})
    lean = mo.turned(base, set(base[1]), (1, 0, 0), -52)

    def pose(kick, sway, low):
        f = mo.aimed(sk, lean, {
            "Spine": (0.02 * sway, 0.62, 0.78), "Spine1": (0.03 * sway, 0.42, 0.9), "Neck": (0, 0.05, 1), "Neck1": (0, -0.1, 1), "Head": (0, -0.12, 1),
            "RightUpLeg": (-0.10, -0.97, 0.10 + kick), "RightLeg": (-0.05, -0.99, -0.12 + kick * 0.5), "RightFoot": (-0.05, -0.55, 0.83), "RightToeBase": (-0.05, -0.3, 0.95),
            "LeftUpLeg": (0.52, -0.80, 0.22), "LeftLeg": (-0.62, 0.66, -0.34), "LeftFoot": (-0.75, 0.55, -0.1), "LeftToeBase": (-0.85, 0.45, 0),
            "LeftShoulder": (0.9, 0.2, 0.3), "LeftArm": (0.45, 0.72, -0.52), "LeftForeArm": (0.18, 0.35 + 0.05 * sway, -0.92), "LeftHand": (0.2, 0.8, -0.35),
            "RightShoulder": (-0.9, 0, 0.35), "RightArm": (-0.78, -0.25 + 0.06 * sway, 0.45), "RightForeArm": (-0.42, -0.62, 0.66 + 0.06 * sway), "RightHand": (-0.3, -0.6, 0.75),
        })
        return Vector((0, 0, low / scale)), f[1]
    # Turned towards the side, so that the stretched leg shows from the chase camera.
    side = lambda f: mo.turned(f, set(f[1]), (0, 0, 1), SLIDE_TURN)
    keys = [pose(0.16, -1, 0.30), pose(0.0, 0, 0.17), pose(0.04, 1, 0.165), pose(0.0, 0.2, 0.17), pose(0.05, -0.8, 0.165)]
    keys = [side(k) for k in keys]
    slide = []
    for a, b, n in zip(keys, keys[1:], (4, 6, 6, 6)):
        slide += [mo.blend(a, b, i / n) for i in range(n)]
    sk.bake("slide", slide + [keys[-1]], scale)

    # Throw: right arm winds up behind the head, whips forwards, and follows through.
    b0 = idle[0]
    up = mo.turned(b0, {"Spine", "Spine1", "Neck", "Neck1", "Head", "LeftShoulder", "RightShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"}, (0, 0, 1), -28)
    fw = mo.turned(b0, {"Spine", "Spine1", "Neck", "Neck1", "LeftShoulder", "RightShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"}, (0, 0, 1), 24)
    wind = mo.aimed(sk, up, {"RightArm": (-0.75, 0.45, 0.5), "RightForeArm": (0.1, 0.45, 0.9), "RightHand": (0.1, 0.75, 0.6), "LeftArm": (0.65, -0.65, -0.1), "LeftForeArm": (0.1, -0.95, 0.2)})
    whip = mo.aimed(sk, fw, {"RightArm": (-0.45, -0.75, 0.5), "RightForeArm": (-0.1, -0.95, 0.3), "RightHand": (0, -0.95, -0.1), "LeftArm": (0.6, 0.3, -0.75), "LeftForeArm": (0.3, -0.5, -0.6)})
    down = mo.aimed(sk, fw, {"RightArm": (-0.1, -0.75, -0.55), "RightForeArm": (0.3, -0.75, -0.55), "RightHand": (0.3, -0.6, -0.7), "LeftArm": (0.55, 0.45, -0.75), "LeftForeArm": (0.3, -0.2, -0.8)})
    throw = []
    for a, b, n in ((b0, wind, 4), (wind, whip, 3), (whip, down, 4), (down, b0, 6)):
        throw += [mo.blend(a, b, (i / n) ** 1.3) for i in range(n)]
    sk.bake("throw", throw + [b0], scale)


def proud_clip(sk, scale, idle):
    """Shows the new clothes: opens the arms, looks down at them, hand on the heart to say thanks."""
    still = idle[0]
    open_arms = mo.aimed(sk, still, {"LeftArm": (0.72, -0.30, -0.55), "LeftForeArm": (0.62, -0.62, 0.10), "LeftHand": (0.6, -0.65, 0.3),
                                     "RightArm": (-0.72, -0.30, -0.55), "RightForeArm": (-0.62, -0.62, 0.10), "RightHand": (-0.6, -0.65, 0.3), "Head": (0, -0.05, 1)})
    looks = mo.aimed(sk, open_arms, {"Spine1": (0.04, -0.02, 1), "Neck": (0.05, -0.30, 1), "Head": (0.12, -0.55, 1)})
    heart = mo.aimed(sk, still, {"RightArm": (-0.42, -0.42, -0.72), "RightForeArm": (0.72, -0.42, 0.42), "RightHand": (0.92, -0.10, 0.18),
                                 "Spine1": (0, -0.12, 1), "Neck": (0, -0.2, 1), "Head": (0, -0.28, 1)})
    frames = []
    for a, c, n in ((still, open_arms, 16), (open_arms, looks, 14), (looks, looks, 16), (looks, open_arms, 12), (open_arms, heart, 18), (heart, heart, 26), (heart, still, 18), (still, still, 14)):
        frames += [mo.blend(a, c, (lambda t: t * t * (3 - 2 * t))(i / n)) for i in range(n)]
    sk.bake("act", frames + [still], scale)


def top_clips(sk, scale, idle):
    """The game of tops: winding the string, casting the top, watching it, joy and despair."""
    still = idle[0]
    ease = lambda t: t * t * (3 - 2 * t)
    holds = {"LeftArm": (0.30, -0.12, -0.95), "LeftForeArm": (-0.42, -0.86, 0.10), "LeftHand": (-0.55, -0.80, 0.10),
             "Spine1": (0, -0.10, 1), "Neck": (0, -0.38, 1), "Head": (0, -0.62, 1)}
    frames = []
    for i in range(20):
        a = 2 * math.pi * i / 20
        x, z = math.cos(a), math.sin(a)
        frames.append(mo.aimed(sk, still, holds | {"RightArm": (-0.36 - 0.05 * x, -0.12, -0.92 + 0.04 * z), "RightForeArm": (0.44 + 0.13 * x, -0.80, 0.20 + 0.20 * z), "RightHand": (0.70, -0.68, 0.05 + 0.25 * z)}))
    sk.bake("wind", frames + [frames[0]], scale)

    # Over the shoulder, down towards the ground, and the string snatched back.
    up = mo.aimed(sk, still, {"RightArm": (-0.62, 0.30, 0.50), "RightForeArm": (0.05, -0.10, 1.0), "RightHand": (0.05, -0.30, 1.0), "LeftArm": (0.42, -0.50, -0.70),
                              "LeftForeArm": (0.05, -0.95, 0.0), "LeftHand": (0, -1, 0), "Spine1": (-0.10, 0.10, 1), "Head": (0, -0.30, 1)})
    down = mo.aimed(sk, still, {"Spine": (0, -0.35, 1), "Spine1": (0.08, -0.62, 1), "Neck": (0, -0.62, 1), "Head": (0, -0.80, 1), "RightArm": (-0.12, -0.80, -0.55), "RightForeArm": (0.02, -0.88, -0.48),
                                "RightHand": (0, -0.85, -0.55), "LeftArm": (0.55, 0.42, -0.72), "LeftForeArm": (0.32, 0.05, -0.95), "LeftHand": (0.2, 0, -1)})
    back = mo.aimed(sk, down, {"RightArm": (-0.55, 0.55, -0.55), "RightForeArm": (-0.10, -0.72, -0.30), "RightHand": (0, -0.95, 0.10), "Spine1": (-0.05, -0.48, 1)})
    watch = mo.aimed(sk, still, {"Spine": (0, -0.12, 1), "Spine1": (0, -0.30, 1), "Neck": (0, -0.50, 1), "Head": (0, -0.72, 1), "LeftArm": (0.34, -0.12, -0.92), "LeftForeArm": (0.02, -0.72, -0.66),
                                 "LeftHand": (0, -0.8, -0.5), "RightArm": (-0.34, -0.12, -0.92), "RightForeArm": (-0.02, -0.72, -0.66), "RightHand": (0, -0.8, -0.5)})
    frames = []
    for a, c, n in ((still, up, 8), (up, down, 5), (down, back, 5), (back, back, 8), (back, watch, 14)):
        frames += [mo.blend(a, c, ease(i / n)) for i in range(n)]
    sk.bake("cast", frames + [watch], scale)

    # Follows the tops with the eyes, shifting the hands.
    left = mo.aimed(sk, watch, {"Head": (0.28, -0.70, 1), "LeftForeArm": (-0.15, -0.90, -0.30), "RightForeArm": (0.12, -0.60, -0.75)})
    right = mo.aimed(sk, watch, {"Head": (-0.28, -0.74, 1), "Spine1": (0, -0.38, 1), "RightForeArm": (0.15, -0.92, -0.25)})
    frames = []
    for a, c, n in ((watch, left, 22), (left, left, 8), (left, right, 30), (right, right, 8), (right, watch, 22)):
        frames += [mo.blend(a, c, ease(i / n)) for i in range(n)]
    sk.bake("watch", frames + [watch], scale)

    fist = lambda k: mo.aimed(sk, still, {"LeftShoulder": (0.90, 0.05, 0.42), "RightShoulder": (-0.90, 0.05, 0.42), "LeftArm": (0.62, -0.18, 0.42 + 0.30 * k), "LeftForeArm": (0.10, -0.20, 1), "LeftHand": (-0.1, -0.2, 1), "RightArm": (-0.62, -0.18, 0.42 + 0.30 * k),
                                          "RightForeArm": (-0.10, -0.20, 1), "RightHand": (0.1, -0.2, 1), "Spine1": (0, 0.06 * k, 1), "Head": (0, 0.10 * k, 1)})
    low, high = fist(-0.6), fist(1.0)
    frames = []
    for i in range(18):
        k = 0.5 - 0.5 * math.cos(2 * math.pi * i / 18)
        f = mo.blend(low, high, k)
        frames.append((f[0] + Vector((0, 0, 0.03 * k)) / scale, f[1]))
    sk.bake("cheer", frames + [frames[0]], scale)

    # Both hands on the head: how could it fall?
    grief = mo.aimed(sk, still, {"LeftShoulder": (0.88, 0.05, 0.46), "RightShoulder": (-0.88, 0.05, 0.46), "LeftArm": (0.80, -0.30, 0.52), "LeftForeArm": (-0.80, 0.06, 0.60), "LeftHand": (-0.86, 0.12, 0.20), "RightArm": (-0.80, -0.30, 0.52), "RightForeArm": (0.80, 0.06, 0.60),
                                 "RightHand": (0.86, 0.12, 0.20), "Spine1": (0, -0.06, 1), "Neck": (0, -0.20, 1), "Head": (0, -0.35, 1)},
                     palms={"Left": (-0.30, 0.0, -0.95), "Right": (0.30, 0.0, -0.95)})
    shakes = [mo.aimed(sk, grief, {"Spine1": (x, -0.08, 1), "Head": (x * 2, -0.38, 1)}) for x in (-0.07, 0.07)]
    frames = []
    for a, c, n in ((shakes[0], shakes[1], 20), (shakes[1], shakes[0], 20)):
        frames += [mo.blend(a, c, ease(i / n)) for i in range(n)]
    sk.bake("grief", frames + [shakes[0]], scale)


# --- Output -------------------------------------------------------------------

def preview(name, rig):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = 380, 480
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.7, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3
    sun.rotation_euler = (0.8, 0.2, -0.6)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    floor = bpy.data.meshes.new("floor")
    floor.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    fo = bpy.data.objects.new("floor", floor)
    for o in (sun, cam, fo):
        sc.collection.objects.link(o)
    sc.camera = cam
    if "--close" in sys.argv:
        sc.render.resolution_x, sc.render.resolution_y = 520, 720
        cam.data.lens = 62
    shots = []
    views = {"front": (-1.6, -3.4, 1.5), "back": (1.0, 3.6, 2.2), "side": (-3.8, 0.0, 1.1), "chase": (0.0, 3.9, 2.6)}
    if name in ("hamza", "simo_jabador"):
        plan = [("idle", 0.3, "front"), ("wind", 0.1, "front"), ("wind", 0.6, "side"), ("cast", 0.2, "side"), ("cast", 0.32, "side"), ("cast", 0.55, "side"), ("watch", 0.1, "front"), ("cheer", 0.5, "front"), ("grief", 0.2, "side"), ("grief", 0.2, "front")]
    elif name[:4] == "kid_" and name > "kid_b":
        plan = [("act", 0.2, "front"), ("act", 0.6, "side")]
    elif name == "jabador_run":
        plan = [("idle", 0.3, "front"), ("act", 0.2, "front"), ("act", 0.3, "front"), ("act", 0.7, "front"), ("run", 0.1, "side"), ("run", 0.35, "side"), ("run", 0.6, "back"), ("slide", 0.6, "side"), ("jump", 0.5, "side"), ("throw", 0.45, "side")]
    elif name == "simo" and "--close" in sys.argv:
        plan = [("idle", 0.3, "front")] + [("run", k / 6, "chase") for k in range(6)] + [("run", 0.1, "side"), ("run", 0.6, "front"), ("jump", 0.5, "chase")]
    elif name == "simo":
        plan = [("idle", 0.3, "front"), ("run", 0.1, "side"), ("run", 0.35, "side"), ("run", 0.6, "back"), ("jump", 0.5, "side"), ("slide", 0.1, "side"), ("slide", 0.6, "back"), ("slide", 0.6, "chase"), ("throw", 0.25, "side"), ("throw", 0.45, "side")]
    else:
        plan = [("idle", 0.3, "front"), ("act", 0.2, "front"), ("act", 0.5, "front"), ("act", 0.8, "side"), ("walk", 0.3, "chase")]
    for i, (clip, t, view) in enumerate(plan):
        a = bpy.data.actions[clip]
        rig.animation_data.action = a
        if hasattr(rig.animation_data, "action_slot") and a.slots:
            rig.animation_data.action_slot = a.slots[0]
        sc.frame_set(int(1 + (a.frame_range[1] - 1) * t))
        cam.location = views[view]
        cam.rotation_euler = (Vector((0, 0, 0.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(PREVIEW / f"{name}_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
    for o in (sun, cam, fo):
        bpy.data.objects.remove(o)


def export(name, rig):
    ad = rig.animation_data
    ad.action = None
    for a in list(bpy.data.actions):
        if a.name.split(".")[0] not in CLIPS:
            bpy.data.actions.remove(a)
            continue
        track = ad.nla_tracks.new()
        track.name = a.name
        track.strips.new(a.name, 1, a)
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", export_yup=True, export_animation_mode="NLA_TRACKS",
                              export_image_format="JPEG" if False else "AUTO", export_optimize_animation_size=True, export_skins=True, export_morph=False)


football_kit.T = sys.modules[__name__]
for who, spec in PEOPLE.items():
    if not ONLY or who in ONLY:
        build(who, spec)
