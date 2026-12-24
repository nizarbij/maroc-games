class_name ShopConfig
extends Resource
## Every number of the grocer's shop: what stands where, what it costs, how things move.

@export_group("Goods")
## The goods on the counter, three rows of eight from the left to the right, the front one first.
## The same list as STOCK in tools/art/build_hanout.py. A good is named after its cell in packs.png.
@export var stock: PackedInt32Array = [19, 0, 1, 2, 4, 7, 6, 17, 3, 5, 8, 9, 10, 23, 16, 22, 12, 13, 14, 15, 18, 11, 20, 21]
@export var in_a_row: int = 8
## Dirhams for each cell.
@export var prices: PackedInt32Array = [2, 2, 2, 3, 1, 2, 3, 1, 3, 2, 3, 2, 7, 7, 7, 7, 2, 1, 8, 2, 10, 12, 1, 1]

@export_group("Showing")
## A chosen good rises and comes nearer.
@export var rises: Vector3 = Vector3(0.0, 0.16, 0.22)
@export var grows: float = 1.35
@export var rise_seconds: float = 0.18
@export var turns_per_second: float = 0.12
## Pixels between the mouse and a good that still count, at 720 lines.
@export var reach: float = 62.0

@export_group("Buying")
@export var fly_seconds: float = 0.55
@export var fly_high: float = 0.28
@export var bag_at: Vector3 = Vector3(0.12, 0.95, -0.42)
@export var bag_scale: float = 1.0
@export var hello_seconds: float = 4.5
@export var said_seconds: float = 2.4
@export var bye_seconds: float = 1.6

@export_group("View")
@export var view_from: Vector3 = Vector3(0.03, 1.76, 1.90)
@export var view_at: Vector3 = Vector3(0.03, 1.40, -0.60)
@export var title_from: Vector3 = Vector3(0.0, 1.72, 2.05)
@export var title_at: Vector3 = Vector3(0.0, 1.50, -1.0)
@export var field_of_view: float = 55.0
@export var view_seconds: float = 0.8
## The keys are written on the screen for so long.
@export var keys_seconds: float = 10.0
@export var street_db: float = -14.0


func price(good: int) -> int:
	return prices[good]


func cell(good: int, sheet: Texture2D) -> AtlasTexture:
	var picture: AtlasTexture = AtlasTexture.new()
	picture.atlas = sheet
	var size: Vector2 = sheet.get_size() / Vector2(4.0, 8.0)
	picture.region = Rect2(Vector2(good % 4, good / 4) * size, size)
	return picture
