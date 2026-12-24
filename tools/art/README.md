# Rebuilding the art

1. Textures: `python make_medina_textures.py <project>` (needs Pillow and numpy)
2. Streets: `blender -b --factory-startup -P build_medina.py -- <project>`
3. Babouche: `blender -b --factory-startup -P build_babouche.py -- <project>`

Then open the project in Godot, which reimports the models. Edits made to a `.glb` by hand are lost when it is rebuilt.

## Casablanca and wall details

1. `blender -b --factory-startup -P render_shops.py -- <project> <folder>`: eight shop interiors.
2. `python make_detail_textures.py <project> <fonts folder> <folder of step 1>`: weather, carved plaster, towers, windows, billboards, leaves.
3. `python make_casablanca_textures.py <project> <fonts folder>`: road, pavement, shutters, signs.
4. `blender -b --factory-startup -P build_casablanca.py -- <project>`: street models. `make_casablanca_scenes.py` places traffic and people.
5. Import in Godot, run `python set_texture_imports.py <project>`, import again.
