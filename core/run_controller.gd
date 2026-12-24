class_name RunController
extends Node3D
## Owns one run: its state, and the order in which everything updates.

enum State { READY, RUNNING, HIT, GAME_OVER, WIN }

const GOLD: Color = Color(1.0, 0.78, 0.35)
## Metres kept free around the player at the end.
const PRIZE_ROOM: float = 6.0
## Metres from something bumped into.
const FORGETS_AFTER: float = 8.0

@export var map_config: MapConfig
@export var character_config: CharacterConfig
@export var input_config: InputConfig
@export var score_config: ScoreConfig

var state: State = State.READY
var mover: LaneMover
var score: RunScore

var _collisions: CollisionChecker
var _over_for: float = 0.0
## What the player ran into. Actors are used again further on, so each is forgotten once passed.
var _bumped: Dictionary[Obstacle, bool] = {}
var _glow: OmniLight3D

var _sun_rest: Basis

@onready var _track: GreyboxTrack = $Track
@onready var _player: RunBody = $Player
@onready var _special: SpecialMove = $Special
## The test street has no crowd and no story, so these three may be missing.
@onready var _life: StreetLife = get_node_or_null("StreetLife")
@onready var _voices: StreetVoices = get_node_or_null("StreetVoices")
@onready var _errands: Errands = get_node_or_null("Errands")
@onready var _camera: ChaseCamera = $ChaseCamera
@onready var _sun: DirectionalLight3D = $Sun
@onready var _world_environment: WorldEnvironment = $WorldEnvironment


func _ready() -> void:
	mover = LaneMover.new(map_config, character_config, input_config)
	score = RunScore.new(score_config)
	score.changed.connect(EventBus.score_changed.emit)
	score.combo_changed.connect(EventBus.combo_changed.emit)
	score.baraka_changed.connect(EventBus.baraka_changed.emit)
	score.purse_changed.connect(EventBus.purse_changed.emit)
	score.lost.connect(_on_score_lost)
	_collisions = CollisionChecker.new(map_config, character_config)
	_sun_rest = _sun.global_basis
	_apply_palette()
	_track.setup(map_config)
	_player.setup(character_config, mover)
	_camera.setup(map_config, _track)
	_special.setup(map_config, mover, _track)
	_special.used.connect(_player.play_special)
	if _errands != null:
		_errands.setup(map_config, mover, _track)
		_errands.served.connect(score.delivered)
		_errands.ran_out.connect(_on_time_ran_out)
		_errands.finished.connect(_on_errands_finished)
		($RunHud as RunHud).show_intro(_errands.config.intro)
	if _life != null:
		if _errands != null:
			_life.stops = _errands.stops
		_life.setup(map_config, mover, _track)
	if _voices != null:
		_voices.setup(_track, _life, mover)
	_glow = OmniLight3D.new()
	_glow.light_color = GOLD
	_glow.omni_range = 6.0
	_glow.light_energy = 2.5
	_glow.position = Vector3(0.0, 1.6, 0.6)
	_glow.visible = false
	_player.add_child(_glow)
	EventBus.habit_corrected.connect(_on_habit_corrected)
	EventBus.coin_taken.connect(score.coin)
	EventBus.lane_change_requested.connect(_on_lane_change_requested)
	EventBus.jump_requested.connect(_on_jump_requested)
	EventBus.slide_requested.connect(_on_slide_requested)
	EventBus.special_requested.connect(_on_special_requested)
	EventBus.pause_requested.connect(_on_pause_requested)
	_set_state(State.READY)


## Runs at a fixed rate (60 times per second), whatever the frame rate. Godot
## smooths the drawn positions between steps ("physics interpolation").
func _physics_process(delta: float) -> void:
	if state == State.GAME_OVER or state == State.WIN:
		_over_for += delta
	if state != State.RUNNING:
		return
	mover.tick(delta)
	_track.set_distance(mover.distance)
	if _life != null:
		_life.tick(delta)
	if score.burning:
		_open_the_way()
	_check_collisions()
	if _errands != null and state == State.RUNNING:
		_errands.tick(delta)
	if state != State.RUNNING:
		return
	if _voices != null:
		_voices.tick(delta)
	score.reached(mover.distance)
	score.tick(delta)
	_show_baraka()
	_turn_the_sky()
	_special.tick(delta)
	_player.update_pose(delta)
	_camera.follow(mover.lane_x, mover.speed_ratio())
	EventBus.run_progressed.emit(mover.distance, mover.speed)


## The street turns under the player, so the sun and the sky must turn with it.
func _turn_the_sky() -> void:
	_sun.global_basis = _track.basis * _sun_rest
	_world_environment.environment.sky_rotation = _track.basis.get_euler()


## Nothing can be walked through: a bump from the front throws the player back, and one from
## the side, or from behind, only sideways. Both cost points. The player ends in a free lane,
## otherwise they would run into the same thing again and again.
func _check_collisions() -> void:
	for before: Obstacle in _bumped.keys():
		if absf(before.ahead) > FORGETS_AFTER:
			_bumped.erase(before)
	var touch: CollisionChecker.Touch = _collisions.check(mover, _track.obstacles())
	if _collisions.near_miss != null and not score.burning:
		score.near_missed()
		EventBus.near_missed.emit(_collisions.near_miss)
	if touch == CollisionChecker.Touch.NONE or score.burning:
		return
	var hit: Obstacle = _collisions.obstacle
	if _bumped.has(hit) and _gets_past(hit):
		return
	_bumped[hit] = true
	var steps_away: bool = hit is StreetActor and hit.cleared_by_special
	if touch == CollisionChecker.Touch.SIDE or hit.comes_from_behind():
		_go_to_lane(_collisions.free_lane(mover.lane, hit, _track.obstacles()))
	else:
		mover.bump()
		if not steps_away:
			_go_to_lane(_collisions.free_lane(mover.lane, hit, _track.obstacles()))
	_player.play_hit()
	EventBus.player_bumped.emit(hit)
	# People jump clear at once, so nobody is run over and nobody is bumped into twice.
	if steps_away:
		(hit as StreetActor).yielding = true
		hit.clear(mover.lane_x)
	score.hit()


## The second time, the player ducks under a rug or hops over rubble by themselves, in case
## every other lane is taken.
func _gets_past(hit: Obstacle) -> bool:
	match hit.way_past:
		Obstacle.WayPast.UNDER:
			mover.request_slide()
		Obstacle.WayPast.OVER:
			mover.request_jump()
		_:
			return false
	return true


func _go_to_lane(lane: int) -> void:
	for i: int in absi(lane - mover.lane):
		mover.request_lane(lane - mover.lane)


## The Baraka: everybody makes way by themselves.
func _open_the_way() -> void:
	for obstacle: Obstacle in _track.obstacles():
		if (obstacle.cleared_by_special or obstacle.respected) and not obstacle.cleared and obstacle.ahead > 0.0 and obstacle.ahead < score_config.baraka_reach:
			obstacle.clear(mover.lane_x)


func _show_baraka() -> void:
	if _glow.visible == score.burning:
		return
	_glow.visible = score.burning
	_sun.light_color = map_config.sun_color.lerp(GOLD, 0.75 if score.burning else 0.0)
	if _life != null:
		_life.coin_pull = score_config.baraka_magnet if score.burning else 1.0


func _on_score_lost() -> void:
	var words: HudWords = ($RunHud as RunHud).words
	_finish(State.GAME_OVER, words.lost_title, words.lost)


func _on_time_ran_out() -> void:
	_finish(State.GAME_OVER, _errands.config.late_title, _errands.config.late)


func _on_errands_finished() -> void:
	_finish(State.WIN, _errands.config.won_title, _errands.config.won)
	_receive_prize()


## The end of the round: the street makes room, Simo turns round in his new jabador, and the
## camera comes closer.
func _receive_prize() -> void:
	if _life != null:
		_life.make_room(PRIZE_ROOM)
	_player.wear_prize()
	_camera.come_closer(mover.lane_x)


func _finish(how: State, title: String, reason: String) -> void:
	_over_for = 0.0
	_player.stop_running()
	Wallet.add(score.purse, false)
	EventBus.run_ended.emit(title, reason)
	_set_state(how)


func _on_habit_corrected(_target: Obstacle) -> void:
	if state == State.RUNNING:
		score.corrected()


func _set_state(new_state: State) -> void:
	state = new_state
	EventBus.run_state_changed.emit(state)


func _accepts_moves() -> bool:
	return state == State.RUNNING and not get_tree().paused


func _on_lane_change_requested(direction: int) -> void:
	if _accepts_moves():
		mover.request_lane(direction)


func _on_jump_requested() -> void:
	if _can_start():
		_start_run()
	elif _accepts_moves():
		mover.request_jump()


func _on_slide_requested() -> void:
	if _accepts_moves():
		mover.request_slide()


func _can_start() -> bool:
	return state == State.READY or ((state == State.GAME_OVER or state == State.WIN) and _over_for >= score_config.restart_delay)


## Special throws a babouche, or honks in the taxi. With a full Baraka it lights that first. A tap also starts the run.
func _on_special_requested() -> void:
	if _can_start():
		_start_run()
	elif _accepts_moves() and not score.light_baraka():
		_special.use()


func _on_pause_requested() -> void:
	if state != State.RUNNING:
		return
	get_tree().paused = not get_tree().paused
	EventBus.pause_changed.emit(get_tree().paused)


func _start_run() -> void:
	mover.reset()
	score.reset()
	_show_baraka()
	_collisions.reset()
	_bumped.clear()
	_track.restart()
	if _errands != null:
		_errands.restart(0)
	if _life != null:
		_life.restart()
	if _voices != null:
		_voices.reset()
	_special.reset()
	_player.start_running()
	_set_state(State.RUNNING)


func _apply_palette() -> void:
	var environment: Environment = _world_environment.environment
	environment.background_color = map_config.sky_color
	environment.ambient_light_color = map_config.sky_color
	environment.fog_light_color = map_config.fog_color
	environment.fog_depth_end = map_config.view_distance
	_sun.light_color = map_config.sun_color
