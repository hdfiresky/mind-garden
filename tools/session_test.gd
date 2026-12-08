extends SceneTree
## End-to-end session wiring: starts a full practice through main.gd, plays
## each round with a bot, reaches results, returns to the hub, and checks the
## save. Headless:
##   godot --headless --path . -s tools/session_test.gd

const MainScript = preload("res://scripts/main.gd")
const GameData = preload("res://scripts/game_data.gd")

var failures := 0


func check(condition: bool, message: String) -> void:
	if condition:
		print("  ok   ", message)
	else:
		failures += 1
		printerr("  FAIL ", message)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("Mind Garden session wiring")
	var path := "user://mind_garden_session_test.json"
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))

	var main = MainScript.new()
	main.save_path = path
	main.skip_title = true
	get_root().add_child(main)
	check(main.screen != null and main.screen.has_method("_bubble_text"), "boots into the hub")

	main._start_session()
	check(main.screen != null and main.screen.has_method("_continue"), "session opens with an intro")

	for i in range(3):
		var intro = main.screen
		intro._continue()
		var round = main.screen
		check(round != null and round.has_method("_begin"), "round %d starts" % (i + 1))
		if round.state == "ready":
			round._begin()
		if round.has_method("_press_orb"):
			_bot_recall(round)
		elif round.has_method("_flip"):
			_bot_match(round)
		else:
			_bot_focus(round)
		check(round.state == "done", "round %d finishes" % (i + 1))
		check(main.screen.has_method("_continue"), "round %d shows a settle card" % (i + 1))

	main.screen._continue()
	check(main.screen.has_method("_detail"), "last settle leads to the results screen")

	var saved := GameData.load_save(path)
	check(int(saved.get("sessions", 0)) == 1, "session counted once")
	check(int(saved.get("xp", 0)) > 0, "session earned leaves")
	check(int(saved.get("streak", 0)) == 1, "first session starts a streak")
	check((saved.get("history", []) as Array).size() == 1, "history records the session")
	check((saved.get("history", [])[0]["results"] as Array).size() == 3, "history holds three rounds")
	for skill in GameData.SKILLS:
		check(float(saved["ratings"][skill]) > 0.0, "%s rating is valid" % skill)

	main.screen.continue_pressed.emit()
	check(main.screen != null and main.screen.has_method("_bubble_text"), "results return to the hub")

	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	print("")
	if failures == 0:
		print("ALL PASS")
	else:
		printerr("%d FAILURE(S)" % failures)
	quit(0 if failures == 0 else 1)


func _bot_recall(screen) -> void:
	var guard := 0
	while screen.state != "done" and guard < 3000:
		guard += 1
		if screen.state == "play" and screen._phase == "input":
			for step in screen._seq:
				screen._press_orb(step)
		screen._tick(0.2)


func _bot_match(screen) -> void:
	var by_rune := {}
	for i in range(screen._cards.size()):
		var rune := int(screen._cards[i].rune)
		if not by_rune.has(rune):
			by_rune[rune] = []
		by_rune[rune].append(i)
	for rune in by_rune.keys():
		var indices: Array = by_rune[rune]
		if indices.size() >= 2:
			screen._flip(indices[0])
			screen._flip(indices[1])
	var guard := 0
	while screen.state != "done" and guard < 200:
		guard += 1
		screen._tick(0.5)


func _bot_focus(screen) -> void:
	screen._entities.clear()
	for i in range(4):
		screen._entities.append({
			"kind": "target",
			"pos": Vector2(140 + i * 90, 140 + (i % 2) * 40),
			"life": 1.0,
			"max_life": 2.0,
			"phase": 0.0,
		})
	for entity in screen._entities.duplicate():
		screen._play_input(entity.pos)
	screen._left = 0.01
	screen._tick(0.05)
	var guard := 0
	while screen.state != "done" and guard < 20:
		guard += 1
		screen._tick(0.5)
