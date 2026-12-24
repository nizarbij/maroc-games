class_name ScoreConfig
extends Resource
## The points of a run. At zero, the run is lost.

@export var start_score: int = 100
## Points lost each time the player bumps into something.
@export var hit_penalty: int = 35
## With many points a bump costs this share of them instead, so it always matters.
@export_range(0.0, 1.0) var hit_share: float = 0.25
## Points won when a babouche or the horn clears the way.
@export var corrected_bonus: int = 15
@export var near_miss_bonus: int = 10
@export var coin_bonus: int = 2

@export_group("Combo")
## Every good move in a row multiplies the next one, up to this.
@export_range(1, 10) var best_combo: int = 5
## Good moves needed for the next step.
@export_range(1, 10) var moves_per_step: int = 2

@export_group("Baraka")
## What each good move adds. At 1 the Special button starts the Baraka.
@export var baraka_corrected: float = 0.10
@export var baraka_near_miss: float = 0.08
@export var baraka_coin: float = 0.015
@export var baraka_stop: float = 0.2
## Everybody makes way by themselves for this long.
@export var baraka_seconds: float = 6.0
@export var baraka_reach: float = 16.0
## Coins are taken from this many times further away.
@export var baraka_magnet: float = 3.0

@export_group("Run")
## One point every so many metres of new street.
@export var metres_per_point: float = 10.0
## Ignores the start button for a moment after losing, so nobody restarts by accident.
@export var restart_delay: float = 0.7
