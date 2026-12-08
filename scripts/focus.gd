extends "res://scripts/round_screen.gd"
## Focus: catch golden fireflies, let the grey moths drift by. Sustained
## attention for about half a minute, with no penalty for a quiet moment.

const INNER := Rect2(64, 62, 512, 226)

var _rng := RandomNumberGenerator.new()
var _left := 28.0
var _duration := 28.0
var _spawn_t := 0.4
var _spawn_interval := 1.1
var _lifetime := 2.0
var _moth_chance := 0.2
var _entities: Array = []
var _hits := 0
var _misses := 0
var _false_alarms := 0
var _reaction_total := 0.0
var _phase := "play"
var _phase_t := 0.0
var _spark_at := Vector2.ZERO
var _spark_t := 0.0
var _ripple_at := Vector2.ZERO
var _ripple_t := 0.0


func instruction_lines() -> Array:
	return [
		"Golden fireflies are yours to catch. Grey moths are not.",
		"About half a minute. Missing one is fine - attention comes back.",
	]


func hint_text() -> String:
	if _phase == "settle":
		return "That is enough for today. Let the last lights settle."
	if _left > _duration - 3.0:
		return "Breathe out, then follow the gold. Let the grey drift by."
	return "Caught %d  -  missed %d  -  moths touched %d" % [_hits, _misses, _false_alarms]


func _start_round() -> void:
	_rng.randomize()
	_duration = 24.0 + 8.0 * difficulty
	_left = _duration
	_spawn_interval = 1.15 - 0.45 * difficulty
	_lifetime = 2.15 - 0.7 * difficulty
	_moth_chance = 0.16 + 0.24 * difficulty
	_spawn_t = 0.8
	_entities.clear()
	_hits = 0
	_misses = 0
	_false_alarms = 0
	_reaction_total = 0.0
	_phase = "play"
	_phase_t = 0.0
	_spawn_t = 0.8


func _tick(delta: float) -> void:
	if _spark_t > 0.0:
		_spark_t -= delta
	if _ripple_t > 0.0:
		_ripple_t -= delta

	if _phase == "settle":
		_phase_t -= delta
		if _phase_t <= 0.0:
			_finish_round()
		return

	_left -= delta
	_spawn_t -= delta
	if _spawn_t <= 0.0 and _left > 0.4:
		_spawn()
		_spawn_t = _spawn_interval * _rng.randf_range(0.72, 1.25)

	for entity in _entities.duplicate():
		entity.life -= delta
		entity.phase += delta
		if entity.life <= 0.0:
			if entity.kind == "target":
				_misses += 1
				_ripple_at = entity.pos
				_ripple_t = 0.4
				play_sfx("miss", 0.82, -8.0)
			_entities.erase(entity)

	if _left <= 0.0:
		_phase = "settle"
		_phase_t = 0.9


func _spawn() -> void:
	var kind := "target" if _rng.randf() > _moth_chance else "moth"
	var pos := Vector2.ZERO
	for attempt in range(16):
		pos = Vector2(
			_rng.randf_range(INNER.position.x + 26.0, INNER.end.x - 26.0),
			_rng.randf_range(INNER.position.y + 40.0, INNER.end.y - 44.0)
		)
		var clear := true
		for entity in _entities:
			if entity.pos.distance_to(pos) < 62.0:
				clear = false
				break
		if clear:
			break
	_entities.append({
		"kind": kind,
		"pos": pos,
		"life": _lifetime,
		"max_life": _lifetime,
		"phase": _rng.randf() * 10.0,
	})


func _play_input(pos: Vector2) -> void:
	if _phase != "play" or paused:
		return
	for i in range(_entities.size() - 1, -1, -1):
		var entity = _entities[i]
		if pos.distance_to(entity.pos) > 25.0:
			continue
		if entity.kind == "target":
			_hits += 1
			_reaction_total += clampf(entity.max_life - entity.life, 0.0, entity.max_life)
			_spark_at = entity.pos
			_spark_t = 0.32
			play_sfx("correct", 1.0 + minf(0.16, _hits * 0.015), -3.0)
		else:
			_false_alarms += 1
			_ripple_at = entity.pos
			_ripple_t = 0.42
			play_sfx("miss", 0.9, -2.0)
		_entities.remove_at(i)
		return


func _finish_round() -> void:
	var accuracy := float(_hits) / maxf(1.0, float(_hits + _misses + _false_alarms))
	finish({
		"skill": "focus",
		"accuracy": accuracy,
		"hits": _hits,
		"misses": _misses,
		"false_alarms": _false_alarms,
		"avg_reaction": _reaction_total / maxf(1.0, float(_hits)),
		"duration": int(round(_duration)),
	})


func _draw_play() -> void:
	var panel := Rect2(48, 52, 544, 244)
	UI.panel(self, panel)
	draw_rect(Rect2(56, 60, 528, 228), Color(0.05, 0.08, 0.13, 0.6))

	# A still pond edge; the fireflies visit it.
	for i in range(33):
		var flow := int(_time * 2.0 + i * 0.17) % 2
		UI.frame(self, "tiles/water", flow, Rect2(56 + i * 16, 252, 16, 16), 2, Color(1, 1, 1, 0.62))
	for i in range(6):
		var mx := 100.0 + float((i * 97) % 440) + sin(_time * 0.5 + i * 1.7) * 12.0
		var my := 90.0 + float((i * 53) % 170) + cos(_time * 0.7 + i) * 8.0
		UI.frame(self, "fx/motes", int(_time * 2.0 + i) % 2, Rect2(mx, my, 8, 8), 2, Color(1, 1, 1, 0.35))

	UI.text(self, "%d caught" % _hits, Vector2(72, 76), 8, UI.GOLD)
	UI.text(self, "%ds left" % int(ceil(_left)), Vector2(520, 76), 8, UI.MUTED)

	for entity in _entities:
		var life_ratio: float = clampf(entity.life / maxf(entity.max_life, 0.01), 0.0, 1.0)
		var fade := clampf((1.0 - life_ratio) * 6.0, 0.0, 1.0)
		var alpha := minf(1.0, fade + 0.25)
		if entity.kind == "target":
			var pulse := fmod(_time * 0.5 + entity.phase, 1.0)
			UI.frame(self, "fx/focus_ring", int(pulse * 3.0) % 3, Rect2(entity.pos - Vector2(48, 48), Vector2(96, 96)), 3, Color(1, 1, 1, 0.7 * alpha))
			var target_frame := int(_time * 7.0 + entity.phase) % 3
			UI.frame(self, "ui/target", target_frame, Rect2(entity.pos - Vector2(24, 24), Vector2(48, 48)), 3, Color(1, 1, 1, alpha))
		else:
			var moth_frame := int(_time * 6.0 + entity.phase) % 2
			UI.frame(self, "ui/moth", moth_frame, Rect2(entity.pos - Vector2(24, 24), Vector2(48, 48)), 2, Color(0.86, 0.88, 0.95, 0.8 * alpha))

	if _spark_t > 0.0:
		var t := 1.0 - _spark_t / 0.32
		UI.frame(self, "fx/spark", clampi(int(t * 4.0), 0, 3), Rect2(_spark_at - Vector2(16, 16), Vector2(32, 32)), 4)
	if _ripple_t > 0.0:
		var t2 := 1.0 - _ripple_t / 0.42
		UI.frame(self, "fx/ripple", clampi(int(t2 * 3.0), 0, 2), Rect2(_ripple_at - Vector2(24, 24), Vector2(48, 48)), 3)

	# Session timer inside the field.
	var bar_rect := Rect2(72, 284, 496, 5)
	UI.bar(self, bar_rect, _left / _duration, UI.AMBER)
	UI.text(self, "a little longer" if _phase == "play" else "settling", Vector2(72, 278), 7, UI.MUTED)
