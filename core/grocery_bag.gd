class_name GroceryBag
extends Node3D
## A paper bag with the bought things in it. The newest ones look out of it.

const GOODS: PackedScene = preload("res://maps/hanout/models/products.glb")
## So many can be seen; the older ones lie under them.
const SEEN: int = 7
## Where a hand holds it.
const GRIP: Vector3 = Vector3(0.0, 0.420, 0.0)

var _things: Array[Node3D] = []


func _ready() -> void:
	var goods: Node3D = GOODS.instantiate()
	var paper: Node3D = goods.get_node("bag")
	paper.owner = null
	paper.reparent(self, false)
	paper.transform = Transform3D.IDENTITY
	goods.free()


## One of the goods of the counter, alone.
static func thing(good: int) -> Node3D:
	var goods: Node3D = GOODS.instantiate()
	var one: Node3D = goods.get_node("good_%02d" % good)
	one.owner = null
	goods.remove_child(one)
	goods.free()
	one.transform = Transform3D.IDENTITY
	one.set_meta(&"good", good)
	return one


func size() -> int:
	return _things.size()


func lay_in(one: Node3D) -> void:
	if one.get_parent() != null:
		one.get_parent().remove_child(one)
	add_child(one)
	_things.append(one)
	_arrange()


## False when no such good is in it.
func take_out(good: int) -> bool:
	for i: int in range(_things.size() - 1, -1, -1):
		if _things[i].get_meta(&"good") == good:
			_things[i].queue_free()
			_things.remove_at(i)
			_arrange()
			return true
	return false


func _arrange() -> void:
	for i: int in _things.size():
		var from_top: int = _things.size() - 1 - i
		_things[i].visible = from_top < SEEN
		var spot: Vector3 = Vector3(sin(i * 2.4) * 0.065, 0.22 - 0.012 * from_top, cos(i * 2.4) * 0.030)
		_things[i].transform = Transform3D(Basis(Vector3.UP, sin(i * 5.3) * 0.6) * Basis(Vector3.BACK, sin(i * 3.1) * 0.5), spot)
		_things[i].reset_physics_interpolation()
