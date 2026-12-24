"""Motion helpers: reads CMU motion capture (.bvh) and hand-made poses, and writes
them as Blender actions on a "cmu_mb" skeleton.

A frame is (hips position in metres, {bone: world rotation relative to its rest pose}).
World here is Blender's: z up, characters face -y.
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

FPS = 30
TO_BLENDER = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
ALIAS = {"LeftHandIndex1": "LeftHandFinger1", "RightHandIndex1": "RightHandFinger1"}


class Bvh:
    def __init__(self, path):
        self.names, self.parents, self.offsets, self.channels = [], [], [], []
        self.ends = {}
        lines = open(path).read().split("\n")
        stack, i, pending = [], 0, None
        while not lines[i].startswith("MOTION"):
            w = lines[i].split()
            if w and w[0] in ("ROOT", "JOINT"):
                pending = len(self.names)
                self.names.append(ALIAS.get(w[1], w[1]))
                self.parents.append(stack[-1] if stack else None)
                self.offsets.append(None)
                self.channels.append([])
            elif w and w[0] == "End":
                pending = -1
            elif w and w[0] == "{":
                stack.append(pending)
            elif w and w[0] == "}":
                stack.pop()
            elif w and w[0] == "OFFSET":
                v = TO_BLENDER @ Vector(map(float, w[1:4]))
                if stack[-1] == -1:
                    self.ends[stack[-2]] = v
                else:
                    self.offsets[stack[-1]] = v
            elif w and w[0] == "CHANNELS":
                self.channels[stack[-1]] = w[2:]
            i += 1
        self.rate = 1 / float(lines[i + 2].split()[-1])
        self.rows = [list(map(float, l.split())) for l in lines[i + 3:] if l.strip()][1:]  # row 0 is a T-pose
        self.leg = sum(self.offsets[self.names.index(n)].length for n in ("LeftLeg", "LeftFoot"))

    def direction(self, name):
        """Rest direction of a bone, towards its main child."""
        k = self.names.index(name)
        kids = [self.offsets[j] for j, p in enumerate(self.parents) if p == k]
        v = max(kids, key=lambda o: o.length) if kids else self.ends.get(k, Vector((0, 0, 1)))
        return v.normalized() if v.length > 1e-6 else None

    def frame(self, seconds):
        x = min(max(seconds * self.rate, 0), len(self.rows) - 1.001)
        return blend(self._row(int(x)), self._row(int(x) + 1), x - int(x))

    def _row(self, r):
        row, k, rot, hips = self.rows[r], 0, {}, Vector()
        for j, name in enumerate(self.names):
            q, pos = Quaternion(), [0, 0, 0]
            for ch in self.channels[j]:
                v = row[k]
                k += 1
                if ch.endswith("position"):
                    pos["XYZ".index(ch[0])] = v
                else:
                    axis = TO_BLENDER @ Vector([1.0 if ch[0] == a else 0.0 for a in "XYZ"])
                    q = q @ Quaternion(axis, math.radians(v))
            if self.parents[j] is None:
                hips = TO_BLENDER @ Vector(pos)
            else:
                q = rot[self.names[self.parents[j]]] @ q
            rot[name] = q
        return hips, rot

    def seconds(self):
        return len(self.rows) / self.rate


def blend(a, b, t):
    return a[0].lerp(b[0], t), {n: a[1][n].slerp(b[1][n], t) for n in a[1]}


def distance(a, b):
    return sum(a[1][n].rotation_difference(b[1][n]).angle for n in ("LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg", "LeftArm", "LeftForeArm", "RightArm", "RightForeArm", "Spine"))


def heading(f):
    v = f[1]["Hips"] @ Vector((0, -1, 0))
    return math.atan2(v.x, -v.y)


def sample(bvh, start, end):
    count = int(round((end - start) * FPS))
    return [bvh.frame(start + i / FPS) for i in range(count + 1)]


def face_forward(frames):
    s = sum(math.sin(heading(f)) for f in frames)
    c = sum(math.cos(heading(f)) for f in frames)
    q = Quaternion((0, 0, 1), -math.atan2(s, c))
    return [(q @ h, {n: q @ r for n, r in rot.items()}) for h, rot in frames]


def in_place(frames, keep=0.0):
    """Removes travel. `keep` is the share of side to side and back and forth motion kept."""
    n = len(frames) - 1
    first, last = frames[0][0], frames[-1][0]
    drift = [first.lerp(last, i / n) for i in range(n + 1)]
    rest = [f[0] - d for f, d in zip(frames, drift)]
    mean = sum(rest, Vector()) / (n + 1)
    return [(Vector(((r.x - mean.x) * keep, (r.y - mean.y) * keep, f[0].z)), f[1]) for f, r in zip(frames, rest)]


def make_loop(frames, shortest, longest, overlap=0.2):
    """Finds the two most similar moments, cuts there and blends the seam."""
    k = max(2, int(overlap * FPS))
    best = min(((distance(frames[i], frames[j]), i, j)
                for i in range(k, len(frames)) for j in range(i + int(shortest * FPS), min(len(frames), i + int(longest * FPS) + 1))))
    _, i, j = best
    out = frames[i:j]
    for m in range(k):
        t = (m + 1) / (k + 1)
        f = blend(frames[j - k + m], frames[i - k + m], t * t * (3 - 2 * t))
        out[len(out) - k + m] = (Vector((f[0].x, f[0].y, f[0].z)), f[1])
    return out + [out[0]]


def calmest(bvh, length):
    """The stillest upright window of a recording, for idle poses."""
    best = None
    t = 0.0
    while t + length < bvh.seconds():
        fs = [bvh.frame(t + length * i / 8) for i in range(9)]
        score = sum(distance(a, b) for a, b in zip(fs, fs[1:]))
        if best is None or score < best[0]:
            best = (score, t)
        t += 0.25
    return best[1]


class Skeleton:
    """Writes frames on an armature whatever its own rest pose is."""

    def __init__(self, armature, reference):
        self.obj = armature
        self.bones = []
        self.rest = {}
        todo = [b for b in armature.data.bones if b.parent is None]
        while todo:
            b = todo.pop(0)
            self.bones.append(b.name)
            self.rest[b.name] = b.matrix_local.copy()
            todo += list(b.children)
        self.align = {}
        for n in self.bones:
            if n not in reference.names:
                continue
            want, have = reference.direction(n), self.direction(n)
            if want is None or have is None or n in ("Hips", "LHipJoint", "RHipJoint", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase", "Head", "Neck", "Neck1", "LowerBack", "Spine", "Spine1", "LeftShoulder", "RightShoulder"):
                self.align[n] = Quaternion()
            else:
                self.align[n] = have.rotation_difference(want)
        b = armature.data.bones
        self.leg = (b["LeftUpLeg"].head_local - b["LeftLeg"].head_local).length + (b["LeftLeg"].head_local - b["LeftFoot"].head_local).length
        self.hips = b["Hips"].head_local.copy()
        for p in armature.pose.bones:
            p.rotation_mode = "QUATERNION"

    def direction(self, n):
        b = self.obj.data.bones[n]
        v = b.tail_local - b.head_local
        return v.normalized() if v.length > 1e-6 else None

    def bake(self, name, frames, scale, ground=None):
        """`scale` turns the source's units into metres for this body."""
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        self.obj.animation_data_create()
        self.obj.animation_data.action = action
        previous = {}
        for i, (hips, rot) in enumerate(frames):
            world = {}
            for n in self.bones:
                b = self.obj.data.bones[n]
                rest = self.rest[n].to_quaternion()
                if n in rot:
                    world[n] = rot[n] @ self.align.get(n, Quaternion()) @ rest
                else:
                    world[n] = world[b.parent.name] @ self.rest[b.parent.name].to_quaternion().inverted() @ rest
                pb = self.obj.pose.bones[n]
                if b.parent:
                    base = world[b.parent.name] @ self.rest[b.parent.name].to_quaternion().inverted() @ rest
                else:
                    base = rest
                    at = Vector((hips.x * scale, hips.y * scale, hips.z * scale))
                    pb.location = rest.inverted() @ (Vector((at.x, at.y, at.z if ground is None else ground)) - Vector((0, 0, self.hips.z)))
                    pb.keyframe_insert("location", frame=i + 1)
                q = base.inverted() @ world[n]
                if n in previous and previous[n].dot(q) < 0:
                    q.negate()
                previous[n] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=i + 1)
        return action


def palm(skeleton, side):
    """Which way the palm looks in the rest pose, from the fingers and the thumb.
    A skeleton without a thumb rests with the arms half down and the thumbs forward."""
    fingers = skeleton.direction(side + "Hand")
    thumb = skeleton.direction(side[0] + "Thumb") if side[0] + "Thumb" in skeleton.rest else Vector((0, -1, 0))
    return fingers.cross(thumb).normalized() * (1 if side == "Left" else -1)


def aimed(skeleton, base, directions, palms=None):
    """A copy of a frame with some bones pointed in given world directions.
    `palms` says where the palm of a hand looks; the forearm takes half of that turn, as a real one does."""
    hips, rot = base
    rot = dict(rot)
    for n, d in directions.items():
        if n not in skeleton.rest:
            continue
        have = skeleton.align.get(n, Quaternion()) @ skeleton.direction(n)
        rot[n] = have.rotation_difference(Vector(d).normalized())
        if n in ("LeftHand", "RightHand"):
            # Fingers follow the hand, slightly curled.
            side = n[:-4]
            whole = rot[n] @ skeleton.align.get(n, Quaternion())
            for finger in (side + "FingerBase", side + "HandFinger1", side[0] + "Thumb"):
                if finger in rot:
                    rot[finger] = whole @ skeleton.align.get(finger, Quaternion()).inverted()
    for side, looks in (palms or {}).items():
        hand, arm = side + "Hand", side + "ForeArm"
        whole = rot[hand] @ skeleton.align.get(hand, Quaternion())
        axis = (whole @ skeleton.direction(hand)).normalized()
        now, want = (v - axis * v.dot(axis) for v in (whole @ palm(skeleton, side), Vector(looks)))
        angle = now.angle(want) * (1 if now.cross(want).dot(axis) > 0 else -1)
        for n in (hand, side + "FingerBase", side + "HandFinger1", side[0] + "Thumb"):
            if n in rot:
                rot[n] = Quaternion(axis, angle) @ rot[n]
        along = (rot[arm] @ skeleton.align.get(arm, Quaternion()) @ skeleton.direction(arm)).normalized()
        rot[arm] = Quaternion(along, angle * 0.5) @ rot[arm]
    return hips, rot


def folded(skeleton, base, side, near, far, thumb):
    """A copy of a frame with the fingers of one hand bent towards the palm, in degrees: the first
    joint, then the others on top of it, then the thumb."""
    hips, rot = base
    rot = dict(rot)
    hand = side + "Hand"
    whole = rot[hand] @ skeleton.align.get(hand, Quaternion())
    along, inside = (whole @ skeleton.direction(hand)).normalized(), (whole @ palm(skeleton, side)).normalized()
    across = along.cross(inside).normalized()
    for n, angle in ((side + "FingerBase", near), (side + "HandFinger1", near + far), (side[0] + "Thumb", thumb)):
        if n in rot:
            rot[n] = Quaternion(across, math.radians(angle)) @ rot[n]
    return hips, rot


def turned(base, bones, axis, degrees):
    """A copy of a frame with some bones rotated together around a world axis."""
    hips, rot = base
    q = Quaternion(Vector(axis), math.radians(degrees))
    return hips, {n: (q @ r if n in bones else r) for n, r in rot.items()}
