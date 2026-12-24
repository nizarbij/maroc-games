class_name ShotGauge
extends Control
## A small bar: how long the shoot button has been held. The end is red: over the garage.

const BACK: Color = Color(0.08, 0.05, 0.04, 0.75)
const TOO_MUCH: Color = Color(0.9, 0.2, 0.14)
const FULL: Color = Color(1.0, 0.96, 0.87)

var _charge: float = 0.0
var _too_much: float = 1.35
var _most: float = 1.8
var _color: Color = Color.WHITE


func show_charge(charge: float, too_much: float, most: float, color: Color) -> void:
	_charge = charge
	_too_much = too_much
	_most = most
	_color = color
	queue_redraw()


func _draw() -> void:
	var inside: Rect2 = Rect2(Vector2.ZERO, size).grow(-3.0)
	draw_rect(Rect2(Vector2.ZERO, size), BACK)
	var red_from: float = inside.size.x * _too_much / _most
	draw_rect(Rect2(inside.position + Vector2(red_from, 0.0), Vector2(inside.size.x - red_from, inside.size.y)), Color(TOO_MUCH, 0.55))
	var filled: float = inside.size.x * clampf(_charge / _most, 0.0, 1.0)
	draw_rect(Rect2(inside.position, Vector2(filled, inside.size.y)), _color if _charge <= _too_much else TOO_MUCH)
	var full: float = inside.position.x + inside.size.x / _most
	draw_line(Vector2(full, 0.0), Vector2(full, size.y), FULL, 2.0)
