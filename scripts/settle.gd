extends Control
## Small interstitial between rounds: one calm insight and a continue button.

signal continue_pressed

const UI = preload("res://scripts/ui_kit.gd")

var title := ""
var lines: Array = []
var button_label := "Continue"
var icon_key := "ui/emblem"
var note := ""
var audio: Node = null

var _hover := Vector2(-1000, -1000)
var _mouse_down := false
var _button_rect := Rect2()


func setup(title_text: String, body_lines: Array, label: String, icon_name: String, audio_ref: Node, footer: String = "") -> void:
	title = title_text
	lines = body_lines
	button_label = label
	icon_key = icon_name
	audio = audio_ref
	note = footer


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	focus_mode = Control.FOCUS_ALL
	mouse_filter = Control.MOUSE_FILTER_STOP
	grab_focus.call_deferred()
	queue_redraw()


func _process(_delta: float) -> void:
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_mouse_down = event.pressed
		if event.pressed and _button_rect.has_point(event.position):
			_continue()
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_ENTER, KEY_SPACE, KEY_KP_ENTER]:
			_continue()


func _continue() -> void:
	if audio != null:
		audio.play("ui_confirm")
	continue_pressed.emit()


func _draw() -> void:
	UI.draw_sky(self)
	UI.draw_ground(self, 316.0, 640.0)
	UI.scrim(self, 0.62)
	var panel := Rect2(128, 74, 384, 204)
	UI.panel(self, panel)

	var icon_pos := Vector2(312, 88)
	UI.icon(self, icon_key, icon_pos)
	UI.text_center(self, Rect2(panel.position.x, 108, panel.size.x, 24), title, 16, UI.PAPER)

	var y := 142.0
	for line in lines:
		var block := Rect2(panel.position.x + 26, y, panel.size.x - 52, 30)
		UI.text_block(self, String(line), block, 9, UI.PAPER_DIM, 3.0)
		y += 30.0

	if not note.is_empty():
		UI.text_center(self, Rect2(panel.position.x + 20, 212, panel.size.x - 40, 14), note, 8, UI.GOLD)

	_button_rect = Rect2(232, 236, 176, 26)
	UI.button(self, _button_rect, button_label, _button_rect.has_point(_hover), _mouse_down and _button_rect.has_point(_hover))
