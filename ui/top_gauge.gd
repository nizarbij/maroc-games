class_name TopGauge
extends Control
## The bar under the hand: first how much string is wound, then the needle of the pull. The
## golden part is where to let go, or where to press.

enum Shows { STRING, PULL }

const BACK: Color = Color(0.12, 0.07, 0.05, 0.85)
const EDGE: Color = Color(0.9, 0.67, 0.28)
const GOLD: Color = Color(1.0, 0.78, 0.22)
const STRING: Color = Color(0.93, 0.89, 0.80)
const DANGER: Color = Color(0.78, 0.18, 0.10)
const NEEDLE: Color = Color(1.0, 0.98, 0.92)

var shows: Shows = Shows.STRING
## The golden part, from 0 to 1 along the bar.
var gold_from: float = 0.0
var gold_to: float = 1.0
var value: float = 0.0


func show_value(what: Shows, at: float, from: float, to: float) -> void:
	shows = what
	value = at
	gold_from = from
	gold_to = to
	queue_redraw()


func _draw() -> void:
	var bar: Rect2 = Rect2(Vector2.ZERO, size).grow(-5.0)
	draw_style_box(_box(BACK, EDGE, 4), Rect2(Vector2.ZERO, size))
	var gold: Rect2 = Rect2(bar.position.x + bar.size.x * gold_from, bar.position.y, bar.size.x * (gold_to - gold_from), bar.size.y)
	if shows == Shows.STRING:
		draw_rect(Rect2(bar.position.x + bar.size.x * gold_to, bar.position.y, bar.size.x * (1.0 - gold_to), bar.size.y), DANGER)
		draw_rect(gold, Color(GOLD, 0.45))
		var right: float = bar.size.x * clampf(value, 0.0, 1.0)
		var inside: bool = value >= gold_from and value <= gold_to
		draw_rect(Rect2(bar.position, Vector2(right, bar.size.y)), GOLD if inside else STRING)
		# The turns of the string.
		var x: float = 10.0
		while x < right:
			draw_line(bar.position + Vector2(x, 0.0), bar.position + Vector2(x - 8.0, bar.size.y), Color(0.45, 0.33, 0.2, 0.55), 2.5, true)
			x += 13.0
		draw_rect(gold, GOLD, false, 3.0)
		return
	for i: int in 24:
		var from: float = i / 24.0
		var good: float = 1.0 - absf(from + 1.0 / 48.0 - 0.5) * 2.0
		draw_rect(Rect2(bar.position + Vector2(bar.size.x * from, 0.0), Vector2(bar.size.x / 24.0 + 1.0, bar.size.y)), DANGER.lerp(Color(0.86, 0.55, 0.16), good))
	draw_rect(gold, GOLD)
	var at: float = bar.position.x + bar.size.x * value
	draw_rect(Rect2(at - 7.0, -9.0, 14.0, size.y + 18.0), Color(0.12, 0.07, 0.05))
	draw_rect(Rect2(at - 4.0, -6.0, 8.0, size.y + 12.0), NEEDLE)


func _box(fill: Color, edge: Color, width: int) -> StyleBoxFlat:
	var box: StyleBoxFlat = StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(width)
	box.set_corner_radius_all(10)
	return box
