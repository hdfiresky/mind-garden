extends "res://scripts/round_screen.gd"
## Pairing: turn two stones, match the runes. No timer, and misses are
## remembered as echoes for the next session.

const CARD := Vector2(48, 64)
const GAP := 12.0

var _rng := RandomNumberGenerator.new()
var _cards: Array = []
var _cols := 4
var _rows := 2
var _pairs_total := 3
var _origin := Vector2.ZERO
var _gap := GAP
var _flipped: Array[int] = []
var _pending: Array[int] = []
var _matched := 0
var _mismatches := 0
var _flips := 0
var _missed_pairs: Array = []
var _phase := "play"
var _phase_t := 0.0
var _hover_card := -1
var _spark_at := Vector2.ZERO
var _spark_t := 0.0
var _ripple_at := Vector2.ZERO
var _ripple_t := 0.0


func instruction_lines() -> Array:
	return [
		"Turn two stones. If their runes agree, the pair stays lit.",
		"No timer. A miss is remembered, and those runes return as an echo.",
	]


func hint_text() -> String:
	if _phase == "resolve":
		return "Not a pair - they settle back. Keep the runes in mind."
	if _phase == "settle":
		return "Every stone is lit."
	return "Flip two stones.  Pairs %d of %d  -  flips %d." % [_matched, _pairs_total, _flips]


func _start_round() -> void:
	_rng.randomize()
	_pairs_total = clampi(3 + int(round(difficulty * 3.0)), 3, 6)
	_cols = 4 if _pairs_total > 3 else 3
	_rows = int(ceil(float(_pairs_total * 2) / float(_cols)))
	_gap = 12.0 if _rows <= 2 else 6.0
	_deal()
	_phase = "play"
	_matched = 0
	_mismatches = 0
	_flips = 0
	_missed_pairs = []
	_flipped.clear()
	_pending.clear()
	_spark_t = 0.0
	_ripple_t = 0.0


func _deal() -> void:
	var echo_runes: Array[int] = []
	if echo is Array:
		for pair in echo:
			if pair is Array and pair.size() == 2:
				for rune in pair:
					var value := clampi(int(rune), 0, 5)
					if not echo_runes.has(value):
						echo_runes.append(value)

	var pair_runes: Array[int] = []
	for rune in echo_runes:
		if pair_runes.size() < _pairs_total:
			pair_runes.append(rune)
	var pool: Array[int] = []
	for rune in range(6):
		if not pair_runes.has(rune):
			pool.append(rune)
	pool.shuffle()
	while pair_runes.size() < _pairs_total and not pool.is_empty():
		pair_runes.append(pool.pop_back())

	var deck: Array[int] = []
	for rune in pair_runes:
		deck.append(rune)
		deck.append(rune)
	deck.shuffle()

	_cards.clear()
	for rune in deck:
		_cards.append({"rune": rune, "matched": false, "revealed": false, "anim": 1.0})
	var grid := Vector2(_cols * CARD.x + (_cols - 1) * _gap, _rows * CARD.y + (_rows - 1) * _gap)
	var center_y := 172.0 if _rows <= 2 else 84.0 + grid.y * 0.5
	_origin = Vector2(320.0 - grid.x * 0.5, center_y - grid.y * 0.5)


func _tick(delta: float) -> void:
	for card in _cards:
		if card.anim < 1.0:
			card.anim = minf(1.0, card.anim + delta / 0.12)
	if _spark_t > 0.0:
		_spark_t -= delta
	if _ripple_t > 0.0:
		_ripple_t -= delta
	match _phase:
		"resolve":
			_phase_t -= delta
			if _phase_t <= 0.0:
				for index in _pending:
					var card = _cards[index]
					card.revealed = false
					card.anim = 0.0
				_pending.clear()
				_flipped.clear()
				_phase = "play"
		"settle":
			_phase_t -= delta
			if _phase_t <= 0.0:
				_finish_round()


func _play_input(pos: Vector2) -> void:
	if _phase != "play" or paused:
		return
	for i in range(_cards.size()):
		if _card_rect(i).grow(2.0).has_point(pos):
			_flip(i)
			return


func _flip(index: int) -> void:
	var card = _cards[index]
	if card.matched or card.revealed:
		return
	card.revealed = true
	card.anim = 0.0
	_flips += 1
	play_sfx("flip")
	_flipped.append(index)
	if _flipped.size() < 2:
		return

	var first = _cards[_flipped[0]]
	var second = _cards[_flipped[1]]
	if first.rune == second.rune:
		first.matched = true
		second.matched = true
		first.revealed = true
		second.revealed = true
		_matched += 1
		_spark_at = _card_rect(_flipped[1]).get_center()
		_spark_t = 0.35
		play_sfx("match")
		_flipped.clear()
		if _matched >= _pairs_total:
			_phase = "settle"
			_phase_t = 0.9
	else:
		_mismatches += 1
		_add_missed([first.rune, second.rune])
		_ripple_at = _card_rect(_flipped[1]).get_center()
		_ripple_t = 0.45
		play_sfx("miss", 1.0, -2.0)
		_phase = "resolve"
		_phase_t = 0.9
		_pending = _flipped.duplicate()


func _add_missed(pair: Array) -> void:
	if _missed_pairs.size() >= 3:
		return
	for other in _missed_pairs:
		if (other[0] == pair[0] and other[1] == pair[1]) or (other[0] == pair[1] and other[1] == pair[0]):
			return
	_missed_pairs.append(pair.duplicate())


func _finish_round() -> void:
	var accuracy := float(_pairs_total) / float(_pairs_total + _mismatches)
	finish({
		"skill": "match",
		"accuracy": accuracy,
		"pairs": _pairs_total,
		"mismatches": _mismatches,
		"flips": _flips,
		"seconds": int(round(_play_time)),
		"missed_pairs": _missed_pairs,
	})


func _card_rect(index: int) -> Rect2:
	var col := index % _cols
	var row := int(index / _cols)
	return Rect2(_origin + Vector2(col * (CARD.x + _gap), row * (CARD.y + _gap)), CARD)


func _draw_play() -> void:
	var panel := Rect2(48, 52, 544, 244)
	UI.panel(self, panel)
	draw_rect(Rect2(56, 60, 528, 228), Color(0.06, 0.06, 0.14, 0.55))

	UI.text_center(self, Rect2(panel.position.x, 66, panel.size.x, 16), "Turn the stones", 10, UI.PAPER)
	UI.text(self, "%d of %d pairs" % [_matched, _pairs_total], Vector2(72, 76), 8, UI.MINT)
	UI.text(self, "%d flips" % _flips, Vector2(520, 76), 8, UI.MUTED)

	for i in range(_cards.size()):
		var card = _cards[i]
		var rect := _card_rect(i)
		var anim: float = card.anim
		var scale := maxf(absf(cos(anim * PI)), 0.06)
		var dest := Rect2(rect.position + Vector2((rect.size.x - rect.size.x * scale) * 0.5, 0), Vector2(rect.size.x * scale, rect.size.y))
		var show_front := (anim >= 0.5) == bool(card.revealed)
		var hovered: bool = rect.has_point(_hover) and _phase == "play" and not card.revealed and not card.matched

		if dest.size.x < 2.0:
			draw_rect(Rect2(dest.position.x, rect.position.y + 4, 1, rect.size.y - 8), UI.INK_SOFT)
			continue

		if show_front:
			UI.panel(self, dest, "ui/panel")
			if card.matched:
				draw_rect(dest.grow(-1.0), Color(UI.MINT, 0.16))
			var rune_w := 32.0 * scale
			var rune_rect := Rect2(Vector2(dest.get_center().x - rune_w * 0.5, rect.position.y + 16), Vector2(rune_w, 32))
			UI.frame(self, "ui/rune_sheet", int(card.rune), rune_rect, 6, Color.WHITE if not card.matched else Color(0.92, 1.0, 0.95))
			if card.matched:
				UI.outline(self, rect.grow(1.0), UI.MINT, 1.0)
		else:
			UI.frame(self, "ui/card_back", 0, dest, 1)
			if hovered:
				draw_rect(Rect2(rect.position.x, rect.position.y - 2, rect.size.x, 1), UI.PAPER_DIM)

		if hovered:
			UI.outline(self, rect.grow(1.0), UI.MINT, 1.0)

	if _spark_t > 0.0:
		var t := 1.0 - _spark_t / 0.35
		UI.frame(self, "fx/spark", clampi(int(t * 4.0), 0, 3), Rect2(_spark_at - Vector2(16, 16), Vector2(32, 32)), 4)
	if _ripple_t > 0.0:
		var t2 := 1.0 - _ripple_t / 0.45
		UI.frame(self, "fx/ripple", clampi(int(t2 * 3.0), 0, 2), Rect2(_ripple_at - Vector2(24, 24), Vector2(48, 48)), 3)
