extends SceneTree
## Art contract check: every asset the game loads exists, matches its declared
## frame size/count, and ships an anchor + JSON manifest.
## Run: godot --headless --path . -s tools/assets_test.gd

const EXPECTED := {
	"chars/guide": [20, 24, 4],
	"chars/sapling": [32, 48, 5],
	"chars/critter": [12, 12, 2],
	"world/bg_sky": [640, 360, 1],
	"world/bg_far": [640, 360, 1],
	"world/bg_near": [640, 360, 1],
	"world/pond": [48, 32, 1],
	"world/shrine": [32, 40, 1],
	"world/lantern": [16, 32, 2],
	"world/bench": [32, 16, 1],
	"world/flower_a": [16, 16, 1],
	"world/flower_b": [16, 16, 1],
	"world/stone": [16, 16, 1],
	"tiles/ground_top": [16, 16, 1],
	"tiles/ground_fill": [16, 16, 1],
	"tiles/path": [16, 16, 1],
	"tiles/water": [16, 16, 2],
	"ui/panel": [24, 24, 1],
	"ui/button": [64, 24, 3],
	"ui/icon_memory": [16, 16, 1],
	"ui/icon_match": [16, 16, 1],
	"ui/icon_focus": [16, 16, 1],
	"ui/icon_streak": [16, 16, 1],
	"ui/icon_leaf": [16, 16, 1],
	"ui/icon_energy": [16, 16, 1],
	"ui/icon_sound": [16, 16, 1],
	"ui/icon_pause": [16, 16, 1],
	"ui/icon_cursor": [16, 16, 1],
	"ui/rune_sheet": [16, 16, 6],
	"ui/orb": [32, 32, 4],
	"ui/card_back": [24, 32, 1],
	"ui/target": [24, 24, 3],
	"ui/moth": [24, 24, 2],
	"ui/emblem": [32, 32, 1],
	"ui/app_icon": [64, 64, 1],
	"fx/spark": [16, 16, 4],
	"fx/ripple": [24, 24, 3],
	"fx/bloom": [32, 32, 4],
	"fx/focus_ring": [48, 48, 3],
	"fx/motes": [8, 8, 2],
}

var failures := 0


func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		printerr("  FAIL ", message)


func _initialize() -> void:
	print("Mind Garden art contract")
	for key in EXPECTED.keys():
		var spec: Array = EXPECTED[key]
		var w := int(spec[0])
		var h := int(spec[1])
		var frames := int(spec[2])
		var png := "res://assets/%s.png" % key
		var manifest := "res://assets/%s.json" % key
		check(ResourceLoader.exists(png), "%s png exists" % key)
		check(FileAccess.file_exists(manifest), "%s json exists" % key)
		check(FileAccess.file_exists("res://assets/%s.aseprite" % key), "%s aseprite source exists" % key)
		if ResourceLoader.exists(png):
			var texture: Texture2D = load(png)
			check(texture.get_width() == w * frames and texture.get_height() == h, "%s sheet is %dx%d x%d" % [key, w, h, frames])
		if FileAccess.file_exists(manifest):
			var data = JSON.parse_string(FileAccess.get_file_as_string(manifest))
			check(data is Dictionary, "%s json parses" % key)
			if data is Dictionary:
				check(int(data.get("width", 0)) == w and int(data.get("height", 0)) == h, "%s json frame size" % key)
				check(int(data.get("frames", 0)) == frames, "%s json frame count" % key)
				check(data.get("anchor", null) is Array, "%s json anchor" % key)
				check((data.get("layers", []) as Array).size() > 0, "%s json layers" % key)
	print("")
	if failures == 0:
		print("ALL PASS")
	else:
		printerr("%d FAILURE(S)" % failures)
	quit(0 if failures == 0 else 1)
