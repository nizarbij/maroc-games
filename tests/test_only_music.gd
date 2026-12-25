extends GutTest
## The owner wants the Andalusian music, the soft sound of the dirhams, and the street recordings
## they chose (the songs of the radio are in test_songs.gd). Whatever else plays must be on a muted bus.
## The music that is not in the public repository may be missing: then nothing plays in its place.

const ROUNDS: Dictionary[String, Array] = {
	"res://maps/medina/look_test.tscn": ["andalusi_fes.ogg", "casa_street.ogg"],
	"res://maps/rooftop/rooftop.tscn": ["andalusi_fes.ogg"],
	"res://maps/massa/massa.tscn": ["casa_street.ogg", "sir_sir.wav"],
	"res://maps/jemaa/jemaa.tscn": ["jemaa_el_fna.ogg"],
	"res://maps/jemaa/hez.tscn": ["jemaa_el_fna.ogg"],
	"res://maps/riad/riad.tscn": ["andalusi_fes.ogg"],
	"res://maps/biy/biy.tscn": ["casa_street.ogg"],
	"res://maps/derb/derb.tscn": ["casa_street.ogg", "slap_a.wav"],
}


func test_only_the_music_can_be_heard() -> void:
	assert_true(AudioServer.is_bus_mute(AudioServer.get_bus_index(&"Effects")), "the effects are muted")
	assert_false(AudioServer.is_bus_mute(AudioServer.get_bus_index(&"Music")), "the music is not")
	for path: String in ROUNDS:
		var round_scene: Node = add_child_autofree((load(path) as PackedScene).instantiate())
		await wait_physics_frames(5)
		var heard: Array[String] = []
		for node: Node in _players(round_scene):
			if node.get("bus") not in [&"Effects", &"Coins", &"SongLeft", &"SongRight"] and node.get_parent() is not SongBox and node.get("stream") != null:
				heard.append((node.get("stream") as AudioStream).resource_path.get_file())
		heard.sort()
		var here: Array = ROUNDS[path].filter(func(file: String) -> bool: return ResourceLoader.exists("res://audio/" + file))
		assert_eq(heard, Array(here, TYPE_STRING, &"", null), path)


## The songs of the supporters: one group on the left, the other on the right, equally loud.
func test_the_two_songs_share_the_ears() -> void:
	var street: MassaController = add_child_autofree((load("res://maps/massa/massa.tscn") as PackedScene).instantiate())
	assert_eq(street.songs.size(), 2)
	assert_eq((street.get_node("SongLeft") as AudioStreamPlayer).volume_db, (street.get_node("SongRight") as AudioStreamPlayer).volume_db)
	var sides: Array[float] = []
	for bus: StringName in [&"SongLeft", &"SongRight"]:
		var index: int = AudioServer.get_bus_index(bus)
		assert_eq(AudioServer.get_bus_volume_db(index), 0.0)
		sides.append((AudioServer.get_bus_effect(index, 0) as AudioEffectPanner).pan)
	assert_eq(sides, [-1.0, 1.0] as Array[float])


func test_a_dirham_plays_its_cash_sound() -> void:
	assert_false(AudioServer.is_bus_mute(AudioServer.get_bus_index(&"Coins")), "the coins are heard")
	var sounds: Node = add_child_autofree((load("res://maps/medina/medina_sounds.tscn") as PackedScene).instantiate())
	for dirhams: int in [1, 5, 10]:
		EventBus.coin_taken.emit(dirhams)
	var heard: Array[String] = []
	for node: Node in _players(sounds):
		if node.get("bus") == &"Coins" and node.get("playing"):
			heard.append((node.get("stream") as AudioStream).resource_path.get_file())
	assert_eq(heard, ["cash_1.wav", "cash_5.wav", "cash_10.wav"] as Array[String])


func _players(under: Node) -> Array[Node]:
	var found: Array[Node] = []
	for kind: String in ["AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D"]:
		found.append_array(under.find_children("*", kind, true, false))
	return found
