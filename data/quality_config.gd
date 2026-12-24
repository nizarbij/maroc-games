class_name QualityConfig
extends Resource
## The steps between the finest picture and the fastest one. One line per step in each list.

## Share of the screen's pixels, along each side, that are really drawn in 3D. Below 0.8 the
## picture is visibly blurred, so it never goes further down.
@export var scales: PackedFloat32Array = [1.0, 1.0, 1.0, 0.9, 0.8]
## 0 none, 1 = 2x, 2 = 4x: smooth edges, without blurring the textures.
@export var edge_samples: PackedInt32Array = [2, 1, 1, 1, 1]
## Distance up to which things cast a shadow.
@export var shadow_metres: PackedFloat32Array = [45.0, 40.0, 32.0, 30.0, 26.0]
## The sky mirrored in metal and glazed tiles.
@export var mirrors: Array[bool] = [true, true, true, true, false]
@export var first_step: int = 1
## Milliseconds between two pictures. Slower than this, the eye sees it: 33 is 30 pictures a second.
@export var slow_ms: float = 33.0
## Below this there is room for a finer picture. 16.7 is 60 pictures a second.
@export var fast_ms: float = 17.5
## Share of that time the graphics card must be working. Otherwise something else is slow, and a
## poorer picture would not help.
@export var card_share: float = 0.7
## Pictures measured before deciding.
@export var pictures: int = 90
## In a run the picture may only become lighter, and never twice within this time.
@export var rest_seconds: float = 6.0
