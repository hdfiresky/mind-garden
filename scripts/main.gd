extends Node2D
## Mind Garden: screen flow, session assembly, persistence, screenshots.

const GameData = preload("res://scripts/game_data.gd")
const AudioScript = preload("res://scripts/audio.gd")
const UI = preload("res://scripts/ui_kit.gd")
const TitleScreen = preload("res://scripts/title.gd")
const HubScreen = preload("res://scripts/hub.gd")
const RecallScreen = preload("res://scripts/recall.gd")
const MatchScreen = preload("res://scripts/match.gd")
const FocusScreen = preload("res://scripts/focus.gd")
const ResultsScreen = preload("res://scripts/results.gd")
const SettleScreen = preload("res://scripts/settle.gd")

const ROUND_COUNT := 3

var save: Dictionary = {}
var audio: Node = null
var host: Control = null
var screen: Control = null
var session := {"plan": [], "index": -1, "results": [], "summaries": []}

var save_path := GameData.SAVE_PATH
var shot_path := ""
var shot_screen := ""
var shot_delay := 2.2
var skip_title := false
var _shot_timer := -1.0


func _ready() -> void:
	_read_cli()
	# Phones get fractional scaling so the 16:9 stage fills the display height;
	# desktop keeps whole-number scaling. Either way the stage is centred.
	if OS.has_feature("mobile"):
		var win := get_window()
		win.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
	save = GameData.load_save(save_path)
	audio = AudioScript.new()
	audio.name = "Audio"
	add_child(audio)
	audio.set_muted(bool(save.get("muted", false)))

	var layer := CanvasLayer.new()
	layer.name = "Screens"
	add_child(layer)
	host = Control.new()
	host.name = "ScreenHost"
	layer.add_child(host)
	host.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	_install_cursor.call_deferred()

	if not shot_path.is_empty():
		_setup_shot()
		_shot_timer = shot_delay
	elif skip_title:
		show_hub()
	else:
		show_title()


func _process(delta: float) -> void:
	if _shot_timer > 0.0:
		_shot_timer -= delta
		if _shot_timer <= 0.0:
			_shot_timer = -1.0
			_capture()


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	if event.keycode == KEY_M:
		_toggle_mute()
	elif event.keycode == KEY_F11:
		var mode := DisplayServer.window_get_mode()
		if mode == DisplayServer.WINDOW_MODE_FULLSCREEN or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		else:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		UI.clear_cache()


func _read_cli() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			shot_path = arg.substr(7)
		elif arg.begins_with("--screen="):
			shot_screen = arg.substr(9)
		elif arg.begins_with("--shot-delay="):
			shot_delay = float(arg.substr(13))
		elif arg.begins_with("--save="):
			save_path = arg.substr(7)


func _install_cursor() -> void:
	var path := "res://assets/ui/icon_cursor.png"
	if ResourceLoader.exists(path):
		Input.set_custom_mouse_cursor(load(path), Input.CURSOR_ARROW, Vector2(2, 2))


# --- screens --------------------------------------------------------------

func _show(node: Control) -> void:
	# The outgoing screen stays under the new one until the fade finishes, so
	# transitions crossfade instead of dipping through an empty background.
	var old = screen
	screen = node
	host.add_child(node)
	node.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	node.modulate.a = 0.0
	var tween := create_tween()
	tween.tween_property(node, "modulate:a", 1.0, 0.18)
	if old != null and is_instance_valid(old):
		tween.tween_callback(old.queue_free)


func show_title() -> void:
	audio.music("garden")
	var title = TitleScreen.new()
	title.setup(audio)
	title.finished.connect(show_hub)
	_show(title)


func show_hub() -> void:
	audio.music("garden")
	var hub = HubScreen.new()
	hub.setup(save, audio)
	hub.practice_requested.connect(_start_session)
	hub.mute_toggled.connect(_toggle_mute)
	_show(hub)


func _show_settle(title: String, lines: Array, label: String, icon: String, callback: Callable, note: String = "") -> void:
	var node = SettleScreen.new()
	node.setup(title, lines, label, icon, audio, note)
	node.continue_pressed.connect(callback)
	_show(node)


func _toggle_mute() -> void:
	save["muted"] = not bool(save.get("muted", false))
	audio.set_muted(bool(save["muted"]))
	GameData.write_save(save, save_path)
	if not bool(save["muted"]):
		audio.play("ui_confirm")
	if screen != null and is_instance_valid(screen):
		screen.queue_redraw()


# --- session --------------------------------------------------------------

func _start_session() -> void:
	var plan: Array = GameData.next_plan(save)
	session = {"plan": plan, "index": -1, "results": [], "summaries": []}
	audio.music("practice")
	var names := PackedStringArray()
	for skill in plan:
		names.append(String(GameData.SKILL_NAMES.get(skill, skill)))
	_show_settle(
		"Today's practice",
		[
			"Three short rounds: %s." % ", ".join(names),
			"We begin with %s. There is no score to beat." % String(GameData.SKILL_NAMES.get(plan[0], plan[0])),
		],
		"Begin",
		"ui/emblem",
		_next_round,
		"about three minutes - stop whenever you like"
	)


func _make_round(skill: String):
	match skill:
		"recall":
			return RecallScreen.new()
		"match":
			return MatchScreen.new()
		"focus":
			return FocusScreen.new()
	return RecallScreen.new()


func _next_round() -> void:
	session["index"] = int(session["index"]) + 1
	if int(session["index"]) >= session["plan"].size():
		_finish_session()
		return
	var skill := String(session["plan"][int(session["index"])])
	var echo_data = null
	if skill == "recall" or skill == "match":
		echo_data = GameData.echo_for(save, skill)
	var node = _make_round(skill)
	node.setup(skill, GameData.difficulty(save, skill), echo_data, audio, {
		"round_index": int(session["index"]),
		"round_count": session["plan"].size(),
	})
	node.done.connect(_on_round_done)
	node.abandoned.connect(_on_round_abandoned)
	_show(node)


func _on_round_done(result: Dictionary) -> void:
	var skill := String(result.get("skill", "recall"))
	var summary := GameData.apply_round(save, result)
	session["results"].append(result)
	session["summaries"].append(summary)
	GameData.write_save(save, save_path)
	audio.play("round_end")

	var last_round: bool = int(session["index"]) >= int(session["plan"].size()) - 1
	var lines: Array = [
		GameData.insight(skill, result, summary),
		"Growth +%d leaves." % int(summary.get("xp_gain", 0)),
	]
	var echo_note := _echo_note(skill)
	_show_settle(
		"%s settled" % String(GameData.SKILL_NAMES.get(skill, "Practice")),
		lines,
		"See the garden" if last_round else "Continue",
		String(UI.SKILL_ICONS.get(skill, "ui/emblem")),
		_next_round,
		echo_note
	)


func _on_round_abandoned() -> void:
	audio.music("garden")
	show_hub()


func _echo_note(skill: String) -> String:
	var echoes: Dictionary = save.get("echoes", {})
	if skill == "recall":
		var sequence = echoes.get("recall", [])
		if sequence is Array and not sequence.is_empty():
			return "An echo of %d returns next session." % sequence.size()
	elif skill == "match":
		var pairs = echoes.get("match", [])
		if pairs is Array and not pairs.is_empty():
			var pair_word := "pair" if pairs.size() == 1 else "pairs"
			var pair_verb := "returns" if pairs.size() == 1 else "return"
			return "%d rune %s %s next session." % [pairs.size(), pair_word, pair_verb]
	return ""


func _finish_session() -> void:
	var finish_data := GameData.finish_session(save, session["results"])
	GameData.write_save(save, save_path)
	audio.music("garden")
	if int(finish_data["stage_after"]) > int(finish_data["stage_before"]):
		audio.play("growth")
	else:
		audio.play("streak")
	_show_results(save, session["results"], session["summaries"], finish_data)


func _show_results(save_data: Dictionary, results: Array, summaries: Array, finish_data: Dictionary) -> void:
	var node = ResultsScreen.new()
	node.setup(save_data, results, summaries, finish_data, audio)
	node.continue_pressed.connect(show_hub)
	_show(node)


# --- screenshots ----------------------------------------------------------

func _setup_shot() -> void:
	audio.set_muted(true)
	var shot_target := shot_screen
	var autostart := true
	var shot_difficulty := 0.4
	if shot_target.ends_with("_ready"):
		autostart = false
		shot_target = shot_target.trim_suffix("_ready")
	if shot_target.ends_with("_max"):
		shot_difficulty = 0.95
		shot_target = shot_target.trim_suffix("_max")
	match shot_target:
		"title":
			show_title()
		"recall", "match", "focus":
			var skill := shot_target
			var echo_data = null
			if skill == "recall":
				echo_data = [0, 2, 1, 3]
			elif skill == "match":
				echo_data = [[0, 2], [3, 5]]
			var node = _make_round(skill)
			node.setup(skill, shot_difficulty, echo_data, audio, {
				"round_index": 1,
				"round_count": ROUND_COUNT,
				"autostart": autostart,
			})
			_show(node)
		"results":
			_show_results_demo()
		"settle":
			_show_settle(
				"Recall settled",
				["That stretched you a little. You held 6 of 9 steps.", "Growth +14 leaves."],
				"Continue",
				"ui/icon_memory",
				func() -> void: pass,
				"An echo of 5 returns next session."
			)
		_:
			show_hub()


func _show_results_demo() -> void:
	var demo := save.duplicate(true)
	demo["xp"] = 268
	demo["streak"] = 4
	demo["ratings"] = {"recall": 4.6, "match": 3.2, "focus": 5.1}
	demo["best"] = {"recall": 0.86, "match": 0.74, "focus": 0.68}
	var demo_results: Array = [
		{"skill": "match", "accuracy": 0.74, "pairs": 4, "mismatches": 2, "flips": 14, "seconds": 38},
		{"skill": "focus", "accuracy": 0.61, "hits": 11, "misses": 5, "false_alarms": 2, "duration": 28},
		{"skill": "recall", "accuracy": 0.83, "steps": 10, "total": 12, "best_seq": 5},
	]
	var demo_summaries: Array = [
		{"skill": "match", "delta": 0.18, "xp_gain": 15},
		{"skill": "focus", "delta": 0.06, "xp_gain": 12},
		{"skill": "recall", "delta": -0.04, "xp_gain": 16},
	]
	var demo_finish := {
		"streak": 4,
		"streak_before": 3,
		"bonus": 4,
		"stage_before": 2,
		"stage_after": 3,
		"echoes": 2,
	}
	_show_results(demo, demo_results, demo_summaries, demo_finish)


func _capture() -> void:
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var folder := shot_path.get_base_dir()
	if not folder.is_empty():
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var error := image.save_png(shot_path)
	if error != OK:
		printerr("could not save screenshot: %s (%d)" % [shot_path, error])
	else:
		print("screenshot: %s %s" % [shot_path, image.get_size()])
	if screen != null and is_instance_valid(screen):
		screen.queue_free()
		screen = null
	await get_tree().process_frame
	UI.clear_cache()
	get_tree().quit(0 if error == OK else 1)
