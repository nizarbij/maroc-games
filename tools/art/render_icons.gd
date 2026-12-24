extends SceneTree
## Renders the icons of the HUD from the models of the game, on a transparent background.
##
## godot --path . -s tools/art/render_icons.gd [-- <folder for close views>]

const BABOUCHE: String = "res://props/babouche/babouche.glb"

var _view: SubViewport
var _world: Environment
var _camera: Camera3D


func _initialize() -> void:
	_run()


func _run() -> void:
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_8X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_view)
	var sky: Sky = Sky.new()
	var panorama: PanoramaSkyMaterial = PanoramaSkyMaterial.new()
	panorama.panorama = load("res://maps/shared/sky_day.hdr")
	sky.sky_material = panorama
	_world = Environment.new()
	_world.background_mode = Environment.BG_COLOR
	_world.sky = sky
	_world.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_world.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	_world.ssao_enabled = true
	_world.ssao_radius = 0.05
	var holder: WorldEnvironment = WorldEnvironment.new()
	holder.environment = _world
	_view.add_child(holder)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 0.6, 0.0)
	sun.light_energy = 1.1
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 6.0
	_view.add_child(sun)
	_camera = Camera3D.new()
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_view.add_child(_camera)
	_camera.position = Vector3(0.0, 0.0, 3.0)
	var values: Array[int] = [1, 5, 10]
	var sizes: Array[float] = [0.405, 0.42, 0.455]
	for i: int in values.size():
		var coin: Node3D = (load("res://props/coins/coin_%d.glb" % values[i]) as PackedScene).instantiate()
		coin.rotation = Vector3(0.12, 0.28, 0.0)
		_view.add_child(coin)
		_camera.size = sizes[i]
		await _shoot("res://ui/art/coin_%d.png" % values[i], Vector2i(512, 512))
		coin.free()
	_world.ambient_light_energy = 0.55
	var pair: Node3D = Node3D.new()
	_view.add_child(pair)
	for side: int in [-1, 1]:
		var shoe: Node3D = (load(BABOUCHE) as PackedScene).instantiate()
		shoe.position = Vector3(side * 0.066, 0.0, 0.035 * side)
		shoe.rotation = Vector3(0.0, -side * 0.12, 0.0)
		pair.add_child(shoe)
	_camera.position = Vector3(1.1, 1.35, -0.75)
	_camera.look_at(Vector3(0.0, 0.015, -0.015))
	_camera.size = 0.36
	await _shoot("res://ui/art/babouches.png", Vector2i(640, 512))
	var more: PackedStringArray = OS.get_cmdline_user_args()
	if not more.is_empty():
		var eyes: Array[Vector3] = [Vector3(0.0, 2.0, 0.01), Vector3(2.0, 0.2, 0.0), Vector3(0.8, 0.9, 1.4), Vector3(-0.5, 0.5, -1.4)]
		for i: int in eyes.size():
			_camera.position = eyes[i]
			_camera.look_at(Vector3(0.0, 0.03, 0.0))
			_camera.size = 0.4
			await _shoot("%s/babouche_%d.png" % [more[0], i], Vector2i(640, 512))
	quit()


## The same picture on black and on white gives the transparency.
func _shoot(path: String, size: Vector2i) -> void:
	_view.size = size
	var dark: Image = await _picture(Color.BLACK)
	var light: Image = await _picture(Color.WHITE)
	var white: float = light.get_pixel(1, 1).g
	var out: Image = Image.create_empty(dark.get_width(), dark.get_height(), false, Image.FORMAT_RGBA8)
	for y: int in dark.get_height():
		for x: int in dark.get_width():
			var colour: Color = dark.get_pixel(x, y)
			var alpha: float = clampf(1.0 - (light.get_pixel(x, y).g - colour.g) / white, 0.0, 1.0)
			if alpha > 0.004:
				out.set_pixel(x, y, Color(colour.r / alpha, colour.g / alpha, colour.b / alpha, alpha))
	out.save_png(path)


func _picture(background: Color) -> Image:
	_world.background_color = background
	for i: int in 6:
		await process_frame
	return _view.get_texture().get_image()
