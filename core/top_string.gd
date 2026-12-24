class_name TopString
extends MeshInstance3D
## A white cotton string through a few points, drawn again at every step.

@export var radius: float = 0.006
@export var smooth: int = 12

const AROUND: int = 5

var _drawn: ImmediateMesh = ImmediateMesh.new()


func _ready() -> void:
	mesh = _drawn
	top_level = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func vanish() -> void:
	_drawn.clear_surfaces()


## A soft curve from `a` to `b`, pulled towards `middle`.
func stretch(a: Vector3, middle: Vector3, b: Vector3) -> void:
	_drawn.clear_surfaces()
	if a.distance_to(b) < 0.01:
		return
	_drawn.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	var before: Array[Vector3] = _ring(a, middle, b, 0)
	for i: int in range(1, smooth + 1):
		var ring: Array[Vector3] = _ring(a, middle, b, i)
		for k: int in AROUND + 1:
			_drawn.surface_add_vertex(before[k % AROUND])
			_drawn.surface_add_vertex(ring[k % AROUND])
		before = ring
	_drawn.surface_end()


func _ring(a: Vector3, middle: Vector3, b: Vector3, i: int) -> Array[Vector3]:
	var t: float = float(i) / smooth
	var at: Vector3 = a.lerp(middle, t).lerp(middle.lerp(b, t), t)
	var along: Vector3 = (middle - a).lerp(b - middle, t).normalized()
	var side: Vector3 = along.cross(Vector3.RIGHT if absf(along.x) < 0.8 else Vector3.UP).normalized() * radius
	var ring: Array[Vector3] = []
	for k: int in AROUND:
		ring.append(at + side.rotated(along, TAU * k / AROUND) if along != Vector3.ZERO else at)
	return ring
