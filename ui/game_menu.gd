class_name GameMenu
extends CanvasLayer
## Autoload `Menu`: the menu that lies over every game. It stops the game, explains it, changes
## the level or goes to another game. It never needs to know the game under it: a round is
## found by its scene file.

const GAMES: Array[String] = ["medina", "rooftop", "massa", "jemaa", "derb", "dama", "biy", "hez", "hanout"]
const SCENES: Dictionary[String, String] = {
	"medina": "res://maps/medina/look_test.tscn",
	"rooftop": "res://maps/rooftop/rooftop.tscn",
	"massa": "res://maps/massa/massa.tscn",
	"jemaa": "res://maps/jemaa/jemaa.tscn",
	"derb": "res://maps/derb/derb.tscn",
	"dama": "res://maps/riad/riad.tscn",
	"biy": "res://maps/biy/biy.tscn",
	"hez": "res://maps/jemaa/hez.tscn",
	"hanout": "res://maps/hanout/hanout.tscn",
}
const MOST_KEYS: int = 6
const GOLD: Color = Color(1.0, 0.84, 0.4)
const CREAM: Color = Color(1.0, 0.96, 0.87)

@export var words: MenuWords
@export var curtain_seconds: float = 0.3

var is_open: bool = false

var _running: bool = false
var _leaving: bool = false
var _toggled_at: int = -1
var _explained: int = 0
## The players that go on while the page of the sound is open.
var _heard: Array[Node] = []

@onready var _panel: Control = %Panel
@onready var _heading: Label = %Heading
@onready var _pages: Dictionary[String, Control] = {"main": %MainPage, "manual": %ManualPage, "level": %LevelPage, "games": %GamesPage, "sound": %SoundPage}
@onready var _music: Slider = %MusicSlider
@onready var _crowd: Slider = %CrowdSlider
@onready var _back: Button = %BackButton
@onready var _open_button: Button = %OpenButton
@onready var _curtain: ColorRect = %Curtain
@onready var _levels: Array[Button] = [%EasyButton, %NormalButton, %HardButton]


func _ready() -> void:
	(%ResumeButton as Button).text = words.menu_resume
	(%ManualButton as Button).text = words.menu_manual
	(%GamesButton as Button).text = words.menu_games
	(%SoundButton as Button).text = words.menu_sound
	(%MusicWord as Label).text = words.sound_music
	(%CrowdWord as Label).text = words.sound_crowd
	(%RestartButton as Button).text = words.menu_restart
	(%QuitButton as Button).text = words.menu_quit
	(%QuitButton as Button).visible = not OS.has_feature("web")
	_back.text = words.menu_back
	_open_button.text = words.menu_title
	for i: int in 3:
		_levels[i].pressed.connect(_choose_level.bind(i))
	(%LevelRestarts as Label).text = words.level_restarts
	for i: int in GAMES.size():
		var card: Button = get_node("%%Game%d" % i)
		(card.get_node("Name") as Label).text = "%d. %s" % [i + 1, name_of(GAMES[i])]
		card.pressed.connect(go_to.bind(SCENES[GAMES[i]]))
	_open_button.pressed.connect(toggle)
	(%ResumeButton as Button).pressed.connect(close)
	(%ManualButton as Button).pressed.connect(_explain_this)
	(%LevelButton as Button).pressed.connect(_show_page.bind("level"))
	(%GamesButton as Button).pressed.connect(_show_page.bind("games"))
	(%SoundButton as Button).pressed.connect(_show_page.bind("sound"))
	_music.value_changed.connect(_on_volume_changed.bind("music"))
	_crowd.value_changed.connect(_on_volume_changed.bind("crowd"))
	(%RestartButton as Button).pressed.connect(restart)
	(%QuitButton as Button).pressed.connect(func() -> void: get_tree().quit())
	(%NextButton as Button).pressed.connect(func() -> void: explain(_explained + 1))
	(%PreviousButton as Button).pressed.connect(func() -> void: explain(_explained - 1))
	_back.pressed.connect(_show_page.bind("main"))
	EventBus.pause_requested.connect(toggle)
	EventBus.run_state_changed.connect(_on_run_state_changed)
	get_tree().scene_changed.connect(_on_scene_changed)
	_panel.visible = false
	_curtain.visible = false
	_show_open_button()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause") and _toggled_at != Engine.get_process_frames():
		get_viewport().set_input_as_handled()
		if is_open and not _pages["main"].visible:
			_show_page("main")
		else:
			toggle()


func toggle() -> void:
	_toggled_at = Engine.get_process_frames()
	if is_open:
		close()
	else:
		open()


func open() -> void:
	if _leaving:
		return
	is_open = true
	get_tree().paused = true
	_panel.visible = true
	_show_open_button()
	_show_page("main")


func close() -> void:
	_let_hear(false)
	is_open = false
	get_tree().paused = false
	_panel.visible = false
	_show_open_button()


func _show_page(page: String) -> void:
	for each: String in _pages:
		_pages[each].visible = each == page
	_back.visible = page != "main"
	_heading.text = {"main": words.menu_title, "manual": words.menu_manual, "level": words.menu_level, "games": words.menu_games, "sound": words.menu_sound}[page]
	_let_hear(page == "sound")
	_music.set_value_no_signal(Settings.music)
	_crowd.set_value_no_signal(Settings.crowd)
	_write_shares()
	var level_names: Array[String] = [words.level_easy, words.level_normal, words.level_hard]
	(%LevelButton as Button).text = "%s: %s" % [words.menu_level, level_names[Settings.level]]
	for i: int in 3:
		_levels[i].text = level_names[i]
		_levels[i].modulate = Color.WHITE if i == Settings.level else Color(0.62, 0.62, 0.62)
	(%LevelNote as Label).text = [words.level_easy_note, words.level_normal_note, words.level_hard_note][Settings.level]
	var first: Dictionary[String, Control] = {"main": %ResumeButton, "manual": _back, "level": _levels[Settings.level], "games": %Game0, "sound": _music}
	first[page].grab_focus()


# --- The manual ---------------------------------------------------------------------------

## The place of the game that is being played in GAMES, or 0.
func current() -> int:
	var scene: Node = get_tree().current_scene
	return maxi(0, SCENES.values().find(scene.scene_file_path)) if scene != null else 0


func _explain_this() -> void:
	_show_page("manual")
	explain(current())


func explain(which: int) -> void:
	_explained = posmod(which, GAMES.size())
	var game: String = GAMES[_explained]
	(%ManualName as Label).text = name_of(game)
	(%ManualRules as Label).text = words.get("rules_" + game)
	var lines: PackedStringArray = (words.get("keys_" + game) as String).split("\n")
	for i: int in MOST_KEYS:
		var row: Control = get_node("%%Row%d" % i)
		row.visible = i < lines.size()
		if row.visible:
			var parts: PackedStringArray = lines[i].split("|")
			(row.get_node("Cap/Text") as Label).text = parts[0]
			(row.get_node("Word") as Label).text = parts[1]


func name_of(game: String) -> String:
	return words.get("game_" + game)


# --- Sound --------------------------------------------------------------------------------

func _on_volume_changed(share: float, which: String) -> void:
	Settings.set(which, share)
	_write_shares()


func _write_shares() -> void:
	(%MusicShare as Label).text = "%d%%" % roundi(Settings.music * 100.0)
	(%CrowdShare as Label).text = "%d%%" % roundi(Settings.crowd * 100.0)


## The menu stops the game and its sounds. On this page they play again: a volume is chosen by ear.
func _let_hear(on: bool) -> void:
	if on == not _heard.is_empty():
		return
	if on:
		for player: Node in get_tree().root.find_children("*", "AudioStreamPlayer", true, false):
			if player.get("bus") in [&"Music", &"Ambience", &"SongLeft", &"SongRight"] and player.process_mode == PROCESS_MODE_INHERIT:
				player.process_mode = PROCESS_MODE_ALWAYS
				_heard.append(player)
	else:
		for player: Node in _heard:
			if is_instance_valid(player):
				player.process_mode = PROCESS_MODE_INHERIT
		_heard.clear()
		Settings.save()


# --- Level and places ---------------------------------------------------------------------

func _choose_level(level: int) -> void:
	var changed: bool = level != Settings.level
	Settings.choose(level as Settings.Level)
	if changed:
		restart()


func restart() -> void:
	if get_tree().current_scene != null:
		go_to(get_tree().current_scene.scene_file_path)


## Behind a black curtain, so that nobody sees a half-built street. The new place opens its own.
func go_to(place: String) -> void:
	if _leaving:
		return
	_leaving = true
	_curtain.visible = true
	_curtain.modulate.a = 0.0
	var closing: Tween = create_tween()
	closing.tween_property(_curtain, "modulate:a", 1.0, curtain_seconds)
	await closing.finished
	close()
	get_tree().change_scene_to_file(place)
	await get_tree().scene_changed
	await get_tree().process_frame
	_curtain.visible = false
	_leaving = false


func _on_scene_changed() -> void:
	_running = false
	_show_open_button()


func _on_run_state_changed(state: RunController.State) -> void:
	_running = state == RunController.State.RUNNING or state == RunController.State.HIT
	_show_open_button()


## While a game runs, its own pause button opens the menu.
func _show_open_button() -> void:
	_open_button.visible = not _running and not is_open
