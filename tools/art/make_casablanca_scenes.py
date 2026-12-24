"""Writes the four 60 m chunks of Casablanca: a street model and what stands beside the road.

python make_casablanca_scenes.py <project folder>
"""
import math
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
P, V, M = "res://characters/people/%s.glb", "res://props/vehicles/%s.glb", "res://props/market/%s.glb"


def spin(turn, x=0.0, z=0.0, y=0.0):
    a = math.radians(turn)
    c, s = round(math.cos(a), 5), round(math.sin(a), 5)
    return f"transform = Transform3D({c}, 0, {s}, 0, 1, 0, {-s}, 0, {c}, {x}, {y}, {z})"


# Traffic and people on the road come from StreetLife (make_street_life.py).
# Chunk: street, scenery (model, x, metres, turn).
PALM = "res://props/plants/palm.glb"
CHUNKS = {
    "casa_a": ("boulevard_a",
               [(PALM, -8.1, 14, 0), (PALM, 8.1, 24, 80), (PALM, -8.1, 40, 200), (V % "coupe", 8.35, 10, 2), (V % "wagon", 8.4, 47, -3), (P % "elder", 9.8, 31, -100)]),
    "casa_b": ("market",
               [(PALM, -8.1, 20, 40), (PALM, -8.1, 48, 130), (M % "ground_stall", 8.9, 8, -90), (M % "crates", 8.7, 20, -80), (P % "seller", 10.0, 24, -90), (M % "ground_stall", 8.9, 25, -90),
                (M % "crates", 8.7, 33, -100), (M % "fruit_cart", 9.1, 46, 150), (P % "porter", 10.4, 44, -110), (V % "van", -8.4, 34, 3)]),
    "casa_c": ("crossroads",
               [(PALM, 8.1, 10, 0), (PALM, -8.1, 6, 170), (P % "sweeper", -9.2, 13, 60), (V % "grand_taxi", 18.0, 22.4, -90), (V % "petit_taxi_b", 26.0, 22.6, -92), (V % "wagon", -17.0, 37.3, 90)]),
    "casa_d": ("boulevard_b",
               [(PALM, 8.1, 14, 50), (PALM, -8.1, 28, 10), (PALM, 8.1, 42, 270), (V % "pickup", -8.45, 36, 2), (P % "gossip", 9.4, 34, -60), (P % "elder", 10.3, 34.3, 110)]),
}

for name, (street, extras) in CHUNKS.items():
    files = [f"res://maps/casablanca/models/{street}.glb"]
    body = []
    use = lambda f: (files.append(f) if f not in files else None) or files.index(f) + 1
    for i, (model, x, metres, turn) in enumerate(extras):
        n = use(model)
        body.append(f'[node name="Scenery{i + 1}" parent="." instance=ExtResource("{n}")]\n{spin(turn, x, -metres, 0.16 if abs(x) < 12 else 0.0)}\n')
    text = ["[gd_scene format=3]", ""] + [f'[ext_resource type="PackedScene" path="{f}" id="{i + 1}"]' for i, f in enumerate(files)]
    text += ["", f'[node name="{"".join(w.capitalize() for w in name.split("_"))}" type="Node3D"]', "", '[node name="Street" parent="." instance=ExtResource("1")]', ""] + body
    (ROOT / f"maps/casablanca/chunks/{name}.tscn").write_text("\n".join(text), newline="\n")
