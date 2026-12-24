class_name ChaseCamera
extends Camera3D
## Follows from behind, along the street, so it also takes the turns instead of
## cutting through walls. Copies only part of the player's sideways movement, and
## widens its view as speed rises.

var _map: MapConfig
var _track: GreyboxTrack


func setup(map: MapConfig, track: GreyboxTrack) -> void:
	_map = map
	_track = track
	# Nothing is drawn beyond the fog.
	far = map.view_distance + map.camera_distance
	follow(0.0, 0.0)


func follow(player_x: float, speed_ratio: float) -> void:
	var x: float = player_x * _map.camera_lateral_follow
	var from: Vector3 = _track.at(-_map.camera_distance, x, _map.camera_height).origin
	look_at_from_position(from, _track.at(_map.camera_look_ahead, x, _map.camera_look_height).origin)
	fov = lerpf(_map.fov_start, _map.fov_max, speed_ratio)


## Walks round to a portrait of the player, who stands on the left of the picture.
func come_closer(player_x: float) -> void:
	var away: Tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	var from: Transform3D = global_transform
	var there: Transform3D = Transform3D(Basis(), _map.portrait_from + Vector3(player_x, 0.0, 0.0)).looking_at(_map.portrait_at + Vector3(player_x, 0.0, 0.0))
	var wide: float = fov
	away.tween_method(func(t: float) -> void:
		global_transform = from.interpolate_with(there, t)
		fov = lerpf(wide, _map.portrait_fov, t), 0.0, 1.0, _map.portrait_seconds)
