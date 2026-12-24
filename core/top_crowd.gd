class_name TopCrowd
extends Node3D
## The neighbours around the circle. They look at the tops; the children jump when it gets
## exciting. A child node may choose its clip with the metadata "clip", and how high it jumps
## with "hop". With "holds" it has a top of its own in the hand.

@export var small_top: PackedScene
@export var small_top_scale: float = 0.62
@export var small_top_at: Vector3 = Vector3(0.0, 0.10, 0.0)
@export var hops_per_second: float = 2.4
@export var calms_in: float = 1.1

var _excitement: float = 0.0
var _time: float = 0.0
## Some stand on a pavement.
var _ground: PackedFloat32Array = []


func _ready() -> void:
	for i: int in get_child_count():
		var body: Node3D = get_child(i)
		_ground.append(body.position.y)
		if not body.has_meta(&"still"):
			body.rotation.y = atan2(-body.position.x, -body.position.z)
		var player: AnimationPlayer = body.find_children("*", "AnimationPlayer", true, false)[0]
		var clip: StringName = body.get_meta(&"clip", &"idle")
		player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		player.play(clip)
		player.seek(fposmod(i * 0.73, player.current_animation_length))
		player.speed_scale = 0.9 + 0.07 * (i % 4)
		if body.has_meta(&"holds"):
			_give_top(body)


func _give_top(body: Node3D) -> void:
	var holder: BoneAttachment3D = BoneAttachment3D.new()
	body.find_children("*", "Skeleton3D", true, false)[0].add_child(holder)
	holder.bone_name = "LeftHand"
	var top: Node3D = small_top.instantiate()
	top.scale = Vector3.ONE * small_top_scale
	top.position = small_top_at
	holder.add_child(top)


func excite(amount: float) -> void:
	_excitement = maxf(_excitement, amount)


func _physics_process(delta: float) -> void:
	_time += delta
	_excitement = move_toward(_excitement, 0.0, delta / calms_in)
	for i: int in get_child_count():
		var body: Node3D = get_child(i)
		var hop: float = body.get_meta(&"hop", 0.0)
		if hop > 0.0:
			body.position.y = _ground[i] + absf(sin((_time + i * 0.21) * hops_per_second * PI)) * hop * minf(1.0, _excitement)
