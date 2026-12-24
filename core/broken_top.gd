class_name BrokenTop
extends Node3D
## The pieces of a smashed top: each flies its own way, bounces on the tiles and lies still.
## Simple arcs, no physics engine: always the same cost.

@export var speed: float = 1.7
@export var up: float = 1.9
@export var gravity: float = 9.0
@export var bounce: float = 0.32
@export var spin_speed: float = 11.0

var _pieces: Array[Node3D] = []
var _speeds: Array[Vector3] = []
var _axes: Array[Vector3] = []
var _spins: Array[float] = []


func _ready() -> void:
	for piece: Node in find_children("Piece*", "MeshInstance3D", true, false):
		_pieces.append(piece as Node3D)
	visible = false


## `lying` is how the whole top lay.
func burst(lying: Transform3D, rng: RandomNumberGenerator) -> void:
	visible = true
	_speeds.clear()
	_axes.clear()
	_spins.clear()
	for piece: Node3D in _pieces:
		var home: Vector3 = piece.get_meta(&"home", piece.position)
		piece.set_meta(&"home", home)
		piece.global_transform = lying * Transform3D(Basis.IDENTITY, home)
		var way: Vector3 = lying.basis * home - lying.basis * Vector3(0.0, 0.14, 0.0)
		way = Vector3(way.x, 0.0, way.z).normalized().rotated(Vector3.UP, rng.randf_range(-0.6, 0.6))
		_speeds.append(way * speed * rng.randf_range(0.5, 1.2) + Vector3.UP * up * rng.randf_range(0.6, 1.25))
		_axes.append(Vector3(rng.randf_range(-1.0, 1.0), rng.randf_range(-0.4, 0.4), rng.randf_range(-1.0, 1.0)).normalized())
		_spins.append(spin_speed * rng.randf_range(0.6, 1.3))


func _physics_process(delta: float) -> void:
	for i: int in _speeds.size():
		if _spins[i] == 0.0:
			continue
		var piece: Node3D = _pieces[i]
		_speeds[i].y -= gravity * delta
		piece.global_position += _speeds[i] * delta
		piece.global_basis = Basis(_axes[i], _spins[i] * delta) * piece.global_basis
		var lowest: float = _lowest(piece)
		if lowest < 0.0 and _speeds[i].y < 0.0:
			piece.global_position.y -= lowest
			_speeds[i] = Vector3(_speeds[i].x * 0.6, -_speeds[i].y * bounce, _speeds[i].z * 0.6)
			_spins[i] *= 0.55
			if _speeds[i].y < 0.25:
				_spins[i] = 0.0


func _lowest(piece: Node3D) -> float:
	var box: AABB = (piece as MeshInstance3D).get_aabb()
	var low: float = INF
	for k: int in 8:
		low = minf(low, (piece.global_transform * box.get_endpoint(k)).y)
	# The corners of the box stand a little outside the wood.
	return low + box.size.length() * 0.10
