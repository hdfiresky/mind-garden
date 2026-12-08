extends Control
## Shared chrome for one practice round: header, progress, ready and pause
## overlays, footer hint. Subclasses implement the play field.

signal done(result: Dictionary)
signal abandoned

const UI = preload("res://scripts/ui_kit.gd")
const GameData = preload("res://scripts/game_data.gd")

var difficulty := 0.0
var echo = null
var audio: Node = null
var opts: Dictionary = {}
var skill := "recall"
var state := "ready"
var paused := false
var round_index := 0
var round_count := 3

var _hover := Vector2(-1000, -1000)
var _mouse_down := false
var _time := 0.0
var _play_time := 0.0
var _ready_button := Rect2()
var _resume_button := Rect2()
var _leave_button := Rect2()
var _pause_button := Rect2()


func setup(skill_id: String, diff: float, echo_data, audio_ref, options: Dictionary = {}) -> void:
	skill = skill_id
	difficulty = clampf(diff, 0.0, 1.0)
	echo = echo_data
	audio = audio_ref
	opts = options
	round_index = int(options.get("round_index", 0))
	round_count = int(options.get("round_count", 3))


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	focus_mode = Control.FOCUS_ALL
	mouse_filter = Control.MOUSE_FILTER_STOP
	if bool(opts.get("autostart", false)):
		_begin.call_deferred()
	else:
		grab_focus.call_deferred()
	queue_redraw()


func _process(delta: float) -> void:
	_time += delta
	if state == "play" and not paused:
		_play_time += delta
		_tick(delta)
	queue_redraw()


# --- subclass hooks -------------------------------------------------------

func _start_round() -> void:
	pass


func _tick(_delta: float) -> void:
	pass


func _draw_play() -> void:
	pass


func _play_input(_pos: Vector2) -> void:
	pass


func _key_input(_event: InputEventKey) -> void:
	pass


func hint_text() -> String:
	return "Take your time."


func instruction_lines() -> Array:
	return ["Take a breath. There is no clock here."]


func echo_line() -> String:
	if echo is Array and not echo.is_empty():
		return "An echo from your last practice returns first."
	return ""


func play_sfx(name: String, pitch: float = 1.0, volume_db: float = 0.0) -> void:
	if audio != null:
		audio.play(name, pitch, volume_db)


# --- flow -----------------------------------------------------------------

func _begin() -> void:
	if state != "ready":
		return
	state = "play"
	paused = false
	_play_time = 0.0
	play_sfx("round_start")
	_start_round()
	grab_focus()
	queue_redraw()


func finish(result: Dictionary) -> void:
	if state == "done":
		return
	state = "done"
	done.emit(result)


# --- input ----------------------------------------------------------------

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and state == "play" and not paused:
		paused = true
		play_sfx("pause")
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_mouse_down = event.pressed
			if event.pressed:
				_handle_click(event.position)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if state == "play":
				paused = not paused
				play_sfx("pause")
				queue_redraw()
			return
		if paused:
			return
		if state == "ready":
			if event.keycode in [KEY_ENTER, KEY_SPACE, KEY_KP_ENTER]:
				_begin()
			return
		if state == "play":
			_key_input(event)


func _handle_click(pos: Vector2) -> void:
	if paused:
		if _resume_button.has_point(pos):
			paused = false
			play_sfx("ui_confirm")
		elif _leave_button.has_point(pos):
			abandoned.emit()
		return
	if state == "ready":
		if _ready_button.has_point(pos):
			_begin()
		return
	if state == "play":
		if _pause_button.has_point(pos):
			paused = true
			play_sfx("pause")
			return
		_play_input(pos)


# --- drawing --------------------------------------------------------------

func _draw() -> void:
	UI.draw_sky(self)
	UI.draw_ground(self, 312.0, 640.0)
	draw_rect(Rect2(Vector2.ZERO, UI.VIEW), Color(0.05, 0.05, 0.12, 0.42))
	_draw_play()
	_draw_chrome()
	if state == "ready":
		_draw_ready()
	if paused:
		_draw_pause()


func _draw_chrome() -> void:
	UI.panel(self, Rect2(8, 6, 624, 32))
	UI.icon(self, UI.SKILL_ICONS.get(skill, "ui/icon_memory"), Vector2(18, 14))
	var name := String(GameData.SKILL_NAMES.get(skill, "Practice")).to_upper()
	UI.text(self, name, Vector2(40, 26), 10, UI.PAPER)
	UI.text(self, String(GameData.SKILL_BLURBS.get(skill, "")), Vector2(40 + UI.text_width(name, 10) + 10, 26), 8, UI.MUTED)

	UI.dots(self, 522, 22, round_count, round_index)

	_pause_button = Rect2(600, 12, 24, 20)
	UI.panel(self, _pause_button)
	UI.icon(self, "ui/icon_pause", _pause_button.position + Vector2(4, 2))

	UI.panel(self, Rect2(8, 312, 624, 40))
	var hint := "Take your time. The round begins when you are ready." if state == "ready" else hint_text()
	var lines := UI.wrap_text(hint, 592, 8)
	var y := 312.0 + 15.0
	for line in lines:
		draw_string(UI.font(), Vector2(24, y), line, HORIZONTAL_ALIGNMENT_CENTER, 592, 8, UI.PAPER_DIM)
		y += 12.0
	if lines.is_empty():
		UI.text_center(self, Rect2(8, 312, 624, 40), hint, 8, UI.PAPER_DIM)


func _draw_ready() -> void:
	UI.scrim(self, 0.62)
	var panel := Rect2(128, 72, 384, 212)
	UI.panel(self, panel)
	UI.icon(self, UI.SKILL_ICONS.get(skill, "ui/icon_memory"), Vector2(312, 84))
	var title := String(GameData.SKILL_NAMES.get(skill, "Practice"))
	UI.text_center(self, Rect2(panel.position.x, 104, panel.size.x, 22), title, 16, UI.PAPER)
	UI.text_center(self, Rect2(panel.position.x, 122, panel.size.x, 14), "a short practice, at your pace", 8, UI.MUTED)

	var y := 142.0
	for line in instruction_lines():
		var block := Rect2(panel.position.x + 26, y, panel.size.x - 52, 40)
		var used := UI.text_block(self, String(line), block, 9, UI.PAPER_DIM, 2.0)
		y += used + 2.0

	var echo_text := echo_line()
	if not echo_text.is_empty():
		UI.text_center(self, Rect2(panel.position.x + 20, 222, panel.size.x - 40, 14), echo_text, 8, UI.GOLD)

	_ready_button = Rect2(232, 242, 176, 26)
	UI.button(self, _ready_button, "I'm ready", _ready_button.has_point(_hover), _mouse_down and _ready_button.has_point(_hover))
	UI.text_center(self, Rect2(panel.position.x, 272, panel.size.x, 10), "Enter to begin  -  Esc pauses", 7, UI.MUTED)


func _draw_pause() -> void:
	UI.scrim(self, 0.66)
	var panel := Rect2(200, 96, 240, 168)
	UI.panel(self, panel)
	UI.text_center(self, Rect2(panel.position.x, 112, panel.size.x, 20), "Paused", 16, UI.PAPER)
	UI.text_center(self, Rect2(panel.position.x, 134, panel.size.x, 14), "The round waits for you.", 8, UI.MUTED)

	_resume_button = Rect2(232, 164, 176, 26)
	UI.button(self, _resume_button, "Resume", _resume_button.has_point(_hover), _mouse_down and _resume_button.has_point(_hover))

	_leave_button = Rect2(232, 200, 176, 24)
	UI.button(self, _leave_button, "Leave practice", _leave_button.has_point(_hover), _mouse_down and _leave_button.has_point(_hover), true, 9)
	UI.text_center(self, Rect2(panel.position.x, 234, panel.size.x, 12), "Progress from finished rounds is kept.", 7, UI.MUTED)
