extends Control
## A quiet title card: the night garden, the emblem, the name.
## Advances after a beat, or on any tap or key.

signal finished

const UI = preload("res://scripts/ui_kit.gd")

var audio: Node = null
var _time := 0.0
var _leaving := false


func setup(audio_ref: Node) -> void:
	audio = audio_ref


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	focus_mode = Control.FOCUS_ALL
	mouse_filter = Control.MOUSE_FILTER_STOP
	grab_focus.call_deferred()
	queue_redraw()


func _process(delta: float) -> void:
	_time += delta
	queue_redraw()
	if _time > 2.8 and not _leaving:
		_leave()


func _gui_input(event: InputEvent) -> void:
	if _leaving:
		return
	var tapped := false
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		tapped = true
	elif event is InputEventScreenTouch and event.pressed:
		tapped = true
	elif event is InputEventKey and event.pressed and not event.echo:
		tapped = true
	if tapped:
		if audio != null:
			audio.play("ui_confirm")
		_leave()


func _leave() -> void:
	_leaving = true
	finished.emit()


func _draw() -> void:
	UI.draw_sky(self)
	draw_rect(Rect2(Vector2.ZERO, UI.VIEW), Color(0.04, 0.045, 0.10, 0.30))

	var bob := sin(_time * 1.4) * 1.5
	UI.frame(self, "ui/emblem", 0, Rect2(288, 66 + bob, 64, 64), 1)
	UI.text_center(self, Rect2(0, 144, 640, 30), "MIND GARDEN", 24, UI.PAPER)
	UI.text_center(self, Rect2(0, 178, 640, 14), "tend your attention", 10, UI.MUTED)
	draw_line(Vector2(272, 202), Vector2(368, 202), Color(UI.GOLD, 0.45), 1.0)
	UI.text_center(self, Rect2(0, 212, 640, 12), "three quiet rounds  -  no scores to beat", 8, UI.PAPER_DIM)

	var pulse := 0.55 + 0.30 * absf(sin(_time * 1.6))
	UI.text_center(self, Rect2(0, 302, 640, 14), "tap to begin", 9, Color(UI.PAPER_DIM, pulse))

	var fx := 430.0 + sin(_time * 0.5) * 16.0
	var fy := 250.0 + cos(_time * 0.7) * 6.0
	UI.frame(self, "fx/motes", int(_time * 2.0) % 2, Rect2(fx, fy, 8, 8), 2, Color(1, 1, 1, 0.42))
