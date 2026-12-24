@tool
extends EditorScenePostImport
## Runs when Godot imports a 3D model: swaps each Blender material for the shared
## Godot material of the same name, so all chunks use one set of textures.
## Models that bring their own textures (people, the taxi) are left alone.

const SHARED: Array[String] = ["res://props/materials", "res://maps/medina/materials"]


func _post_import(scene: Node) -> Object:
	var own: String = get_source_file().get_base_dir().path_join("../materials").simplify_path()
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for surface: int in mesh.get_surface_count():
			for folder: String in [own] + SHARED:
				var path: String = folder.path_join(mesh.surface_get_material(surface).resource_name + ".tres")
				if ResourceLoader.exists(path):
					mesh.surface_set_material(surface, load(path))
					break
	return scene
