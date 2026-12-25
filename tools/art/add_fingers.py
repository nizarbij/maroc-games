"""Gives a finished person real fingers on the right hand: five times three bones.

python add_fingers.py <project folder> <from> <to>      for example: simo_floor simo_biy

The people of the card tables have hands of one or two pieces. To shoot a marble the first finger
must curl and the thumb must flick. The mesh has its fingers already: this script finds them (the
points that lie furthest from the wrist along the skin), puts bones into them and shares the skin
out again. It works on the .glb itself, so the body, the clothes and the motion stay the same. The
pictures are not copied: the new file uses those of the old one.
"""
import heapq
import json
import pathlib
import struct
import sys

import numpy as np

NAMES = ("Thumb", "Index", "Middle", "Ring", "Little")
# The knuckle of each long finger: its height between the wrist and the tip of the middle finger.
KNUCKLE = (0.0, 0.475, 0.475, 0.445, 0.405)
# The two other joints, as shares of the way from the tip to the knuckle. The thumb: to its root.
JOINTS = ((0.27, 0.56), (0.27, 0.54), (0.27, 0.54), (0.27, 0.54), (0.29, 0.55))
TYPES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


class Glb:
    def __init__(self, path):
        raw = path.read_bytes()
        size = struct.unpack("<I", raw[12:16])[0]
        self.j = json.loads(raw[20:20 + size])
        self.bin = raw[28 + size:]
        self.parts = [self.bin[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in self.j["bufferViews"]]

    def read(self, index):
        a = self.j["accessors"][index]
        kind, many = KINDS[a["componentType"]], TYPES[a["type"]]
        data = np.frombuffer(self.parts[a["bufferView"]], kind, a["count"] * many, a.get("byteOffset", 0))
        return data.reshape(a["count"], many).copy() if many > 1 else data.copy()

    def write(self, index, data):
        """A part of its own for the new numbers of an accessor."""
        a = self.j["accessors"][index]
        a.update(count=len(data), componentType=next(k for k, v in KINDS.items() if v == data.dtype))
        a.pop("byteOffset", None)
        view = {k: v for k, v in self.j["bufferViews"][a["bufferView"]].items() if k == "target"}
        self.j["bufferViews"].append(view)
        self.parts.append(data.tobytes())
        a["bufferView"] = len(self.parts) - 1

    def save(self, path):
        used = {a["bufferView"] for a in self.j["accessors"]}
        out, views, places = b"", [], {}
        for i, part in enumerate(self.parts):
            if i in used:
                places[i] = len(views)
                views.append({**self.j["bufferViews"][i], "buffer": 0, "byteOffset": len(out), "byteLength": len(part)})
                out += part + b"\0" * (-len(part) % 4)
        for a in self.j["accessors"]:
            a["bufferView"] = places[a["bufferView"]]
        self.j["bufferViews"], self.j["buffers"] = views, [{"byteLength": len(out)}]
        text = json.dumps(self.j, separators=(",", ":"), ensure_ascii=False).encode()
        text += b" " * (-len(text) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(out), b"BIN\0") + out)


def unit(v):
    return v / np.linalg.norm(v)


def far_along(starts, edges, count):
    """The way along the skin from some points to every other."""
    near = [[] for _ in range(count)]
    for a, b, d in edges:
        near[a].append((b, d))
        near[b].append((a, d))
    far = np.full(count, np.inf)
    queue = [(0.0, s) for s in starts]
    for _, s in queue:
        far[s] = 0.0
    while queue:
        d, a = heapq.heappop(queue)
        if d <= far[a]:
            for b, more in near[a]:
                if d + more < far[b]:
                    far[b] = d + more
                    heapq.heappush(queue, (far[b], b))
    return far


def edges_of(points, faces):
    pairs = {tuple(sorted((int(f[i]), int(f[(i + 1) % 3])))) for f in faces for i in range(3)}
    return [(a, b, float(np.linalg.norm(points[a] - points[b]))) for a, b in pairs if a != b]


def tips_of(points, edges):
    """The ends of the five fingers: thumb, first finger, and so on to the little one."""
    low = np.flatnonzero(points[:, 1] < np.quantile(points[:, 1], 0.06))
    ground = far_along(low, edges, len(points))
    top = np.ones(len(points), bool)
    for a, b, _ in edges:
        top[a if ground[a] < ground[b] else b] = False
    tips, ways = [], []
    for i in sorted(np.flatnonzero(top), key=lambda i: -ground[i]):
        if len(tips) < 5 and ground[i] > 0.05 and all(w[i] > 0.035 for w in ways):
            tips.append(i)
            ways.append(far_along([i], edges, len(points)))
    assert len(tips) == 5
    # The thumb ends lowest. The others by their distance from it.
    thumb = min(range(5), key=lambda k: points[tips[k]][1])
    flat = lambda k: points[tips[k]] * (1, 0, 1)
    order = [thumb] + sorted((k for k in range(5) if k != thumb), key=lambda k: np.linalg.norm(flat(k) - flat(thumb)))
    return [tips[k] for k in order], [ways[k] for k in order]


def bones_of(points, tips, ways):
    """The place of three joints and the tip for each finger, and the way the palm looks."""
    high = max(points[t][1] for t in tips)
    mine = np.argmin(ways, axis=0)
    # The knuckles lie side by side across the hand, a little nearer to its back.
    cut = points[(np.abs(points[:, 1] - 0.43 * high) < 0.010) & (mine != 0)] * (1, 0, 1)
    wide = unit(np.linalg.svd(cut - cut.mean(0))[2][0] * (1, 0, 1))
    wide *= np.sign(wide @ (points[tips[1]] - points[tips[4]]))
    spread = (cut @ wide).min(), (cut @ wide).max()
    middle_of = lambda s: cut.mean(0) + wide * (spread[0] + (spread[1] - spread[0]) * s - cut.mean(0) @ wide)
    palm = unit(np.cross(wide, (0, 1, 0)))
    chains = []
    for k, tip in enumerate(tips):
        ring = lambda far, wide=0.007: points[(mine == k) & (abs(ways[k] - far) < wide)].mean(0)
        end = points[tip]
        inner = ring(0.012, 0.012)
        if k == 0:
            root = np.array([points[:, 0].mean(), high * 0.17, 0.0])
            root[[0, 2]] = 0.42 * ring(0.062)[[0, 2]]
            length = np.linalg.norm(end - ring(0.03)) + np.linalg.norm(ring(0.03) - ring(0.062)) + np.linalg.norm(ring(0.062) - root)
        else:
            root = middle_of((0, 0.86, 0.62, 0.38, 0.14)[k]) - palm * 0.003 + np.array((0, KNUCKLE[k] * high, 0))
            half = ring(0.032)
            length = np.linalg.norm(end - half) + np.linalg.norm(half - root)
        outer, middle = (ring(length * s, 0.005) for s in JOINTS[k])
        chains.append(np.array([root, middle, outer, end + (end - inner) * 0.02]))
    return chains, palm, wide


def frames_of(chains, palm):
    """The bones: y along the finger. Turned around x, a finger curls towards the palm."""
    all_frames = []
    for k, chain in enumerate(chains):
        frames = []
        for i in range(3):
            y = unit(chain[i + 1] - chain[i])
            # The thumb closes against the side of the first finger.
            to = palm if k else unit(chains[1][1] + palm * 0.030 - chain[1])
            x = unit(np.cross(y, to))
            frame = np.eye(4)
            frame[:3, :3] = np.c_[x, y, np.cross(x, y)]
            frame[:3, 3] = chain[i]
            frames.append(frame)
        all_frames.append(frames)
    return all_frames


def share_out(points, edges, chains, ways):
    """How much each point follows the hand (0) and the fifteen bones (1 to 15)."""
    pulls = np.zeros((len(points), 16))
    mine = np.argmin(ways, axis=0)
    soft = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for i, p in enumerate(points):
        k = mine[i]
        c = chains[k]
        past = []
        for n in range(3):
            # Before or after the joint, along the bone that halves its angle.
            way = unit(c[n + 1] - c[n]) if n == 0 else unit(unit(c[n + 1] - c[n]) + unit(c[n] - c[n - 1]))
            wide = (0.016 if k == 0 else 0.012) if n == 0 else 0.006
            past.append(soft(((p - c[n]) @ way) / (2 * wide) + 0.5))
        if k == 0:
            # The palm beside the thumb belongs to the hand.
            line = c[1] - c[0]
            t = np.clip((p - c[0]) @ line / (line @ line), 0, 1)
            past[0] *= 1 - soft((np.linalg.norm(p - c[0] - line * t) - 0.018) / 0.014)
        past = [past[0], past[0] * past[1], past[0] * past[1] * past[2]]
        pulls[i, 0] = 1 - past[0]
        pulls[i, 1 + 3 * k:4 + 3 * k] = past[0] - past[1], past[1] - past[2], past[2]
    for _ in range(3):
        total, many = pulls.copy(), np.ones(len(points))
        for a, b, _ in edges:
            total[a] += pulls[b]
            total[b] += pulls[a]
            many[a] += 1
            many[b] += 1
        # Only where the fingers grow out of the hand: their tips stay clean.
        near = np.clip(pulls[:, 0:1] * 4, 0, 1)
        pulls = pulls * (1 - near) + total / many[:, None] * near
    return pulls


def main():
    root, source, target = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    folder = root / "characters/people"
    glb = Glb(folder / f"{source}.glb")
    j = glb.j
    skin = j["skins"][0]
    names = [j["nodes"][n].get("name") for n in skin["joints"]]
    binds = glb.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    hand_joints = [i for i, n in enumerate(names) if n in ("RightHand", "RightFingerBase", "RightHandFinger1", "RThumb")]
    hand = names.index("RightHand")
    rest = np.linalg.inv(binds[hand])
    # The skin of the hand, from every mesh that has some, with the seams closed.
    found = []
    for mesh in j["meshes"]:
        for prim in mesh["primitives"]:
            at = prim["attributes"]
            joints, weights = glb.read(at["JOINTS_0"]), glb.read(at["WEIGHTS_0"])
            share = np.where(np.isin(joints, hand_joints), weights, 0).sum(1)
            if (share > 0.5).sum() > 200:
                found.append((prim, share))
    assert len(found) == 1, [f[0]["material"] for f in found]
    prim, share = found[0]
    at = prim["attributes"]
    places, joints, weights = glb.read(at["POSITION"]), glb.read(at["JOINTS_0"]), glb.read(at["WEIGHTS_0"])
    faces = glb.read(prim["indices"]).reshape(-1, 3)
    chosen = np.flatnonzero(share > 0.5)
    _, first, welded = np.unique(np.round(places[chosen], 5), axis=0, return_index=True, return_inverse=True)
    welded = welded.ravel()
    index = np.full(len(places), -1)
    index[chosen] = welded
    inside = faces[(index[faces] >= 0).all(1)]
    local = (np.c_[places[chosen][first], np.ones(len(first))] @ np.linalg.inv(rest).T)[:, :3]
    edges = edges_of(local, index[inside])
    tips, ways = tips_of(local, edges)
    chains, palm, across = bones_of(local, tips, ways)
    frames = frames_of(chains, palm)
    pulls = share_out(local, edges, chains, ways)

    # The new bones hang on the hand; each looks at its place from the one before it.
    hand_node = skin["joints"][hand]
    new, news = [], []
    for k, name in enumerate(NAMES):
        before, parent = np.eye(4), hand_node
        for n in range(3):
            turned = np.linalg.inv(before) @ frames[k][n]
            j["nodes"].append({"name": f"Right{name}{n + 1}", "translation": turned[:3, 3].tolist(), "rotation": quaternion(turned[:3, :3])})
            node = len(j["nodes"]) - 1
            j["nodes"][parent].setdefault("children", []).append(node)
            before, parent = frames[k][n], node
            news.append(len(skin["joints"]))
            skin["joints"].append(node)
            new.append(np.linalg.inv(rest @ frames[k][n]))
    glb.write(skin["inverseBindMatrices"], np.concatenate([binds, new]).transpose(0, 2, 1).reshape(-1, 16).astype(np.float32))

    # What belonged to the hand in one piece goes to the fingers. The arm keeps its share.
    bones = np.array([hand] + news)
    for i in np.flatnonzero(index >= 0):
        mix = {}
        for joint, weight in zip(joints[i], weights[i]):
            if joint in hand_joints:
                for bone, pull in zip(bones, pulls[index[i]]):
                    mix[bone] = mix.get(bone, 0) + weight * pull
            elif weight > 0:
                mix[joint] = mix.get(joint, 0) + weight
        best = sorted(mix.items(), key=lambda m: -m[1])[:4]
        best += [(0, 0.0)] * (4 - len(best))
        total = sum(w for _, w in best)
        joints[i], weights[i] = [b for b, _ in best], [w / total for _, w in best]
    glb.write(at["JOINTS_0"], joints)
    glb.write(at["WEIGHTS_0"], weights)

    # The pictures of the old file, which Godot has already laid beside it.
    for picture in j.get("images", []):
        end = {"image/png": "png", "image/jpeg": "jpg"}[picture.pop("mimeType")]
        picture.pop("bufferView")
        picture["uri"] = f"{source}_{picture['name']}.{end}"
        assert (folder / picture["uri"]).exists(), picture["uri"]
    glb.save(folder / f"{target}.glb")
    print(target, (folder / f"{target}.glb").stat().st_size, "palm", palm.round(2), "across", across.round(2))
    for name, chain in zip(NAMES, chains):
        print(name, [c.round(3).tolist() for c in chain], [round(float(np.linalg.norm(b - a)), 3) for a, b in zip(chain, chain[1:])])


def quaternion(m):
    w = np.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    if w > 0.05:
        q = [(m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w]
    else:
        values, vectors = np.linalg.eigh(np.array([
            [m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0],
            [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
            [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0],
            [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]]))
        q = vectors[:, np.argmax(values)]
    return [float(v) for v in np.array(q) / np.linalg.norm(q)]


if __name__ == "__main__":
    main()
