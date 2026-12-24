class_name SoundConfig
extends Resource
## How loud the music and the people are before the player touches anything, and at full volume.
## The player changes the two shares on the page of the sound in the menu.

## From 0 (silent) to 1 (full).
@export_range(0.0, 1.0, 0.05) var music: float = 0.8
@export_range(0.0, 1.0, 0.05) var crowd: float = 0.3
## Decibels added to everything on the bus when its share is 1.
@export var music_full_db: float = 6.0
@export var crowd_full_db: float = 0.0
