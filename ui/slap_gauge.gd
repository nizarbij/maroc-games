class_name SlapGauge
extends Control
## The force of the slap. The green part turns something over: less and it falls back, more and it
## goes round completely. Orange: the right force, but place, hand and sweep are not good enough.

const BACK: Color = Color(0.08, 0.05, 0.04, 0.82)
const GOOD: Color = Color(0.22, 0.80, 0.34)
const NOT_YET: Color = Color(1.0, 0.55, 0.12, 0.85)
const TOO_MUCH: Color = Color(0.86, 0.18, 0.12, 0.75)
const LINE: Color = Color(1.0, 0.96, 0.87)

var _force: float = 0.0
var _good: Vector2 = Vector2.ZERO
var _works: bool = false


func show_force(force: float, good: Vector2, works: bool) -> void:
	_works = works
	_force = force
	_good = good
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), BACK)
	var inside: Rect2 = Rect2(Vector2.ZERO, size).grow(-4.0)
	if _good.y > _good.x:
		draw_rect(_part(inside, _good.y, 1.0), TOO_MUCH)
		draw_rect(_part(inside, _good.x, _good.y), GOOD if _works else NOT_YET)
	var y: float = inside.end.y - inside.size.y * _force
	draw_rect(Rect2(inside.position.x, y, inside.size.x, inside.end.y - y), Color(LINE, 0.28))
	draw_rect(Rect2(-5.0, y - 3.0, size.x + 10.0, 6.0), LINE)


static func _part(inside: Rect2, from: float, to: float) -> Rect2:
	return Rect2(inside.position.x, inside.end.y - inside.size.y * to, inside.size.x, inside.size.y * (to - from))
