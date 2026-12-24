extends Node
## Autoload: what the player chose in the menu, kept on the disk. A game asks `tuned` for its
## numbers before it begins, so a new level counts from the next start. The volumes count at once:
## they belong to the audio buses "Music" and "Ambience", through which every scene plays.

enum Level { EASY, NORMAL, HARD }

const SAVED: String = "user://settings.cfg"

var level: Level = Level.NORMAL
## Shares of the full volume, from 0 to 1.
var music: float = 0.0:
	set(share):
		music = clampf(share, 0.0, 1.0)
		_set_bus(&"Music", music, _sound.music_full_db)
var crowd: float = 0.0:
	set(share):
		crowd = clampf(share, 0.0, 1.0)
		_set_bus(&"Ambience", crowd, _sound.crowd_full_db)
## Tests and tools run without a window: they never read or write the choice of the player.
var keeps: bool = DisplayServer.get_name() != "headless"

var _changes: DifficultyConfig = preload("res://data/difficulty.tres")
var _sound: SoundConfig = preload("res://data/sound.tres")


func _ready() -> void:
	music = _sound.music
	crowd = _sound.crowd
	var saved: ConfigFile = ConfigFile.new()
	if keeps and saved.load(SAVED) == OK:
		level = clampi(saved.get_value("game", "level", Level.NORMAL), Level.EASY, Level.HARD) as Level
		music = saved.get_value("sound", "music", music)
		crowd = saved.get_value("sound", "crowd", crowd)


func choose(new_level: Level) -> void:
	level = new_level
	save()


func save() -> void:
	if not keeps:
		return
	var saved: ConfigFile = ConfigFile.new()
	saved.set_value("game", "level", level)
	saved.set_value("sound", "music", music)
	saved.set_value("sound", "crowd", crowd)
	saved.save(SAVED)


func _set_bus(bus: StringName, share: float, full_db: float) -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index(bus), linear_to_db(maxf(share, 0.0001)) + full_db)


## The numbers of a game for the chosen level. The normal ones are given back as they are.
func tuned(config: Resource) -> Resource:
	if level == Level.NORMAL:
		return config
	var changes: Dictionary[String, Dictionary] = _changes.easy if level == Level.EASY else _changes.hard
	var kind: String = (config.get_script() as Script).get_global_name()
	var own: Resource = config.duplicate()
	for number: String in changes.get(kind, {}):
		own.set(number, _times(config.get(number), changes[kind][number]))
	return own


static func _times(value: Variant, share: float) -> Variant:
	if value is Array:
		var all: Array = (value as Array).duplicate()
		for i: int in all.size():
			all[i] = _times(all[i], share)
		return all
	if value is int:
		return roundi(value * share)
	return value * share
