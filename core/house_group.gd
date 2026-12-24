class_name HouseGroup
extends Node3D
## A guide and his tourists come out of a house, one behind the other, and gather in front of
## it: he explains, they look up and take pictures. They fill two lanes; the third stays free.
##
## Like StreetActor, everything depends on how far the player still is, never on time.
## The scene is drawn for a door on the right; for a door on the left it is mirrored.

## In the order in which they come out. The guide is the first.
@export var members: Array[StepAside]
## Metres before the player arrives when the guide steps out, how much later each next one
## does, and the metres the player runs while one of them walks to their place.
@export var starts_at: float = 38.0
@export var next_after: float = 3.4
@export var walk_metres: float = 17.0
## Size of the open door drawn over the closed one.
@export var door_size: Vector2 = Vector2(1.3, 2.5)
@export var door_out: float = 0.10
@export var inside_dark: Color = Color(0.035, 0.022, 0.016)
@export var inside_light: Color = Color(0.36, 0.22, 0.11)

const TURN_SPEED: float = 7.0
## Behind the wall, and just in front of the door.
const INSIDE: float = 0.55
const DOORSTEP: float = 0.45

var _actor: StreetActor
var _places: Array[Vector3] = []
var _looks: PackedFloat32Array = []
var _done: PackedFloat32Array = []
var _speeds: PackedFloat32Array = []
var _door: MeshInstance3D
var _last: float = INF


func _ready() -> void:
	_actor = get_parent() as StreetActor
	for member: StepAside in members:
		_places.append(member.position)
		_looks.append(member.rotation.y)
		_done.append(0.0)
		_speeds.append(0.0)
	_door = MeshInstance3D.new()
	_door.mesh = _open_door()
	_door.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_door)


func _physics_process(delta: float) -> void:
	if not _actor.visible or _actor.cleared:
		return
	var side: float = _actor.door_side
	var wall: float = side * _actor.door_wall - _actor.lane_x
	_door.position = Vector3(wall - side * door_out, 0.0, 0.0)
	_door.rotation.y = -side * PI * 0.5
	_door.scale.x = clampf((starts_at + 5.0 - _actor.ahead) / 4.0, 0.02, 1.0)
	# A new appearance, or the player was thrown back: no legs for that.
	var jumped: bool = absf(_actor.ahead - _last) > 3.0
	_last = _actor.ahead
	for i: int in members.size():
		_move(i, side, wall, delta, jumped)


func _move(i: int, side: float, wall: float, delta: float, jumped: bool) -> void:
	var member: StepAside = members[i]
	var from: Vector3 = Vector3(wall + side * INSIDE, 0.0, 0.0)
	var step_out: Vector3 = Vector3(wall - side * DOORSTEP, 0.0, 0.0)
	var goal: Vector3 = _places[i] * Vector3(side, 1.0, 1.0)
	var first: float = from.distance_to(step_out)
	var way: float = first + step_out.distance_to(goal)
	var done: float = clampf((starts_at - i * next_after - _actor.ahead) / walk_metres, 0.0, 1.0)
	var along: float = done * way
	var speed: float = 0.0 if jumped else (done - _done[i]) * way / delta
	_done[i] = done
	_speeds[i] = 0.0 if jumped else lerpf(_speeds[i], speed, minf(1.0, 12.0 * delta))
	member.visible = done > 0.0
	member.position = from.move_toward(step_out, along) if along < first else step_out.move_toward(goal, along - first)
	var look: float = _looks[i] * side
	if done < 1.0:
		var ahead: Vector3 = (step_out - from) if along < first else (goal - step_out)
		look = atan2(ahead.x, ahead.z)
	member.rotation.y = look if jumped else rotate_toward(member.rotation.y, look, TURN_SPEED * delta)
	member.walk_at(_speeds[i])
	member.stand_here()


## A dark hall with a little light on its floor.
func _open_door() -> Mesh:
	var gradient: Gradient = Gradient.new()
	gradient.set_color(0, inside_light)
	gradient.set_color(1, inside_dark)
	var light: GradientTexture2D = GradientTexture2D.new()
	light.gradient = gradient
	light.width = 32
	light.height = 32
	light.fill = GradientTexture2D.FILL_RADIAL
	light.fill_from = Vector2(0.5, 0.92)
	light.fill_to = Vector2(0.5, 0.25)
	var paint: StandardMaterial3D = StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_texture = light
	var quad: QuadMesh = QuadMesh.new()
	quad.size = door_size
	quad.center_offset = Vector3(0.0, door_size.y * 0.5, 0.0)
	quad.material = paint
	return quad
