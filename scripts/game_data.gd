extends RefCounted
## Mind Garden progress: save file, adaptive ratings, spaced-repetition echoes.
##
## Every function is static and pure over the passed save Dictionary, so the
## whole progression can be tested headless (tools/logic_test.gd).

const SAVE_PATH := "user://mind_garden_save.json"
const SKILLS := ["recall", "match", "focus"]
const SKILL_NAMES := {"recall": "Recall", "match": "Pairing", "focus": "Focus"}
const SKILL_BLURBS := {
	"recall": "working memory",
	"match": "association",
	"focus": "sustained attention",
}
const STAGE_XP := 120


static func default_save() -> Dictionary:
	return {
		"version": 1,
		"ratings": {"recall": 3.0, "match": 3.0, "focus": 3.0},
		"best": {"recall": 0.0, "match": 0.0, "focus": 0.0},
		"echoes": {"recall": [], "match": []},
		"xp": 0,
		"streak": 0,
		"last_practice": "",
		"sessions": 0,
		"history": [],
		"muted": false,
		"reduce_motion": false,
	}


static func load_save(path: String = SAVE_PATH) -> Dictionary:
	var data := default_save()
	if not FileAccess.file_exists(path):
		return data
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary:
		push_warning("save file was not a dictionary: %s" % path)
		return data
	for key in data.keys():
		if not parsed.has(key):
			continue
		if data[key] is Dictionary and parsed[key] is Dictionary:
			for sub in data[key].keys():
				if parsed[key].has(sub):
					data[key][sub] = parsed[key][sub]
		else:
			data[key] = parsed[key]

	for skill in SKILLS:
		data["ratings"][skill] = clampf(float(data["ratings"].get(skill, 3.0)), 1.0, 10.0)
		data["best"][skill] = clampf(float(data["best"].get(skill, 0.0)), 0.0, 1.0)
		if not data["echoes"].get(skill) is Array:
			data["echoes"][skill] = []
	data["xp"] = maxi(0, int(data.get("xp", 0)))
	data["streak"] = maxi(0, int(data.get("streak", 0)))
	data["sessions"] = maxi(0, int(data.get("sessions", 0)))
	data["muted"] = bool(data.get("muted", false))
	if not data["history"] is Array:
		data["history"] = []
	return data


static func write_save(data: Dictionary, path: String = SAVE_PATH) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_warning("could not write save: %s" % path)
		return
	file.store_string(JSON.stringify(data, "  ") + "\n")
	file.close()


static func today() -> String:
	return Time.get_date_string_from_system(false)


static func shift_date(date_string: String, days: int) -> String:
	var stamp := Time.get_unix_time_from_datetime_string(date_string + "T12:00:00")
	return Time.get_datetime_string_from_unix_time(stamp + days * 86400, false).substr(0, 10)


static func streak_after(last_date: String, date: String, current: int) -> int:
	if last_date == "":
		return 1
	if last_date == date:
		return maxi(current, 1)
	var diff := int((_day_stamp(date) - _day_stamp(last_date)) / 86400.0)
	return current + 1 if diff == 1 else 1


static func difficulty(data: Dictionary, skill: String) -> float:
	var rating := float(data["ratings"].get(skill, 3.0))
	return clampf((rating - 1.0) / 9.0, 0.0, 1.0)


static func next_plan(data: Dictionary) -> Array:
	var rotation := int(data.get("sessions", 0)) % 3
	var order := SKILLS.duplicate()
	order.sort_custom(func(a: String, b: String) -> bool:
		var ra := float(data["ratings"].get(a, 3.0))
		var rb := float(data["ratings"].get(b, 3.0))
		if absf(ra - rb) < 0.05:
			return ((SKILLS.find(a) - rotation + 3) % 3) < ((SKILLS.find(b) - rotation + 3) % 3)
		return ra < rb
	)
	return order


static func apply_round(data: Dictionary, result: Dictionary) -> Dictionary:
	var skill := String(result.get("skill", "recall"))
	if not SKILLS.has(skill):
		skill = "recall"
	var accuracy := clampf(float(result.get("accuracy", 0.0)), 0.0, 1.0)
	var before := float(data["ratings"].get(skill, 3.0))
	# People settle near the difficulty they are given, so compare against it.
	var expected := 0.52 + 0.05 * before
	var delta := clampf((accuracy - expected) * 1.15 + 0.02, -0.35, 0.35)
	var after := clampf(before + delta, 1.0, 10.0)
	data["ratings"][skill] = after

	var xp_gain := 8 + int(round(accuracy * 10.0))
	if accuracy >= 0.999:
		xp_gain += 2
	data["xp"] = int(data["xp"]) + xp_gain
	data["best"][skill] = maxf(float(data["best"].get(skill, 0.0)), accuracy)
	_update_echoes(data, skill, result)

	return {
		"skill": skill,
		"accuracy": accuracy,
		"rating_before": before,
		"rating_after": after,
		"delta": after - before,
		"xp_gain": xp_gain,
	}


static func _update_echoes(data: Dictionary, skill: String, result: Dictionary) -> void:
	if skill == "recall":
		var failed: Array = result.get("failed_sequences", [])
		var longest: Array = []
		for seq in failed:
			if seq is Array and seq.size() > longest.size():
				longest = seq
		data["echoes"]["recall"] = longest.duplicate()
	elif skill == "match":
		var missed: Array = result.get("missed_pairs", [])
		var kept: Array = []
		for pair in missed:
			if pair is Array and pair.size() == 2 and kept.size() < 3:
				var duplicate := false
				for other in kept:
					if other[0] == pair[0] and other[1] == pair[1]:
						duplicate = true
						break
				if not duplicate:
					kept.append([int(pair[0]), int(pair[1])])
		data["echoes"]["match"] = kept


static func echo_for(data: Dictionary, skill: String) -> Array:
	var value = data.get("echoes", {}).get(skill, [])
	return value.duplicate() if value is Array else []


static func echo_count(data: Dictionary) -> int:
	var echoes: Dictionary = data.get("echoes", {})
	var total := 0
	var recall = echoes.get("recall", [])
	if recall is Array and not recall.is_empty():
		total += 1
	var match_pairs = echoes.get("match", [])
	if match_pairs is Array:
		total += match_pairs.size()
	return total


static func finish_session(data: Dictionary, results: Array) -> Dictionary:
	var stage_before := garden_stage(data)
	var streak_before := int(data.get("streak", 0))
	var date := today()
	data["streak"] = streak_after(String(data.get("last_practice", "")), date, streak_before)
	data["last_practice"] = date
	data["sessions"] = int(data.get("sessions", 0)) + 1
	var bonus := mini(int(data["streak"]), 7)
	data["xp"] = int(data["xp"]) + bonus

	var entry := {"date": date, "results": []}
	for item in results:
		entry["results"].append({
			"skill": String(item.get("skill", "recall")),
			"accuracy": roundf(float(item.get("accuracy", 0.0)) * 100.0) / 100.0,
		})
	data["history"].append(entry)
	while data["history"].size() > 60:
		data["history"].pop_front()

	return {
		"streak": int(data["streak"]),
		"streak_before": streak_before,
		"bonus": bonus,
		"stage_before": stage_before,
		"stage_after": garden_stage(data),
		"echoes": echo_count(data),
	}


static func garden_stage(data: Dictionary) -> int:
	return clampi(1 + int(int(data.get("xp", 0)) / STAGE_XP), 1, 5)


static func stage_progress(data: Dictionary) -> float:
	if garden_stage(data) >= 5:
		return 1.0
	return float(int(data.get("xp", 0)) % STAGE_XP) / float(STAGE_XP)


static func flower_count(data: Dictionary) -> int:
	return mini(24, int(data.get("xp", 0)) / 25)


static func accuracy(results: Array) -> float:
	if results.is_empty():
		return 0.0
	var total := 0.0
	for result in results:
		total += clampf(float(result.get("accuracy", 0.0)), 0.0, 1.0)
	return total / results.size()


static func insight(skill: String, result: Dictionary, summary: Dictionary) -> String:
	var delta := float(summary.get("delta", 0.0))
	var mood := "Steady - that is the point."
	if delta > 0.08:
		mood = "That stretched you a little."
	elif delta < -0.04:
		mood = "A softer round. It still counts."
	match skill:
		"recall":
			var held := int(result.get("steps", 0))
			var total := int(result.get("total", held))
			return "%s You held %d of %d steps." % [mood, held, total]
		"match":
			return "%s %d pairs, %d misses." % [mood, int(result.get("pairs", 0)), int(result.get("mismatches", 0))]
		"focus":
			return "%s %d fireflies caught, %d drifted by." % [
				mood, int(result.get("hits", 0)), int(result.get("misses", 0))
			]
	return mood


static func _day_stamp(date_string: String) -> float:
	if date_string == "":
		return 0.0
	return float(Time.get_unix_time_from_datetime_string(date_string + "T00:00:00"))
