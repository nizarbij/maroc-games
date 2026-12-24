"""blender -b --factory-startup -P build_goods.py -- <project folder> <folder of Poly Haven glTF scans>"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import goods

root, scans = map(pathlib.Path, sys.argv[sys.argv.index("--") + 1:][:2])
goods.build_library(scans, root / "props/materials", root / "tools/art/goods.json")
