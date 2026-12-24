class_name TopSounds
extends Node
## Everything heard on the roof: the music, the medina far below, the whirr of each top, the
## knocks of the wood, and the voices in Darija. All but the music goes to the muted
## "Effects" bus, see StreetSounds.

@export var speech: SpeechBook
@export_group("Loops")
@export_file("*.ogg") var music: String
@export var music_db: float = -6.0
@export var music_title_db: float = -3.0
@export var ambience: AudioStream
@export var ambience_db: float = -19.0
@export var whirr: AudioStreamWAV
@export var whirr_db: float = -9.0
## Height of the whirr when the top falls, and at full speed.
@export var whirr_low: float = 0.55
@export var whirr_high: float = 1.35
@export_group("Tops")
@export var knocks: Array[AudioStream]
@export var string_pulled: AudioStream
@export var fall: AudioStream
@export var smash: AudioStream
@export var wind_turn: AudioStream
@export_group("Events")
@export var start: AudioStream
@export var game_won: AudioStream
@export var won: AudioStream
@export var lost: AudioStream

const PLAYERS: int = 8

var _players: Array[AudioStreamPlayer] = []
var _next: int = 0
var _voice: AudioStreamPlayer
var _music: AudioStreamPlayer
var _whirrs: Array[AudioStreamPlayer] = []


func _ready() -> void:
	for i: int in PLAYERS:
		_players.append(_new_player(null, 0.0))
	_voice = _new_player(null, -2.0)
	var song: AudioStream = OptionalMusic.find(music)
	if song != null:
		_music = _loop(song, music_title_db)
		_music.bus = &"Music"
	_loop(ambience, ambience_db)
	whirr.loop_mode = AudioStreamWAV.LOOP_FORWARD
	whirr.loop_end = roundi(whirr.get_length() * whirr.mix_rate)
	for i: int in 2:
		_whirrs.append(_new_player(whirr, -60.0))


func _new_player(stream: AudioStream, volume: float) -> AudioStreamPlayer:
	var player: AudioStreamPlayer = AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = volume
	player.bus = &"Effects"
	add_child(player)
	return player


func _loop(stream: AudioStream, volume: float) -> AudioStreamPlayer:
	(stream as AudioStreamOggVorbis).loop = true
	var player: AudioStreamPlayer = _new_player(stream, volume)
	player.play()
	return player


func play(stream: AudioStream, volume: float = -4.0, pitch: float = 1.0) -> void:
	var player: AudioStreamPlayer = _players[_next]
	_next = (_next + 1) % _players.size()
	player.stream = stream
	player.volume_db = volume
	player.pitch_scale = pitch
	player.play()


## Says a written line. A calm one does not cut somebody else.
func speak(line: String, urgent: bool = true) -> void:
	var stream: AudioStream = speech.voice_of(line)
	if stream != null and (urgent or not _voice.playing):
		_voice.stream = stream
		_voice.play()


func set_music(playing: bool) -> void:
	if _music != null:
		create_tween().tween_property(_music, "volume_db", music_db if playing else music_title_db, 0.6)


## `spin` from 0 to 1. A fallen top is silent.
func turn(which: int, spin: float) -> void:
	var player: AudioStreamPlayer = _whirrs[which]
	if spin <= 0.0:
		player.stop()
		return
	if not player.playing:
		player.play(which * 0.7)
	player.pitch_scale = lerpf(whirr_low, whirr_high, sqrt(spin)) * (1.0 + 0.06 * which)
	player.volume_db = whirr_db - 7.0 * (1.0 - spin)


func knock(strength: float) -> void:
	play(knocks.pick_random(), lerpf(-10.0, 0.0, clampf(strength / 1.6, 0.0, 1.0)), randf_range(0.93, 1.08))
