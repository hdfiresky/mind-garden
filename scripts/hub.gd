extends Control
## The garden hub: three practice stations, the sapling, Lumen, and the
## day's plan. Clicking a station explains it; the button starts a session.

signal practice_requested
signal mute_toggled

const UI = preload("res://scripts/ui_kit.gd")
const GameData = preload("res://scripts/game_data.gd")

var save: Dictionary = {}
var audio: Node = null
var _time := 0.0
var _hover := Vector2(-1000, -1000)
var _hover_station := ""
var _selected := ""
var _begin_rect := Rect2()
var _mute_rect := Rect2()

const STATIONS := [
	{
		"id": "recall", "x": 280.0, "y": 296.0, "icon": "ui/icon_memory",
		"prop": "world/lantern", "frames": 2,
		"line": "Lanterns hold a sequence. Watch, then repeat it back.",
	},
	{
		"id": "match", "x": 400.0, "y": 296.0, "icon": "ui/icon_match",
		"prop": "world/pond", "frames": 1,
		"line": "Turn two stones. Matching runes stay lit.",
	},
	{
		"id": "focus", "x": 520.0, "y": 296.0, "icon": "ui/icon_focus",
		"prop": "world/shrine", "frames": 1,
		"line": "Follow the gold fireflies. Let the grey moths drift by.",
	},
]

const FLOWERS := [
	Vector2(252, 306), Vector2(336, 312), Vector2(356, 304), Vector2(452, 310),
	Vector2(478, 306), Vector2(244, 318), Vector2(268, 306), Vector2(312, 306),
	Vector2(344, 318), Vector2(364, 312), Vector2(432, 306), Vector2(444, 318),
	Vector2(492, 306), Vector2(492, 318), Vector2(256, 310), Vector2(384, 318),
]
const STONES := [Vector2(320, 314), Vector2(430, 318)]


func setup(save_data: Dictionary, audio_ref: Node) -> void:
	save = save_data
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


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
		var station := _station_at(event.position)
		_hover_station = String(station.get("id", ""))
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		if _begin_rect.has_point(event.position):
			if audio != null:
				audio.play("ui_confirm")
			practice_requested.emit()
			return
		if _mute_rect.has_point(event.position):
			mute_toggled.emit()
			return
		var station := _station_at(event.position)
		if not station.is_empty():
			_selected = String(station.id)
			if audio != null:
				audio.play("ui_move")
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_ENTER, KEY_SPACE, KEY_KP_ENTER]:
			if audio != null:
				audio.play("ui_confirm")
			practice_requested.emit()


func _station_at(pos: Vector2) -> Dictionary:
	for station in STATIONS:
		var rect := Rect2(station.x - 28, station.y - 48, 56, 58)
		if rect.has_point(pos):
			return station
	return {}


func _station(id: String) -> Dictionary:
	for station in STATIONS:
		if String(station.id) == id:
			return station
	return {}


func _bubble_text() -> String:
	if _selected.is_empty():
		return "Your mind is a garden. Three short rounds today - no scores to beat."
	var station := _station(_selected)
	if not station.is_empty():
		return String(station.line)
	return "Your mind is a garden."


func _draw() -> void:
	UI.draw_sky(self)
	UI.draw_ground(self, 296.0, 240.0, 560.0)
	_draw_path_and_depth()

	# Quiet garden dressing behind the stations.
	UI.frame(self, "world/bench", 0, Rect2(456, 304, 32, 16), 1, Color(1, 1, 1, 0.9))
	var flower_count := mini(FLOWERS.size(), 8 + GameData.flower_count(save))
	for i in range(flower_count):
		var pos: Vector2 = FLOWERS[i]
		var key := "world/flower_a" if i % 2 == 0 else "world/flower_b"
		var sway := sin(_time * 1.4 + i) * 0.6
		UI.frame(self, key, 0, Rect2(pos.x + sway, pos.y - 12, 16, 16), 1, Color(1, 1, 1, 0.95))
	for pos in STONES:
		UI.frame(self, "world/stone", 0, Rect2(pos.x - 8, pos.y - 12, 16, 16), 1, Color(1, 1, 1, 0.9))

	# The sapling grows where the trail begins, the garden's quiet centrepiece.
	var stage := GameData.garden_stage(save)
	UI.frame(self, "chars/sapling", stage - 1, Rect2(342, 270, 32, 48), 5)
	for pip in range(5):
		var pip_rect := Rect2(344 + pip * 7, 323, 4, 3)
		draw_rect(pip_rect, UI.MINT if pip < stage else Color(0.30, 0.28, 0.40))

	for station in STATIONS:
		var id := String(station.id)
		var lit := (_hover_station == id or _selected == id)
		var sprint := UI.skill_color(id)
		var bob := sin(_time * 1.8 + station.x * 0.01) * 1.0
		var prop_h: float = 40.0 if id == "focus" else 32.0
		var prop_top: float = float(station.y) - prop_h
		if id == "recall":
			UI.frame(self, "world/lantern", int(_time * 2.0) % 2, Rect2(station.x - 8, station.y - 32, 16, 32), 2)
		elif id == "match":
			UI.frame(self, "world/pond", 0, Rect2(station.x - 24, station.y - 32, 48, 32), 1)
		else:
			UI.frame(self, "world/shrine", 0, Rect2(station.x - 16, station.y - 40, 32, 40), 1)

		# The skill badge sits on its station, tied by a thin stem.
		var badge_y: float = prop_top - 24.0 + bob * 0.6
		draw_line(Vector2(station.x, badge_y + 18), Vector2(station.x, prop_top - 1), Color(sprint, 0.38), 1.0)
		var badge := Rect2(station.x - 9, badge_y, 18, 18)
		UI.panel(self, badge, "ui/panel")
		UI.icon(self, String(station.icon), badge.position + Vector2(1, 1))
		if lit:
			UI.outline(self, Rect2(station.x - 26, badge_y - 4, 52, station.y - badge_y + 8), sprint, 1.0)
		UI.text_center(self, Rect2(station.x - 32, 334, 64, 10), String(GameData.SKILL_NAMES[id]), 8, UI.PAPER if lit else UI.PAPER_DIM)

	# Lumen drifts above the garden.
	var guide_y := 146.0
	UI.frame(self, "chars/guide", int(_time * 5.0) % 4, Rect2(300, guide_y, 20, 24), 4)
	var critter_y := 122.0 + sin(_time * 2.6 + 1.0) * 4.0
	UI.frame(self, "chars/critter", int(_time * 6.0) % 2, Rect2(470, critter_y, 12, 12), 2, Color(1, 1, 1, 0.85))
	for i in range(7):
		var mx := 258.0 + float((i * 61) % 360) + sin(_time * 0.4 + i * 1.3) * 9.0
		var my := 150.0 + float((i * 43) % 120) + cos(_time * 0.55 + i) * 6.0
		UI.frame(self, "fx/motes", int(_time * 2.0 + i) % 2, Rect2(mx, my, 8, 8), 2, Color(1, 1, 1, 0.32))

	_draw_bubble()
	_draw_plan_panel()
	_draw_top_bar()


func _draw_path_and_depth() -> void:
	# A trodden trail leaves through the lower edge and narrows to the horizon.
	var near_l := 334.0
	var near_r := 374.0
	var far_l := 355.0
	var far_r := 361.0
	draw_colored_polygon(PackedVector2Array([
		Vector2(near_l, 360), Vector2(near_r, 360),
		Vector2(far_r, 296), Vector2(far_l, 296),
	]), Color(0.36, 0.25, 0.18, 0.85))
	# Frayed edges, so it does not read as a cut-out slab.
	var edge := Color(0.29, 0.20, 0.15, 0.55)
	draw_line(Vector2(near_l, 360), Vector2(far_l, 296), edge, 1.0)
	draw_line(Vector2(near_r, 360), Vector2(far_r, 296), edge, 1.0)
	for pebble in [[346.0, 350.0, 3.0], [362.0, 339.0, 2.0], [352.0, 330.0, 2.0],
			[364.0, 320.0, 3.0], [357.0, 310.0, 2.0], [350.0, 341.0, 2.0]]:
		draw_rect(Rect2(pebble[0], pebble[1], pebble[2], 2), Color(0.44, 0.33, 0.24, 0.75))
	# The near edge of the garden settles into shadow.
	for i in range(10):
		draw_rect(Rect2(0, 340 + i * 2.0, UI.VIEW.x, 2), Color(0.03, 0.03, 0.07, 0.005 * float(i + 1)))


func _draw_top_bar() -> void:
	UI.panel(self, Rect2(8, 6, 624, 40))
	UI.icon(self, "ui/emblem", Vector2(16, 10))
	UI.text(self, "MIND GARDEN", Vector2(56, 30), 16, UI.PAPER)
	UI.text(self, "tend your attention", Vector2(56, 42), 8, UI.MUTED)

	var streak := int(save.get("streak", 0))
	UI.chip(self, Rect2(404, 14, 88, 24), "ui/icon_streak", str(streak) if streak > 0 else "new")
	UI.chip(self, Rect2(498, 14, 84, 24), "ui/icon_leaf", str(int(save.get("xp", 0))))

	_mute_rect = Rect2(590, 14, 24, 24)
	UI.panel(self, _mute_rect)
	UI.icon(self, "ui/icon_sound", _mute_rect.position + Vector2(4, 4))
	if bool(save.get("muted", false)):
		draw_line(_mute_rect.position + Vector2(5, 6), _mute_rect.position + Vector2(19, 20), UI.CLAY, 2.0)


func _draw_bubble() -> void:
	var bubble := Rect2(250, 56, 366, 58)
	UI.panel(self, bubble)
	UI.text(self, "LUMEN", bubble.position + Vector2(12, 14), 7, UI.GOLD)
	UI.text_block(self, _bubble_text(), Rect2(bubble.position + Vector2(12, 20), Vector2(bubble.size.x - 24, 34)), 9, UI.PAPER_DIM, 2.0)


func _draw_plan_panel() -> void:
	UI.panel(self, Rect2(16, 52, 216, 252))
	UI.text(self, "TODAY'S PRACTICE", Vector2(28, 74), 8, UI.MUTED)

	var row_y := 86.0
	var plan: Array = GameData.next_plan(save)
	for id_value in plan:
		var id := String(id_value)
		var station := _station(id)
		if station.is_empty():
			continue
		var row := Rect2(24, row_y, 200, 34)
		var active := _hover_station == id or _selected == id
		if active:
			draw_rect(row, Color(UI.skill_color(id), 0.16))
			draw_rect(Rect2(row.position.x, row.position.y, 2, row.size.y), UI.skill_color(id))
		UI.icon(self, String(station.icon), Vector2(30, row_y + 8))
		UI.text(self, String(GameData.SKILL_NAMES[id]), Vector2(52, row_y + 14), 10, UI.PAPER)
		UI.text(self, String(GameData.SKILL_BLURBS[id]), Vector2(52, row_y + 26), 8, UI.MUTED)
		var rating := float(save.get("ratings", {}).get(id, 3.0))
		var pips := int(round(rating * 0.5))
		for p in range(5):
			var pip := Rect2(188 + p * 7, row_y + 13, 4, 4)
			draw_rect(pip, UI.skill_color(id) if p < pips else Color(0.3, 0.28, 0.4))
		row_y += 36.0

	draw_line(Vector2(28, 198), Vector2(220, 198), UI.INK_SOFT, 1.0)
	UI.text(self, "3 rounds  -  about 3 minutes", Vector2(28, 212), 8, UI.MUTED)

	_begin_rect = Rect2(28, 220, 192, 26)
	UI.button(self, _begin_rect, "Begin practice", _begin_rect.has_point(_hover), false)

	var echo_n := GameData.echo_count(save)
	if echo_n > 0:
		UI.text(self, "%d echo%s return%s today" % [echo_n, "es" if echo_n != 1 else "", "" if echo_n != 1 else "s"], Vector2(28, 260), 8, UI.GOLD)
	else:
		UI.text(self, "no echoes waiting", Vector2(28, 260), 8, UI.MUTED)
	UI.text(self, "sapling stage %d of 5" % GameData.garden_stage(save), Vector2(28, 276), 8, UI.PAPER_DIM)
	UI.bar(self, Rect2(28, 282, 192, 5), GameData.stage_progress(save), UI.MINT)
