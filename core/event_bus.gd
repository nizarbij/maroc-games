extends Node
## Autoload (a node Godot keeps alive for the whole game, reachable by name).
## Holds signals only, so systems can talk without knowing about each other.

@warning_ignore_start("unused_signal")

# Player intentions, from any device.
signal lane_change_requested(direction: int)
signal jump_requested
signal slide_requested
signal special_requested
signal pause_requested

# Run status, for UI and later systems.
signal run_state_changed(state: RunController.State)
signal run_progressed(distance: float, speed: float)
signal pause_changed(paused: bool)
signal active_chunks_changed(count: int)

# The Special button: babouches on foot, horn and headlights in the taxi.
signal babouches_changed(count: int)
## The player wanted to throw one and has none.
signal babouches_empty
signal special_status_changed(text: String)
signal habit_corrected(target: Obstacle)
## Aimed at something that cannot move.
signal special_wasted(target: Obstacle)

# The street.
## Somebody is about to overtake in the lane at `lane_x`.
signal warned(lane_x: float, words: String)
signal coin_taken(dirhams: int)
signal babouche_found
## Somebody says something: `actor.words` on the way, one of its answers once corrected.
signal spoke(actor: StreetActor, line: String)
## The screen says something short, which is also heard. Urgent words cut the others.
signal announced(line: String, urgent: bool)
## Somebody was dodged at the last moment.
signal near_missed(target: Obstacle)

# Deliveries.
signal errand_changed(text: String, number: int, total: int)
## Metres to the next stop, its side of the street and the seconds left.
signal errand_progressed(metres: float, lane_x: float, seconds: float)
signal errand_done(words: String, seconds: int)
signal errand_missed(words: String)
signal run_ended(title: String, reason: String)

# Score.
## Dirhams picked up in this run.
signal purse_changed(dirhams: int, change: int)
signal score_changed(value: int, change: int)
signal combo_changed(combo: int)
## From 0 to 1, and true while it burns.
signal baraka_changed(share: float, burning: bool)
signal player_bumped(target: Obstacle)
