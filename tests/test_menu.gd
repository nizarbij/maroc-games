extends GutTest
## The menu over the games, and what the level changes.


func after_each() -> void:
	Menu.close()
	Settings.level = Settings.Level.NORMAL


func test_every_game_can_be_found_and_is_explained() -> void:
	for i: int in GameMenu.GAMES.size():
		var game: String = GameMenu.GAMES[i]
		assert_true(ResourceLoader.exists(GameMenu.SCENES[game]), game)
		Menu.explain(i)
		assert_ne((Menu.get_node("%ManualRules") as Label).text, "")
		var lines: PackedStringArray = (Menu.words.get("keys_" + game) as String).split("\n")
		assert_between(lines.size(), 2, GameMenu.MOST_KEYS)
		for line: String in lines:
			assert_eq(line.split("|").size(), 2, line)


func test_the_menu_stops_the_game_and_lets_it_go_on() -> void:
	EventBus.pause_requested.emit()
	assert_true(Menu.is_open)
	assert_true(get_tree().paused)
	EventBus.pause_requested.emit()
	assert_false(Menu.is_open)
	assert_false(get_tree().paused)


func test_escape_works_in_every_game_even_before_it_begins() -> void:
	for game: String in GameMenu.GAMES:
		var place: Node = add_child_autofree((load(GameMenu.SCENES[game]) as PackedScene).instantiate())
		await wait_process_frames(2)
		for open: bool in [true, false]:
			var key: InputEventKey = InputEventKey.new()
			key.physical_keycode = KEY_ESCAPE
			key.keycode = KEY_ESCAPE
			key.pressed = true
			get_viewport().push_input(key)
			assert_eq(Menu.is_open, open, game)
			assert_eq(get_tree().paused, open, game)
			await wait_process_frames(2)
		place.queue_free()
		await wait_process_frames(1)


func test_the_level_changes_only_its_own_numbers() -> void:
	var normal: MassaConfig = load("res://maps/massa/massa_config.tres")
	assert_eq(Settings.tuned(normal), normal)
	Settings.level = Settings.Level.EASY
	var easy: MassaConfig = Settings.tuned(normal)
	Settings.level = Settings.Level.HARD
	var hard: MassaConfig = Settings.tuned(normal)
	for i: int in normal.rival_error.size():
		assert_gt(easy.rival_error[i], normal.rival_error[i])
		assert_lt(hard.rival_error[i], normal.rival_error[i])
	assert_eq(hard.shot_speed, normal.shot_speed)
	assert_eq(hard.goals_to_win, normal.goals_to_win)


## A mistyped name in difficulty.tres would change nothing, silently.
func test_every_number_of_the_levels_exists() -> void:
	var changes: DifficultyConfig = load("res://data/difficulty.tres")
	var kinds: Dictionary[String, Resource] = {"MapConfig": MapConfig.new(), "ScoreConfig": ScoreConfig.new(), "TopConfig": TopConfig.new(), "MassaConfig": MassaConfig.new(), "RondaConfig": RondaConfig.new(), "SlapConfig": SlapConfig.new(), "HezConfig": HezConfig.new(), "DamaConfig": DamaConfig.new(), "BiyConfig": BiyConfig.new()}
	for level: Dictionary[String, Dictionary] in [changes.easy, changes.hard]:
		for kind: String in level:
			for number: String in level[kind]:
				assert_true(number in kinds[kind], "%s.%s" % [kind, number])


func test_a_whole_game_can_be_played_at_every_level() -> void:
	for level: Settings.Level in [Settings.Level.EASY, Settings.Level.HARD]:
		Settings.level = level
		var rng: RandomNumberGenerator = RandomNumberGenerator.new()
		rng.seed = 3
		var game: SlapMatch = SlapMatch.new(Settings.tuned(load("res://maps/derb/slap_config.tres")), rng)
		game.deal()
		while not game.is_over():
			if game.pile.is_empty():
				game.lay(1)
			game.slap(game.choose(game.who_plays()))
		assert_true(game.is_over())


func test_the_volumes_of_the_music_and_of_the_crowd_are_apart() -> void:
	var before: Array[float] = [Settings.music, Settings.crowd]
	var music: int = AudioServer.get_bus_index(&"Music")
	var crowd: int = AudioServer.get_bus_index(&"Ambience")
	assert_gt(AudioServer.get_bus_volume_db(music), AudioServer.get_bus_volume_db(crowd) + 10.0, "the music is over the noise of the street")
	var place: Node = add_child_autofree((load("res://maps/hanout/hanout.tscn") as PackedScene).instantiate())
	var street: Node = place.get_node("StreetSound")
	Menu.open()
	assert_eq(street.process_mode, Node.PROCESS_MODE_INHERIT)
	Menu._show_page("sound")
	assert_eq(street.process_mode, Node.PROCESS_MODE_ALWAYS, "a volume is chosen by ear")
	var loud: float = AudioServer.get_bus_volume_db(music)
	(Menu.get_node("%CrowdSlider") as Slider).value = 0.0
	assert_lt(AudioServer.get_bus_volume_db(crowd), -60.0)
	assert_eq(AudioServer.get_bus_volume_db(music), loud)
	(Menu.get_node("%MusicSlider") as Slider).value = 1.0
	assert_gt(AudioServer.get_bus_volume_db(music), loud)
	assert_eq((Menu.get_node("%MusicShare") as Label).text, "100%")
	Menu._show_page("main")
	assert_eq(street.process_mode, Node.PROCESS_MODE_INHERIT)
	Settings.music = before[0]
	Settings.crowd = before[1]


## The first screen offers every game of the menu, and this street is one of them.
func test_the_first_screen_offers_every_game() -> void:
	var street: Node = add_child_autofree((load(GameMenu.SCENES["medina"]) as PackedScene).instantiate())
	await wait_process_frames(3)
	var cards: GameCards = street.get_node("RunHud").get_node("%Games")
	assert_eq(cards.get_child_count(), GameMenu.GAMES.size())
	watch_signals(cards)
	watch_signals(EventBus)
	for i: int in GameMenu.GAMES.size():
		assert_not_null((cards.get_child(i).get_node("Picture") as TextureRect).texture)
		assert_true(ResourceLoader.exists(GameMenu.SCENES[GameMenu.GAMES[i]]))
	assert_true((cards.get_child(0) as Button).has_focus())
	(cards.get_child(0) as Button).pressed.emit()
	assert_signal_emitted_with_parameters(cards, "chosen", [GameMenu.SCENES["medina"]])
	assert_signal_emitted(EventBus, "jump_requested", "the card of this street starts the run")


func test_space_opens_the_chosen_game_and_does_not_start_the_street() -> void:
	var street: Node = add_child_autofree((load(GameMenu.SCENES["medina"]) as PackedScene).instantiate())
	await wait_process_frames(3)
	var hud: Node = street.get_node("RunHud")
	var cards: GameCards = hud.get_node("%Games")
	cards.chosen.disconnect(hud._choose)
	watch_signals(cards)
	watch_signals(EventBus)
	for code: Key in [KEY_UP, KEY_RIGHT, KEY_SPACE]:
		for down: bool in [true, false]:
			var key: InputEventKey = InputEventKey.new()
			key.physical_keycode = code
			key.keycode = code
			key.pressed = down
			get_viewport().push_input(key)
	assert_signal_emit_count(cards, "chosen", 1)
	assert_signal_emitted_with_parameters(cards, "chosen", [GameMenu.SCENES["rooftop"]])
	assert_signal_not_emitted(EventBus, "jump_requested")
