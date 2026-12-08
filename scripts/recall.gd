extends "res://scripts/round_screen.gd"
## Recall: watch a sequence of four lantern orbs, then tap it back.
## Three sequences; a miss reveals the rest so the pattern is learned,
## and the longest failed sequence returns as an echo next session.

const SEQ_COUNT := 3

var ORB_COLORS := [UI.VIOLET, UI.MINT, UI.AMBER, UI.SKY_BLUE]

var _rng := RandomNumberGenerator.new()
var _seq: Array[int] = []
var _pips: Array[int] = []
var _length := 3
var _seq_index := 0
var _is_echo := false
var _echo_parts: Array[int] = []
var _phase := "show"
var _phase_t := 0.0
var _show_idx := 0
var _lit := -1
var _input_pos := 0
var _attempts := 0
var _steps_ok := 0
var _best_seq := 0
var _failed: Array = []
var _feedback := ""
var _spark_at := -1
var _spark_t := 0.0
var _ripple_at := -1
var _ripple_t := 0.0


func instruction_lines() -> Array:
	return [
		"Four lanterns flash in an order. Watch, then tap the same order back.",
		"Three sequences. A miss reveals the rest, so the pattern still settles in.",
	]


func hint_text() -> String:
	if not _feedback.is_empty():
		return _feedback
	match _phase:
		"show":
			return "Watch the lanterns."
		"reveal":
			return "Watch the rest - this is how it sticks."
		"input":
			return "Tap the orbs in order. Keys 1-4 work too."
	return "Breathe. The sequence will wait."


func _start_round() -> void:
	_rng.randomize()
	_length = clampi(3 + int(round(difficulty * 4.0)), 3, 7)
	_seq_index = 0
	_attempts = 0
	_steps_ok = 0
	_best_seq = 0
	_failed = []
	_echo_parts = []
	if echo is Array and echo.size() >= 3 and echo.size() <= 9:
		for value in echo:
			_echo_parts.append(clampi(int(value), 0, 3))
	_next_sequence()


func _next_sequence() -> void:
	_seq_index += 1
	if _seq_index > SEQ_COUNT:
		_finish_round()
		return
	_seq.clear()
	_pips.clear()
	_is_echo = _seq_index == 1 and not _echo_parts.is_empty()
	if _is_echo:
		for value in _echo_parts:
			_seq.append(value)
	else:
		for i in range(_length):
			_seq.append(_rng.randi_range(0, 3))
	for i in range(_seq.size()):
		_pips.append(0)

	_show_idx = 0
	_lit = -1
	_input_pos = 0
	_phase = "show"
	_phase_t = 0.8 if _seq_index == 1 else 0.5
	_feedback = "An echo returns - watch." if _is_echo else "Watch the lanterns."
	_spark_t = 0.0
	_ripple_t = 0.0


func _tick(delta: float) -> void:
	if _spark_t > 0.0:
		_spark_t -= delta
	if _ripple_t > 0.0:
		_ripple_t -= delta
	match _phase:
		"show", "reveal":
			_phase_t -= delta
			if _phase_t > 0.0:
				return
			if _lit >= 0:
				_lit = -1
				_phase_t = 0.14
				if _show_idx >= _seq.size():
					_end_watching()
				return
			if _show_idx >= _seq.size():
				_end_watching()
				return
			_lit = _seq[_show_idx]
			if _phase == "reveal" and _show_idx < _pips.size():
				_pips[_show_idx] = 1
			_show_idx += 1
			_phase_t = 0.42
			play_sfx("orb_%d" % (_lit + 1), 1.0, -4.0)
		"gap":
			_phase_t -= delta
			if _phase_t <= 0.0:
				_next_sequence()
		"input":
			pass


func _end_watching() -> void:
	_lit = -1
	if _phase == "reveal":
		_phase = "gap"
		_phase_t = 0.55
		_feedback = "Good. The next echo is yours."
	else:
		_begin_input()


func _begin_input() -> void:
	_phase = "input"
	_lit = -1
	_input_pos = 0
	_feedback = "Your turn - tap the order."


func _press_orb(index: int) -> void:
	if _phase != "input" or paused:
		return
	_attempts += 1
	if index == _seq[_input_pos]:
		_steps_ok += 1
		_pips[_input_pos] = 1
		_input_pos += 1
		_spark_at = index
		_spark_t = 0.32
		play_sfx("orb_%d" % (index + 1), 1.0, -2.0)
		if _input_pos >= _seq.size():
			_best_seq = maxi(_best_seq, _seq.size())
			_length = clampi(maxi(_length, _seq.size()) + 1, 3, 9)
			_feedback = "Held. The lanterns grow a little."
			_phase = "gap"
			_phase_t = 0.75
			_lit = -1
		else:
			_lit = index
			_phase_t = 0.14
	else:
		_failed.append(_seq.duplicate())
		_length = maxi(3, _seq.size() - 1)
		_ripple_at = index
		_ripple_t = 0.45
		play_sfx("miss", 1.0, -2.0)
		_feedback = "Not quite - watch the rest."
		_phase = "reveal"
		_show_idx = _input_pos
		_lit = -1
		_phase_t = 0.55


func _finish_round() -> void:
	var accuracy := 0.0 if _attempts == 0 else float(_steps_ok) / float(_attempts)
	finish({
		"skill": "recall",
		"accuracy": accuracy,
		"steps": _steps_ok,
		"total": _attempts,
		"best_seq": _best_seq,
		"failed_sequences": _failed,
		"sequences": SEQ_COUNT,
	})


func _play_input(pos: Vector2) -> void:
	for i in range(4):
		if _orb_rect(i).grow(6.0).has_point(pos):
			_press_orb(i)
			return


func _key_input(event: InputEventKey) -> void:
	var index := -1
	match event.keycode:
		KEY_1, KEY_KP_1:
			index = 0
		KEY_2, KEY_KP_2:
			index = 1
		KEY_3, KEY_KP_3:
			index = 2
		KEY_4, KEY_KP_4:
			index = 3
	if index >= 0:
		_press_orb(index)


func _orb_rect(index: int) -> Rect2:
	return Rect2(220 + index * 56, 224, 32, 32)


func _draw_play() -> void:
	var panel := Rect2(48, 52, 544, 244)
	UI.panel(self, panel)
	draw_rect(Rect2(56, 60, 528, 228), Color(0.06, 0.06, 0.14, 0.55))

	var label := "Watch the sequence"
	if _phase == "input":
		label = "Your turn"
	elif _phase == "reveal":
		label = "Watch the rest"
	elif _phase == "gap":
		label = "Held"
	UI.text_center(self, Rect2(panel.position.x, 68, panel.size.x, 18), label, 11, UI.PAPER)
	UI.text_center(self, Rect2(panel.position.x, 84, panel.size.x, 12), "sequence %d of %d" % [_seq_index, SEQ_COUNT], 8, UI.MUTED)

	if _phase == "show" and _is_echo:
		UI.text(self, "echo", Vector2(500, 74), 8, UI.GOLD)

	# The stage orb.
	var stage_center := Vector2(320, 142)
	if _lit >= 0:
		UI.frame(self, "fx/focus_ring", int(_time * 3.6) % 3, Rect2(stage_center - Vector2(48, 48), Vector2(96, 96)), 3, Color(1, 1, 1, 0.8))
		UI.frame(self, "ui/orb", _lit, Rect2(stage_center - Vector2(32, 32), Vector2(64, 64)), 4)
	else:
		var dim := Color(1, 1, 1, 0.18)
		UI.frame(self, "ui/orb", 0, Rect2(stage_center - Vector2(32, 32), Vector2(64, 64)), 4, dim)

	# Sequence pips.
	var pip_gap := 9.0
	var start := 320.0 - (_seq.size() - 1) * pip_gap * 0.5
	for i in range(_seq.size()):
		var color := Color(0.28, 0.26, 0.38)
		if i < _input_pos:
			color = UI.MINT
		elif _phase == "show" and i == _show_idx - 1:
			color = UI.AMBER
		draw_rect(Rect2(start + i * pip_gap - 2, 192, 5, 5), color)

	# Orb buttons.
	for i in range(4):
		var rect := _orb_rect(i)
		var lit := _lit == i
		var tint := Color.WHITE if lit else Color(1, 1, 1, 0.72)
		if _phase == "input" and rect.grow(6.0).has_point(_hover):
			UI.outline(self, rect.grow(3.0), ORB_COLORS[i], 1.0)
			tint = Color.WHITE
		UI.frame(self, "ui/orb", i, rect, 4, tint)
		UI.text_center(self, Rect2(rect.position.x, rect.end.y + 2, rect.size.x, 10), str(i + 1), 8, UI.MUTED)
		if _spark_t > 0.0 and _spark_at == i:
			var t := 1.0 - _spark_t / 0.32
			UI.frame(self, "fx/spark", clampi(int(t * 4.0), 0, 3), Rect2(rect.get_center() - Vector2(16, 16), Vector2(32, 32)), 4)
		if _ripple_t > 0.0 and _ripple_at == i:
			var t2 := 1.0 - _ripple_t / 0.45
			UI.frame(self, "fx/ripple", clampi(int(t2 * 3.0), 0, 2), Rect2(rect.get_center() - Vector2(24, 24), Vector2(48, 48)), 3)

	UI.text_center(self, Rect2(panel.position.x, 272, panel.size.x, 12), "sequences grow to %d" % _length, 8, UI.MUTED)
