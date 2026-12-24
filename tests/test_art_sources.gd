extends GutTest
## Section 9A: every game texture must come from a source we may use.


func test_every_texture_has_an_allowed_source() -> void:
	var file: FileAccess = FileAccess.open("res://references/sources.csv", FileAccess.READ)
	assert_not_null(file, "references/sources.csv is missing")
	var header: PackedStringArray = file.get_csv_line()
	var allowed: Array[String] = []
	while not file.eof_reached():
		var row: PackedStringArray = file.get_csv_line()
		if row.size() == header.size() and row[header.find("allowed_use")] == "texture":
			for output: String in row[header.find("game_files")].split(";", false):
				allowed.append(output)
	var checked: int = 0
	for map: String in DirAccess.get_directories_at("res://maps"):
		var folder: String = "res://maps/%s/textures" % map
		if not DirAccess.dir_exists_absolute(folder):
			continue
		for name: String in DirAccess.get_files_at(folder):
			if name.get_extension() in ["png", "jpg", "webp"]:
				checked += 1
				assert_has(allowed, "%s/%s" % [map, name])
	assert_gt(checked, 0)
