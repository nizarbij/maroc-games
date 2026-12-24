class_name StreetSounds
extends Node
## Everything heard in a run: the street, the voices in Darija, the instruments. Listens to
## the EventBus, so no other script plays a sound except the horn and the babouches.
## The owner wants the music alone: every other sound goes to the "Effects" bus (an audio
## channel of the mixer), which is muted in default_bus_layout.tres.

@export_group("Street")
## A long recording of the real place, played in a loop.
@export var ambience: AudioStream
@export var ambience_db: float = -9.0

@export_group("Music")
## Andalusian music of Fes, a little louder on the title screen.
@export_file("*.ogg") var music: String
@export var music_db: float = -6.0
@export var music_title_db: float = -3.0
## Qraqeb, the iron castanets of the Gnawa. They join in while the Baraka burns.
@export var castanets: AudioStream
@export var castanets_db: float = -9.0

@export_group("Voices")
## The recording of each written line.
@export var speech: SpeechBook
@export var speech_db: float = 1.0
@export var announcer_db: float = -4.0

@export_group("Bumps")
@export var person: Array[AudioStream]
@export var thing: Array[AudioStream]
@export var vehicle: Array[AudioStream]
@export var bump_db: float = -3.0

@export_group("Good moves")
@export var corrected: Array[AudioStream]
## The clink of 1 dirham, then of 5 and of 10.
@export var coins: Array[AudioStream]
@export var coin_db: float = -9.0
## In a line of coins, each one sounds higher by these semitones. The notes fit the music.
@export var coin_steps: Array[float] = [0.0, 2.0, 5.0, 7.0]
@export var near_miss: AudioStream
@export var served: AudioStream
@export var baraka: AudioStream
@export var found: AudioStream

@export_group("Events")
@export var start: AudioStream
@export var warning: AudioStream
@export var lost: AudioStream
@export var won: AudioStream

## Several short sounds may overlap.
const PLAYERS: int = 8
const COIN_PLAYERS: int = 6

var _players: Array[AudioStreamPlayer] = []
var _voices: Array[AudioStreamPlayer3D] = []
var _announcer: AudioStreamPlayer
var _music: AudioStreamPlayer
var _castanets: AudioStreamPlayer
var _coin_players: Array[AudioStreamPlayer] = []
var _next: int = 0
var _next_coin: int = 0
var _next_voice: int = 0
var _coin_row: int = 0
var _coin_left: float = 0.0
var _burning: bool = false


func _ready() -> void:
	for i: int in PLAYERS:
		_players.append(_new_player(null, 0.0))
	for i: int in COIN_PLAYERS:
		var player: AudioStreamPlayer = _new_player(null, coin_db)
		player.bus = &"Coins"
		_coin_players.append(player)
	for i: int in 4:
		var voice: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
		voice.unit_size = 11.0
		voice.max_db = 4.0
		voice.bus = &"Effects"
		add_child(voice)
		_voices.append(voice)
	_announcer = _new_player(null, announcer_db)
	if ambience != null:
		_loop(ambience, ambience_db).bus = &"Ambience"
	var song: AudioStream = OptionalMusic.find(music)
	if song != null:
		_music = _loop(song, music_title_db)
		_music.bus = &"Music"
	if castanets != null:
		_castanets = _loop(castanets, -60.0)
	EventBus.player_bumped.connect(_on_bumped)
	EventBus.habit_corrected.connect(func(_target: Obstacle) -> void: _play_one(corrected, -4.0))
	EventBus.coin_taken.connect(_on_coin)
	EventBus.babouche_found.connect(func() -> void: _play(found, -4.0))
	EventBus.near_missed.connect(func(_target: Obstacle) -> void: _play(near_miss, -9.0, randf_range(1.0, 1.15)))
	EventBus.errand_done.connect(func(_words: String, _seconds: int) -> void: _play(served, -6.0))
	EventBus.warned.connect(_on_warned)
	EventBus.announced.connect(_on_announced)
	EventBus.run_state_changed.connect(_on_state_changed)
	EventBus.baraka_changed.connect(_on_baraka)
	EventBus.spoke.connect(_on_spoke)


func _new_player(stream: AudioStream, volume: float) -> AudioStreamPlayer:
	var player: AudioStreamPlayer = AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = volume
	player.bus = &"Effects"
	add_child(player)
	return player


func _loop(stream: AudioStream, volume: float) -> AudioStreamPlayer:
	var player: AudioStreamPlayer = _new_player(stream, volume)
	if stream is AudioStreamOggVorbis:
		(stream as AudioStreamOggVorbis).loop = true
	else:
		player.finished.connect(player.play)
	player.play()
	return player


func _on_state_changed(state: RunController.State) -> void:
	match state:
		RunController.State.RUNNING:
			_play(start, -5.0)
			_fade(_music, music_db)
		RunController.State.GAME_OVER:
			_play(lost, -4.0)
			_fade(_music, music_title_db)
		RunController.State.WIN:
			_play(won, -3.0)
			_fade(_music, music_title_db)


func _fade(player: AudioStreamPlayer, volume: float) -> void:
	if player != null:
		create_tween().tween_property(player, "volume_db", volume, 0.6)


func _process(delta: float) -> void:
	_coin_left -= delta


func _on_bumped(target: Obstacle) -> void:
	match target.touched:
		Obstacle.Touched.PERSON:
			_play_one(person, bump_db)
		Obstacle.Touched.THING:
			_play_one(thing, bump_db)
		Obstacle.Touched.VEHICLE:
			_play_one(vehicle, bump_db)


## A soft "cash in" that fades away. It has its own bus, which is not muted, and its own players,
## so that a coin never cuts the fade of the one before.
func _on_coin(dirhams: int) -> void:
	_coin_row = _coin_row + 1 if _coin_left > 0.0 else 0
	_coin_left = 0.7
	if coins.is_empty():
		return
	var kind: int = 0 if dirhams < 5 else (1 if dirhams < 10 else 2)
	var player: AudioStreamPlayer = _coin_players[_next_coin]
	_next_coin = (_next_coin + 1) % _coin_players.size()
	player.stream = coins[mini(kind, coins.size() - 1)]
	player.pitch_scale = 1.0
	if kind == 0 and not coin_steps.is_empty():
		player.pitch_scale = pow(2.0, coin_steps[mini(_coin_row, coin_steps.size() - 1)] / 12.0)
	player.play()


func _on_baraka(_share: float, burning: bool) -> void:
	if burning == _burning:
		return
	_burning = burning
	_fade(_castanets, castanets_db if burning else -60.0)
	if burning:
		_play(baraka, -4.0)


func _on_warned(_lane_x: float, words: String) -> void:
	_play(warning, -4.0)
	_on_announced(words, true)


func _on_announced(line: String, urgent: bool) -> void:
	if speech == null or (_announcer.playing and not urgent):
		return
	var stream: AudioStream = speech.voice_of(line)
	if stream != null:
		_announcer.stream = stream
		_announcer.play()


func _on_spoke(actor: StreetActor, line: String) -> void:
	_speak(actor, actor.voice, 0.0)
	if speech != null:
		_speak(actor, speech.voice_of(line), speech_db)


func _speak(actor: StreetActor, stream: AudioStream, volume: float) -> void:
	if stream == null:
		return
	var voice: AudioStreamPlayer3D = _voices[_next_voice]
	_next_voice = (_next_voice + 1) % _voices.size()
	voice.stream = stream
	voice.global_position = actor.global_position
	voice.volume_db = volume
	voice.pitch_scale = randf_range(0.96, 1.04)
	voice.play()


func _play_one(streams: Array[AudioStream], volume: float) -> void:
	if not streams.is_empty():
		_play(streams.pick_random(), volume, randf_range(0.94, 1.06))


func _play(stream: AudioStream, volume: float, pitch: float = 1.0) -> void:
	if stream == null:
		return
	var player: AudioStreamPlayer = _players[_next]
	_next = (_next + 1) % _players.size()
	player.stream = stream
	player.volume_db = volume
	player.pitch_scale = pitch
	player.play()
