extends Control
## Calm end-of-session summary: per-skill growth, garden stage, echoes.

signal continue_pressed

const UI = preload("res://scripts/ui_kit.gd")
const GameData = preload("res://scripts/game_data.gd")

var save: Dictionary = {}
var results: Array = []
var summaries: Array = []
var finish_data: Dictionary = {}
var audio: Node = null

var _time := 0.0
var _hover := Vector2(-1000, -1000)
var _mouse_down := false
var _button_rect := Rect2()
var _leaf_gain := 0


func setup(save_data: Dictionary, results_data: Array, summaries_data: Array, finish: Dictionary, audio_ref: Node) -> void:
	save = save_data
	results = results_data
	summaries = summaries_data
	finish_data = finish
	audio = audio_ref

	_leaf_gain = int(finish.get("bonus", 0))
	for item in summaries_data:
		_leaf_gain += int(item.get("xp_gain", 0))


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	focus_mode = Control.FOCUS_ALL
	mouse_filter = Control.MOUSE_FILTER_STOP
	grab_focus.call_deferred()
	queue_redraw()


func _process(delta: float) -> void:
	_time += delta
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_mouse_down = event.pressed
		if event.pressed and _button_rect.has_point(event.position):
			if audio != null:
				audio.play("ui_confirm")
			continue_pressed.emit()
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_ENTER, KEY_SPACE, KEY_KP_ENTER]:
			if audio != null:
				audio.play("ui_confirm")
			continue_pressed.emit()


func _draw() -> void:
	UI.draw_sky(self)
	UI.draw_ground(self, 312.0, 640.0)
	draw_rect(Rect2(Vector2.ZERO, UI.VIEW), Color(0.05, 0.05, 0.12, 0.54))

	var grew := int(finish_data.get("stage_after", 1)) > int(finish_data.get("stage_before", 1))

	# Header.
	UI.panel(self, Rect2(48, 14, 544, 54))
	UI.icon(self, "ui/emblem", Vector2(62, 25))
	UI.text(self, "Practice complete", Vector2(102, 40), 16, UI.PAPER)
	var avg := int(round(GameData.accuracy(results) * 100.0))
	UI.text(self, "%d rounds  -  %d%% held  -  no scores to beat" % [results.size(), avg], Vector2(102, 54), 8, UI.MUTED)
	if grew:
		UI.text(self, "the garden grew", Vector2(462, 40), 9, UI.MINT)

	# Per-skill rows.
	UI.panel(self, Rect2(48, 68, 544, 160))
	var row_y := 84.0
	for i in range(results.size()):
		var result: Dictionary = results[i]
		var summary: Dictionary = summaries[i] if i < summaries.size() else {}
		var skill := String(result.get("skill", "recall"))
		var color := UI.skill_color(skill)
		var name := String(GameData.SKILL_NAMES.get(skill, "Practice"))
		UI.icon(self, String(UI.SKILL_ICONS.get(skill, "ui/icon_memory")), Vector2(64, row_y + 7))
		UI.text(self, name, Vector2(88, row_y + 17), 10, UI.PAPER)
		UI.text(self, String(GameData.SKILL_BLURBS.get(skill, "")), Vector2(88 + UI.text_width(name, 10) + 9, row_y + 17), 8, UI.MUTED)
		var row_reveal := smoothstep(0.0, 1.0, clampf((_time - 0.25 - i * 0.10) / 0.5, 0.0, 1.0))
		UI.bar(self, Rect2(88, row_y + 24, 230, 6), float(result.get("accuracy", 0.0)) * row_reveal, color)
		UI.text(self, _detail(skill, result), Vector2(330, row_y + 17), 8, UI.PAPER_DIM)
		var delta := float(summary.get("delta", 0.0))
		var rounded := snappedf(delta, 0.1)
		var delta_text := "steady"
		var delta_color := UI.MUTED
		if rounded >= 0.1:
			delta_text = "%+.1f" % delta
			delta_color = UI.MINT
		elif rounded <= -0.1:
			delta_text = "%+.1f" % delta
			delta_color = UI.CLAY
		UI.text(self, delta_text, Vector2(544, row_y + 17), 9, delta_color, HORIZONTAL_ALIGNMENT_RIGHT, 32)
		if i < results.size() - 1:
			draw_line(Vector2(64, row_y + 43), Vector2(576, row_y + 43), Color(1, 1, 1, 0.06), 1.0)
		row_y += 46.0

	# Footer garden.
	UI.panel(self, Rect2(48, 236, 544, 102))
	var stage := int(finish_data.get("stage_after", GameData.garden_stage(save)))
	var reveal := smoothstep(0.0, 1.0, clampf((_time - 0.15) / 0.75, 0.0, 1.0))
	if grew:
		var bloom_t := (_time - 0.35) / 1.1
		if bloom_t >= 0.0 and bloom_t < 1.0:
			var bloom_frame := clampi(int(bloom_t * 4.0), 0, 3)
			UI.frame(self, "fx/bloom", bloom_frame, Rect2(56, 260, 64, 64), 4, Color(1, 1, 1, 1.0 - bloom_t * 0.7))
	UI.frame(self, "chars/sapling", stage - 1, Rect2(72, 274, 32, 48), 5)

	var stage_label := "Garden stage %d of 5" % stage
	UI.text(self, stage_label, Vector2(118, 260), 10, UI.PAPER)
	UI.bar(self, Rect2(118, 266, 180, 6), GameData.stage_progress(save) * reveal, UI.MINT)
	var leaf_t := smoothstep(0.0, 1.0, clampf((_time - 0.4) / 0.7, 0.0, 1.0))
	var leaves := int(save.get("xp", 0)) - _leaf_gain + int(round(float(_leaf_gain) * leaf_t))
	var streak := int(finish_data.get("streak", save.get("streak", 0)))
	UI.text(self, "streak %d  -  %d leaves" % [streak, leaves], Vector2(118, 288), 8, UI.PAPER_DIM)
	var echoes := int(finish_data.get("echoes", GameData.echo_count(save)))
	if echoes > 0:
		var echo_word := "echo" if echoes == 1 else "echoes"
		var echo_verb := "returns" if echoes == 1 else "return"
		UI.text(self, "%d %s %s next time" % [echoes, echo_word, echo_verb], Vector2(118, 302), 8, UI.GOLD)
	else:
		UI.text(self, "no echoes waiting", Vector2(118, 302), 8, UI.MUTED)
	if grew:
		UI.text(self, "Your sapling grew.", Vector2(320, 288), 8, UI.MINT)
	UI.text(self, "best recall %d%%  -  match %d%%  -  focus %d%%" % [
		int(round(float(save.get("best", {}).get("recall", 0.0)) * 100.0)),
		int(round(float(save.get("best", {}).get("match", 0.0)) * 100.0)),
		int(round(float(save.get("best", {}).get("focus", 0.0)) * 100.0)),
	], Vector2(118, 318), 7, UI.MUTED)

	_button_rect = Rect2(412, 300, 160, 26)
	UI.button(self, _button_rect, "Back to the garden", _button_rect.has_point(_hover), _mouse_down and _button_rect.has_point(_hover), true, 9)


func _detail(skill: String, result: Dictionary) -> String:
	match skill:
		"recall":
			return "held %d of %d - best run %d" % [
				int(result.get("steps", 0)), int(result.get("total", 0)), int(result.get("best_seq", 0))
			]
		"match":
			return "%d pairs - %d misses" % [int(result.get("pairs", 0)), int(result.get("mismatches", 0))]
		"focus":
			return "%d caught - %d missed - %d moths" % [
				int(result.get("hits", 0)), int(result.get("misses", 0)), int(result.get("false_alarms", 0))
			]
	return ""
