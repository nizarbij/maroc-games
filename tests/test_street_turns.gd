extends GutTest
## The real medina street, with its turns.

const STEP: float = 1.0 / 120.0

var run: RunController
var track: GreyboxTrack


func before_each() -> void:
	run = (load("res://maps/medina/look_test.tscn") as PackedScene).instantiate()
	add_child_autofree(run)
	run.set_physics_process(false)
	track = run.get_node("Track")


func test_the_medina_really_turns() -> void:
	var turns: int = 0
	for chunk: Node in track.get_children():
		if chunk is StreetChunk and (chunk as StreetChunk).turn != StreetChunk.Turn.NONE:
			turns += 1
	assert_gt(turns, 3)


func test_the_player_always_stands_on_the_middle_of_the_street_facing_ahead() -> void:
	for step: int in 900:
		track.set_distance(step * 0.83)
		var here: Transform3D = track.at(0.0, 0.0, 0.0)
		if here.origin.length() > 0.01 or absf(angle_difference(here.basis.get_euler().y, 0.0)) > 0.001:
			fail_test("off the street at %.1f m: %s" % [step * 0.83, here])
			return
	pass_test("on the street")


func test_the_path_has_no_jump_or_kink() -> void:
	var before: Transform3D = track.at(-5.0, 0.0, 0.0)
	for step: int in range(1, 480):
		var now: Transform3D = track.at(-5.0 + step * 0.25, 0.0, 0.0)
		var turned: float = rad_to_deg(before.basis.get_euler().y - now.basis.get_euler().y)
		if absf(before.origin.distance_to(now.origin) - 0.25) > 0.001 or absf(wrapf(turned, -180.0, 180.0)) > 2.5:
			fail_test("kink %.2f m ahead" % (-5.0 + step * 0.25))
			return
		before = now
	pass_test("smooth")


func test_chunks_near_the_player_never_overlap() -> void:
	for step: int in 180:
		track.set_distance(step * 2.0)
		for near: int in range(-1, 12):
			for far: int in range(near + 4, 13):
				var gap: float = track.at(near * 10.0, 0.0, 0.0).origin.distance_to(track.at(far * 10.0, 0.0, 0.0).origin)
				if gap < 12.0:
					fail_test("the street crosses itself at %d m" % (step * 2))
					return
	pass_test("never crosses itself")


## Everybody StreetLife places, on several streets: those who meet the player together never close every lane.
func test_there_is_always_a_way_through(luck: int = use_parameters([1, 2, 3, 4])) -> void:
	var life: StreetLife = run.get_node("StreetLife")
	var map: MapConfig = run.map_config
	life.fixed_seed = luck
	life.restart()
	EventBus.jump_requested.emit()
	var rows: int = 0
	while run.mover.distance < 600.0:
		run.mover.distance += 1.0
		run.score.value = 100
		track.set_distance(run.mover.distance)
		life.tick(1.0 / 60.0)
		var waiting: Array[StreetActor] = []
		for actor: StreetActor in life.active():
			if actor.way_past == Obstacle.WayPast.AROUND and not actor.cleared and not actor.comes_from_behind() and actor.habit != StreetActor.Habit.STEPS_BACK:
				waiting.append(actor)
		for one: StreetActor in waiting:
			var closed: Array[int] = []
			for other: StreetActor in waiting:
				if absf(other.meets_at - one.meets_at) > one.half_length + other.half_length + 1.0:
					continue
				for lane: int in map.lane_count:
					if absf(other.meets_x - map.lane_center_x(lane)) < map.lane_width * (0.5 * other.lanes_wide - 0.01) and not closed.has(lane):
						closed.append(lane)
			rows += 1
			if closed.size() >= map.lane_count:
				fail_test("every lane is closed at %.0f m by %s, street %d" % [one.meets_at, one.name, luck])
				return
	assert_gt(rows, 100, "the street is alive")


func test_no_taxi_in_the_medina() -> void:
	for node: Node in track.find_children("*", "", true, false):
		assert_false(node.name.to_lower().contains("taxi") or node.name.to_lower().contains("car_"), node.name)
