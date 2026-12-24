extends GutTest
## The radio of the fifth round and of the grocer's.

const BOX: PackedScene = preload("res://ui/song_box.tscn")


func test_each_song_has_a_name_a_file_and_a_gain() -> void:
	var songs: SongList = load("res://data/spacetoon_songs.tres")
	assert_eq(songs.titles.size(), 20)
	assert_eq(songs.files.size(), 20)
	assert_eq(songs.gains.size(), 20)


func test_the_player_changes_the_song() -> void:
	var box: SongBox = add_child_autofree(BOX.instantiate())
	if not box.visible:
		pending("the songs are not on this computer")
		return
	var player: AudioStreamPlayer = box.get_node("%Player")
	var names: PackedStringArray = box.songs.titles
	var first: int = names.find(box.title())
	assert_true(player.playing)
	(box.get_node("%NextButton") as Button).pressed.emit()
	assert_eq(box.title(), names[(first + 1) % 20])
	assert_eq((box.get_node("%SongName") as Label).text, box.title())
	assert_true(player.playing, "the new song plays")
	var key: InputEventAction = InputEventAction.new()
	key.action = &"song_back"
	key.pressed = true
	box._unhandled_input(key)
	assert_eq(box.title(), names[first])
	for i: int in 20:
		box.change(1)
	assert_eq(box.title(), names[first], "after the last comes the first")
	player.finished.emit()
	assert_eq(box.title(), names[(first + 1) % 20], "the next song starts by itself")


func test_the_next_scene_goes_on_with_the_same_song() -> void:
	var box: SongBox = add_child_autofree(BOX.instantiate())
	if not box.visible:
		pending("the songs are not on this computer")
		return
	box.change(3)
	var heard: String = box.title()
	remove_child(box)
	var next: SongBox = add_child_autofree(BOX.instantiate())
	assert_eq(next.title(), heard)


func test_both_scenes_have_the_radio() -> void:
	for path: String in ["res://maps/derb/derb.tscn", "res://maps/hanout/hanout.tscn"]:
		var place: Node = add_child_autofree((load(path) as PackedScene).instantiate())
		assert_not_null(place.get_node_or_null("SongBox"), path)
