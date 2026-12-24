class_name SongList
extends Resource
## Songs the player can choose from. tools/audio/cut_songs.py writes the list.

## The names, as they are shown.
@export var titles: PackedStringArray
@export_file("*.mp3") var files: PackedStringArray
## Decibels added to each song, so that they are all equally loud.
@export var gains: PackedFloat32Array
## Decibels of all the songs together.
@export var volume_db: float = -5.0
