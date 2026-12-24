"""Writes the obstacle scenes and the four test chunks that use them.

python make_habit_scenes.py <project folder>
People face +z, which is towards the player. x and z are metres from the obstacle's centre.
"""
import math
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
P = "res://characters/people/%s.glb"
H = "res://props/habits/%s.glb"
# name: (lanes wide, [(model, x, z, turn, move_by, turn_by, duration, hop, delay)])
SCENES = {
    "litter": (1, [(H % "litter", 0, 0, 0, (0, 0, 0), 0, 0.45, 0.5, 0)]),
    "overflow": (1, [(H % "overflow", 0, 0, 0, (0, 0, 0), 0, 0.5, 0.25, 0)]),
    "terrace": (1, [(H % "terrace", 0, 0, 0, (0, 0, 0), 0, 0.45, 0.3, 0)]),
    "donkey": (1, [("res://props/animals/donkey.glb", 0, 0, 38, (0, 0, 0), 0, 0.9, 0, 0)]),
    "cart": (1, [((H % "cart", H % "cart_load", P % "porter"), 0, 0, 0, (0, 0, 0), 0, 0.9, 0, 0)]),
    "quarrel": (2, [(P % "quarrel_a", -0.62, 0, 90, (-1.95, 0, -0.4), 0, 0.5, 0, 0), (P % "quarrel_b", 0.62, 0.1, -90, (-3.3, 0, 0.7), 0, 0.75, 0, 0.12)]),
    "gossip": (1, [(P % "elder", -0.42, 0, 75, (0, 0, 0.5), 0, 0.55, 0, 0.1), (P % "quarrel_b", 0.45, 0, -75, (0, 0, -0.5), 0, 0.6, 0, 0)]),
    "seller": (1, [(P % "seller", 0, 0, 0, (0, 0, 0), 0, 0.7, 0, 0), (H % "litter_none", 0, 0, 0, (0, 0, 0), 0, 0, 0, 0)]),
    "sweeper": (1, [(P % "sweeper", 0.1, 0, 0, (0, 0, 0), 0, 0.6, 0, 0), (H % "bucket", -0.65, 0.35, 0, (0, 0, 0), 0, 0.5, 0.2, 0)]),
}
OVER = {"litter": 0.45, "terrace": 0.6}        # low enough to jump over, and how high
# Half the length along the street, for collisions.
LONG = {"litter": 0.6, "overflow": 0.6, "terrace": 0.6, "donkey": 0.95, "cart": 1.7, "quarrel": 0.45, "gossip": 0.4, "seller": 0.4, "sweeper": 0.5}
# Where each thing stands once cleared: x across the street, against the wall.
WALL = {"litter": 3.45, "overflow": 3.4, "terrace": 3.5, "donkey": 3.3, "cart": 3.35, "gossip": 3.6, "seller": 3.6, "sweeper": 3.6}


def node(name, scene, x, z):
    return f'[node name="{name}" parent="." instance=ExtResource("{scene}")]\ntransform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x}, 0, {z})\n'


def obstacle(kind, side, lane_x, narrow=False):
    """One scene per kind and lane, because the way to the wall depends on the lane."""
    lanes, parts = SCENES[kind]
    parts = [p for p in parts if "none" not in p[0]]
    several = lambda m: m if isinstance(m, tuple) else (m,)
    models = sorted({m for p in parts for m in several(p[0])})
    out = ["[gd_scene format=3]", "", '[ext_resource type="Script" path="res://core/obstacle.gd" id="1"]', '[ext_resource type="Script" path="res://core/step_aside.gd" id="2"]']
    out += [f'[ext_resource type="PackedScene" path="{m}" id="m{i}"]' for i, m in enumerate(models)]
    out += ["", f'[node name="{kind.capitalize()}" type="Node3D"]', 'script = ExtResource("1")', f"lanes_wide = {lanes}"] + [f"half_length = {LONG[kind]}"] + (["way_past = 1", f"pass_height = {OVER[kind]}"] if kind in OVER else []) + (["dodges_at = 5.0"] if kind == "donkey" else []) + (["cleared_by_special = false"] if kind == "cart" and narrow else []) + [""]
    for i, (model, x, z, turn, move, turn_by, duration, hop, delay) in enumerate(parts):
        mx, my, mz = move
        if kind in WALL:
            # In a derb people flatten against the wall. A cart has no room to move at all.
            wall = 2.85 if narrow else WALL[kind]
            mx = side * wall - lane_x - x
            if kind in ("overflow", "terrace"):
                turn_by = side * -90
        a = math.radians(turn)
        c, s = round(math.cos(a), 5), round(math.sin(a), 5)
        out += [f'[node name="Part{i + 1}" type="Node3D" parent="."]', f"transform = Transform3D({c}, 0, {s}, 0, 1, 0, {-s}, 0, {c}, {x}, 0, {z})", 'script = ExtResource("2")',
                f"move_by = Vector3({mx:.2f}, {my}, {mz})", f"turn_by = {turn_by}", f"duration = {duration}", f"hop = {hop}", f"delay = {delay}"] + (["looks_ahead = false"] if kind == "cart" else []) + [""]
        for k, m in enumerate(several(model)):
            out += [f'[node name="Model{k + 1}" parent="Part{i + 1}" instance=ExtResource("m{models.index(m)}")]']
            if m.endswith("porter.glb"):
                out += ["transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1.0)"]
            out += [""]
    return "\n".join(out)


def low_rug(index):
    return f'''[gd_scene format=3]

[ext_resource type="Script" path="res://core/obstacle.gd" id="1"]
[ext_resource type="PackedScene" path="res://props/habits/low_rug_{index}.glb" id="2"]

[node name="LowRug" type="Node3D"]
script = ExtResource("1")
way_past = 2
pass_height = 1.15
half_length = 0.12
cleared_by_special = false

[node name="Model" parent="." instance=ExtResource("2")]
'''


# chunk: (street model, turn, [(kind, lane x, z, side it clears to)])
CHUNKS = {
    "street_obstacles_a": ("street_b", 0, [("donkey", -2, -8, -1), ("cart", 2, -10, 1), ("quarrel", -1, -24, -1)]),
    "street_obstacles_b": ("street_b", 0, [("litter", -2, -11, -1), ("terrace", 0, -11, 1), ("litter", 2, -11, 1), ("low_rug_a", -2, -28, 0), ("low_rug_b", 0, -28, 0), ("low_rug_c", 2, -28, 0)]),
    "street_obstacles_c": ("street_b", 0, [("litter", -2, -15, -1), ("seller", 0, -15, 1), ("low_rug_b", 2, -15, 0)]),
    "street_obstacles_d": ("street_b", 0, [("low_rug_c", -2, -2, 0), ("low_rug_a", 0, -2, 0), ("overflow", 2, -2, 1), ("gossip", -2, -19, -1), ("terrace", 0, -19, 1), ("sweeper", 2, -19, 1)]),
    "narrow_a": ("derb_a", 0, [("cart", 2, -5, 1), ("buttress", -2, -20.5, 0), ("seller", 2, -28, 1)]),
    "narrow_b": ("derb_b", 0, [("gossip", -2, -6, -1), ("buttress", 2, -20.5, 0), ("sweeper", -2, -28.5, -1)]),
    "turn_left": ("turn_left", 1, []),
    "turn_right": ("turn_right", -1, []),
}
BUTTRESS = '''[gd_scene format=3]

[ext_resource type="Script" path="res://core/obstacle.gd" id="1"]

[node name="Buttress" type="Node3D"]
script = ExtResource("1")
half_length = 0.7
cleared_by_special = false
'''

folder = ROOT / "props/habits"
for name, (street, turn, rows) in CHUNKS.items():
    files, body = [f"res://maps/medina/models/{street}.glb"], []
    narrow = street.startswith("derb")
    for i, (kind, x, z, side) in enumerate(rows):
        if kind == "buttress":
            file = kind
            (folder / f"{file}.tscn").write_text(BUTTRESS, newline="\n")
        elif kind.startswith("low_rug"):
            file = kind
            (folder / f"{file}.tscn").write_text(low_rug(kind[-1]), newline="\n")
        else:
            file = kind + "_" + {-2: "left", -1: "left", 0: "middle", 1: "right", 2: "right"}[x] + ("_narrow" if narrow else "")
            (folder / f"{file}.tscn").write_text(obstacle(kind, side, x, narrow), newline="\n")
        path = f"res://props/habits/{file}.tscn"
        if path not in files:
            files.append(path)
        body.append(node(f"{kind.title().replace('_', '')}{i + 1}", files.index(path) + 1, x, z))
    text = ["[gd_scene format=3]", "", '[ext_resource type="Script" path="res://core/street_chunk.gd" id="s"]'] + [f'[ext_resource type="PackedScene" path="{f}" id="{i + 1}"]' for i, f in enumerate(files)]
    root = "".join(w.capitalize() for w in name.split("_"))
    text += ["", f'[node name="{root}" type="Node3D"]', 'script = ExtResource("s")', f"turn = {turn}", "", '[node name="Street" parent="." instance=ExtResource("1")]', ""] + body
    (ROOT / f"maps/medina/chunks/{name}.tscn").write_text("\n".join(text), newline="\n")
