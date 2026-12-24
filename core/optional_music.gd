class_name OptionalMusic
extends RefCounted
## Two songs have no cleared rights: they stay on the computer of the owner and are not in the
## public repository. The game asks here for them, and is silent when they are missing.


## The song, or null.
static func find(path: String) -> AudioStream:
	return load(path) if ResourceLoader.exists(path) else null
