class_name PetitTaxi
extends RunBody
## The red taxi Simo borrows in Casablanca. It leans, steers, dives when braking and
## its wheels turn at the real speed.

@export_node_path("Node3D") var body_path: NodePath = ^"Body"

var _config: VehicleConfig
var _mover: LaneMover
var _wheels: Array[Node3D] = []
var _rolled: float = 0.0
var _time: float = 0.0
var _flash_left: float = 0.0
var _recoil: float = 0.0

@onready var _body: Node3D = get_node(body_path)
@onready var _lights: Node3D = $Lights
@onready var _shell: Node3D = _body.find_child("Body", true, false)


func _ready() -> void:
	for wheel: String in ["FrontLeft", "FrontRight", "BackLeft", "BackRight"]:
		_wheels.append(_body.find_child(wheel, true, false) as Node3D)


func setup(config: CharacterConfig, mover: LaneMover) -> void:
	_config = config as VehicleConfig
	_mover = mover


## Two quick flashes of the headlights.
func play_special() -> void:
	_flash_left = _config.flash_seconds


func play_hit() -> void:
	_recoil = 1.0


func update_pose(delta: float) -> void:
	_time += delta
	position = Vector3(_mover.lane_x, _mover.height, 0.0)
	var steer: float = _mover.lean_amount()
	var smooth: float = 1.0 - exp(-_config.lean_response * delta)
	_body.rotation.y = lerpf(_body.rotation.y, -steer * deg_to_rad(_config.yaw_degrees), smooth)
	_shell.rotation.z = lerpf(_shell.rotation.z, -steer * deg_to_rad(_config.lean_degrees), smooth)
	_flash_left = maxf(0.0, _flash_left - delta)
	_lights.visible = _flash_left > 0.0 and fmod(_flash_left, _config.flash_seconds * 0.5) > _config.flash_seconds * 0.17
	_recoil = move_toward(_recoil, 0.0, delta / _config.bump_recover_time)
	var pitch: float = -_config.recoil_degrees * sin(_recoil * TAU) * _recoil
	if _mover.sliding:
		pitch -= _config.brake_dive_degrees
	elif not _mover.grounded:
		pitch += _config.hop_pitch_degrees * signf(_mover.vertical_speed)
	_body.rotation.x = lerpf(_body.rotation.x, deg_to_rad(pitch), 1.0 - exp(-_config.pitch_response * delta))
	_shell.position.y = sin(_time * _config.shake_rate) * _config.shake_height
	_rolled = fposmod(_rolled + _mover.speed * delta / _config.wheel_radius, TAU)
	for index: int in _wheels.size():
		var turn: float = -steer * deg_to_rad(_config.front_wheel_degrees) if index < 2 else 0.0
		_wheels[index].basis = Basis(Vector3.UP, turn) * Basis(Vector3.RIGHT, -_rolled)
