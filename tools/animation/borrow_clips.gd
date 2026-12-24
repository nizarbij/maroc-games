extends SceneTree
## Moves clips of the Universal Animation Library (Quaternius, CC0) onto our own people.
##
## godot --headless --path . -s tools/animation/borrow_clips.gd -- <library.glb> <person> <clip>=<name> ...
##
## Both skeletons are compared in their resting pose. Every bone then follows the turn of its
## partner, so the bodies may have other lengths. Writes characters/clips/<person>.res.

const PARTNERS: Dictionary[String, String] = {
	"Hips": "DEF-hips", "LowerBack": "DEF-spine.001", "Spine": "DEF-spine.002", "Spine1": "DEF-spine.003",
	"Neck": "DEF-neck", "Head": "DEF-head",
	"LeftShoulder": "DEF-shoulder.L", "LeftArm": "DEF-upper_arm.L", "LeftForeArm": "DEF-forearm.L", "LeftHand": "DEF-hand.L",
	"RightShoulder": "DEF-shoulder.R", "RightArm": "DEF-upper_arm.R", "RightForeArm": "DEF-forearm.R", "RightHand": "DEF-hand.R",
	"LeftUpLeg": "DEF-thigh.L", "LeftLeg": "DEF-shin.L", "LeftFoot": "DEF-foot.L",
	"RightUpLeg": "DEF-thigh.R", "RightLeg": "DEF-shin.R", "RightFoot": "DEF-foot.R",
}
## The bone at the far end shows where a bone points.
const ENDS: Dictionary[String, String] = {
	"LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand", "RightArm": "RightForeArm", "RightForeArm": "RightHand",
	"LeftUpLeg": "LeftLeg", "LeftLeg": "LeftFoot", "RightUpLeg": "RightLeg", "RightLeg": "RightFoot",
}
const RATE: float = 30.0


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	var reader: GLTFDocument = GLTFDocument.new()
	var read: GLTFState = GLTFState.new()
	reader.append_from_file(words[0], read)
	var library: Node3D = reader.generate_scene(read)
	root.add_child(library)
	var person: Node3D = (load("res://characters/people/%s.glb" % words[1]) as PackedScene).instantiate()
	root.add_child(person)
	var from: Skeleton3D = library.find_children("*", "Skeleton3D", true, false)[0]
	var to: Skeleton3D = person.find_children("*", "Skeleton3D", true, false)[0]
	var player: AnimationPlayer = library.find_children("*", "AnimationPlayer", true, false)[0]
	var own: AnimationPlayer = person.find_children("*", "AnimationPlayer", true, false)[0]
	var place: String = String(own.get_node(own.root_node).get_path_to(to))
	var made: AnimationLibrary = AnimationLibrary.new()
	for wish: String in words.slice(2):
		var pair: PackedStringArray = wish.split("=")
		made.add_animation(pair[1], _borrow(player, pair[0], from, to, place))
		print("BORROWED %s for %s" % [wish, words[1]])
	ResourceSaver.save(made, "res://characters/clips/%s.res" % words[1], ResourceSaver.FLAG_COMPRESS)
	quit()


func _borrow(player: AnimationPlayer, clip: String, from: Skeleton3D, to: Skeleton3D, place: String) -> Animation:
	var source: Animation = player.get_animation(clip)
	var made: Animation = Animation.new()
	made.length = source.length
	if clip.ends_with("_Loop"):
		made.loop_mode = Animation.LOOP_LINEAR
	var bones: Array[int] = []
	var tracks: Dictionary[int, int] = {}
	for i: int in to.get_bone_count():
		if to.get_bone_name(i) in PARTNERS:
			bones.append(i)
			tracks[i] = made.add_track(Animation.TYPE_ROTATION_3D)
			made.track_set_path(tracks[i], NodePath("%s:%s" % [place, to.get_bone_name(i)]))
	var hips: int = to.find_bone("Hips")
	var way: int = made.add_track(Animation.TYPE_POSITION_3D)
	made.track_set_path(way, NodePath("%s:Hips" % place))
	var from_hips: int = from.find_bone("DEF-hips")
	var over: Basis = to.get_bone_global_rest(to.get_bone_parent(hips)).basis if to.get_bone_parent(hips) >= 0 else Basis.IDENTITY
	var tall: float = to.get_bone_global_rest(hips).origin.y / from.get_bone_global_rest(from_hips).origin.y
	for step: int in ceili(source.length * RATE) + 1:
		var time: float = minf(step / RATE, source.length)
		var theirs: Array[Transform3D] = _pose(source, from, time)
		var turned: Dictionary[int, Basis] = {}
		for i: int in to.get_bone_count():
			var above: int = to.get_bone_parent(i)
			var parent: Basis = turned[above] if above >= 0 else Basis.IDENTITY
			var rest: Basis = to.get_bone_global_rest(i).basis.orthonormalized()
			if i in bones:
				var partner: int = from.find_bone(PARTNERS[to.get_bone_name(i)])
				var turn: Basis = theirs[partner].basis.orthonormalized() * from.get_bone_global_rest(partner).basis.orthonormalized().inverse()
				turned[i] = turn * _straighten(from, to, to.get_bone_name(i)) * rest
				made.rotation_track_insert_key(tracks[i], time, (parent.inverse() * turned[i]).get_rotation_quaternion())
			else:
				turned[i] = parent * to.get_bone_rest(i).basis.orthonormalized()
		var moved: Vector3 = (theirs[from_hips].origin - from.get_bone_global_rest(from_hips).origin) * tall
		made.position_track_insert_key(way, time, to.get_bone_rest(hips).origin + over.inverse() * moved)
	return made


## Every bone of the library at a moment, seen from its skeleton.
func _pose(source: Animation, from: Skeleton3D, time: float) -> Array[Transform3D]:
	var local: Array[Transform3D] = []
	for i: int in from.get_bone_count():
		local.append(from.get_bone_rest(i))
	for track: int in source.get_track_count():
		var bone: int = from.find_bone(source.track_get_path(track).get_concatenated_subnames())
		if bone < 0:
			continue
		if source.track_get_type(track) == Animation.TYPE_ROTATION_3D:
			local[bone].basis = Basis(source.rotation_track_interpolate(track, time))
		elif source.track_get_type(track) == Animation.TYPE_POSITION_3D:
			local[bone].origin = source.position_track_interpolate(track, time)
	for i: int in from.get_bone_count():
		if from.get_bone_parent(i) >= 0:
			local[i] = local[from.get_bone_parent(i)] * local[i]
	return local


## Our people do not rest with their arms like the people of the library.
func _straighten(from: Skeleton3D, to: Skeleton3D, bone: String) -> Basis:
	var chain: String = bone
	if bone.ends_with("Hand"):
		chain = bone.replace("Hand", "ForeArm")
	if chain not in ENDS:
		return Basis.IDENTITY
	var end: String = ENDS[chain]
	var ours: Vector3 = to.get_bone_global_rest(to.find_bone(end)).origin - to.get_bone_global_rest(to.find_bone(chain)).origin
	var theirs: Vector3 = from.get_bone_global_rest(from.find_bone(PARTNERS[end])).origin - from.get_bone_global_rest(from.find_bone(PARTNERS[chain])).origin
	return Basis(Quaternion(ours.normalized(), theirs.normalized()))
