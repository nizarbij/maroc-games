extends SceneTree
## Renders the picture behind the title screen from the models of the game: Bab Boujloud at the
## golden hour, with settings that are too heavy for playing.
##
## godot --path . -s tools/art/render_title.gd -- <output png> [camera number] [width]

## Each line: model, clip, moment in the clip, place, direction in degrees.
const PEOPLE: Array[Array] = [
	["simo", "run", 0.3, Vector3(0.15, 0.0, -3.4), 180.0],
	["lady_a", "walk", 0.3, Vector3(-1.7, 0.0, -8.6), 172.0],
	["lady_b", "walk", 0.8, Vector3(-1.05, 0.0, -9.1), 186.0],
	["donkeyman", "walk", 0.5, Vector3(2.0, 0.0, -8.0), 8.0],
	["donkey", "walk", 0.35, Vector3(1.35, 0.0, -9.6), 4.0],
	["haj", "walk", 0.2, Vector3(-0.35, 0.0, -17.5), 5.0],
	["guerrab", "idle", 0.2, Vector3(-1.95, 0.0, -5.6), 50.0],
	["youth", "idle", 0.7, Vector3(2.15, 0.0, -5.6), -70.0],
	["kid_a", "run", 0.3, Vector3(0.35, 0.0, -15.2), 20.0],
	["walker", "walk", 0.6, Vector3(0.9, 0.0, -20.0), 180.0],
	["breadman", "walk", 0.1, Vector3(-0.9, 0.0, -22.0), 2.0],
]
const CAMERAS: Array[Array] = [
	[Vector3(0.0, 1.5, 9.0), Vector3(0.0, 4.2, -14.0), 50.0],
	[Vector3(-0.9, 0.95, -3.6), Vector3(0.25, 3.4, -16.0), 62.0],
	[Vector3(-0.1, 1.75, 1.6), Vector3(0.0, 3.0, -17.0), 60.0],
	[Vector3(0.0, 1.7, -33.0), Vector3(0.0, 4.0, -15.0), 60.0],
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var arguments: PackedStringArray = OS.get_cmdline_user_args()
	var wide: int = int(arguments[2]) if arguments.size() > 2 else 1920
	var view: SubViewport = SubViewport.new()
	view.size = Vector2i(wide, wide * 10 / 16)
	view.msaa_3d = Viewport.MSAA_8X
	view.positional_shadow_atlas_size = 8192
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	RenderingServer.directional_shadow_atlas_set_size(8192, false)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_ULTRA)
	root.add_child(view)
	var world: Environment = (load("res://maps/medina/medina_environment.tres") as Environment).duplicate()
	world.background_energy_multiplier = 1.0
	world.ambient_light_energy = 1.15
	world.ambient_light_color = Color(1.0, 0.86, 0.74)
	world.ambient_light_sky_contribution = 0.6
	world.ssil_enabled = true
	world.ssil_intensity = 1.5
	world.ssao_enabled = true
	world.ssao_radius = 0.8
	world.ssao_intensity = 2.2
	world.glow_enabled = true
	world.glow_intensity = 0.5
	world.volumetric_fog_enabled = true
	world.volumetric_fog_density = 0.012
	world.volumetric_fog_albedo = Color(1.0, 0.86, 0.68)
	world.volumetric_fog_anisotropy = 0.6
	world.fog_enabled = false
	world.tonemap_exposure = 1.1
	world.adjustment_saturation = 1.14
	var holder: WorldEnvironment = WorldEnvironment.new()
	holder.environment = world
	view.add_child(holder)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-31.0, 32.0, 0.0)
	sun.light_color = Color(1.0, 0.80, 0.56)
	sun.light_energy = 2.6
	sun.light_angular_distance = 0.6
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60.0
	view.add_child(sun)
	var at: float = 0.0
	for chunk: String in ["gate", "textile"]:
		var street: Node3D = (load("res://maps/medina/chunks/%s.tscn" % chunk) as PackedScene).instantiate()
		view.add_child(street)
		street.position.z = at
		at -= 30.0
	for line: Array in PEOPLE:
		var path: String = "res://props/animals/donkey.glb" if line[0] == "donkey" else "res://characters/people/%s.glb" % line[0]
		var person: Node3D = (load(path) as PackedScene).instantiate()
		view.add_child(person)
		person.position = line[3]
		person.rotation_degrees.y = line[4]
		var player: AnimationPlayer = person.find_child("AnimationPlayer", true, false)
		var clip: String = line[1]
		if player.has_animation(clip):
			player.play(clip)
			player.seek(player.get_animation(clip).length * float(line[2]), true)
			player.pause()
		else:
			print(line[0], " has ", player.get_animation_list())
		if line[0] == "simo":
			_wear_babouches(person)
	var camera: Camera3D = Camera3D.new()
	view.add_child(camera)
	var chosen: Array = CAMERAS[int(arguments[1]) if arguments.size() > 1 else 0]
	camera.look_at_from_position(chosen[0], chosen[1])
	camera.fov = chosen[2]
	camera.make_current()
	for i: int in 70:
		await process_frame
	view.get_texture().get_image().save_png(arguments[0])
	quit()


func _wear_babouches(person: Node3D) -> void:
	var skeleton: Skeleton3D = person.find_child("Skeleton3D", true, false)
	var config: CharacterConfig = load("res://characters/simo_config.tres")
	for side: String in ["Left", "Right"]:
		var foot: Transform3D = skeleton.get_bone_global_rest(skeleton.find_bone(side + "Foot"))
		var toe: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone(side + "ToeBase")).origin
		var forward: Vector3 = Vector3(toe.x - foot.origin.x, 0.0, toe.z - foot.origin.z).normalized()
		var middle: Vector3 = Vector3(foot.origin.x, 0.0, foot.origin.z) + forward * config.shoe_forward
		var flat: Transform3D = Transform3D(Basis.looking_at(forward).scaled(Vector3.ONE * config.shoe_scale), middle)
		var shoe: Node3D = (load("res://props/babouche/babouche.glb") as PackedScene).instantiate()
		person.add_child(shoe)
		shoe.global_transform = skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(side + "Foot")) * foot.affine_inverse() * flat
