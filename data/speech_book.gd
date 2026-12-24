class_name SpeechBook
extends Resource
## The recording that goes with each written line. Whatever is shown can also be heard.

@export var voices: Dictionary[String, AudioStream] = {}


func voice_of(line: String) -> AudioStream:
	return voices.get(line)
