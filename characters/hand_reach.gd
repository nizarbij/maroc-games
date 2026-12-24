class_name HandReach
extends SkeletonModifier3D
## Puts both hands of a seated player exactly where they belong, after the animation has moved the
## body. A SkeletonModifier3D is a child of the skeleton that may change its bones at the end of
## every frame. The elbow follows from the lengths of the arm: "inverse kinematics".

const LEFT: int = 0
const RIGHT: int = 1

## In the world: from the wrist, y along the fingers, z out of the palm.
var goals: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
## Degrees the body bends over the table.
var lean: float = 0.0

var _before: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var _lean_before: float = 0.0
var _spine: int
var _bones: Array[PackedInt32Array] = []
## Where the palm looks, seen from the bone of each hand.
var _palms: PackedVector3Array = []


func setup(skeleton: Skeleton3D) -> void:
	_spine = skeleton.find_bone("Spine")
	for side: String in ["Left", "Right"]:
		var hand: int = skeleton.find_bone(side + "Hand")
		_bones.append(PackedInt32Array([skeleton.find_bone(side + "Arm"), skeleton.find_bone(side + "ForeArm"), hand]))
		var rest: Transform3D = skeleton.get_bone_global_rest(hand)
		var fingers: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone(side + "HandFinger1")).origin - rest.origin
		var thumb: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone(side[0] + "Thumb")).basis.y
		_palms.append(rest.basis.inverse() * (fingers.cross(thumb) * (1.0 if side == "Left" else -1.0)).normalized())


## The goals move with the steps of the physics, like the cards; pictures come in between.
func _physics_process(_delta: float) -> void:
	_before = goals.duplicate()
	_lean_before = lean


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton: Skeleton3D = get_skeleton()
	var share: float = Engine.get_physics_interpolation_fraction()
	var spine: Transform3D = skeleton.get_bone_global_pose(_spine)
	spine.basis = Basis(Vector3.RIGHT, deg_to_rad(lerpf(_lean_before, lean, share))) * spine.basis
	skeleton.set_bone_global_pose(_spine, spine)
	for side: int in 2:
		_reach(skeleton, _bones[side], skeleton.global_transform.affine_inverse() * _before[side].interpolate_with(goals[side], share), _palms[side])


func _reach(skeleton: Skeleton3D, arm: PackedInt32Array, goal: Transform3D, palm: Vector3) -> void:
	var shoulder: Vector3 = skeleton.get_bone_global_pose(arm[0]).origin
	var elbow: Vector3 = skeleton.get_bone_global_pose(arm[1]).origin
	var wrist: Vector3 = skeleton.get_bone_global_pose(arm[2]).origin
	var upper: float = shoulder.distance_to(elbow)
	var fore: float = elbow.distance_to(wrist)
	var way: Vector3 = (goal.origin - shoulder).limit_length((upper + fore) * 0.995)
	var far: float = way.length()
	# The elbow stays on the side where the animation has it.
	var out: Vector3 = (elbow - shoulder).slide(way.normalized()).normalized()
	var along: float = (upper * upper - fore * fore + far * far) / (2.0 * far)
	var bend: Vector3 = shoulder + way.normalized() * along + out * sqrt(maxf(0.0, upper * upper - along * along))
	_point(skeleton, arm[0], arm[1], bend)
	_point(skeleton, arm[1], arm[2], shoulder + way)
	var hand: Transform3D = skeleton.get_bone_global_pose(arm[2])
	hand.basis = goal.basis.orthonormalized() * _frame(hand.basis.y, hand.basis * palm).inverse() * hand.basis
	skeleton.set_bone_global_pose(arm[2], hand)


## Turns a bone so that the next one comes to a place.
func _point(skeleton: Skeleton3D, bone: int, next: int, place: Vector3) -> void:
	var pose: Transform3D = skeleton.get_bone_global_pose(bone)
	var now: Vector3 = (skeleton.get_bone_global_pose(next).origin - pose.origin).normalized()
	pose.basis = Basis(Quaternion(now, (place - pose.origin).normalized())) * pose.basis
	skeleton.set_bone_global_pose(bone, pose)


## A hand: y along the fingers, z out of the palm.
static func _frame(fingers: Vector3, palm: Vector3) -> Basis:
	var y: Vector3 = fingers.normalized()
	var z: Vector3 = palm.slide(y).normalized()
	return Basis(y.cross(z), y, z)


## A hand on the table: the wrist, the way of the fingers, and how far they point down.
static func lying(wrist: Vector3, fingers: Vector2, down: float) -> Transform3D:
	return Transform3D(_frame(Vector3(fingers.x, -down, fingers.y), Vector3.DOWN), wrist)
