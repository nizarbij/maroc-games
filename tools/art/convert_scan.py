"""Turns a one-material .glb scan into the folder layout that goods.py reads.

blender -b --factory-startup -P convert_scan.py -- <model.glb> <scans folder> <name> <triangles> [height in metres]
"""
import pathlib
import sys

import bpy
from mathutils import Matrix

source, scans, name, triangles, height = (sys.argv[sys.argv.index("--") + 1:] + ["0"])[:5]
out = pathlib.Path(scans) / name
(out / "textures").mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects:
    o.select_set(o in parts)
bpy.context.view_layer.objects.active = parts[0]
if len(parts) > 1:
    bpy.ops.object.join()
o = bpy.context.object
o.data.transform(o.matrix_world)
o.parent, o.matrix_world = None, Matrix()
w = o.modifiers.new("w", "WELD")
w.merge_threshold = 0.0005
d = o.modifiers.new("d", "DECIMATE")
d.ratio = int(triangles) / sum(len(p.vertices) - 2 for p in o.data.polygons)
for m in list(o.modifiers):
    bpy.ops.object.modifier_apply(modifier=m.name)
if float(height):
    o.data.transform(Matrix.Scale(float(height) / o.dimensions.z, 4))
nodes = o.data.materials[0].node_tree
bsdf = next(n for n in nodes.nodes if n.type == "BSDF_PRINCIPLED")


def texture(socket):
    todo = [l.from_node for l in bsdf.inputs[socket].links]
    while todo:
        n = todo.pop()
        if n.type == "TEX_IMAGE":
            return n.image
        todo += [l.from_node for i in n.inputs for l in i.links]
    return None


def flat(colour):
    im = bpy.data.images.new("flat", 64, 64)
    im.pixels.foreach_set(list(colour) * 4096)
    return im


for key, im in (("diff", texture("Base Color")), ("nor_gl", texture("Normal") or flat((0.5, 0.5, 1, 1))), ("rough", flat((0.55, 0.55, 0.55, 1)))):
    im.filepath_raw = str(out / "textures" / f"{name}_{key}_1k.png")
    im.file_format = "PNG"
    im.save()
for other in list(bpy.context.scene.objects):
    if other is not o:
        bpy.data.objects.remove(other)
bpy.ops.export_scene.gltf(filepath=str(out / f"{name}.gltf"), export_format="GLTF_SEPARATE", export_materials="NONE")
