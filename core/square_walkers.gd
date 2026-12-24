class_name SquareWalkers
extends Node3D
## People who cross the big square, up and down. Every child has two places as metadata, "from"
## and "to", and "stride", the speed at which its feet do not slide.

@export var slower: float = 0.82
@export var turns_per_second: float = 2.2

var _goals: Array[Vector3] = []
var _other: Array[Vector3] = []
var _speeds: PackedFloat32Array = []


func _ready() -> void:
	for i: int in get_child_count():
		var body: Node3D = get_child(i)
		var from: Vector3 = body.get_meta(&"from")
		var to: Vector3 = body.get_meta(&"to")
		body.position = from.lerp(to, fposmod(i * 0.37 + 0.15, 1.0))
		body.rotation.y = _towards(to - from)
		_goals.append(to)
		_other.append(from)
		_speeds.append(float(body.get_meta(&"stride")) * slower)
		var player: AnimationPlayer = body.find_children("*", "AnimationPlayer", true, false)[0]
		player.get_animation(&"walk").loop_mode = Animation.LOOP_LINEAR
		player.play(&"walk")
		player.seek(fposmod(i * 0.31, player.current_animation_length))
		player.speed_scale = slower


static func _towards(way: Vector3) -> float:
	return atan2(way.x, way.z)


## They walk where they look, so a turn is a small curve and nobody slides.
func _physics_process(delta: float) -> void:
	for i: int in get_child_count():
		var body: Node3D = get_child(i)
		var way: Vector3 = _goals[i] - body.position
		if way.length() < 0.8:
			var next: Vector3 = _other[i]
			_other[i] = _goals[i]
			_goals[i] = next
		body.rotation.y = rotate_toward(body.rotation.y, _towards(way), turns_per_second * delta)
		body.position += Vector3(sin(body.rotation.y), 0.0, cos(body.rotation.y)) * _speeds[i] * delta
