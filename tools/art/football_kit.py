"""The football kit of the third round: shirt, shorts and socks cut from the same shells as the
jabador, all on one painted sheet. No real brand and no badge of a federation: a crest and a
mark of our own.
Used by build_people.py, which lends its tools (`T`).
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

T = None            # build_people, set by it
SIZE = 2048
WIDE = 0.52         # metres of shirt, from the middle, shown by half the width of a panel
# Where things are on the sheet (u0, v0, u1, v1): front and back of the shirt, then plain cloths.
FRONT, BACK = (0.0, 0.36, 0.5, 1.0), (0.5, 0.36, 1.0, 1.0)
PLAIN = {"trim": (0.0, 0.0, 0.2, 0.34), "shorts": (0.2, 0.0, 0.6, 0.34), "stripe": (0.6, 0.0, 0.7, 0.34), "socks": (0.7, 0.0, 1.0, 0.34)}


def star(x, y, cx, cy, r, thin):
    """Distance test of the five-pointed star drawn with five lines."""
    points = [(cx + r * math.sin(2 * math.pi * k * 2 / 5), cy + r * math.cos(2 * math.pi * k * 2 / 5)) for k in range(5)]
    on = np.zeros(x.shape, dtype=bool)
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        length = math.hypot(x1 - x0, y1 - y0)
        t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / length ** 2, 0, 1)
        on |= np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)) < thin
    return on


def crest(px, here, x, y, kit):
    """A badge of our own: a green ring, a gold line and a white star. Not the one of a federation."""
    colour = lambda name: np.array(kit[name], dtype=np.float32)
    r = np.hypot(x, y)
    px[here & (r < 0.0290), :3] = colour("gold")
    px[here & (r < 0.0272), :3] = np.array((0.015, 0.33, 0.19))
    px[here & (np.abs(r - 0.0195) < 0.0008), :3] = colour("gold")
    px[here & (np.abs(r - 0.0235) < 0.0012) & (np.sin(np.arctan2(y, x) * 24) > 0), :3] = (0.9, 0.88, 0.8)
    px[here & star(x, y, 0, 0.0, 0.0135, 0.0017), :3] = (0.92, 0.90, 0.84)


def little_babouche(px, here, x, y, kit):
    """The gold mark of the game: a slipper with its pointed toe."""
    sole = (np.abs(y + 0.0085 + 0.10 * np.clip(x, 0, 1)) < 0.0016) & (np.abs(x) < 0.021)
    upper = (((x - 0.004) / 0.019) ** 2 + ((y + 0.006) / 0.0105) ** 2 < 1) & (y > -0.0065 - 0.10 * np.clip(x, 0, 1)) & (x > -0.006)
    heel = (x > -0.021) & (x < -0.004) & (y > -0.0065) & (y < -0.0035 + 0.0045 * np.clip((-0.010 - x) / 0.011, 0, 1))
    toe = np.hypot(x - 0.0235, y + 0.0045) < 0.0030
    px[here & (sole | upper | heel | toe), :3] = np.array(kit["gold"], dtype=np.float32)


def sheet(kit):
    """The painted cloth, and its relief."""
    n = SIZE
    v, u = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n
    px = np.ones((n, n, 4), dtype=np.float32)
    colour = lambda name: np.array(kit[name], dtype=np.float32)
    px[..., :3] = colour("shirt")
    for x0, y0, x1, y1 in (FRONT, BACK):
        here = (u >= x0) & (u < x1) & (v >= y0)
        # Metres from the middle of the chest, and up from the hem.
        x, y = (u - (x0 + x1) / 2) / (x1 - x0) * 2 * WIDE, (v - y0) / (y1 - y0) * 0.80
        # Big stars that touch, in two columns, and the lines that join them. Tone on tone.
        wide, tall = 0.108, 0.104
        cx, cy = (np.floor(x / wide) + 0.5) * wide, (np.floor(y / tall) + 0.5) * tall
        lines = star(x - cx, y - cy, 0, -0.002, 0.052, 0.0011) | star(x - cx, y - cy, 0, -0.002, 0.043, 0.0007)
        lines |= (np.abs(np.abs(x - cx) / wide + np.abs(y - cy) / tall - 0.5) < 0.0075)
        lines |= (np.abs(np.abs(x - cx) * 0.58 + np.abs(y - cy) - tall * 0.5) < 0.0009)
        middle = here & (np.abs(x) < 0.108)
        px[here & ~middle, :3] = colour("shirt") * 0.93
        px[middle & lines, :3] = colour("shirt") * 0.45 + colour("pattern") * 0.55
        px[here & ~middle & lines, :3] = colour("shirt") * 0.75 + colour("pattern") * 0.15
        # Fine stitches along the panel.
        px[here & (np.abs(np.abs(x) - 0.110) < 0.0009), :3] = colour("pattern")
        px[here & (np.abs(np.abs(x) - 0.114) < 0.0014) & (((y * 180) % 1) < 0.5), :3] = colour("pattern")
        if x0 == 0:
            crest(px, here & (np.abs(x - 0.088) < 0.04), x - 0.088, y - 0.455, kit)
            little_babouche(px, here & (np.abs(x + 0.088) < 0.04), x + 0.088, y - 0.455, kit)
        else:
            px[here & star(x, y, 0.0, 0.47, 0.035, 0.0035), :3] = colour("gold")
    for name, (x0, y0, x1, y1) in PLAIN.items():
        here = (u >= x0) & (u < x1) & (v >= y0) & (v < y1)
        px[here, :3] = colour({"stripe": "shirt2", "shorts": "shorts", "socks": "socks", "trim": "trim"}[name])
        t, s = (v - y0) / (y1 - y0), (u - x0) / (x1 - x0)
        if name == "socks":
            for a, b, c in ((0.845, 0.857, "white"), (0.815, 0.845, "trim")):
                px[here & (t > a) & (t < b), :3] = colour(c)
            for a, b, c in ((0.605, 0.615, "white"), (0.585, 0.605, "trim")):
                px[here & (t > a) & (t < b) & (s < 0.40), :3] = colour(c)
            px[here & (((u * 300) % 1) < 0.3), :3] *= 0.93
        if name == "shorts":
            # Front in the left half, back in the right one. Metres, as in shorts_uv.
            x, y = (s * 4 - 1) * 0.26, t * 0.5
            crest(px, here & (s < 0.5) & (np.abs(x + 0.115) < 0.04), x + 0.115, y - 0.075, kit)
            little_babouche(px, here & (s < 0.5) & (np.abs(x - 0.115) < 0.04), x - 0.115, y - 0.075, kit)
    grain = 0.965 + 0.035 * (((np.arange(n)[:, None] + np.arange(n)[None, :]) // 2) % 2)
    px[..., :3] = np.clip(px[..., :3] * grain[..., None], 0, 1)
    im = bpy.data.images.new("kit", n, n)
    im.pixels.foreach_set(px.ravel())
    im.pack()
    # Creases: long and slanting, stronger towards the hem.
    rng = np.random.default_rng(5)
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f, f)
    wave = np.exp(-((np.abs(fx + 0.35 * fy) - 13) / 7.0) ** 2) * np.exp(-(fy / 7.0) ** 2) * np.exp(2j * math.pi * rng.random((n, n)))
    h = np.real(np.fft.ifft2(wave))
    h /= np.abs(h).max()
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 11, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 11
    size = np.sqrt(dx ** 2 + dy ** 2 + 1)
    q = np.ones((n, n, 4), dtype=np.float32)
    q[..., 0], q[..., 1], q[..., 2] = 0.5 - dx / size / 2, 0.5 - dy / size / 2, 0.5 + 0.5 / size
    folds = bpy.data.images.new("kit_folds", n, n)
    folds.colorspace_settings.name = "Non-Color"
    folds.pixels.foreach_set(q.ravel())
    folds.pack()
    return im, folds


def wear(body, rig, kit):
    """Dresses a body. Returns the new mesh."""
    new = body.copy()
    new.data = body.data.copy()
    new.name = "kit"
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
    crotch, neck, knee = b["LeftUpLeg"].head_local.z, b["Neck"].head_local.z, b["LeftLeg"].head_local.z
    joint, elbow, foot = (b["Left" + n].head_local.copy() for n in ("Arm", "ForeArm", "Foot"))
    shoulder = abs(joint.x)
    hem, short_hem = crotch - 0.055, knee + 0.075
    upper = (elbow - joint).normalized()
    sleeve = (elbow - joint).length * 0.70
    mirror = lambda p: Vector((abs(p.x), p.y, p.z))
    down_arm = lambda p: (mirror(p) - joint).dot(upper)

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

    def drop(bm, test):
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f.calc_center_median())], context="FACES")

    def hang(bm, test, depth):
        """The edge of the cloth is turned inwards, so that it has a thickness."""
        edges = [e for e in bm.edges if e.is_boundary and all(test(v.co) for v in e.verts)]
        made = bmesh.ops.extrude_edge_only(bm, edges=edges)["geom"]
        for v in (g for g in made if isinstance(g, bmesh.types.BMVert)):
            v.co += depth(v.co)

    layer_of = lambda bm: bm.verts.layers.deform.active
    # Shorts: wide, to just above the knee.
    shorts = shell(lambda v, g: tights in g and v.co.z < crotch + 0.16 and v.co.z > knee - 0.06 and abs(v.co.x) < 0.4)
    T.iron(shorts, lambda v: True, 12)
    for v in shorts.verts:
        low = max(0.0, min(1.0, (crotch + 0.02 - v.co.z) / (crotch - short_hem)))
        n = v.normal.copy()
        n.z *= 0.1
        side = 1 if v.co.x > 0 else -1
        a = math.atan2(v.co.y - b["LeftUpLeg"].head_local.y, abs(v.co.x) - b["LeftUpLeg"].head_local.x)
        inner = max(0.0, -math.cos(a)) * low
        v.co += n * (0.012 + (0.030 + 0.006 * math.sin(a * 5 + side)) * low * (1 - 0.65 * inner))
    cut(shorts, (0, 0, short_hem), (0, 0, 1))
    drop(shorts, lambda c: c.z < short_hem)
    hang(shorts, lambda p: abs(p.z - short_hem) < 0.002, lambda p: Vector((0, 0, 0.03)) + Vector((b["LeftUpLeg"].head_local.x * (1 if p.x > 0 else -1) - p.x, b["LeftUpLeg"].head_local.y - p.y, 0)).normalized() * 0.006)

    # Socks, pulled up under the knee.
    high_sock = knee - 0.055
    helpers = {g.index for g in new.vertex_groups if g.name.startswith("helper") or g.name.startswith("joint")}
    socks = shell(lambda v, g: not helpers & set(g.keys()) and v.co.z < knee and v.co.z > 0.05 and abs(v.co.x) < 0.4)
    T.iron(socks, lambda v: True, 2)
    for v in socks.verts:
        v.co += v.normal * 0.0055
    cut(socks, (0, 0, high_sock), (0, 0, 1))
    drop(socks, lambda c: c.z > high_sock)
    hang(socks, lambda p: abs(p.z - high_sock) < 0.002, lambda p: Vector((foot.x * (1 if p.x > 0 else -1) - p.x, foot.y - p.y, 0)).normalized() * 0.004 + Vector((0, 0, -0.02)))

    # The shirt hangs from the chest, outside the shorts.
    top = shell(lambda v, g: (tights in g and v.co.z > crotch - 0.02 and (abs(v.co.x) < shoulder or down_arm(v.co) < sleeve + 0.05)) or skirt in g)
    layer = layer_of(top)
    high = max(v.co.z for v in top.verts if skirt in v[layer])
    neckline = neck - 0.045
    T.iron(top, lambda v: v.co.z < neckline, 9)
    for v in top.verts:
        n = v.normal.copy()
        loose = 0.014
        if skirt in v[layer]:
            n.z, loose = 0, 0.021
        elif abs(v.co.x) > shoulder - 0.01:
            loose = 0.014 + 0.017 * max(0.0, min(1.0, down_arm(v.co) / sleeve))
        elif v.co.z > neckline:
            loose = 0.010
        v.co += n * loose
    chest = T.drape(top, layer, skirt, b, high, hem, 0.03, 0.05, (6, 0.005))
    # The seam between the two shells must not show.
    seam = lambda v: abs(v.co.z - high) < 0.07 and abs(v.co.x) < shoulder + 0.03
    bmesh.ops.remove_doubles(top, verts=[v for v in top.verts if seam(v)], dist=0.006)
    bmesh.ops.recalc_face_normals(top, faces=top.faces)
    T.iron(top, lambda v: seam(v) and abs(v.co.x) < 0.11, 8)
    T.iron(top, seam, 1)
    T.iron(top, lambda v: chest - 0.12 < v.co.z < joint.z - 0.02 and abs(v.co.x) > 0.09 and down_arm(v.co) < sleeve - 0.03, 5)
    T.soften(top, layer, new, b)
    # The sleeve belongs to the arm: otherwise it opens like a wing when the arm goes up.
    arm_of = {s: new.vertex_groups[n].index for s, n in ((1, "LeftArm"), (-1, "RightArm"))}
    for v in top.verts:
        along = down_arm(v.co)
        if abs(v.co.x) < shoulder - 0.02 or (mirror(v.co) - joint - upper * along).length > 0.105 or along > sleeve + 0.06:
            continue
        t = max(0.0, min(1.0, (down_arm(v.co) - 0.005) / 0.075))
        t = t * t * (3 - 2 * t)
        for g in list(v[layer].keys()):
            v[layer][g] *= 1 - t
        mine = arm_of[1 if v.co.x > 0 else -1]
        v[layer][mine] = v[layer].get(mine, 0.0) + t
    cut(top, (0, 0, hem), (0, 0, 1))
    drop(top, lambda c: c.z < hem)
    out = lambda c: abs(c.x) > shoulder + 0.02
    for x in (-1, 1):
        for along in (sleeve - 0.018, sleeve):
            at, way = joint + upper * along, Vector((upper.x * x, upper.y, upper.z))
            cut(top, (at.x * x, at.y, at.z), way, lambda f: f.calc_center_median().x * x > shoulder)
    drop(top, lambda c: out(c) and down_arm(c) > sleeve)
    # Round collar, as seen from the front: half an ellipse on the chest, a flatter one on the back.
    ridge = max(v.co.z for v in top.verts if 0.066 < abs(v.co.x) < 0.086)
    nape, ring_x, trim_w = b["Neck"].head_local.y, 0.072, 0.017
    ring_z = lambda c: 0.074 if c.y < nape else 0.022
    near_neck = lambda c: abs(c.x) < 0.13 and c.z > neck - 0.17

    def above(c):
        """Metres inside the hole of the collar. Negative: on the shirt."""
        if not near_neck(c):
            return -1.0
        down = max(0.0, ridge - c.z)
        a = math.atan2(down / ring_z(c), abs(c.x) / ring_x)
        return math.hypot(ring_x * math.cos(a), ring_z(c) * math.sin(a)) - math.hypot(c.x, down)
    sectors = 18
    for grow in (trim_w, 0.0):
        for front in (True, False):
            deep = (0.074 if front else 0.022) + grow
            for k in range(sectors):
                a = math.pi * (k + 0.5) / sectors
                at = Vector(((ring_x + grow) * math.cos(a), 0, ridge - deep * math.sin(a)))
                way = Vector((math.cos(a) / (ring_x + grow), 0, -math.sin(a) / deep)).normalized()

                def mine(f):
                    c = f.calc_center_median()
                    if not near_neck(c) or (c.y < nape) != front:
                        return False
                    return abs(math.atan2(max(0.0, ridge - c.z) / deep, c.x / (ring_x + grow)) - a) < 0.8 * math.pi / sectors
                cut(top, at, way, mine)
    cut(top, (0, 0, neck + 0.022), (0, 0, 1), lambda f: near_neck(f.calc_center_median()))
    drop(top, lambda c: above(c) > 0 or c.z > neck + 0.022)
    hang(top, lambda p: near_neck(p) and above(p) > -0.004, lambda p: Vector((-p.x, nape - p.y, 0)).normalized() * (0.005 if p.y < nape + 0.01 else 0.048) + Vector((0, 0, -0.010 if p.y < nape + 0.01 else -0.001)))
    drop(top, lambda c: above(c) > 0.014 and c.y < nape)
    hang(top, lambda p: abs(p.z - hem) < 0.002, lambda p: Vector((-p.x, -p.y, 0)).normalized() * 0.008 + Vector((0, 0, 0.03)))
    hang(top, lambda p: abs(p.x) > shoulder and abs(down_arm(p) - sleeve) < 0.003, lambda p: Vector((-upper.x * (1 if p.x > 0 else -1), -upper.y, -upper.z)) * 0.014 - (Vector(((abs(p.x) - (joint + upper * sleeve).x) * (1 if p.x > 0 else -1), p.y - (joint + upper * sleeve).y, p.z - (joint + upper * sleeve).z))).normalized() * 0.006)
    middle = sum(v.co.y for v in top.verts if abs(v.co.z - hem) < 0.05) / max(1, sum(1 for v in top.verts if abs(v.co.z - hem) < 0.05))

    hip = b["LeftUpLeg"].head_local.y
    panel = lambda c: abs(c.x) > 0.10 and not out(c) and c.z < joint.z - 0.11 and abs(c.y - middle) < 0.032
    band = lambda c: abs(c.x) > b["LeftUpLeg"].head_local.x + 0.02 and c.z < crotch - 0.03 and abs(c.y - hip) < 0.028
    for bm, y, half, low in ((top, middle, 0.032, 0.10), (shorts, hip, 0.028, 0.10)):
        for s in (-1, 1):
            cut(bm, (0, y + s * half, 0), (0, 1, 0), lambda f: abs(f.calc_center_median().x) > low and (bm is shorts or not out(f.calc_center_median())))
    cut(top, (0, 0, joint.z - 0.11), (0, 0, 1), lambda f: abs(f.calc_center_median().x) > 0.10 and not out(f.calc_center_median()))

    # One mesh. Each part knows its place on the sheet.
    def paint(bm, uv_of):
        uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
        for f in bm.faces:
            uv_of(f, uv)

    def plain(name, f, uv, across, up):
        x0, y0, x1, y1 = PLAIN[name]
        for l in f.loops:
            l[uv].uv = (x0 + (x1 - x0) * min(0.97, max(0.03, across(l.vert.co))), y0 + (y1 - y0) * min(0.98, max(0.02, up(l.vert.co))))

    def shirt_uv(f, uv):
        c = f.calc_center_median()
        cuff = out(c) and down_arm(c) > sleeve - 0.018
        if above(c) > -trim_w or cuff or panel(c):
            plain("trim", f, uv, lambda p: 0.5 + p.y * 2.2 + p.x * 0.4, lambda p: (p.z - hem) / 0.8)
            return
        x0, y0, x1, y1 = FRONT if f.normal.y < 0 else BACK
        turn = 1 if f.normal.y < 0 else -1
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = ((x0 + x1) / 2 + min(0.98, max(-0.98, p.x * turn / WIDE)) * (x1 - x0) / 2, y0 + min(0.99, max(0.01, (p.z - hem) / 0.80)) * (y1 - y0))

    def shorts_uv(f, uv):
        c = f.calc_center_median()
        if band(c):
            plain("stripe", f, uv, lambda p: 0.5 + p.y * 0.8, lambda p: (p.z - short_hem) / 0.5)
        elif f.normal.y < 0:
            plain("shorts", f, uv, lambda p: min(0.495, (p.x / 0.26 + 1) / 4), lambda p: (p.z - short_hem) / 0.5)
        else:
            plain("shorts", f, uv, lambda p: max(0.505, 0.5 + (-p.x / 0.26 + 1) / 4), lambda p: (p.z - short_hem) / 0.5)

    paint(shorts, shorts_uv)
    paint(socks, lambda f, uv: plain("socks", f, uv, lambda p: 0.5 + p.y * 2.5, lambda p: p.z / high_sock))
    paint(top, shirt_uv)
    for part in (shorts, socks):
        mesh = bpy.data.meshes.new("part")
        part.to_mesh(mesh)
        part.free()
        top.from_mesh(mesh)
    top.to_mesh(new.data)
    top.free()
    im, folds = sheet(kit)
    cloth = T.material("kit", im, folds, roughness=0.72)
    cloth.use_backface_culling = False
    T.finish(new, cloth)
    return new, dict(hem=hem, short_hem=short_hem, sock=high_sock, sleeve=sleeve, joint=joint, upper=upper, neck=neck)


def soles(kit):
    """Boots in two colours: the sole and the heel."""
    for o in [o for o in bpy.data.objects if o.type == "MESH" and "shoes" in o.name]:
        o.data.materials.append(T.material("sole", tuple(c ** 2.2 for c in kit["sole"]), roughness=0.5))
        # The sock goes into the boot: nothing of the boot above the ankle.
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (o.matrix_world @ f.calc_center_median()).z > 0.125], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        for f in o.data.polygons:
            z = (o.matrix_world @ f.center).z
            if z < 0.020:
                f.material_index = len(o.data.materials) - 1


def drop_hidden(body, rig, cut):
    """Removes the skin under the kit."""
    b = rig.data.bones
    ankle = b["LeftFoot"].head_local.z + 0.05
    arm = lambda p: (Vector((abs(p.x), p.y, p.z)) - cut["joint"]).dot(cut["upper"])
    bm = bmesh.new()
    bm.from_mesh(body.data)
    hidden = lambda p: (p.z > cut["short_hem"] + 0.05 and p.z < cut["neck"] - (0.10 if abs(p.x) < 0.10 else -0.05) and (abs(p.x) < cut["joint"].x - 0.02 or arm(p) < cut["sleeve"] - 0.05)) or (ankle < p.z < cut["sock"] - 0.045)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if hidden(v.co)], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()


def kick_clips(mo, sk, mocap, still, run):
    """Real shots, recorded: the strike, and a softer one for the pass. Contact is 0.30 s after the start."""
    for name, file, contact, share in (("kick", "11_01", 3.37, 1.0), ("pass", "10_03", 1.13, 0.62)):
        src = mo.Bvh(mocap / f"{file}.bvh")
        frames = mo.in_place(mo.face_forward(mo.sample(src, contact - 0.30, contact + 0.42)), 0.25)
        scale = sk.leg / src.leg
        if share < 1:
            up = still[0].z * (scale and 1.0)
            frames = [(f[0], mo.blend((f[0], still[1]), f, share)[1]) for f in frames]
        sk.bake(name, frames, scale)


def keeper_clips(mo, sk, still, scale):
    """In front of the own garage everybody is a keeper: waiting with bent knees, and diving to both sides."""
    ease = lambda t: t * t * (3 - 2 * t)
    hips = still[0].z
    bones = set(still[1])

    def guard(sway):
        f = mo.aimed(sk, still, {
            "Spine": (0.03 * sway, -0.30, 1), "Spine1": (0.03 * sway, -0.36, 1), "Neck": (0, -0.20, 1), "Head": (0, -0.12, 1),
            "LeftUpLeg": (0.30, -0.52, -0.80), "LeftLeg": (0.06, 0.42, -0.90), "RightUpLeg": (-0.30, -0.52, -0.80), "RightLeg": (-0.06, 0.42, -0.90),
            "LeftFoot": (0.25, -0.85, -0.45), "RightFoot": (-0.25, -0.85, -0.45),
            "LeftArm": (0.62, -0.42, -0.62), "LeftForeArm": (0.30, -0.86, 0.10 + 0.05 * sway), "LeftHand": (0.12, -0.70, 0.70),
            "RightArm": (-0.62, -0.42, -0.62), "RightForeArm": (-0.30, -0.86, 0.10 - 0.05 * sway), "RightHand": (-0.12, -0.70, 0.70)})
        return Vector((0.02 * sway / scale, 0, hips * 0.885)), f[1]
    ready = guard(0)

    # Joy with the elbows low: a short sleeve opens like a wing over a raised arm.
    def joy(k):
        f = mo.aimed(sk, still, {"LeftArm": (0.72, -0.30, -0.42 + 0.22 * k), "LeftForeArm": (0.16, -0.42, 0.95), "LeftHand": (-0.05, -0.25, 1), "RightArm": (-0.72, -0.30, -0.42 + 0.22 * k),
                                 "RightForeArm": (-0.16, -0.42, 0.95), "RightHand": (0.05, -0.25, 1), "Spine1": (0, 0.05 * k, 1), "Head": (0, 0.10 * k, 1)})
        return f[0] + Vector((0, 0, 0.05 * max(0, k))) / scale, f[1]
    sk.bake("cheer", [mo.blend(joy(-0.8), joy(1.0), 0.5 - 0.5 * math.cos(2 * math.pi * i / 16)) for i in range(17)], scale)
    # Beaten: hands on the hips, the head shakes slowly. The arms stay down, so the shirt hangs well.
    def beaten(shake):
        return mo.aimed(sk, still, {
            "LeftArm": (0.60, 0.34, -0.72), "LeftForeArm": (-0.36, -0.42, -0.83), "LeftHand": (-0.34, -0.66, -0.66),
            "RightArm": (-0.60, 0.34, -0.72), "RightForeArm": (0.36, -0.42, -0.83), "RightHand": (0.34, -0.66, -0.66),
            "Spine1": (0.02 * shake, -0.10, 1), "Neck": (0.04 * shake, -0.34, 1), "Head": (0.16 * shake, -0.52, 1)},
            palms={"Left": (-0.90, 0.42, 0.05), "Right": (0.90, 0.42, 0.05)})
    frames = []
    for a, c in ((beaten(-1), beaten(1)), (beaten(1), beaten(-1))):
        frames += [mo.blend(a, c, ease(i / 26)) for i in range(26)]
    sk.bake("grief", frames + [frames[0]], scale)
    frames = []
    for a, c in ((guard(-1), guard(1)), (guard(1), guard(-1))):
        frames += [mo.blend(a, c, ease(i / 15)) for i in range(15)]
    sk.bake("guard", frames + [frames[0]], scale)

    for name, x in (("dive_left", 1), ("dive_right", -1)):
        near, far = ("Left", "Right") if x > 0 else ("Right", "Left")

        def stretched(tilt, height, knee):
            f = mo.turned(still, bones, (0, 1, 0), tilt * x)
            f = mo.aimed(sk, f, {
                near + "Shoulder": (0.8 * x, -0.1, 0.6), far + "Shoulder": (0.2 * x, -0.1, 0.95),
                near + "Arm": (0.95 * x, -0.22, 0.20), near + "ForeArm": (0.95 * x, -0.25, 0.22), near + "Hand": (0.95 * x, -0.15, 0.25),
                far + "Arm": (0.80 * x, -0.32, 0.55), far + "ForeArm": (0.95 * x, -0.28, 0.08), far + "Hand": (0.95 * x, -0.2, 0.10),
                near + "UpLeg": (-0.55 * x, -0.62 * knee, -0.60), near + "Leg": (-0.85 * x, 0.50 * knee, -0.35),
                far + "UpLeg": (-0.80 * x, -0.10, -0.45), far + "Leg": (-0.92 * x, 0.22, -0.32)})
            return Vector((0, 0, height / scale)), f[1]
        push = mo.aimed(sk, ready, {near + "Arm": (0.85 * x, -0.4, -0.1), near + "ForeArm": (0.8 * x, -0.5, 0.35), "Spine": (0.35 * x, -0.2, 1), "Spine1": (0.45 * x, -0.2, 1)})
        fly, land = stretched(66, 0.66, 1.0), stretched(82, 0.20, 0.5)
        knees = (Vector((0, 0, hips * 0.80)), ready[1])
        frames = []
        for a, c, n in ((ready, push, 2), (push, fly, 5), (fly, land, 7), (land, land, 5), (land, knees, 9), (knees, ready, 4)):
            frames += [mo.blend(a, c, ease(i / n)) for i in range(n)]
        sk.bake(name, frames + [ready], scale)
