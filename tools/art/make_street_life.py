"""Writes everything StreetLife uses: one scene per kind of trouble, passers-by, chunk
scenes, and the list of what may happen on each map.

python make_street_life.py <project folder>

People and animals face +z, towards the player. Vehicles face -z, the way the player goes.
x and z are metres from the middle of the obstacle.
"""
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
P, V, A = "res://characters/people/%s.glb", "res://props/vehicles/%s.glb", "res://props/animals/%s.glb"
H, M = "res://props/habits/%s.glb", "res://props/market/%s.glb"
STANDS, CROSSES, FOLLOWS, STEPS_BACK, OVERTAKES, FALLS, MERGES, BRAKES = range(8)
AROUND, OVER, UNDER = range(3)
# Everything written or heard: id -> [Darija, French meaning, who says it].
WORDS = json.loads((ROOT / "tools/text/darija.json").read_text(encoding="utf-8"))
# Speed at which the feet of each clip do not slide, and when the feet pass each other.
STRIDES = json.loads((ROOT / "tools/art/strides.json").read_text(encoding="utf-8"))
# Their hands are full: they cannot run. Standing, they breathe and look around with their load.
LOADED = ("breadman", "boxman", "tanner", "porter", "office", "worker_f", "shopper_a", "shopper_b", "shopper_c", "shopper_d", "sackman")


def say(*names):
    return tuple(WORDS[n][0] for n in names)


def legs(model, clip):
    """How somebody moves: (clip at rest, moment held at rest, walking clip, its speed, running speed)."""
    s = STRIDES.get(model.split("/")[-1].removesuffix(".glb"))
    if not s or s["walk"][0] <= 0.1:
        return clip, 0.0, "walk", 0.0, 0.0
    if model.split("/")[-1].removesuffix(".glb") in LOADED:
        return "idle", 0.0, "walk", s["walk"][0], 0.0
    walks = clip in ("walk", "run") or s["act"][0] > 0.5
    return ("idle" if walks else clip), 0.0, "walk", s["walk"][0], s["run"][0]
PERSON, THING, VEHICLE = range(3)


def spin(turn, x=0.0, z=0.0, y=0.0):
    a = math.radians(turn)
    c, s = round(math.cos(a), 5), round(math.sin(a), 5)
    return f"transform = Transform3D({c}, 0, {s}, 0, 1, 0, {-s}, 0, {c}, {x}, {y}, {z})"


def part(model, x=0.0, z=0.0, turn=0.0, gap=0.4, clip="act", duration=0.5, hop=0.0, delay=0.0, looks=True, turn_by=0.0, back=0.0, up=0.0):
    """Something that steps aside as one piece. `model` is a name or [(name, x, z, turn, y)]."""
    return dict(models=model if isinstance(model, list) else [(model, 0, 0, 0, 0)], x=x, z=z, turn=turn, gap=gap, clip=clip,
                duration=duration, hop=hop, delay=delay, looks=looks, turn_by=turn_by, back=back, up=up)


def trouble(parts, says=(), answers=(), weight=1.0, copies=2, start=0, alone=False, passable=False, outer=False, door=False, house=False, **kw):
    kw.setdefault("half_length", 0.4)
    return dict(parts=parts, says=says, answers=answers, weight=weight, copies=copies, start=start, alone=alone, passable=passable, outer=outer, door=door, house=house, kw=kw)


# --- The medina -----------------------------------------------------------------------------
MEDINA = {
    # Beasts and carts: they fill a lane and hardly move.
    "donkey": trouble([part(A % "donkey", z=0.35, turn=180, gap=0.62, duration=0.8), part(P % "donkeyman", -0.1, -1.05, 180, gap=0.4, duration=0.6)],
                      say("donkey_1", "donkey_2"), say("donkey_a1", "donkey_a2"), 1.5, 2, pace=0.12, half_length=1.25, dodges_at=5.0),
    "donkey_stops": trouble([part(A % "donkey", z=0.1, turn=25, gap=0.62, clip="idle", duration=0.8), part(P % "haj", 0.35, 1.0, 200, gap=0.4, clip="idle", duration=0.6)],
                            say("stubborn_1", "stubborn_2"), say("stubborn_a1"), 1.0, 2, 120, half_length=1.1, dodges_at=5.0),
    "cart_sacks": trouble([part([(H % "cart", 0, 0, 0, 0), (H % "cart_load", 0, 0, 0, 0), (P % "porter", 0, 1.0, 0, 0)], gap=0.62, duration=0.8, looks=False)],
                          say("balak", "sacks_2"), say("sacks_a1", "sacks_a2"), 1.2, 1, pace=-0.12, half_length=1.7),
    "cart_bales": trouble([part([(H % "cart", 0, 0, 180, 0), (H % "bales", 0, 0.55, 0, 0), (P % "porter", 0, -1.0, 180, 0)], gap=0.62, duration=0.8, looks=False)],
                          say("balak", "bales_1"), say("bales_a1"), 1.2, 1, 60, pace=0.13, half_length=1.7),
    "cart_bottles": trouble([part([(H % "cart", 0, 0, 0, 0), (H % "bottles", 0, 0, 0, 0), (P % "porter", 0, 1.0, 0, 0)], gap=0.62, duration=0.8, looks=False)],
                            say("bottles_1"), say("bottles_a1"), 1.0, 1, 100, pace=-0.12, half_length=1.7),
    # People who want something from you.
    "rug_seller": trouble([part(P % "rugman", clip="act")], say("rug_1", "rug_2", "rug_3"), say("rug_a1", "rug_a2"), 1.3, 2),
    "guerrab": trouble([part(P % "guerrab", clip="act")], say("guerrab_1", "guerrab_2"), say("guerrab_a1"), 1.2, 2),
    "photo": trouble([part(P % "tourist", -0.72, 0, 90, gap=0.4), part(P % "selfie", 0.72, 0, -90, gap=0.4, back=-0.8, duration=0.8, delay=0.1)],
                     say("photo_1", "photo_2"), say("photo_a1"), 1.2, 2, 30, lanes_wide=2, half_length=0.45),
    "selfie": trouble([part(P % "selfie", clip="act")], say("selfie_1", "selfie_2"), say("selfie_a1"), 0.9, 1),
    # People who block it without noticing.
    "quarrel": trouble([part(P % "quarrel_a", -0.62, 0, 90, gap=0.4), part(P % "quarrel_b", 0.62, 0.1, -90, gap=0.4, back=-0.9, duration=0.75, delay=0.1)],
                       say("quarrel_1", "quarrel_2", "quarrel_3"), say("quarrel_a1"), 1.3, 2, lanes_wide=2, half_length=0.5),
    "gossip": trouble([part(P % "elder", -0.4, 0, 75, gap=0.4, delay=0.1), part(P % "quarrel_b", 0.42, 0, -75, gap=0.4, back=-0.8, duration=0.6)],
                      say("gossip_1", "gossip_2"), say("gossip_a1"), 1.2, 2),
    "texting": trouble([part(P % "youth", clip="act")], say("texting_1", "texting_2"), say("texting_a1"), 1.2, 2),
    "sweeper": trouble([part(P % "sweeper", 0.1, 0, 0, gap=0.45), part(H % "bucket", -0.45, 0.35, gap=0.35, hop=0.2, looks=False)], say("sweeper_1"), say("sweeper_a1"), 0.8, 1, half_length=0.5),
    "shopper": trouble([part(P % "lady_a", turn=180, clip="act", gap=0.45)], say("shopper_1"), say("shopper_a1"), 0.8, 1, pace=0.12),
    "bags": trouble([part(P % "shopper_a", turn=180, clip="walk", gap=0.45)], say("shopper_1"), say("shopper_a1"), 1.0, 1, pace=0.12),
    "bags_man": trouble([part(P % "shopper_b", clip="walk", gap=0.45)], say("shopper_1"), say("shopper_a1"), 1.0, 1, pace=-0.11),
    "sack": trouble([part(P % "sackman", turn=180, clip="walk", gap=0.45)], say("balak"), say("sacks_a1"), 1.0, 1, pace=0.12),
    "hides": trouble([part(P % "tanner", clip="act", gap=0.45)], say("hides_1"), say("hides_a1"), 1.0, 2, 40, pace=-0.12),
    # People who cut your path.
    "bread": trouble([part(P % "breadman", clip="act", gap=0.4)], say("bread_1"), say("bread_a1"), 1.2, 2, alone=False, habit=CROSSES, sidestep=0.13),
    "boxes": trouble([part(P % "boxman", clip="act", gap=0.4)], say("boxes_1"), say("boxes_a1"), 1.4, 2, habit=CROSSES, sidestep=0.12),
    "crossing": trouble([part(P % "woman_c", clip="walk", gap=0.4)], say("crossing_1"), say("crossing_a1"), 1.1, 2, habit=CROSSES, sidestep=0.13),
    "kids": trouble([part(P % "kid_a", clip="run", gap=0.35), part(P % "kid_b", 0, 0.9, clip="run", gap=0.35, back=0.7)], say("kids_1", "kids_2"), say("kids_a1"), 1.2, 2, 60, True, habit=CROSSES, sidestep=0.3, half_length=0.5),
    # A guide in his best clothes brings his group out of a house, and explains the street to them.
    # They gather in front of the door and fill two lanes; the third stays free.
    "tour": trouble([part(P % "guide", -0.55, 0.35, 60, clip="act"), part(P % "tourist", 0.55, -0.55, -60, clip="act"), part(P % "tourist_b", 0.02, -1.20, -20, clip="act"),
                     part(P % "tourist_c", 0.98, 0.45, -85, clip="act"), part(P % "tourist_d", 0.78, -1.45, -25, clip="act")],
                    say("tour_1", "tour_2"), say("tour_a1"), 4.0, 1, 30, True, house=True, lanes_wide=2, half_length=1.2),
    # People of the quarter who come out of the mosque, on their way home. One side stays free.
    "crowd": trouble([part(P % "elder", -0.85, 0.5, 0, clip="walk"), part(P % "haj", -0.25, -0.3, 0, clip="walk"), part(P % "lady_b", 0.38, 0.4, 0, clip="walk"), part(P % "walker", 0.95, -0.4, 0, clip="walk"), part(P % "lady_c", 0.1, -1.3, 0, clip="walk")],
                     say("crowd_1"), (), 1.0, 1, door=True, pace=-0.08, lanes_wide=2, half_length=1.2, cleared_by_special=True, respected=True),
    # Things in the way: jump, or slide.
    "ball": trouble([part([(H % "football", 0, 0, 0, 0.13)], gap=0.3, hop=0.5, looks=False)], say("ball_1"), say("ball_a1"), 0.8, 1, 60, passable=True, habit=CROSSES, sidestep=0.35, way_past=OVER, pass_height=0.35, half_length=0.2, touched=THING, turns_to_walk=False, words_height=0.9),
    "litter": trouble([part(H % "litter", gap=0.7, hop=0.4, looks=False)], (), (), 1.0, 2, passable=True, way_past=OVER, pass_height=0.45, half_length=0.6, touched=THING),
    "crates": trouble([part(H % "crates_pile", gap=0.7, hop=0.3, looks=False)], (), (), 1.0, 2, passable=True, way_past=OVER, pass_height=0.5, half_length=0.6, touched=THING),
    "terrace": trouble([part(H % "terrace", gap=0.7, hop=0.3, looks=False)], (), (), 0.8, 1, passable=True, way_past=OVER, pass_height=0.6, half_length=0.55, touched=THING),
    "overflow": trouble([part(H % "overflow", gap=0.75, hop=0.25, looks=False)], (), (), 0.8, 1, outer=True, half_length=0.6, touched=THING),
    "rug_a": trouble([part(H % "low_rug_a", looks=False)], (), (), 1.0, 1, passable=True, way_past=UNDER, pass_height=1.15, half_length=0.12, cleared_by_special=False, touched=THING),
    "rug_b": trouble([part(H % "low_rug_b", looks=False)], (), (), 1.0, 1, passable=True, way_past=UNDER, pass_height=1.15, half_length=0.12, cleared_by_special=False, touched=THING),
    "rug_c": trouble([part(H % "low_rug_c", looks=False)], (), (), 1.0, 1, passable=True, way_past=UNDER, pass_height=1.15, half_length=0.12, cleared_by_special=False, touched=THING),
    "rubble": trouble([part(H % "rubble", looks=False)], say("rubble_1"), (), 1.0, 2, 80, passable=True, habit=FALLS, settles_at=7.0, way_past=OVER, pass_height=0.4, half_length=0.45, cleared_by_special=False, touched=THING, words_height=2.6),
    # From behind.
    "moped": trouble([part([(V % "moped", 0, 0, 0, 0), (P % "rider", 0, 0.1, 180, 0)], looks=False)], say("balak"), (), 1.5, 2, 90, True, habit=OVERTAKES, pace=1.9, half_length=0.9, cleared_by_special=False, touched=VEHICLE),
    "moped_red": trouble([part([(V % "moped_red", 0, 0, 0, 0), (P % "rider", 0, 0.1, 180, 0)], looks=False)], say("moped_red_1"), (), 1.2, 1, 240, True, habit=OVERTAKES, pace=2.2, half_length=0.9, cleared_by_special=False, touched=VEHICLE),
    # People with manners. They exist too.
    "polite": trouble([part(P % "haj", clip="walk", gap=0.4)], say("polite_1"), (), 1.0, 2, passable=True, habit=STEPS_BACK, settles_at=8.0, pace=-0.1),
}

# --- Casablanca -----------------------------------------------------------------------------
KERB = dict(up=0.16)
car = lambda name, **kw: part(V % name, looks=False, **{"duration": 0.9, **kw})
walk_off = lambda name, x=0.0, z=0.0, turn=0.0, clip="act", **kw: part(P % name, x, z, turn, clip=clip, **{"gap": -1.0, "duration": 1.3, **KERB, **kw})
CASABLANCA = {
    "taxi_brakes": trouble([car("petit_taxi_b")], ("Casa-Port ? Montez !", "Une cliente ! STOP !"), ("Oui, oui, j'avance !", "Et alors, je travaille !"), 1.5, 2, habit=BRAKES, pace=0.55, settles_at=22.0, half_length=2.0, words_height=2.2),
    "taxi_merges": trouble([car("petit_taxi_b")], ("Clignotant ? Quel clignotant ?",), ("Hé, doucement !",), 1.6, 2, habit=MERGES, pace=0.5, settles_at=15.0, half_length=2.0, words_height=2.2),
    "coupe_merges": trouble([car("coupe")], ("Je tourne, je tourne !",), ("Quoi ? J'ai mis le bras !",), 1.4, 2, 100, habit=MERGES, pace=0.52, settles_at=16.0, half_length=2.2, words_height=1.9),
    "phoning": trouble([car("wagon")], ("Allô ? Je suis au volant…",), ("Je te rappelle !",), 1.2, 1, pace=0.4, weave_width=0.55, weave_length=34.0, half_length=2.3, words_height=2.0),
    "grand_taxi": trouble([car("grand_taxi")], ("Mohammedia, une place !",), ("Zid, zid !",), 1.2, 2, pace=0.42, half_length=2.35, words_height=2.2),
    "bus": trouble([car("bus", duration=1.4)], ("Avancez au fond !",), ("Je suis un bus, moi !",), 1.0, 1, 80, pace=0.4, half_length=5.3, words_height=3.2),
    "truck": trouble([car("truck", duration=1.3)], ("Déménagement !",), ("Doucement, il y a le frigo !",), 1.0, 1, 40, pace=0.38, half_length=3.2, words_height=3.4),
    "pickup": trouble([part([(V % "pickup", 0, 0, 0, 0), (M % "crates", 0, 1.55, 90, 0.62)], looks=False, duration=1.0)], ("Les tomates arrivent !",), ("Mes tomates !",), 1.1, 1, pace=0.36, half_length=2.6, words_height=2.2),
    "triporteur": trouble([part([(V % "triporteur", 0, -0.6, 0, 0), (H % "bales", 0, 1.1, 0, 0.0), (P % "rider", 0, -0.5, 180, 0)], looks=False, duration=0.8)], ("Je livre toute la rue !", "Trois roues, zéro frein !"), ("Tiens bien le canapé !",), 1.5, 2, pace=0.33, weave_width=0.3, weave_length=26.0, half_length=1.6, words_height=2.5),
    "horse_cart": trouble([part([(V % "horse_cart", 0, 1.0, 0, 0), (A % "horse", 0, -1.6, 0, 0), (P % "tea_a", 0, 0.1, 180, 0.72)], looks=False, duration=1.2, clip="walk")], ("Hue, Caramel !",), ("Caramel n'aime pas le klaxon !",), 1.3, 1, 60, pace=0.16, half_length=3.2, words_height=2.8),
    "fruit_cart": trouble([part([(M % "fruit_cart", 0, 0, 180, 0), (P % "porter", 0, -1.25, 180, 0)], looks=False, duration=1.2)], ("Limoun ! Limoun !", "Oranges bien sucrées !"), ("Goûte, goûte !",), 1.3, 2, pace=0.1, half_length=2.0),
    "wrong_way": trouble([car("coupe", turn=180)], ("C'est juste cent mètres !", "Sens interdit ? Depuis quand ?"), ("Recule, toi !",), 1.3, 1, 120, pace=-0.35, wakes_at=150.0, half_length=2.2, words_height=1.9),
    "double_parked": trouble([car("van", turn=-6), walk_off("gossip", 1.35, 0.6, 200)], ("Deux minutes, chef !",), ("J'avais mis les warnings !",), 1.3, 2, outer=True, half_length=2.6, words_height=2.3),
    "accident": trouble([car("wagon", x=-0.9, z=-2.2, turn=14), car("petit_taxi_b", x=0.9, z=1.6, turn=-24), walk_off("quarrel_a", -1.7, 1.5, 80), walk_off("quarrel_b", -0.45, 1.6, -95)],
                        ("Regarde ma portière !", "C'est toi qui as freiné !", "On fait un constat ?"), (), 1.2, 1, 60, lanes_wide=2, half_length=3.7, cleared_by_special=False, touched=VEHICLE),
    "dispute": trouble([walk_off("quarrel_a", -0.62, 0, 90), walk_off("quarrel_b", 0.62, 0.1, -90, duration=1.5, back=-0.7)], ("Descends de ta voiture !", "Tu sais qui je suis ?"), ("Ça va, ça va, on est frères !",), 1.2, 2, half_length=0.5),
    "jaywalkers": trouble([walk_off("lady_b", -0.35, 0, 0, "walk"), walk_off("woman_c", 0.35, 0.8, 0, "walk", back=0.6)], ("Le passage piéton ? Plus loin !",), ("Aïe, aïe, aïe !",), 1.4, 2, habit=CROSSES, sidestep=0.1, half_length=0.6),
    "businessman": trouble([walk_off("office")], ("Vends ! Non, achète !",), ("Mon costume !",), 1.2, 2, habit=CROSSES, sidestep=0.11),
    "worker": trouble([walk_off("worker_f")], ("Je suis en retard !",), ("Pardon !",), 1.0, 1, habit=CROSSES, sidestep=0.14),
    "ground_stall": trouble([part([(M % "ground_stall", 0, 0.3, 0, 0), (M % "crates", 0.9, -0.9, 12, 0)], gap=-1.2, looks=False, duration=0.7, hop=0.25, **KERB), walk_off("seller", -0.2, -1.0)],
                            ("Tout à dix dirhams !", "La route, c'est ma boutique !"), ("Rangez tout, vite !",), 1.5, 2, outer=True, half_length=1.1),
    "ball": trouble([part([(H % "football", 0, 0, 0, 0.13)], gap=-1.0, hop=0.5, looks=False), walk_off("kid_a", 0, 1.4, 0, "run", duration=0.9)], ("Le ballon !",), ("Merci tonton !",), 1.0, 1, 80, habit=CROSSES, sidestep=0.16, half_length=0.9),
    "moped": trouble([part([(V % "moped", 0, 0, 0, 0), (P % "rider", 0, 0.1, 180, 0)], looks=False)], ("Pardon, pardon !",), (), 1.4, 2, 90, True, habit=OVERTAKES, pace=1.5, half_length=0.9, cleared_by_special=False, touched=VEHICLE),
    "moped_red": trouble([part([(V % "moped_red", 0, 0, 0, 0), (P % "rider", 0, 0.1, 180, 0)], looks=False)], ("Livraison express !",), (), 1.2, 1, 200, True, habit=OVERTAKES, pace=1.6, half_length=0.9, cleared_by_special=False, touched=VEHICLE),
}
ALL_VEHICLES = ("taxi", "coupe", "phoning", "grand", "bus", "truck", "pickup", "tripor", "horse", "wrong", "double", "fruit")


# What is heard when they speak.
VOICES = {"donkey": "bray", "donkey_stops": "bray", "guerrab": "bell", "taxi_brakes": "taxi_horn", "taxi_merges": "taxi_horn", "wrong_way": "taxi_horn", "bus": "taxi_horn", "grand_taxi": "taxi_horn", "horse_cart": "hooves", "accident": "taxi_horn"}


def text(value):
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (tuple, list)):
        return "PackedStringArray(" + ", ".join('"%s"' % v.replace('"', '\\"') for v in value) + ")"
    return str(value)


def legs_of(models, clip):
    """The lines of a scene that tell somebody how to walk: those of the first model that has legs."""
    found = [legs(m, clip) for m in models]
    rest, held, walk, slow, fast = next((f for f in found if f[3] > 0), found[0])
    return [f'clip = &"{rest}"'] + ([f"rest_time = {held}", f'walk_clip = &"{walk}"', f"walk_stride = {slow}", f"run_stride = {fast}"] if slow else [])


def actor(name, t, casa):
    parts = t["parts"]
    models = sorted({m[0] for p in parts for m in p["models"]})
    out = ["[gd_scene format=3]", "", '[ext_resource type="Script" path="res://core/street_actor.gd" id="1"]', '[ext_resource type="Script" path="res://core/step_aside.gd" id="2"]']
    out += [f'[ext_resource type="PackedScene" path="{m}" id="m{i}"]' for i, m in enumerate(models)]
    if name in VOICES:
        out.append(f'[ext_resource type="AudioStream" path="res://audio/{VOICES[name]}.wav" id="voice"]')
    kw = dict(t["kw"], says=t["says"], answers=t["answers"])
    if not casa and kw.get("pace") and kw.get("habit") != OVERTAKES:
        # Nobody walks further than this before meeting the player, or they would reach the next row.
        kw["wakes_at"] = round(min(110.0, 4.5 / abs(kw["pace"])), 1)
    # Wide things leave little room once pushed to the wall of a derb.
    kw.setdefault("cleared_reach", 0.2 if any(p["gap"] >= 0.6 for p in parts) else 0.4)
    if casa and name.startswith(ALL_VEHICLES):
        kw.setdefault("touched", VEHICLE)
        kw.update(is_vehicle=True, cleared_reach=1.75)
    out += ["", f'[node name="{"".join(w.capitalize() for w in name.split("_"))}" type="Node3D"]', 'script = ExtResource("1")'] + [f"{k} = {text(v)}" for k, v in kw.items()] + (['voice = ExtResource("voice")'] if name in VOICES else []) + [""]
    for i, p in enumerate(parts):
        out += [f'[node name="Part{i + 1}" type="Node3D" parent="."]', spin(p["turn"], p["x"], p["z"]), 'script = ExtResource("2")',
                f'move_by = Vector3(0, {p["up"]}, {p["back"]})', f'wall_gap = {p["gap"]}', f'turn_by = {p["turn_by"]}', f'duration = {p["duration"]}', f'hop = {p["hop"]}', f'delay = {p["delay"]}'] + legs_of([m[0] for m in p["models"]], p["clip"]) + ([] if p["looks"] else ["looks_ahead = false"]) + [""]
        for k, (m, x, z, turn, y) in enumerate(p["models"]):
            out += [f'[node name="Model{k + 1}" parent="Part{i + 1}" instance=ExtResource("m{models.index(m)}")]', spin(turn, x, z, y), ""]
    if t["house"]:
        out.insert(2, '[ext_resource type="Script" path="res://core/house_group.gd" id="house"]')
        names = ", ".join(f'NodePath("../Part{i + 1}")' for i in range(len(parts)))
        out += ['[node name="House" type="Node3D" parent="." node_paths=PackedStringArray("members")]', 'script = ExtResource("house")', f"members = [{names}]", ""]
    return "\n".join(out)


def passer(person, clip="act", walks=0.0, noise=None):
    """`person` is one name, or the names of a group: they talk face to face, or walk in a line."""
    people = [person] if isinstance(person, str) else list(person)
    use = [p if "/" in p else P % p for p in people]
    found = [legs(m, clip) for m in use]
    out = ["[gd_scene format=3]", "", '[ext_resource type="Script" path="res://core/passer.gd" id="1"]'] + [f'[ext_resource type="PackedScene" path="{m}" id="m{i}"]' for i, m in enumerate(use)]
    out += [f'[ext_resource type="AudioStream" path="res://audio/{noise}.wav" id="noise"]'] if noise else []
    floats = lambda k: "PackedFloat32Array(" + ", ".join(str(f[k]) for f in found) + ")"
    gap = 0.86 if walks else 0.92
    out += ["", '[node name="Passer" type="Node3D"]', 'script = ExtResource("1")', f'clip = &"{found[0][0] if len(people) == 1 or walks else "act"}"', f"walks = {walks}", f"walk_strides = {floats(3)}", f"run_strides = {floats(4)}",
            f"half_width = {max(WIDE.get(p, 0.26) for p in people)}", f"half_long = {round(gap * (len(people) - 1) / 2, 2)}", f"keeps_straight = {text(len(people) > 1 or people[0] in BULKY)}"] + (['noise = ExtResource("noise")'] if noise else []) + [""]
    for i in range(len(people)):
        z = (i - (len(people) - 1) / 2) * gap
        out += [f'[node name="Model{i + 1}" parent="." instance=ExtResource("m{i}")]', spin(180 if i and not walks else 0, 0, round(z, 2)), ""]
    return "\n".join(out)


# Half of how wide they are, with what they carry. The bulky ones never turn across the street.
WIDE = {"boxman": 0.35, "breadman": 0.30, "tanner": 0.31, "lady_a": 0.31, "rugman": 0.31, "lady_b": 0.26, "shopper_a": 0.36, "shopper_b": 0.36, "shopper_c": 0.36, "shopper_d": 0.33, "sackman": 0.33}
BULKY = ("boxman", "breadman", "tanner", "rugman", "shopper_a", "shopper_b", "shopper_c", "shopper_d", "sackman")
# (name of the scene, who, clip, speed). Above zero they walk away from the player, below they come.
PASSERS = {
    "medina": [
        # Back from the market with full bags.
        ("shopper_a", "shopper_a", "walk", 1.05), ("shopper_b", "shopper_b", "walk", -1.1), ("shopper_c", "shopper_c", "walk", 1.0), ("shopper_d", "shopper_d", "walk", -1.15), ("lady_a", "lady_a", "walk", 1.0),
        # At work.
        ("sackman", "sackman", "walk", -1.2), ("tanner", "tanner", "act", 1.1), ("breadman", "breadman", "act", -1.15), ("boxman", "boxman", "act", 1.1),
        # Taking a walk, alone or together.
        ("friends", ("lady_b", "woman_a"), "walk", -1.0), ("walkers", ("walker", "quarrel_b"), "walk", 1.1), ("elders", ("haj", "gossip"), "walk", -0.9), ("lady_c", "lady_c", "walk", 1.0), ("woman_b", "woman_b", "walk", -1.1), ("woman_c", "woman_c", "walk", 1.1), ("worker_f", "worker_f", "walk", -1.2), ("kid_a", "kid_a", "walk", 1.3),
        # Talking, with their hands.
        ("chat_men", ("chat_b", "quarrel_a"), "act", 0.0), ("chat_women", ("chat_a", "woman_a"), "act", 0.0), ("chat_mixed", ("gossip", "walker"), "act", 0.0),
        # Busy standing.
        ("youth", "youth", "act", 0.0), ("tourist_b", "tourist_b", "act", 0.0), ("rugman", "rugman", "act", 0.0)],
    "casablanca": [(n, n, c, w) for n, c, w in (("office", "act", 1.3), ("lady_a", "act", -1.0), ("worker_f", "walk", 1.3), ("walker", "walk", -1.3), ("lady_c", "walk", 1.1), ("youth", "act", 0.0), ("seller", "act", 0.0), ("elder", "act", 0.0),
                   ("gossip", "act", 0.0), ("lady_b", "walk", -0.9), ("kid_a", "run", 2.6), ("haj", "walk", 0.8), ("tourist", "act", 0.0), ("quarrel_a", "act", 0.0))],
}
# Those who wait by the golden ring.
CUSTOMERS = {"medina": [("haj", "idle"), ("woman_c", "idle"), ("guide", "act")], "casablanca": [("lady_a", "idle"), ("guide", "act"), ("office", "idle")]}
LIFE = {
    "medina": dict(quiet_seconds=5.0, gap_seconds_start=1.25, gap_seconds_worst=0.92, smallest_gap=7.5, worst_after=700.0, tight_start=0.35, tight_worst=0.8, passable_chance=0.5, seen_from=62.0, stop_clearance=7.0, after_bend=2.5,
                   half_width=2.4, warning_seconds=1.2, passer_gap=2.6, passer_x=2.08, passer_view=48.0, passer_copies=2, coin_reach=0.75),
    "casablanca": dict(quiet_seconds=5.0, gap_seconds_start=1.35, gap_seconds_worst=0.95, smallest_gap=16.0, worst_after=1400.0, tight_start=0.3, tight_worst=0.75, passable_chance=0.0, seen_from=150.0, stop_clearance=16.0, after_bend=6.0,
                       half_width=7.0, warning_seconds=1.2, passer_gap=9.0, passer_x=8.9, passer_height=0.16, passer_view=85.0, passer_copies=2, passer_nearest=7.1, coin_reach=1.6, coin_spacing=3.2, coin_height=0.95, coins_in_bend=0),
}


def life(folder, troubles, settings):
    head = ['[ext_resource type="Script" path="res://data/street_life_config.gd" id="1"]', '[ext_resource type="Script" path="res://data/encounter.gd" id="2"]']
    head += [f'[ext_resource type="PackedScene" path="res://maps/shared/coin_{v}_{folder}.tscn" id="coin{v}"]' for v in COINS]
    if folder == "medina":
        head.append('[ext_resource type="PackedScene" path="res://maps/shared/lost_babouches.tscn" id="lost"]')
    subs, ids = [], []
    for name, t in troubles.items():
        head.append(f'[ext_resource type="PackedScene" path="res://maps/{folder}/life/{name}.tscn" id="s_{name}"]')
        subs += [f'[sub_resource type="Resource" id="e_{name}"]', 'script = ExtResource("2")', f'scene = ExtResource("s_{name}")', f'weight = {t["weight"]}', f'copies = {t["copies"]}', f'from_metre = {float(t["start"])}',
                 f'alone = {text(t["alone"])}', f'passable = {text(t["passable"])}', f'outer_lanes_only = {text(t["outer"])}', f'from_door = {text(t["door"])}', f'from_house = {text(t["house"])}', ""]
        ids.append(f'SubResource("e_{name}")')
    people = PASSERS[folder]
    for i, (scene, _who, _clip, _walks) in enumerate(people):
        head.append(f'[ext_resource type="PackedScene" path="res://maps/{folder}/life/passer_{scene}.tscn" id="p{i}"]')
    out = ['[gd_resource type="Resource" script_class="StreetLifeConfig" format=3]', ""] + head + [""] + subs
    out += ["[resource]", 'script = ExtResource("1")', f'encounters = Array[ExtResource("2")]([{", ".join(ids)}])', "passers = Array[PackedScene]([%s])" % ", ".join(f'ExtResource("p{i}")' for i in range(len(people))),
            "coin_scenes = Array[PackedScene]([%s])" % ", ".join(f'ExtResource("coin{v}")' for v in COINS), "coin_worths = PackedInt32Array(%s)" % ", ".join(map(str, COINS))]
    if folder == "medina":
        out.append('babouche_scene = ExtResource("lost")')
    return "\n".join(out + [f"{k} = {v}" for k, v in settings.items()]) + "\n"


COINS = (1, 5, 10)


def coin(value, size):
    s = size
    return "\n".join(["[gd_scene format=3]", "", f'[ext_resource type="PackedScene" path="res://props/coins/coin_{value}.glb" id="1"]', "", '[node name="Coin" type="Node3D"]', "",
                      '[node name="Model" parent="." instance=ExtResource("1")]', f"transform = Transform3D({s}, 0, 0, 0, {s}, 0, 0, 0, {s}, 0, 0, 0)", ""])


def lost_babouches(size=1.9):
    """A pair, side by side, tilted so that a runner sees them from behind and above."""
    out = ["[gd_scene format=3]", "", '[ext_resource type="PackedScene" path="res://props/babouche/babouche.glb" id="1"]', "", '[node name="LostBabouches" type="Node3D"]', ""]
    c, k = round(size * math.cos(0.6), 4), round(size * math.sin(0.6), 4)
    for name, x in (("Left", -0.13), ("Right", 0.13)):
        out += [f'[node name="{name}" parent="." instance=ExtResource("1")]', f"transform = Transform3D({size}, 0, 0, 0, {c}, {-k}, 0, {k}, {c}, {x}, 0, 0)", ""]
    return "\n".join(out)


# --- Chunks ------------------------------------------------------------------------------------
STREETS = {"gate": ("bab_boujloud", 0, 0, []), "textile": ("souk_textile", 0, 0, []), "copper": ("souk_copper", 0, 0, []), "spice": ("souk_spice", 0, 0, []), "food": ("souk_food", 0, 0, []), "hidden": ("souk_hidden", 0, 0, []),
           "turn_left": ("turn_left", 1, 0, []), "turn_right": ("turn_right", -1, 0, []), "narrow_a": ("derb_a", 0, 2.05, [("buttress", -1.2, 21.2)]), "narrow_b": ("derb_b", 0, 2.05, [("buttress", 1.2, 21.2)]),
           "narrow_c": ("derb_c", 0, 2.05, []), "narrow_left": ("derb_left", 1, 2.05, []), "narrow_right": ("derb_right", -1, 2.05, []), "square": ("square", 0, 0, [])}
# The large carved door: where it is, and where the crowd that comes out has reached the street.
DOORS = {"hidden": 6.0}
ANIMALS = {"textile": [("cat", -2.0, 13.0, 30, 0)], "food": [("hen", 1.95, 11.95, 80, 0), ("hen", 2.0, 12.7, -30, 0), ("cat", -2.0, 21.0, 100, 0)], "hidden": [("pigeon", 0.4, 29.0, 20, 0), ("pigeon", -0.3, 29.4, 140, 0)],
           "gate": [("pigeon", -1.0, 26.0, 60, 0), ("pigeon", -5.2, 20.5, 200, 0), ("pigeon", 5.4, 20.0, 40, 0)], "narrow_a": [("cat", 1.8, 16.0, -100, 0)], "narrow_b": [("cat", -1.8, 27.0, 60, 0)],
           "square": [("pigeon", 3.0, 12.0, 60, 0), ("pigeon", 3.6, 12.6, 170, 0), ("pigeon", -3.0, 15.4, -40, 0), ("cat", -4.9, 11.2, 100, 0)], "narrow_c": [("cat", 1.75, 12.6, -90, 0)]}


# Sellers who shout by their stall, in the gaps between two shops:
# (scene, x, metres from the start of the piece of street, which way they look).
CRIERS = {"gate": [("tomatoes", -2.2, 10.75, 50), ("come_near", 2.2, 17.25, -50)], "textile": [("come_near", 2.08, 17.6, -50)], "copper": [("come_near_old", 2.08, 12.4, -50)],
          "spice": [("come_near", -2.05, 11.75, 50)], "food": [("tomatoes", -2.05, 12.0, 50), ("tomatoes_young", 2.05, 17.4, -50), ("come_near_old", -2.05, 23.9, 50)]}
# scene -> (who, his cries). A cry has several takes, "_2", "_3", so that it never sounds like a machine.
CRIES = {"tomatoes": ("seller", ("maticha", "maticha_2")), "tomatoes_young": ("quarrel_a", ("maticha_3", "maticha")), "come_near": ("seller", ("qerreb", "qerreb_2")), "come_near_old": ("quarrel_b", ("qerreb_3", "qerreb"))}


def crier(who, cries):
    """A person of the street with a voice at the height of the mouth."""
    found = [voice_file(c) for c in cries]
    found = [f for f in found if f]
    lines = passer(who, "act").split("\n")
    lines[2:2] = ['[ext_resource type="Script" path="res://core/crier.gd" id="crier"]'] + [f'[ext_resource type="AudioStream" path="res://{f}" id="c{i}"]' for i, f in enumerate(found)]
    return "\n".join(lines + ['[node name="Crier" type="AudioStreamPlayer3D" parent="."]', "transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1.6, 0.15)", "volume_db = 3.0", "unit_size = 9.0", "max_db = 4.0", "max_distance = 40.0",
                              'script = ExtResource("crier")', "cries = Array[AudioStream]([%s])" % ", ".join(f'ExtResource("c{i}")' for i in range(len(found))), ""])


def voice_file(name):
    """A recording of our own comes before the machine's."""
    for f in (f"audio/darija/own/{name}.wav", f"audio/darija/{name}.wav"):
        if (ROOT / f).exists():
            return f
    return None


def chunk(name, street, turn, half, fixed):
    spots = json.loads((ROOT / f"tools/art/spots/{street}.json").read_text(encoding="utf-8"))
    free = json.loads((ROOT / f"tools/art/free/{street}.json").read_text(encoding="utf-8"))
    houses = ROOT / f"tools/art/doors/{street}.json"
    doors = json.loads(houses.read_text(encoding="utf-8")) if houses.exists() else []
    files, body = [f"res://maps/medina/models/{street}.glb"], []
    use = lambda f: (files.append(f) if f not in files else None) or files.index(f) + 1
    for i, (kind, x, metres) in enumerate(fixed):
        body += [f'[node name="Fixed{i + 1}" parent="." instance=ExtResource("{use("res://props/habits/%s.tscn" % kind)}")]', spin(0, x, -metres), ""]
    for i, (who, x, y, z, facing) in enumerate(spots):
        body += [f'[node name="Worker{i + 1}" parent="." instance=ExtResource("{use("res://maps/medina/life/worker_%s.tscn" % who)}")]', spin(facing, x, z, y), ""]
    for i, (who, x, metres, turned, y) in enumerate(ANIMALS.get(name, [])):
        body += [f'[node name="Animal{i + 1}" parent="." instance=ExtResource("{use(A % who)}")]', spin(turned, x, -metres, y), ""]
    for i, (who, x, metres, facing) in enumerate(CRIERS.get(name, [])):
        body += [f'[node name="Crier{i + 1}" parent="." instance=ExtResource("{use("res://maps/medina/life/crier_%s.tscn" % who)}")]', spin(facing, x, -metres), ""]
        # Those who walk along the wall go round him.
        room = free["left" if x < 0 else "right"]
        for k in range(len(room)):
            if abs(k * 0.5 - metres) <= 0.5:
                room[k] = min(room[k], round(abs(x) - 0.3, 2))
    out = ["[gd_scene format=3]", "", '[ext_resource type="Script" path="res://core/street_chunk.gd" id="s"]'] + [f'[ext_resource type="PackedScene" path="{f}" id="{i + 1}"]' for i, f in enumerate(files)]
    return "\n".join(out + ["", f'[node name="{"".join(w.capitalize() for w in name.split("_"))}" type="Node3D"]', 'script = ExtResource("s")', f"turn = {turn}", f"half_width = {float(half)}", f"door_at = {DOORS.get(name, 0.0)}",
                            *(f"free_{side} = PackedFloat32Array({', '.join(map(str, free[side]))})" for side in ("left", "right")),
                            *(f"doors_{side} = PackedFloat32Array({', '.join(str(m) for m, k in doors if k == way)})" for side, way in (("left", -1), ("right", 1))), "", '[node name="Street" parent="." instance=ExtResource("1")]', ""] + body)


def write(path, content):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


for folder, troubles in (("medina", MEDINA), ("casablanca", CASABLANCA)):
    for name, t in troubles.items():
        write(f"maps/{folder}/life/{name}.tscn", actor(name, t, folder == "casablanca"))
    for scene, who, clip, walks in PASSERS[folder]:
        write(f"maps/{folder}/life/passer_{scene}.tscn", passer(who, clip, walks))
    for value in COINS:
        write(f"maps/shared/coin_{value}_{folder}.tscn", coin(value, 1.0 if folder == "medina" else 1.8))
    write(f"maps/{folder}/{folder}_life.tres", life(folder, troubles, LIFE[folder]))
for who in ("smith", "potter", "tea_a", "tea_b", "tanner"):
    write(f"maps/medina/life/worker_{who}.tscn", passer(who, "idle" if who == "tanner" else "act", 0.0, "hammer" if who == "smith" else None))
for folder, people in CUSTOMERS.items():
    for who, clip in people:
        write(f"maps/{folder}/life/customer_{who}.tscn", passer(who, clip))
for scene, (who, cries) in CRIES.items():
    write(f"maps/medina/life/crier_{scene}.tscn", crier(who, cries))
for name, (street, turn, half, fixed) in STREETS.items():
    write(f"maps/medina/chunks/{name}.tscn", chunk(name, street, turn, half, fixed))
write("maps/shared/lost_babouches.tscn", lost_babouches())


# --- Words -------------------------------------------------------------------------------------
def speech():
    """Which recording goes with which line. A recording of our own comes before the machine's."""
    rows = {}
    for name, (words, _french, who) in WORDS.items():
        if voice_file(name):
            rows[words] = voice_file(name)
    out = ['[gd_resource type="Resource" script_class="SpeechBook" format=3]', "", '[ext_resource type="Script" path="res://data/speech_book.gd" id="1"]']
    out += [f'[ext_resource type="AudioStream" path="res://{f}" id="v{i}"]' for i, f in enumerate(rows.values())]
    out += ["", "[resource]", 'script = ExtResource("1")', "voices = Dictionary[String, AudioStream]({", ",\n".join(f'"{w}": ExtResource("v{i}")' for i, w in enumerate(rows)), "})", ""]
    return "\n".join(out)


def hud_words(script="ui/hud_words.gd", kind="HudWords", base=None):
    """`base` is the script that `script` extends, if it has words too."""
    names = [line.split("var ")[1].split(":")[0] for file in (base, script) if file for line in (ROOT / file).read_text(encoding="utf-8").splitlines() if line.startswith("@export var")]
    out = [f'[gd_resource type="Resource" script_class="{kind}" format=3]', "", f'[ext_resource type="Script" path="res://{script}" id="1"]', "", "[resource]", 'script = ExtResource("1")']
    return "\n".join(out + [f'{n} = "{WORDS[n][0]}"' for n in names] + [""])


def errands():
    """The story of the medina run: numbers stay as they are, only the words come from the list."""
    path = ROOT / "maps/medina/medina_errands.tres"
    kept = [l for l in path.read_text(encoding="utf-8").split("intro = ")[0].splitlines()]
    block = lambda key, *names: f"{key} = PackedStringArray(" + ", ".join(f'"{WORDS[n][0]}"' for n in names) + ")"
    words = [f'intro = "{WORDS["intro"][0]}"', block("orders", *(f"order_{i}" for i in range(1, 7))), block("thanks", "thanks_1", "thanks_2", "thanks_3"), block("missed", "missed_1")]
    words += [f'{n} = "{WORDS[n][0]}"' for n in ("late_title", "late", "won_title", "won")]
    return "\n".join(kept + words) + "\n"


def review():
    out = ["# Darija à relire", "", "Chaque ligne du jeu, écrite et parlée. Tout est **TO REVIEW** : corrigez la colonne darija ici ou dans `tools/text/darija.json`.",
           "Pour remplacer une voix, déposez votre enregistrement dans `audio/darija/own/<id>.wav`.", "", "| id | Darija | Sens | Voix | État |", "|---|---|---|---|---|"]
    return "\n".join(out + [f"| {n} | {a.replace(chr(10), ' ')} | {f} | {w or 'texte seul'} | TO REVIEW |" for n, (a, f, w) in WORDS.items()]) + "\n"


write("maps/shared/darija_voices.tres", speech())
write("ui/hud_darija.tres", hud_words())
write("maps/rooftop/top_words.tres", hud_words("data/top_words.gd", "TopWords"))
write("maps/massa/massa_words.tres", hud_words("data/massa_words.gd", "MassaWords"))
write("maps/jemaa/ronda_words.tres", hud_words("data/ronda_words.gd", "RondaWords", "data/card_words.gd"))
write("maps/biy/biy_words.tres", hud_words("data/biy_words.gd", "BiyWords", "data/card_words.gd"))
write("maps/riad/dama_words.tres", hud_words("data/dama_words.gd", "DamaWords", "data/card_words.gd"))
write("maps/jemaa/hez_words.tres", hud_words("data/hez_words.gd", "HezWords", "data/card_words.gd"))
write("maps/derb/slap_words.tres", hud_words("data/slap_words.gd", "SlapWords"))
write("maps/hanout/shop_words.tres", hud_words("data/shop_words.gd", "ShopWords"))
write("ui/menu_words.tres", hud_words("data/menu_words.gd", "MenuWords"))
write("maps/medina/medina_errands.tres", errands())
write("DARIJA_TO_REVIEW.md", review())
print(len(MEDINA), "medina,", len(CASABLANCA), "Casablanca")
