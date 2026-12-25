"""Turns on mipmaps and GPU compression for every texture used in 3D.

python set_texture_imports.py <project folder>, then import again.
Godot only does this by itself when a texture is seen in the open editor. Without mipmaps,
distant surfaces shimmer and cost more.
"""
import pathlib
import re
import sys

ROOT, count = pathlib.Path(sys.argv[1]), 0
for folder in ("maps/medina/textures", "maps/casablanca/textures", "maps/riad/textures", "maps/biy/textures", "props", "characters"):
    for path in (ROOT / folder).rglob("*.import"):
        text = path.read_text(encoding="utf-8")
        if 'importer="texture"' not in text:
            continue
        new = re.sub(r"mipmaps/generate=\w+", "mipmaps/generate=true", re.sub(r"compress/mode=\d", "compress/mode=2", text))
        if "nor" in path.name.split("_")[-1] or "_nor_" in path.name:
            new = re.sub(r"compress/normal_map=\d", "compress/normal_map=1", new)
        if path.name.startswith("leaves"):
            new = new.replace("mipmaps/preserve_alpha_test_coverage=false", "mipmaps/preserve_alpha_test_coverage=true")
        if new != text:
            path.write_text(new, encoding="utf-8", newline="\n")
            count += 1
print(count, "changed")
