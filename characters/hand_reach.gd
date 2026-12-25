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
## Somebody who kneels bends at the hips and gets much further than at a table. The legs stay.
var from_hips: bool = false
## Then the shoulder of the right hand comes forward too: degrees for each degree of the bend.
var twist: float = 0.0
## Degrees the fingers of each hand close: a hollow hand.
var hollow: Array[float] = [0.0, 0.0]
## Degrees of a hand closed around a handle: the palm, the fingers, and the thumb across them.
## Zero: not closed.
var grips: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
## For a right hand with real fingers: degrees each bone curls (x) and leans aside (y), and how
## quickly it gets there: about the share of the way in a tenth of a second.
var fingers: Dictionary[StringName, Vector2] = {}
var fingers_speed: float = 12.0
## Seen through their own eyes: without the head, which would be in the way.
var headless: bool = false
## A hand that is left to the animation.
var free_hand: Array[bool] = [false, false]
## Metres each hand stays away from its goal because the arm is too short.
var missing: Array[float] = [0.0, 0.0]

var _before: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var _lean_before: float = 0.0
var _spine: int
## Around which point the body bends, where the shoulders are before that, and the length of each arm.
var _pivot: Vector3
var _hips: int
var _thighs: PackedInt32Array = []
var _shoulders: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _arms: Array[float] = [0.0, 0.0]
var _bones: Array[PackedInt32Array] = []
var _fingers: Array[PackedInt32Array] = []
var _neck: int
## Where the palm looks, seen from the bone of each hand.
var _palms: PackedVector3Array = []
var _fingers_now: Dictionary[StringName, Vector2] = {}


func setup(skeleton: Skeleton3D) -> void:
	_spine = skeleton.find_bone("Spine")
	_neck = skeleton.find_bone("Neck")
	_hips = skeleton.find_bone("Hips")
	for side: String in ["Left", "Right"]:
		_thighs.append(skeleton.find_bone(side + "UpLeg"))
	for side: String in ["Left", "Right"]:
		var hand: int = skeleton.find_bone(side + "Hand")
		_bones.append(PackedInt32Array([skeleton.find_bone(side + "Arm"), skeleton.find_bone(side + "ForeArm"), hand]))
		_fingers.append(PackedInt32Array([skeleton.find_bone(side + "FingerBase"), skeleton.find_bone(side + "HandFinger1"), skeleton.find_bone(side[0] + "Thumb")]))
		var rest: Transform3D = skeleton.get_bone_global_rest(hand)
		var finger: int = skeleton.find_bone(side + "HandFinger1")
		if finger < 0:
			# The people of the library have hands of one piece. At rest the thumbs look forward.
			var along: Vector3 = rest.basis.y.normalized()
			_palms.append(rest.basis.orthonormalized().inverse() * along.cross(Vector3.BACK).normalized() * (1.0 if side == "Left" else -1.0))
			continue
		var fingers: Vector3 = skeleton.get_bone_global_rest(finger).origin - rest.origin
		var thumb: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone(side[0] + "Thumb")).basis.y
		_palms.append(rest.basis.inverse() * (fingers.cross(thumb) * (1.0 if side == "Left" else -1.0)).normalized())


## A hand with real fingers knows its palm from its knuckles.
func has_fingers() -> bool:
	return get_skeleton().find_bone("RightLittle1") >= 0


func palm_from_fingers() -> void:
	var skeleton: Skeleton3D = get_skeleton()
	var across: Vector3 = skeleton.get_bone_rest(skeleton.find_bone("RightIndex1")).origin - skeleton.get_bone_rest(skeleton.find_bone("RightLittle1")).origin
	_palms[RIGHT] = across.slide(Vector3.UP).normalized().cross(Vector3.UP)


## The palm as it really looks, straight away from the knuckles. The rounds with cards keep the older
## measure, half turned to the thumb: their hands were placed with it.
func palms_from_knuckles() -> void:
	for side: int in 2:
		_palms[side] = Vector3.RIGHT if side == LEFT else Vector3.LEFT


## The goals move with the steps of the physics, like the cards; pictures come in between.
func _physics_process(_delta: float) -> void:
	_before = goals.duplicate()
	_lean_before = lean


func _process_modification_with_delta(delta: float) -> void:
	var skeleton: Skeleton3D = get_skeleton()
	var share: float = Engine.get_physics_interpolation_fraction()
	for side: int in 2:
		_shoulders[side] = skeleton.get_bone_global_pose(_bones[side][0]).origin
	_bend(skeleton, lerpf(_lean_before, lean, share))
	for side: int in 2:
		if free_hand[side]:
			continue
		_reach(skeleton, skeleton.global_transform.affine_inverse() * _before[side].interpolate_with(goals[side], share), side)
		if hollow[side] != 0.0:
			_close(skeleton, side, Vector3.ONE * hollow[side], 0.0)
		elif grips[side] != Vector3.ZERO:
			_close(skeleton, side, Vector3(grips[side].x, grips[side].y, 0.0), grips[side].z)
	for bone: StringName in fingers:
		var now: Vector2 = (_fingers_now.get(bone, Vector2.ZERO) as Vector2).lerp(fingers[bone], 1.0 - exp(-delta * fingers_speed))
		_fingers_now[bone] = now
		var i: int = skeleton.find_bone(bone)
		skeleton.set_bone_pose_rotation(i, skeleton.get_bone_rest(i).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, deg_to_rad(now.x)) * Quaternion(Vector3.BACK, deg_to_rad(now.y)))
	if headless:
		skeleton.set_bone_pose_scale(_neck, Vector3.ONE * 0.001)


func _bend(skeleton: Skeleton3D, degrees: float) -> void:
	var thighs: Array[Transform3D] = [skeleton.get_bone_global_pose(_thighs[LEFT]), skeleton.get_bone_global_pose(_thighs[RIGHT])]
	var bone: int = _hips if from_hips else _spine
	var pose: Transform3D = skeleton.get_bone_global_pose(bone)
	_pivot = (thighs[LEFT].origin + thighs[RIGHT].origin) * 0.5 if from_hips else pose.origin
	var turned: Basis = _bent(degrees)
	skeleton.set_bone_global_pose(bone, Transform3D(turned * pose.basis, _pivot + turned * (pose.origin - _pivot)))
	if from_hips:
		for side: int in 2:
			skeleton.set_bone_global_pose(_thighs[side], thighs[side])


func _bent(degrees: float) -> Basis:
	return Basis(Vector3.RIGHT, deg_to_rad(degrees)) * Basis(Vector3.UP, deg_to_rad(degrees * twist))


## The least degrees the body must bend for a hand to come to a place of the world. Never more
## than `most`.
func lean_to(place: Vector3, side: int, least: float, most: float) -> float:
	var skeleton: Skeleton3D = get_skeleton()
	var goal: Vector3 = skeleton.global_transform.affine_inverse() * place
	var degrees: float = least
	while degrees < most:
		var shoulder: Vector3 = _pivot + _bent(degrees) * (_shoulders[side] - _pivot)
		if shoulder.distance_to(goal) < _arms[side] * 0.97:
			break
		degrees += 1.0
	return degrees


## Bends the fingers towards the palm.
func _close(skeleton: Skeleton3D, side: int, degrees: Vector3, thumb: float) -> void:
	var hand: Basis = skeleton.get_bone_global_pose(_bones[side][2]).basis.orthonormalized()
	var across: Vector3 = hand.y.cross(hand * _palms[side]).normalized()
	for i: int in 3:
		var bone: int = _fingers[side][i]
		if bone >= 0:
			var pose: Transform3D = skeleton.get_bone_global_pose(bone)
			pose.basis = Basis(across, deg_to_rad(degrees[i])) * pose.basis
			if i == 2 and thumb != 0.0:
				pose.basis = Basis(across.cross(hand * _palms[side]).normalized(), deg_to_rad(thumb)) * pose.basis
			skeleton.set_bone_global_pose(bone, pose)


func _reach(skeleton: Skeleton3D, goal: Transform3D, side: int) -> void:
	var arm: PackedInt32Array = _bones[side]
	var palm: Vector3 = _palms[side]
	var shoulder: Vector3 = skeleton.get_bone_global_pose(arm[0]).origin
	var elbow: Vector3 = skeleton.get_bone_global_pose(arm[1]).origin
	var wrist: Vector3 = skeleton.get_bone_global_pose(arm[2]).origin
	var upper: float = shoulder.distance_to(elbow)
	var fore: float = elbow.distance_to(wrist)
	_arms[side] = upper + fore
	var way: Vector3 = (goal.origin - shoulder).limit_length((upper + fore) * 0.995)
	var short: Vector3 = goal.origin - shoulder - way
	if headless:
		# Through his own eyes the body would hide the ground if it bent. The shoulder, which is
		# not in the picture, comes forward instead.
		var arm_pose: Transform3D = skeleton.get_bone_global_pose(arm[0])
		arm_pose.origin += short
		skeleton.set_bone_global_pose(arm[0], arm_pose)
		shoulder += short
		elbow += short
		short = Vector3.ZERO
	missing[side] = short.length()
	var far: float = way.length()
	# The elbow stays on the side where the animation has it.
	var out: Vector3 = (elbow - shoulder).slide(way.normalized()).normalized()
	var along: float = (upper * upper - fore * fore + far * far) / (2.0 * far)
	var bend: Vector3 = shoulder + way.normalized() * along + out * sqrt(maxf(0.0, upper * upper - along * along))
	_point(skeleton, arm[0], arm[1], bend)
	_point(skeleton, arm[1], arm[2], shoulder + way)
	var hand: Transform3D = skeleton.get_bone_global_pose(arm[2])
	hand.basis = goal.basis.orthonormalized() * frame(hand.basis.y, hand.basis * palm).inverse() * hand.basis
	skeleton.set_bone_global_pose(arm[2], hand)


## Turns a bone so that the next one comes to a place.
func _point(skeleton: Skeleton3D, bone: int, next: int, place: Vector3) -> void:
	var pose: Transform3D = skeleton.get_bone_global_pose(bone)
	var now: Vector3 = (skeleton.get_bone_global_pose(next).origin - pose.origin).normalized()
	pose.basis = Basis(Quaternion(now, (place - pose.origin).normalized())) * pose.basis
	skeleton.set_bone_global_pose(bone, pose)


## A hand: y along the fingers, z out of the palm.
static func frame(fingers: Vector3, palm: Vector3) -> Basis:
	var y: Vector3 = fingers.normalized()
	var z: Vector3 = palm.slide(y).normalized()
	return Basis(y.cross(z), y, z)


## A hand on the table: the wrist, the way of the fingers, and how far they point down.
static func lying(wrist: Vector3, fingers: Vector2, down: float) -> Transform3D:
	return Transform3D(frame(Vector3(fingers.x, -down, fingers.y), Vector3.DOWN), wrist)
