extends SceneTree
## Headless checks for Mind Garden progression. Run:
##   godot --headless --path . -s tools/logic_test.gd

const GD = preload("res://scripts/game_data.gd")

var failures := 0


func check(condition: bool, message: String) -> void:
	if condition:
		print("  ok   ", message)
	else:
		failures += 1
		printerr("  FAIL ", message)


func _init() -> void:
	print("Mind Garden logic")
	var data := GD.default_save()
	check(GD.SKILLS.size() == 3, "three skills")
	check(GD.next_plan(data).size() == 3, "plan covers every skill")
	check(is_equal_approx(GD.difficulty(data, "recall"), 2.0 / 9.0), "difficulty starts gentle")

	# A perfect round should grow the rating; a poor one should lower it.
	var strong := GD.apply_round(data.duplicate(true), {"skill": "recall", "accuracy": 1.0, "failed_sequences": []})
	var weak := GD.apply_round(data.duplicate(true), {"skill": "recall", "accuracy": 0.1, "failed_sequences": []})
	check(strong.rating_after > 3.0, "success raises rating")
	check(weak.rating_after < 3.0, "struggle lowers rating")
	check(strong.xp_gain > weak.xp_gain, "success pays more growth")

	# Ratings are clamped.
	var maxed := data.duplicate(true)
	maxed["ratings"]["recall"] = 10.0
	check(GD.apply_round(maxed, {"skill": "recall", "accuracy": 1.0}).rating_after <= 10.0, "rating capped at 10")

	# Streak arithmetic.
	var now := GD.today()
	var yesterday := GD.shift_date(now, -1)
	check(GD.streak_after("", now, 0) == 1, "first practice starts streak")
	check(GD.streak_after(yesterday, now, 4) == 5, "consecutive day extends streak")
	check(GD.streak_after(now, now, 4) == 4, "same day does not double count")
	check(GD.streak_after(GD.shift_date(now, -3), now, 9) == 1, "gap restarts streak")

	# Weakest skill first.
	var mixed := GD.default_save()
	mixed["ratings"] = {"recall": 8.0, "match": 1.5, "focus": 4.0}
	var plan := GD.next_plan(mixed)
	check(plan.size() == 3 and plan[0] == "match", "weakest skill goes first")
	check(plan.has("recall") and plan.has("focus"), "plan keeps variety")

	# Spaced repetition echoes.
	var echo_data := GD.default_save()
	GD.apply_round(echo_data, {"skill": "recall", "accuracy": 0.3, "failed_sequences": [[0, 1, 2], [1, 3, 0, 2]]})
	check(GD.echo_for(echo_data, "recall").size() == 4, "longest failed sequence becomes an echo")
	GD.apply_round(echo_data, {"skill": "match", "accuracy": 0.4, "missed_pairs": [[0, 2], [0, 2], [4, 5]]})
	check(GD.echo_for(echo_data, "match").size() == 2, "missed pairs deduplicate into echoes")
	check(GD.echo_count(echo_data) == 3, "echo count adds both skills")

	# Garden stages.
	var garden := GD.default_save()
	garden["xp"] = GD.STAGE_XP - 1
	check(GD.garden_stage(garden) == 1, "stage 1 below threshold")
	var fin := GD.finish_session(garden, [{"skill": "recall", "accuracy": 1.0}])
	check(fin.stage_after == 2, "crossing xp threshold grows the sapling")
	check(garden["streak"] == 1, "session records streak")
	check(garden["history"].size() == 1, "session enters history")
	check(GD.stage_progress(garden) >= 0.0, "stage progress in range")

	# Save round trip.
	var path := "user://mind_garden_test.json"
	GD.write_save(echo_data, path)
	var loaded := GD.load_save(path)
	check(is_equal_approx(float(loaded["ratings"]["recall"]), float(echo_data["ratings"]["recall"])), "save round trip keeps ratings")
	check(loaded["echoes"]["match"].size() == 2, "save round trip keeps echoes")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))

	# Insight lines are non-empty for every skill.
	for skill in GD.SKILLS:
		var line := GD.insight(skill, {"steps": 4, "total": 6, "pairs": 3, "mismatches": 1, "hits": 8, "misses": 2}, {"delta": 0.1})
		check(line.length() > 10, "insight line for %s" % skill)

	print("")
	if failures == 0:
		print("ALL PASS")
	else:
		printerr("%d FAILURE(S)" % failures)
	quit(0 if failures == 0 else 1)
