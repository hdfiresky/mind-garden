extends SceneTree
## Headless checks for the three playable rounds. Drives the real screens
## through their real state machines with no window.
## Run: godot --headless --path . -s tools/flow_test.gd

const RecallScreen = preload("res://scripts/recall.gd")
const MatchScreen = preload("res://scripts/match.gd")
const FocusScreen = preload("res://scripts/focus.gd")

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
	print("Mind Garden round flow")
	_test_recall()
	_test_match()
	_test_focus()
	_test_echoes()
	print("")
	if failures == 0:
		print("ALL PASS")
	else:
		printerr("%d FAILURE(S)" % failures)
	quit(0 if failures == 0 else 1)


func _test_recall() -> void:
	var screen = RecallScreen.new()
	screen.setup("recall", 0.0, null, null, {"round_index": 0, "round_count": 3})
	var captured: Array = []
	screen.done.connect(func(result: Dictionary) -> void: captured.append(result))
	get_root().add_child(screen)
	screen._begin()

	var guard := 0
	while screen.state != "done" and guard < 2000:
		guard += 1
		if screen.state == "play" and screen._phase == "input":
			for step in screen._seq:
				screen._press_orb(step)
		screen._tick(0.2)
	check(screen.state == "done", "recall round reaches done")
	check(is_equal_approx(float(captured[0].get("accuracy", 0.0)), 1.0), "perfect recall scores 1.0")
	check(int(captured[0].get("steps", 0)) > 0, "recall counts held steps")
	check(int(captured[0].get("best_seq", 0)) >= 3, "recall tracks a sequence ceiling")
	check((captured[0].get("failed_sequences", []) as Array).is_empty(), "perfect recall leaves no echo")
	screen.queue_free()


func _test_match() -> void:
	var screen = MatchScreen.new()
	screen.setup("match", 0.0, null, null, {"round_index": 1, "round_count": 3})
	var captured: Array = []
	screen.done.connect(func(result: Dictionary) -> void: captured.append(result))
	get_root().add_child(screen)
	screen._begin()

	var by_rune := {}
	for i in range(screen._cards.size()):
		var rune := int(screen._cards[i].rune)
		if not by_rune.has(rune):
			by_rune[rune] = []
		by_rune[rune].append(i)
	var flips := 0
	for rune in by_rune.keys():
		var indices: Array = by_rune[rune]
		if indices.size() >= 2:
			screen._flip(indices[0])
			screen._flip(indices[1])
			flips += 2
	check(flips == screen._pairs_total * 2, "match dealt one pair per rune")
	var guard := 0
	while screen.state != "done" and guard < 300:
		guard += 1
		screen._tick(0.5)
	check(screen.state == "done", "match round reaches done")
	check(is_equal_approx(float(captured[0].get("accuracy", 0.0)), 1.0), "clean match scores 1.0")
	check(int(captured[0].get("mismatches", -1)) == 0, "clean match records no misses")
	screen.queue_free()


func _test_focus() -> void:
	var screen = FocusScreen.new()
	screen.setup("focus", 0.3, null, null, {"round_index": 2, "round_count": 3})
	var captured: Array = []
	screen.done.connect(func(result: Dictionary) -> void: captured.append(result))
	get_root().add_child(screen)
	screen._begin()

	screen._entities.clear()
	screen._entities.append({"kind": "target", "pos": Vector2(300, 150), "life": 1.0, "max_life": 2.0, "phase": 0.0})
	screen._play_input(Vector2(300, 150))
	check(screen._hits == 1, "tapping a firefly counts a catch")
	screen._entities.append({"kind": "moth", "pos": Vector2(400, 150), "life": 1.0, "max_life": 2.0, "phase": 0.0})
	screen._play_input(Vector2(400, 150))
	check(screen._false_alarms == 1, "tapping a moth counts a false alarm")
	screen._entities.append({"kind": "target", "pos": Vector2(200, 200), "life": 0.05, "max_life": 2.0, "phase": 0.0})
	screen._tick(0.2)
	check(screen._misses >= 1, "an expired firefly counts a miss")

	screen._left = 0.01
	screen._tick(0.05)
	var guard := 0
	while screen.state != "done" and guard < 50:
		guard += 1
		screen._tick(0.5)
	check(screen.state == "done", "focus round reaches done")
	check(float(captured[0].get("accuracy", 0.0)) > 0.0, "focus scores the catches it kept")
	screen.queue_free()


func _test_echoes() -> void:
	var recall = RecallScreen.new()
	recall.setup("recall", 0.0, [0, 3, 1], null, {"round_index": 0, "round_count": 3})
	get_root().add_child(recall)
	recall._begin()
	check(recall._seq == [0, 3, 1], "recall opens with the saved echo")
	recall.queue_free()

	var match_screen = MatchScreen.new()
	match_screen.setup("match", 0.0, [[1, 4]], null, {"round_index": 0, "round_count": 3})
	get_root().add_child(match_screen)
	match_screen._begin()
	var runes := []
	for card in match_screen._cards:
		runes.append(int(card.rune))
	check(runes.has(1) and runes.has(4), "match re-deals the echoed runes")
	match_screen.queue_free()
