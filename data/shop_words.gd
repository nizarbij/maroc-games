class_name ShopWords
extends Resource
## Every word of the grocer's shop and of the way home. tools/art/make_street_life.py fills it from
## tools/text/darija.json. `good_7` is the name of the good drawn in cell 7 of packs.png.

@export var shop_title: String
@export var shop_subtitle: String
@export var shop_intro: String
@export var shop_start: String
@export var shop_hello: String
@export var shop_thanks_1: String
@export var shop_thanks_2: String
@export var shop_thanks_3: String
@export var shop_returned: String
@export var shop_no_money: String
@export var shop_bye: String
@export var shop_list: String
@export var shop_empty: String
@export var shop_total: String
@export var shop_dirhams: String
@export var shop_home: String
@export var shop_earn: String
@export var shop_help_choose: String
@export var shop_help_buy: String
@export var shop_help_back: String
@export var home_arrives: String
@export var home_title: String
@export var home_full: String
@export var home_empty: String
@export var home_spent: String
@export var home_again: String
@export var good_0: String
@export var good_1: String
@export var good_2: String
@export var good_3: String
@export var good_4: String
@export var good_5: String
@export var good_6: String
@export var good_7: String
@export var good_8: String
@export var good_9: String
@export var good_10: String
@export var good_11: String
@export var good_12: String
@export var good_13: String
@export var good_14: String
@export var good_15: String
@export var good_16: String
@export var good_17: String
@export var good_18: String
@export var good_19: String
@export var good_20: String
@export var good_21: String
@export var good_22: String
@export var good_23: String
@export var top_back: String


func good(cell: int) -> String:
	return get("good_%d" % cell)
