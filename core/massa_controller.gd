class_name MassaController
extends Node3D
## The third round: street football between two garages. MassaMatch holds the rules; this node
## gives it the stick and the three buttons, then moves the players, the ball and the camera.

@export var config: MassaConfig
@export_file("*.tscn") var home: String
@export_file("*.tscn") var next_round: String
## Each match has its own luck. A test sets the seed.
@export var luck: int = 0
## The music of the round.
@export_file("*.wav") var music: String = "res://audio/sir_sir.wav"
## The songs of the two groups of supporters, left and right. When both files are there, they are
## heard instead of the music.
@export var songs: Array[String] = []

var game: MassaMatch

var _words: MassaWords
var _bodies: Array[Footballer] = []
var _each: int = 1
var _time: float = 0.0
var _shake: float = 0.0
var _view_from: Vector3
var _view_at: Vector3
var _ball_from: Vector3
## The shoot button is held: for how long (1 is full), and towards which corner the ball curls.
var _charging: bool = false
var _charge: float = 0.0
var _shoot: bool = false
var _pass: bool = false
var _trick: bool = false
var _weak_told: float = 0.0
var _rule_told: float = 0.0
var _slow: float = 1.0
## The street of one against one, and where the things in it stand then.
var _narrow: MassaConfig
var _stood: Dictionary[Node3D, Vector3] = {}

@onready var _all: Array[Footballer] = [$Simo, $Hamza, $Mehdi, $Anas]
@onready var _ball: Node3D = $Ball
@onready var _skin: MeshInstance3D = $Ball/Skin
@onready var _shade: Node3D = $BallShade
@onready var _ring: MeshInstance3D = $Ring
@onready var _arrow: Node3D = $Ring/Arrow
@onready var _camera: Camera3D = $Camera
@onready var _hud: MassaHud = $MassaHud
@onready var _crowd: TopCrowd = $Crowd
@onready var _dots: Array[Node] = $Dots.get_children()
@onready var _dust: GPUParticles3D = $Dust
@onready var _alarm: Node3D = $Alarm
@onready var _trail: GPUParticles3D = $Ball/Trail
@onready var _flames: GPUParticles3D = $Ball/Flames
@onready var _confetti: GPUParticles3D = $Confetti
@onready var _music: AudioStreamPlayer = $Music
@onready var _singers: Array[AudioStreamPlayer] = [$SongLeft, $SongRight]
@onready var _street: AudioStreamPlayer = $Street
@onready var _lines: Array[Decal] = [$LineFar, $LineNear]


func _ready() -> void:
	_words = _hud.words
	_narrow = config
	for thing: Node in [$Sign, $SignArabic, $Moped] + $Crowd.get_children():
		_stood[thing as Node3D] = (thing as Node3D).position
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if luck == 0:
		rng.randomize()
	else:
		rng.seed = luck
	game = MassaMatch.new(config, rng)
	game.phase_changed.connect(_on_phase)
	game.kicked.connect(_on_kicked)
	game.dived.connect(func(p: MassaPlayer) -> void: _body(p).dive(p))
	game.saved.connect(_on_saved)
	game.bounced.connect(_on_bounced)
	game.scored.connect(_on_scored)
	game.went_out.connect(_on_out)
	game.tricked.connect(func(p: MassaPlayer) -> void: _body(p).trick(p))
	game.tackled.connect(_on_tackled)
	game.lifted.connect(func(p: MassaPlayer) -> void: _body(p).kick(p, game.ball, false))
	game.combo_grew.connect(_on_combo)
	_hud.stick_pixels = config.stick_pixels
	_hud.play_pressed.connect(start)
	_hud.again_pressed.connect(func() -> void: start(_each))
	_hud.back_pressed.connect(_go_to.bind(home))
	_hud.next_pressed.connect(_go_to.bind(next_round))
	_hud.pause_pressed.connect(_toggle_pause)
	_hud.shoot_down.connect(_begin_shot)
	_hud.shoot_up.connect(_end_shot)
	_hud.show_prize(config.prize_dirhams)
	_hud.pass_pressed.connect(func() -> void: _pass = true)
	_hud.trick_pressed.connect(func() -> void: _trick = true)
	for body: Footballer in _all:
		body.setup(config)
	(_street.stream as AudioStreamOggVorbis).loop = true
	_street.play()
	_start_songs()
	_skin.scale = Vector3.ONE * config.ball_radius * 2.0 * config.ball_scale
	_camera.fov = config.field_of_view
	_view_from = config.title_from
	_view_at = config.title_at
	_wait_for_players()


## Before the match they stand in the street, two against two.
func _wait_for_players() -> void:
	_ring.visible = false
	_ball.position = Vector3(0.0, config.ball_radius, 0.0)
	var places: Array[Vector2] = [Vector2(-1.1, 1.2), Vector2(-2.3, -0.6), Vector2(1.2, 0.9), Vector2(2.4, -0.8)]
	for i: int in _all.size():
		var p: MassaPlayer = MassaPlayer.new(i / 2, i % 2)
		p.place = places[i]
		p.facing = Vector2(-places[i].x * 0.35, 1.0).normalized()
		_all[i].put(p, game.ground_at(p.place.x))
	_place_camera(1.0)


func start(each: int) -> void:
	if game.phase != MassaMatch.Phase.WAITING and game.phase != MassaMatch.Phase.MATCH_OVER:
		return
	_each = each
	_open_street(each)
	_shoot = false
	_charging = false
	_pass = false
	_trick = false
	_confetti.emitting = false
	_bodies.clear()
	for i: int in _all.size():
		var plays: bool = i % 2 < each
		_all[i].visible = plays
		if plays:
			_bodies.append(_all[i])
	_hud.show_game(each)
	_set_songs(config.songs_db)
	EventBus.run_state_changed.emit(RunController.State.RUNNING)
	game.start(each)
	for i: int in _bodies.size():
		_bodies[i].put(game.players[i], game.ground_at(game.players[i].place.x))
	_ball.reset_physics_interpolation()


## Two against two play in a wider street.
func _open_street(each: int) -> void:
	config = _narrow.for_teams(each)
	game.play_on(config)
	var wide: bool = each > 1
	($Street3D as Node3D).visible = not wide
	($StreetWide as Node3D).visible = wide
	for thing: Node3D in _stood:
		thing.position = _narrow.widened(_stood[thing]) if wide else _stood[thing]
	for line: Decal in _lines:
		line.size.x = config.half_length * 2.0 - 0.2
	for body: Footballer in _all:
		body.setup(config)


func _body(p: MassaPlayer) -> Footballer:
	return _bodies[game.players.find(p)]


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause"):
		_toggle_pause()
	elif event.is_action_pressed(&"shoot"):
		if game.phase == MassaMatch.Phase.MATCH_OVER and game.phase_seconds() > 1.0:
			start(_each)
		_hud.press(MassaHud.Pad.SHOOT)
		_begin_shot()
	elif event.is_action_released(&"shoot"):
		_end_shot()
	elif event.is_action_pressed(&"pass_ball"):
		_pass = true
		_tell_one_touch()
		_hud.press(MassaHud.Pad.PASS)
	elif event.is_action_pressed(&"trick"):
		_trick = true
		_hud.press(MassaHud.Pad.TRICK)


## In front of the own garage, with the ball at the others, the same button is a dive.
func _begin_shot() -> void:
	if game.may_dive():
		game.dive(_lean())
		return
	_charging = game.phase == MassaMatch.Phase.PLAYING
	_charge = 0.0
	_hud.swipe = 0.0


func _end_shot() -> void:
	_shoot = _shoot or _charging
	_tell_one_touch()
	_charging = false


## While the shoot button is held at the ball, the arrows choose the curl. Without the ball they
## still move the player.
func _physics_process(delta: float) -> void:
	_slow_down(delta)
	var lean: Vector2 = _lean()
	var aims: bool = _charging or _shoot
	var curl: float = _curl(lean) if aims else 0.0
	if _charging:
		_charge = minf(_charge + delta / config.charge_seconds, config.charge_most)
		_charging = game.phase == MassaMatch.Phase.PLAYING
	game.aiming = aims
	step(delta, Vector2.ZERO if aims and game.owner == game.you else lean, _pass, _shoot, _charge, curl, _trick)
	_show_aim(curl)
	_pass = false
	_trick = false
	_shoot = false


## Time runs slower while a shot flies to the garage of the player.
func _slow_down(delta: float) -> void:
	var wanted: float = config.save_slow if game.shot_comes() else 1.0
	_slow = move_toward(_slow, wanted, delta / _slow * 6.0)
	Engine.time_scale = _slow


func _exit_tree() -> void:
	Engine.time_scale = 1.0


## The rule of the road, said when it is about to be broken.
func _tell_one_touch() -> void:
	if game.phase == MassaMatch.Phase.PLAYING and game.used_touch(game.you) and game.in_reach(game.you) and _rule_told <= 0.0:
		_rule_told = 5.0
		_hud.toast(_words.massa_one_touch, MassaHud.LOSS_COLOR)


func _curl(lean: Vector2) -> float:
	if absf(_hud.swipe) > 0.3:
		return _hud.swipe
	return lean.y if absf(lean.y) > 0.4 else 0.0


## The dotted way of the ball and the bar over the head.
func _show_aim(curl: float) -> void:
	var me: Vector3 = Vector3(game.you.place.x, 0.0, game.you.place.y) if game.you != null else Vector3.ZERO
	_hud.show_charge(_charging, _camera.unproject_position(me + Vector3.UP * 2.35), _charge, config.charge_too_much, config.charge_most, game.shot_power(game.you) if _charging else 0.0)
	var shown: bool = _charging and (game.owner == null or game.owner == game.you) and me.distance_to(Vector3(game.ball.x, 0.0, game.ball.z)) < config.aim_from
	var way: PackedVector3Array = game.preview(_charge, curl) if shown else PackedVector3Array()
	for i: int in _dots.size():
		var dot: Node3D = _dots[i]
		dot.visible = shown
		if shown:
			dot.position = way[roundi(float(i + 1) / _dots.size() * (way.size() - 1))]


## One step of the round, with the wishes of the player. Tests call this directly.
func step(delta: float, lean: Vector2, pass_pressed: bool, shoot_pressed: bool, charge: float = 1.0, curl: float = 0.0, trick: bool = false) -> void:
	_time += delta
	_weak_told -= delta
	_rule_told -= delta
	game.tick(delta, lean, pass_pressed, shoot_pressed, charge, curl, trick)
	if game.phase != MassaMatch.Phase.WAITING:
		_show_players(delta)
		_show_ball(delta)
	_place_camera(1.0 - exp(-delta / config.view_seconds))


func _lean() -> Vector2:
	var lean: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	var stick: Vector2 = Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if stick.length() > 0.25:
		lean += stick
	return (lean + _hud.stick).limit_length(1.0)


func _show_players(delta: float) -> void:
	var plays: bool = game.phase == MassaMatch.Phase.PLAYING
	for i: int in _bodies.size():
		var p: MassaPlayer = game.players[i]
		if plays or _walks():
			var ball_away: bool = (game.ball.x - p.place.x) * p.attack() > 1.6
			_bodies[i].follow(p, game.stands_at(p.place.x), plays and ball_away and game.keeps(p), delta)
	_ring.visible = plays or _walks()
	_hud.show_ball_is_yours(game.owner == game.you or game.holder == game.you or game.lifts(game.you))
	_hud.show_dive(game.danger())
	var friend: MassaPlayer = game.pass_goes_to()
	_hud.show_pass_way(friend != null, _camera.unproject_position(_body(friend).position + Vector3.UP * 2.05) if friend != null else Vector2.ZERO)
	var shooter: MassaPlayer = game.owner
	_alarm.visible = plays and shooter != null and shooter.wind_left > 0.0
	if _alarm.visible:
		_alarm.position = Vector3(shooter.place.x, game.stands_at(shooter.place.x) + 2.05 + 0.06 * sin(_time * 22.0), shooter.place.y)
	var me: Footballer = _body(game.you)
	var power: float = game.shot_power(game.you) if plays else 0.0
	var ready: bool = plays and game.may_kick(game.you) and game.in_reach(game.you)
	_ring.position = Vector3(game.you.place.x, game.ground_at(game.you.place.x) + 0.02, game.you.place.y)
	_arrow.position.y = 2.02 + 0.05 * sin(_time * 6.0) + me.position.y
	(_ring.material_override as StandardMaterial3D).albedo_color = MassaHud.power_color(power) if ready else (Color(0.9, 0.25, 0.2, 0.55) if game.used_touch(game.you) else Color(1.0, 1.0, 1.0, 0.75))


## Everybody goes to a place before a kick-off or a touch.
func _walks() -> bool:
	return game.phase == MassaMatch.Phase.KICKOFF or game.phase == MassaMatch.Phase.TOUCH


## The ball turns as it rolls.
func _show_ball(delta: float) -> void:
	var at: Vector3 = game.ball
	if _walks():
		# The children throw it back.
		var t: float = clampf(game.phase_seconds() / (config.kickoff_seconds if game.phase == MassaMatch.Phase.KICKOFF else config.touch_seconds), 0.0, 1.0)
		at = _ball_from.lerp(game.ball, t) + Vector3.UP * sin(t * PI) * 1.1 * minf(1.0, _ball_from.distance_to(game.ball))
	else:
		_ball_from = at
	var moved: Vector3 = at - _ball.position
	moved.y = 0.0
	if moved.length() > 0.0005:
		_skin.basis = (Basis(Vector3.UP.cross(moved).normalized(), moved.length() / config.ball_radius) * _skin.basis).orthonormalized().scaled(Vector3.ONE * config.ball_radius * 2.0 * config.ball_scale)
	_ball.position = at
	var flies: bool = game.phase == MassaMatch.Phase.PLAYING and game.owner == null and game.ball_speed.length() > config.trail_from
	_flames.emitting = game.fire and game.phase != MassaMatch.Phase.KICKOFF
	_trail.emitting = flies and not game.fire
	var ground: float = game.ground_at(at.x)
	_shade.position = Vector3(at.x, ground + 0.012, at.z)
	_shade.scale = Vector3.ONE * clampf(1.15 - (at.y - ground) * 0.25, 0.5, 1.0)


func _on_phase(phase: MassaMatch.Phase) -> void:
	match phase:
		MassaMatch.Phase.KICKOFF:
			_hud.show_goals(game.goals)
			if game.goals[0] + game.goals[1] == 0:
				_ball_from = game.ball
				_hud.toast(_words.massa_go)
			elif maxi(game.goals[0], game.goals[1]) == config.goals_to_win - 1:
				_hud.toast(_words.massa_last)
		MassaMatch.Phase.MATCH_OVER:
			_finish()


## The name of the move and the count, for the combos of the player.
func _on_combo(team: int, count: int, move: MassaMatch.Move) -> void:
	_crowd.excite(0.3 * count)
	if team == 0:
		var line: String = [_words.massa_move_step, _words.massa_move_lift, _words.massa_move_volley, _words.massa_move_one_two, _words.massa_move_rebound, _words.massa_move_steal][move]
		_hud.show_combo(line, count, config.fire_from)


func _on_kicked(p: MassaPlayer, what: MassaPlayer.Want) -> void:
	_body(p).kick(p, game.ball, what == MassaPlayer.Want.SHOOT)
	if game.fire:
		_shake = 0.6
		_puff(game.ball)
		_hud.toast(_words.massa_fire, MassaHud.GOLD_COLOR if p.team == 0 else MassaHud.LOSS_COLOR)
	if p == game.you and what == MassaPlayer.Want.SHOOT and game.shot_power(p) < config.weak_told and _weak_told <= 0.0:
		_weak_told = 6.0
		_hud.toast(_words.massa_weak, MassaHud.LOSS_COLOR)


func _on_saved(p: MassaPlayer, _kept: bool) -> void:
	_crowd.excite(1.2)
	_hud.toast(_words.massa_you_saved if p.team == 0 else _words.massa_saved, MassaHud.GAIN_COLOR if p.team == 0 else MassaHud.CREAM)


func _on_out(team: int, place: Vector3) -> void:
	_ball_from = place
	_crowd.excite(0.6)
	_hud.toast(_words.massa_touch_yours if team == 0 else _words.massa_touch, MassaHud.GAIN_COLOR if team == 0 else MassaHud.CREAM)


func _on_tackled(p: MassaPlayer, from: MassaPlayer, taken: bool) -> void:
	_body(p).tackle(p, game.ball)
	if taken:
		_puff(game.ball)
		if p == game.you or from == game.you:
			_shake = 0.4


func _on_bounced(place: Vector3, strength: float) -> void:
	if strength > 0.7:
		_puff(place)


func _puff(place: Vector3) -> void:
	_dust.global_position = place
	_dust.restart()


func _on_scored(team: int, place: Vector3) -> void:
	_shake = 1.0
	_puff(place)
	_crowd.excite(3.0)
	_hud.show_goals(game.goals)
	_hud.toast(_words.massa_goal if team == 0 else _words.massa_conceded, MassaHud.GOLD_COLOR if team == 0 else MassaHud.LOSS_COLOR)
	for i: int in _bodies.size():
		_bodies[i].feel(&"cheer" if game.players[i].team == team else &"grief")


func _finish() -> void:
	var won: bool = game.winner == 0
	var place: Vector3 = Vector3(-0.4, 0.0, 1.4)
	for i: int in _bodies.size():
		var p: MassaPlayer = game.players[i]
		if p.team == 0:
			p.place = Vector2(place.x - 1.0 * p.number, place.z - 0.5 * p.number)
		else:
			p.place = Vector2(-2.2 + 1.1 * p.number, -2.6)
		p.facing = Vector2(0.25, 1.0).normalized()
		_bodies[i].put(p, game.ground_at(p.place.x))
		_bodies[i].feel(&"cheer" if (p.team == 0) == won else &"grief")
	_ring.visible = false
	_alarm.visible = false
	_view_from = place + config.end_from + Vector3(0.6, 0.3, 1.6)
	_view_at = place + config.end_at
	_camera.reset_physics_interpolation()
	_hud.show_end(_words.massa_won_title if won else _words.massa_lost_title, _words.massa_won if won else _words.massa_lost, won)
	_set_songs(config.songs_title_db)
	_crowd.excite(3.0)
	if won:
		Wallet.add(config.prize_dirhams)
		_confetti.global_position = place + Vector3(0.0, 3.0, 0.2)
		_confetti.restart()
	EventBus.run_state_changed.emit(RunController.State.WIN if won else RunController.State.GAME_OVER)


func _place_camera(share: float) -> void:
	var from: Vector3 = config.view_from
	var at: Vector3 = config.view_at
	match game.phase:
		MassaMatch.Phase.WAITING:
			from = config.title_from + Vector3(sin(_time * 0.15) * 0.35, 0.0, 0.0)
			at = config.title_at + Vector3(sin(_time * 0.15 + 0.8) * 0.5, 0.0, 0.0)
		MassaMatch.Phase.MATCH_OVER:
			from = Vector3(-0.4, 0.0, 1.4) + config.end_from
			at = Vector3(-0.4, 0.0, 1.4) + config.end_at
		_:
			var follow: Vector3 = Vector3(game.ball.x * config.view_follow.x, 0.0, game.ball.z * config.view_follow.y)
			from += follow
			at += follow * 1.6
	_view_from = _view_from.lerp(from, share)
	_view_at = _view_at.lerp(at, share)
	_shake = move_toward(_shake, 0.0, 0.05)
	var jolt: Vector3 = Vector3(sin(_time * 71.0), cos(_time * 83.0), 0.0) * _shake * config.shake
	_camera.look_at_from_position(_view_from + jolt, _view_at + jolt)


## Two buses do the sides: SongLeft is only heard on the left, SongRight only on the right.
func _start_songs() -> void:
	_music.stream = OptionalMusic.find(music)
	_music.volume_db = -50.0
	var both: bool = songs.size() == 2 and ResourceLoader.exists(songs[0]) and ResourceLoader.exists(songs[1])
	if not both and _music.stream != null:
		_music.play()
	for i: int in (2 if both else 0):
		var song: AudioStream = load(songs[i])
		song.set("loop", true)
		_singers[i].stream = song
		_singers[i].volume_db = -50.0
		_singers[i].play()
	_set_songs(config.songs_title_db)


func _set_songs(volume: float) -> void:
	for singer: AudioStreamPlayer in [_music, _singers[0], _singers[1]]:
		create_tween().tween_property(singer, "volume_db", volume, config.songs_seconds)


func _toggle_pause() -> void:
	if game.phase == MassaMatch.Phase.WAITING or game.phase == MassaMatch.Phase.MATCH_OVER:
		return
	get_tree().paused = not get_tree().paused
	_hud.show_pause(get_tree().paused)


func _go_to(place: String) -> void:
	_hud.close_curtain().tween_callback(func() -> void: get_tree().change_scene_to_file(place))
