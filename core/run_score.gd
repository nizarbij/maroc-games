class_name RunScore
extends RefCounted
## Counts points, the combo and the Baraka. Pure logic, so tests can check it without a scene.

signal changed(value: int, change: int)
signal combo_changed(combo: int)
signal baraka_changed(share: float, burning: bool)
signal purse_changed(dirhams: int, change: int)
signal lost

var value: int = 0
## Dirhams picked up during this run.
var purse: int = 0
var combo: int = 1
## From 0 to 1. Full, it waits for the Special button.
var baraka: float = 0.0
var burning: bool = false

var _config: ScoreConfig
var _metres_paid: float = 0.0
var _moves: int = 0


func _init(config: ScoreConfig) -> void:
	_config = config
	reset()


func reset() -> void:
	value = _config.start_score
	purse = 0
	purse_changed.emit(purse, 0)
	_metres_paid = 0.0
	_moves = 0
	baraka = 0.0
	burning = false
	_set_combo(1)
	changed.emit(value, 0)
	baraka_changed.emit(baraka, burning)


## Only new metres count: being pushed back and running again earns nothing.
func reached(distance: float) -> void:
	while distance - _metres_paid >= _config.metres_per_point:
		_metres_paid += _config.metres_per_point
		_add(1)


func hit() -> void:
	_moves = 0
	_set_combo(1)
	_add(-maxi(_config.hit_penalty, roundi(value * _config.hit_share)))
	if value == 0:
		lost.emit()


func corrected() -> void:
	_good_move(_config.corrected_bonus, _config.baraka_corrected)


func near_missed() -> void:
	_good_move(_config.near_miss_bonus, _config.baraka_near_miss)


## Coins fill the Baraka, but they do not raise the combo.
func coin(dirhams: int = 1) -> void:
	purse += dirhams
	purse_changed.emit(purse, dirhams)
	_add(_config.coin_bonus * dirhams * combo)
	_fill(_config.baraka_coin)


func delivered(points: int) -> void:
	_add(points * combo)
	_fill(_config.baraka_stop)


## Lights the Baraka when it is full. Returns false otherwise.
func light_baraka() -> bool:
	if baraka < 1.0 or burning:
		return false
	burning = true
	baraka_changed.emit(baraka, burning)
	return true


func tick(delta: float) -> void:
	if not burning:
		return
	baraka = maxf(0.0, baraka - delta / _config.baraka_seconds)
	burning = baraka > 0.0
	baraka_changed.emit(baraka, burning)


func _good_move(points: int, share: float) -> void:
	_add(points * combo)
	_moves += 1
	_set_combo(mini(_config.best_combo, 1 + floori(float(_moves) / _config.moves_per_step)))
	_fill(share)


func _fill(share: float) -> void:
	if burning or baraka >= 1.0:
		return
	baraka = minf(1.0, baraka + share)
	baraka_changed.emit(baraka, burning)


func _set_combo(wanted: int) -> void:
	if wanted != combo:
		combo = wanted
		combo_changed.emit(combo)


func _add(points: int) -> void:
	var before: int = value
	value = maxi(0, value + points)
	changed.emit(value, value - before)
