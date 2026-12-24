class_name DifficultyConfig
extends Resource
## What an easy and a hard game change. Each game keeps its own numbers for the normal level; here
## stands by how much some of them are multiplied: "MassaConfig" -> { "rival_speed": 1.03 }.

@export var easy: Dictionary[String, Dictionary] = {}
@export var hard: Dictionary[String, Dictionary] = {}
