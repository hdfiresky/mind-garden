extends RefCounted
## Shared drawing kit. Every call happens inside a CanvasItem._draw().
## Textures are looked up at runtime so the game still runs (with fallbacks)
## while art is being generated.

const VIEW := Vector2(640, 360)

const INK := Color("#241b2f")
const INK_SOFT := Color("#3b2f4a")
const PAPER := Color("#f4ead8")
const MUTED := Color("#a99d93")
const PAPER_DIM := Color("#cfc3b4")
const VIOLET := Color("#9a7bd6")
const MINT := Color("#6fbf8c")
const AMBER := Color("#f0a95c")
const CLAY := Color("#d4736a")
const GLOW := Color("#8fe3d0")
const GOLD := Color("#f2c96b")
const SKY_BLUE := Color("#7fb7d6")
const NIGHT := Color("#2b2a4a")
const NIGHT_DEEP := Color("#1b1a33")
const GRASS := Color("#557d52")

const SKILL_ICONS := {
	"recall": "ui/icon_memory",
	"match": "ui/icon_match",
	"focus": "ui/icon_focus",
}

static var _textures := {}
static var _styles := {}
static var _font: Font = null


static func font() -> Font:
	if _font == null:
		_font = ThemeDB.fallback_font
	return _font


static func tex(key: String) -> Texture2D:
	if _textures.has(key):
		return _textures[key]
	var path := "res://assets/%s.png" % key
	var res: Texture2D = null
	if ResourceLoader.exists(path):
		res = load(path)
	_textures[key] = res
	return res


static func has_tex(key: String) -> bool:
	return tex(key) != null


static func frame(ci: CanvasItem, key: String, index: int, rect: Rect2, frames: int, modulate: Color = Color.WHITE) -> void:
	var t := tex(key)
	if t == null:
		ci.draw_rect(rect, Color(0.35, 0.32, 0.45, 0.85))
		return
	var width := float(t.get_width()) / float(maxi(frames, 1))
	index = wrapi(index, 0, maxi(frames, 1))
	var src := Rect2(index * width, 0, width, float(t.get_height()))
	ci.draw_texture_rect_region(t, rect, src, modulate)


static func icon(ci: CanvasItem, key: String, pos: Vector2, scale: float = 1.0, modulate: Color = Color.WHITE) -> void:
	var t := tex(key)
	if t == null:
		ci.draw_rect(Rect2(pos, Vector2(16, 16) * scale), Color(0.6, 0.55, 0.7, 0.6))
		return
	ci.draw_texture_rect(t, Rect2(pos, t.get_size() * scale), false, modulate)


static func _panel_style(key: String, margin: int = 8) -> StyleBoxTexture:
	var id := "%s:%d" % [key, margin]
	if _styles.has(id):
		return _styles[id]
	var sb := StyleBoxTexture.new()
	sb.texture = tex(key)
	sb.texture_margin_left = margin
	sb.texture_margin_right = margin
	sb.texture_margin_top = margin
	sb.texture_margin_bottom = margin
	sb.content_margin_left = margin
	sb.content_margin_right = margin
	sb.content_margin_top = margin * 0.6
	sb.content_margin_bottom = margin * 0.6
	_styles[id] = sb
	return sb


static func panel(ci: CanvasItem, rect: Rect2, key: String = "ui/panel", modulate: Color = Color.WHITE) -> void:
	if tex(key) == null:
		ci.draw_rect(rect, NIGHT)
		ci.draw_rect(rect, INK, false, 1.0)
		return
	ci.draw_style_box(_panel_style(key), rect)


static func _button_style(state: int) -> StyleBoxTexture:
	var id := "button:%d" % state
	if _styles.has(id):
		return _styles[id]
	var sb := StyleBoxTexture.new()
	sb.texture = tex("ui/button")
	sb.region_rect = Rect2(state * 64, 0, 64, 24)
	sb.texture_margin_left = 8
	sb.texture_margin_right = 8
	sb.texture_margin_top = 8
	sb.texture_margin_bottom = 8
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	_styles[id] = sb
	return sb


static func button(ci: CanvasItem, rect: Rect2, label: String, hovered: bool, pressed: bool = false, enabled: bool = true, size: int = 10) -> void:
	var state := 2 if pressed and hovered else (1 if hovered else 0)
	if tex("ui/button") == null:
		var base := Color("#37504a")
		if state == 1:
			base = Color("#4a6a5e")
		elif state == 2:
			base = Color("#263a34")
		ci.draw_rect(rect, base)
		ci.draw_rect(rect, INK, false, 1.0)
	else:
		var tint := Color.WHITE if enabled else Color(1, 1, 1, 0.45)
		ci.draw_style_box(_button_style(state), rect)
	var color := PAPER if enabled else Color(PAPER, 0.6)
	text_center(ci, rect, label, size, color)


static func text(ci: CanvasItem, value: String, pos: Vector2, size: int = 10, color: Color = PAPER, align: int = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0) -> void:
	ci.draw_string(font(), pos, value, align, width, size, color)


static func text_center(ci: CanvasItem, rect: Rect2, value: String, size: int = 10, color: Color = PAPER) -> void:
	var f := font()
	var baseline := rect.position.y + (rect.size.y - f.get_height(size)) * 0.5 + f.get_ascent(size)
	ci.draw_string(f, Vector2(rect.position.x, baseline), value, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, size, color)


static func text_width(value: String, size: int = 10) -> float:
	return font().get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x


static func wrap_text(value: String, width: float, size: int = 10) -> PackedStringArray:
	var words := value.split(" ", false)
	var lines := PackedStringArray()
	var line := ""
	for word in words:
		var candidate := word if line.is_empty() else line + " " + word
		if text_width(candidate, size) <= width or line.is_empty():
			line = candidate
		else:
			lines.append(line)
			line = word
	if not line.is_empty():
		lines.append(line)
	return lines


static func text_block(ci: CanvasItem, value: String, rect: Rect2, size: int = 10, color: Color = PAPER, line_gap: float = 2.0) -> float:
	var lines := wrap_text(value, rect.size.x, size)
	var line_height := font().get_height(size)
	var y := rect.position.y + font().get_ascent(size)
	for line in lines:
		ci.draw_string(font(), Vector2(rect.position.x, y), line, HORIZONTAL_ALIGNMENT_LEFT, rect.size.x, size, color)
		y += line_height + line_gap
	return y - rect.position.y


static func bar(ci: CanvasItem, rect: Rect2, value: float, fill: Color) -> void:
	ci.draw_rect(rect, NIGHT_DEEP)
	var inner := rect.grow(-1.0)
	var w := inner.size.x * clampf(value, 0.0, 1.0)
	if w > 0.0:
		ci.draw_rect(Rect2(inner.position, Vector2(w, inner.size.y)), fill)
	ci.draw_rect(rect, INK, false, 1.0)


static func chip(ci: CanvasItem, rect: Rect2, key: String, value: String, size: int = 9) -> void:
	panel(ci, rect)
	icon(ci, key, rect.position + Vector2(5, (rect.size.y - 16) * 0.5))
	text(ci, value, rect.position + Vector2(25, rect.size.y * 0.5 + size * 0.36), size, PAPER)


static func dots(ci: CanvasItem, center_x: float, y: float, count: int, index: int) -> void:
	var gap := 12.0
	var start := center_x - (count - 1) * gap * 0.5
	for i in range(count):
		var color := Color(0.32, 0.29, 0.42)
		if i < index:
			color = MINT
		elif i == index:
			color = AMBER
		var r := Rect2(Vector2(start + i * gap - 3, y - 3), Vector2(6, 6))
		ci.draw_rect(r, color)
		ci.draw_rect(r.grow(1.0), INK, false, 1.0)


static func draw_sky(ci: CanvasItem) -> void:
	var sky := tex("world/bg_sky")
	if sky != null:
		ci.draw_texture_rect(sky, Rect2(Vector2.ZERO, VIEW), false)
	else:
		var bands := 9
		for i in range(bands):
			var t := float(i) / float(bands - 1)
			var top := Color("#14152e").lerp(Color("#3b3763"), t)
			ci.draw_rect(Rect2(0, i * VIEW.y / bands, VIEW.x, VIEW.y / bands + 1), top)
	var far := tex("world/bg_far")
	if far != null:
		ci.draw_texture_rect(far, Rect2(Vector2.ZERO, VIEW), false)
	var near := tex("world/bg_near")
	if near != null:
		ci.draw_texture_rect(near, Rect2(Vector2.ZERO, VIEW), false)


static func tile_row(ci: CanvasItem, key: String, y: float, x0: float, x1: float, fallback: Color) -> void:
	var t := tex(key)
	if t == null:
		ci.draw_rect(Rect2(x0, y, x1 - x0, 16), fallback)
		return
	var x := x0
	while x < x1:
		ci.draw_texture_rect(t, Rect2(x, y, 16, 16), false)
		x += 16.0


static func draw_ground(ci: CanvasItem, y: float = 296.0, path_from: float = 240.0, path_to: float = 640.0) -> void:
	var fill := tex("tiles/ground_fill")
	if fill == null:
		ci.draw_rect(Rect2(0, y + 16, VIEW.x, VIEW.y - y - 16), Color("#4a3a34"))
	else:
		var row := y + 16.0
		while row < VIEW.y:
			var x := 0.0
			while x < VIEW.x:
				ci.draw_texture_rect(fill, Rect2(x, row, 16, 16), false)
				x += 16.0
			row += 16.0
	tile_row(ci, "tiles/ground_top", y, 0, VIEW.x, GRASS)
	if path_from < path_to:
		tile_row(ci, "tiles/path", y, path_from, minf(path_to, VIEW.x), Color("#6b5540"))


static func clear_cache() -> void:
	_textures.clear()
	_styles.clear()
	_font = null


static func skill_color(skill: String) -> Color:
	match skill:
		"recall":
			return VIOLET
		"match":
			return MINT
		"focus":
			return AMBER
	return PAPER


static func scrim(ci: CanvasItem, alpha: float = 0.58) -> void:
	ci.draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.04, 0.04, 0.09, alpha))


static func outline(ci: CanvasItem, rect: Rect2, color: Color = INK, width: float = 1.0) -> void:
	ci.draw_rect(rect, color, false, width)


static func center_rect(center: Vector2, size: Vector2) -> Rect2:
	return Rect2(center - size * 0.5, size)
