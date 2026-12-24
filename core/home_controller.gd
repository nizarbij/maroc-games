class_name HomeController
extends Node3D
## The last scene: Simo walks home through the derb with his shopping, pushes the blue door, goes in,
## the door closes behind him and the game is over.

enum State { WALKING, OPENING, ENTERING, OVER }

## To the top step, in front of the door.
@export var way: PackedVector3Array = [Vector3(-0.3, 0.0, 6.6), Vector3(-0.7, 0.0, 2.4), Vector3(-1.55, 0.0, 0.0), Vector3(-1.85, 0.0, -1.3), Vector3(-1.85, 0.3, -2.0)]
## Where he stops, inside.
@export var inside: Vector3 = Vector3(-1.85, 0.3, -4.2)
## Metres each second: the pace of the clip.
@export var pace: float = 1.1
@export var turn_speed: float = 5.0
@export_group("Door")
## The hand reaches the door, then pushes it.
@export var reach_seconds: float = 0.55
@export var push_seconds: float = 1.1
@export var open_degrees: float = 100.0
## He walks in when the door is open by this share.
@export var goes_in_at: float = 0.7
@export var close_seconds: float = 1.0
@export var hall_light: float = 1.6
## Where the fist touches the door, from the middle of its foot, and how far it follows it.
@export var touch: Vector3 = Vector3(0.12, 1.02, 0.09)
@export var push_far: float = 0.16
@export var end_wait: float = 0.5
@export_group("View")
## The camera walks backwards before him, then stands and looks at the door.
@export var walk_view: Vector3 = Vector3(0.95, 1.45, -2.7)
@export var walk_look: Vector3 = Vector3(-0.1, 1.05, 0.0)
@export var door_view: Vector3 = Vector3(0.35, 1.6, 1.55)
@export var door_look: Vector3 = Vector3(-1.75, 1.2, -2.35)
## The card lies on the right half of the screen: the door goes to the left.
@export var card_shift: Vector3 = Vector3(1.0, 0.0, 0.0)
@export var turns_at: float = 0.45
@export var view_seconds: float = 1.1
@export_group("Bags")
## A second bag for more things than this.
@export var one_bag_holds: int = 7
@export var bag_scale: float = 0.92
## The arms hang under the weight: so much of their length, so far from the hip, and they swing a little.
@export var arm_hangs: float = 0.985
@export var arm_out: float = 0.085
@export var arm_swings: float = 0.09
## Degrees the palm, the fingers and the thumb close around the handles.
@export var grip: Vector3 = Vector3(10.0, 112.0, 62.0)
## The hollow of the fist, from the wrist: along the hand, and out of the palm.
@export var fist: Vector2 = Vector2(0.096, 0.030)
@export_group("Places")
@export var shop: ShopConfig
@export var slipper: PackedScene
@export var shoes: CharacterConfig
@export var simo_clips: AnimationLibrary
@export_file("*.tscn") var start_again: String
@export_file("*.ogg") var music: String

var state: State = State.WALKING

var _time: float = 0.0
var _next: int = 1
var _gone: float = 0.0
var _long: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
var _bags: Array[GroceryBag] = []
var _skeleton: Skeleton3D
var _hands: HandReach
## 0 the right arm hangs, 1 its hand is on the door.
var _reach: float = 0.0
## 0 the door is closed, 1 it is open.
var _open: float = 0.0
var _clips: AnimationPlayer

@onready var _simo: Node3D = $Simo
@onready var _camera: Camera3D = $Camera
@onready var _hud: HomeHud = $HomeHud
@onready var _door: Node3D = $Door
@onready var _left_leaf: Node3D = $Door/LeftLeaf
@onready var _right_leaf: Node3D = $Door/RightLeaf
@onready var _lamp: OmniLight3D = $HallLight
@onready var _music: AudioStreamPlayer = $Music


func _ready() -> void:
	_skeleton = _simo.find_children("*", "Skeleton3D", true, false)[0]
	_clips = _simo.find_children("*", "AnimationPlayer", true, false)[0]
	Slippers.put_on(_simo, slipper, shoes, shoes.prize_leather)
	_clips.add_animation_library(&"home", simo_clips)
	_fill_bags()
	_hands = HandReach.new()
	_hands.setup(_skeleton)
	_hands.palms_from_knuckles()
	_skeleton.add_child(_hands)
	for i: int in way.size() - 1:
		_long += way[i].distance_to(way[i + 1])
	_simo.position = way[0]
	_simo.rotation.y = _way_of(way[1] - way[0])
	_clips.play(&"home/walk_home")
	_hud.again_pressed.connect(_again)
	_hud.tell(_hud.words.home_arrives)
	_music.stream = OptionalMusic.find(music)
	if _music.stream != null:
		(_music.stream as AudioStreamOggVorbis).loop = true
		_music.play()
	_swing_door()
	_place_camera(1.0)


func _fill_bags() -> void:
	var many: int = 0
	for good: int in Wallet.goods:
		for i: int in Wallet.goods[good]:
			if _bags.is_empty() or (many == one_bag_holds and _bags.size() == 1):
				var bag: GroceryBag = GroceryBag.new()
				add_child(bag)
				_bags.append(bag)
			_bags[-1].lay_in(GroceryBag.thing(good))
			many += 1


static func _way_of(direction: Vector3) -> float:
	return atan2(direction.x, direction.z)


func _physics_process(delta: float) -> void:
	_time += delta
	match state:
		State.WALKING:
			_gone += pace * delta
			_walk(way[_next], delta)
			if _simo.position.is_equal_approx(way[_next]):
				_next += 1
				if _next == way.size():
					_open_door()
		State.ENTERING:
			_walk(inside, delta)
			if _simo.position.is_equal_approx(inside) and _clips.current_animation != "idle":
				_close_door()
	_swing_door()
	_carry()
	_place_camera(minf(1.0, delta / view_seconds * 2.2))


func _walk(to: Vector3, delta: float) -> void:
	var direction: Vector3 = to - _simo.position
	_simo.position = _simo.position.move_toward(to, pace * delta)
	if Vector2(direction.x, direction.z).length() > 0.02:
		_simo.rotation.y = lerp_angle(_simo.rotation.y, _way_of(direction), minf(1.0, turn_speed * delta))


func _open_door() -> void:
	state = State.OPENING
	_hud.tell("")
	_clips.play(&"idle", 0.3)
	var steps: Tween = _tween()
	steps.tween_property(self, "_reach", 1.0, reach_seconds).set_trans(Tween.TRANS_SINE)
	steps.tween_property(self, "_open", goes_in_at, push_seconds * goes_in_at).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	steps.tween_callback(_go_in)
	steps.tween_property(self, "_open", 1.0, push_seconds * (1.0 - goes_in_at))
	steps.parallel().tween_property(self, "_reach", 0.0, reach_seconds).set_trans(Tween.TRANS_SINE)


func _go_in() -> void:
	state = State.ENTERING
	_clips.play(&"home/walk_home", 0.25)


func _close_door() -> void:
	_clips.play(&"idle", 0.3)
	var steps: Tween = _tween()
	steps.tween_property(self, "_open", 0.0, close_seconds).set_trans(Tween.TRANS_SINE)
	steps.tween_interval(end_wait)
	steps.tween_callback(_end)


func _tween() -> Tween:
	return create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)


func _end() -> void:
	state = State.OVER
	_hud.show_end(shop)


func _again() -> void:
	Wallet.empty_bag()
	Menu.go_to(start_again)


func _swing_door() -> void:
	_left_leaf.rotation_degrees.y = open_degrees * _open
	_right_leaf.rotation_degrees.y = -open_degrees * _open
	_lamp.light_energy = hall_light * minf(1.0, _open * 3.0)


## The bags pull the arms down, the fingers are closed around the handles, and each bag hangs upright
## under its fist. A hand without a bag stays with the animation, but the right one pushes the door.
func _carry() -> void:
	var body: Transform3D = _simo.global_transform
	var walks: bool = state != State.OPENING and _clips.current_animation == "home/walk_home"
	var step: float = sin(_clips.current_animation_position / _clips.current_animation_length * TAU) if walks else 0.0
	for side: int in 2:
		var mirror: float = 1.0 if side == HandReach.LEFT else -1.0
		var name_of: String = "Left" if side == HandReach.LEFT else "Right"
		var which: int = 0 if side == HandReach.RIGHT else 1
		var holds: bool = which < _bags.size()
		var pushes: float = _reach if side == HandReach.RIGHT else 0.0
		_hands.free_hand[side] = not holds and pushes == 0.0
		if _hands.free_hand[side]:
			continue
		var shoulder: Vector3 = _joint(name_of + "Arm")
		var long: float = shoulder.distance_to(_joint(name_of + "ForeArm")) + _joint(name_of + "ForeArm").distance_to(_joint(name_of + "Hand"))
		var hangs: Vector3 = Vector3(arm_out * mirror, 0.0, step * arm_swings * mirror)
		hangs.y = -sqrt(maxf(0.0, pow(long * arm_hangs, 2.0) - hangs.length_squared()))
		# y along the fingers, z out of the palm: it looks at the leg.
		var hand: Transform3D = body * Transform3D(HandReach.frame(Vector3.DOWN, Vector3(-mirror, 0.0, 0.0)), shoulder + hangs)
		if pushes > 0.0:
			var place: Vector3 = _door.position + touch + Vector3(0.0, 0.0, -push_far * minf(1.0, _open / goes_in_at))
			# With a bag the knuckles push, and the fingers keep the handles; else the flat hand.
			var way_of_hand: Basis = HandReach.frame(Vector3(0.0, -0.55, -1.0), Vector3(0.0, -1.0, 0.55)) if holds else HandReach.frame(Vector3(0.0, 1.0, -0.35), Vector3(0.0, -0.35, -1.0))
			var on_door: Transform3D = Transform3D(way_of_hand, place - way_of_hand * Vector3(0.0, fist.x, 0.0))
			hand = hand.interpolate_with(on_door, pushes)
		_hands.goals[side] = hand
		_hands.grips[side] = grip if holds else Vector3(0.01, 0.0, 0.0)
		if holds:
			var held: Vector3 = hand * Vector3(0.0, fist.x, fist.y)
			var along: Basis = Basis(Vector3.UP, _simo.rotation.y + PI * 0.5).scaled(Vector3.ONE * bag_scale)
			_bags[which].transform = Transform3D(along, held - along * GroceryBag.GRIP)


## A joint of Simo, seen from his feet, before the hands are moved.
func _joint(bone: String) -> Vector3:
	return _simo.global_transform.affine_inverse() * _skeleton.global_transform * _skeleton.get_bone_global_pose(_skeleton.find_bone(bone)).origin


func _place_camera(share: float) -> void:
	var from: Vector3 = _simo.position + walk_view
	var at: Vector3 = _simo.position + walk_look
	if _gone > turns_at * _long:
		from = door_view
		at = door_look
	if state == State.OVER:
		from += Vector3(sin(_time * 0.3) * 0.08, 0.0, 0.0)
		at += card_shift
	_view_from = from if share == 1.0 else _view_from.lerp(from, share)
	_view_at = at if share == 1.0 else _view_at.lerp(at, share)
	_camera.look_at_from_position(_view_from, _view_at)
