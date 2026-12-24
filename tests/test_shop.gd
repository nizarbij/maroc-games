extends GutTest
## The grocer's shop: the money of the player, the bag, the counter and the way home.

var _money: int


func before_each() -> void:
	_money = Wallet.dirhams
	Wallet.goods.clear()


func after_each() -> void:
	Wallet.dirhams = _money
	Wallet.goods.clear()
	get_tree().paused = false


func _shop() -> ShopController:
	var shop: ShopController = (load("res://maps/hanout/hanout.tscn") as PackedScene).instantiate()
	add_child_autofree(shop)
	return shop


func test_a_good_costs_its_price_and_can_be_given_back() -> void:
	Wallet.dirhams = 9
	assert_true(Wallet.buy(12, 7))
	assert_eq(Wallet.dirhams, 2)
	assert_false(Wallet.buy(12, 7), "not enough")
	assert_eq(Wallet.goods, {12: 1} as Dictionary[int, int])
	assert_true(Wallet.give_back(12, 7))
	assert_false(Wallet.give_back(12, 7), "nothing left to give back")
	assert_eq(Wallet.dirhams, 9)
	assert_true(Wallet.goods.is_empty())


func test_every_good_has_a_price_a_name_and_a_place() -> void:
	var shop: ShopController = _shop()
	var words: ShopWords = load("res://maps/hanout/shop_words.tres")
	assert_eq(shop.config.stock.size(), 24)
	assert_eq(shop.config.prices.size(), 24)
	var last: Vector3
	for i: int in shop.config.stock.size():
		var good: int = shop.config.stock[i]
		assert_gt(shop.config.price(good), 0)
		assert_ne(words.good(good), "")
		var place: Vector3 = (shop.get_node("Goods/good_%02d" % good) as Node3D).position
		if i % shop.config.in_a_row > 0:
			assert_gt(place.x, last.x, "from the left to the right")
		last = place


func test_the_mouse_finds_every_good_of_the_counter() -> void:
	var shop: ShopController = _shop()
	shop.start()
	await wait_physics_frames(90)
	for i: int in shop.config.stock.size():
		var middle: Vector3 = (shop.get_node("Goods/good_%02d" % shop.config.stock[i]) as Node3D).position
		shop.pick(-1)
		middle = shop._places[shop.config.stock[i]].origin + Vector3(0.0, 0.07, 0.0)
		assert_eq(shop.place_under((shop.get_node("Camera") as Camera3D).unproject_position(middle)), i)


func test_buying_fills_the_bag_until_the_money_is_gone() -> void:
	var shop: ShopController = _shop()
	Wallet.dirhams = 20
	shop.start()
	shop.pick(shop.config.stock.find(12))
	for i: int in 4:
		shop.buy()
	assert_eq(Wallet.goods.get(12, 0), 2, "seven dirhams each")
	assert_eq(Wallet.dirhams, 6)
	shop.give_back(12)
	assert_eq(Wallet.dirhams, 13)
	await wait_seconds(0.9)
	assert_eq((shop.get_node("Bag") as GroceryBag).size(), 1, "the one given back in the air is not in the bag")


func test_what_was_bought_before_is_still_in_the_bag() -> void:
	Wallet.goods[2] = 3
	assert_eq((_shop().get_node("Bag") as GroceryBag).size(), 3)


func test_simo_walks_home_and_the_game_is_over() -> void:
	for with_goods: bool in [true, false]:
		Wallet.goods.clear()
		if with_goods:
			Wallet.goods.assign({12: 2, 3: 8})
		var home: HomeController = (load("res://maps/derb/home.tscn") as PackedScene).instantiate()
		home.pace = 30.0
		home.reach_seconds = 0.1
		home.push_seconds = 0.1
		home.close_seconds = 0.1
		home.end_wait = 0.1
		add_child_autofree(home)
		assert_eq(home._bags.size(), 2 if with_goods else 0)
		await wait_seconds(1.6)
		assert_eq(home.state, HomeController.State.OVER)
		assert_lt((home.get_node("Simo") as Node3D).position.z, -4.0, "he is inside")
		assert_almost_eq((home.get_node("Door/LeftLeaf") as Node3D).rotation.y, 0.0, 0.01, "the door is closed behind him")
		assert_true((home.get_node("HomeHud/EndScreen") as Control).visible)
		assert_eq((home.get_node("%HomeHud") if home.has_node("%HomeHud") else home.get_node("HomeHud")).get_node("%Grid").get_child_count(), 2 if with_goods else 0)
