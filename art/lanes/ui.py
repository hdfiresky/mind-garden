"""Mind Garden UI lane: nine-slice surfaces, glyphs, runes, orbs and emblems.

Every asset here is drawn with hard pixels at native UI density: no resampling,
no anti-aliasing, one light direction (upper left), warm ink keylines and paper
highlights. Ramps come from ``art/palette.py``; nothing in this module edits it.

    python art/build.py ui
    artkit check assets/ui --strict
"""

from __future__ import annotations

import math

from artkit import Art, Asset, Tag, mix, ramp

from palette import (
    FOCUS,
    GLOW,
    GOLD,
    INK,
    INK_SOFT,
    MATCH,
    MEMORY,
    MOON,
    NEAR,
    NIGHT,
    PAPER,
    PAPER_DIM,
    SHADOW,
    STAR,
    STONE,
)
from registry import asset

UI = "ui"
NINE = {"nine_slice": {"left": 8, "top": 8, "right": 8, "bottom": 8}}

# art/palette.py has no blue family; the sky-blue orb derives one here instead of
# editing the shared file.
SKY = ramp("#6f9fd6", 5)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #


def _disc(brush, cx: float, cy: float, r: float, color) -> None:
    _band(brush, cx, cy, 0.0, r, color)


def _band(brush, cx: float, cy: float, r0: float, r1: float, color) -> None:
    """Opaque annulus between two radii, snapped to whole pixels."""
    for y in range(brush.art.h):
        for x in range(brush.art.w):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            if r0 <= math.hypot(dx, dy) < r1:
                brush.pixel(x, y, color)


def _almond(brush, p0, p1, half: float, color, power: float = 0.5) -> None:
    """Filled leaf-like almond between two points, widest in the middle."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy
    length = math.sqrt(length2)
    for y in range(brush.art.h):
        for x in range(brush.art.w):
            px, py = x + 0.5 - x0, y + 0.5 - y0
            t = (px * dx + py * dy) / length2
            if not 0.0 <= t <= 1.0:
                continue
            width = half * (math.sin(math.pi * t) ** power)
            if abs(px * dy - py * dx) / length <= width:
                brush.pixel(x, y, color)


def _crescent(brush, cx: float, cy: float, r: float, bite, color) -> None:
    """Moon: a disc with a second disc taken out of it."""
    for y in range(brush.art.h):
        for x in range(brush.art.w):
            px, py = x + 0.5 - cx, y + 0.5 - cy
            if px * px + py * py <= r * r:
                qx, qy = px - bite[0], py - bite[1]
                if qx * qx + qy * qy > r * r:
                    brush.pixel(x, y, color)


def _tidy(a: Art) -> None:
    """Drop one-pixel corner artefacts so silhouettes survive strict checks."""
    for frame in range(1, a.frames + 1):
        alpha = a.compose(frame).getchannel("A").load()
        dead = []
        for y in range(a.h):
            for x in range(a.w):
                if not alpha[x, y]:
                    continue
                linked = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < a.w and 0 <= ny < a.h and alpha[nx, ny]:
                        linked = True
                        break
                if not linked:
                    dead.append((x, y))
        for name in a.layer_names:
            brush = a[name, frame]
            for x, y in dead:
                brush.pixel(x, y, (0, 0, 0, 0))


def _grid(*rows: str) -> tuple[str, ...]:
    """16x16 glyph rows, asserted so a miscounted row cannot slip through."""
    if len(rows) != 16:
        raise ValueError(f"glyph needs 16 rows, got {len(rows)}")
    for i, row in enumerate(rows):
        if len(row) != 16:
            raise ValueError(f"glyph row {i} has {len(row)} columns: {row!r}")
    return rows


def _glyph(rows, colors, name: str) -> Asset:
    a = Art(16, 16, layers=("glyph",))
    a["glyph"].pixel_map(_grid(*rows), colors)
    _tidy(a)
    return Asset(a, name, anchor=(8, 8), scale_class=UI)


# --------------------------------------------------------------------------- #
# surfaces
# --------------------------------------------------------------------------- #


@asset("ui/panel")
def panel() -> Asset:
    """24x24 nine-slice: dark indigo fill, warm paper rim, recessed ink edge."""
    a = Art(24, 24, layers=("bg", "border", "content"))
    a["bg"].rrect(0, 0, 24, 24, 4, NIGHT[2])
    a["border"].rrect(0, 0, 24, 24, 4, PAPER_DIM)
    a["border"].rect(4, 0, 16, 1, PAPER)  # lit top of the frame
    a["border"].rrect(1, 1, 22, 22, 3, NIGHT[2])
    a["content"].rrect(1, 1, 22, 22, 3, NIGHT[1])
    a["content"].rrect(2, 2, 20, 20, 2, (0, 0, 0, 0))
    return Asset(a, "panel", anchor=(0, 0), scale_class=UI, meta=dict(NINE))


BUTTON_FILL = mix(NEAR[2], STONE[2], 0.38)
BUTTON_HOVER = mix(BUTTON_FILL, GOLD[2], 0.18)
BUTTON_DOWN = mix(BUTTON_FILL, NEAR[0], 0.5)
BUTTON_SHADE = mix(BUTTON_FILL, INK, 0.55)
BUTTON_RIM = mix(BUTTON_FILL, PAPER_DIM, 0.34)
BUTTON_DOWN_RIM = mix(BUTTON_DOWN, PAPER_DIM, 0.16)

# the moth is a distractor: slate, low value, but still visible on night ground
MOTH_WING = mix(STONE[2], STONE[3], 0.22)
MOTH_SHADE = mix(STONE[1], STONE[2], 0.45)


def _button_frame(a: Art, frame: int, fill, rim, shade, offset: int) -> None:
    height = 24 - offset
    base, border, gloss = a["base", frame], a["border", frame], a["gloss", frame]
    base.rrect(0, offset, 64, height, 4, fill)
    base.rrect(1, offset + 1, 62, height - 2, 3, shade)
    base.rrect(1, offset + 1, 62, height - 3, 3, fill)
    gloss.rect(3, offset + 1, 58, 1, rim)
    border.rrect(0, offset, 64, height, 4, INK)
    border.rrect(1, offset + 1, 62, height - 2, 3, (0, 0, 0, 0))


@asset("ui/button")
def button() -> Asset:
    """64x24 nine-slice in three states; the centre stays dark for paper text."""
    a = Art(64, 24, layers=("base", "border", "gloss"), frames=3)
    _button_frame(a, 1, BUTTON_FILL, BUTTON_RIM, BUTTON_SHADE, 0)
    _button_frame(a, 2, BUTTON_HOVER, GOLD[3], BUTTON_SHADE, 0)
    _button_frame(a, 3, BUTTON_DOWN, BUTTON_DOWN_RIM, mix(BUTTON_DOWN, INK, 0.45), 1)
    _tidy(a)
    return Asset(
        a,
        "button",
        anchor=(0, 0),
        cols=3,
        scale_class=UI,
        tags=[Tag("idle", 1, 1, 200), Tag("hover", 2, 2, 200), Tag("pressed", 3, 3, 200)],
        meta=dict(NINE),
    )


# --------------------------------------------------------------------------- #
# 16x16 skill icons
# --------------------------------------------------------------------------- #


@asset("ui/icon_memory")
def icon_memory() -> Asset:
    """Violet eye: recall reads as looking back, and it survives 16 px."""
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    for y in range(16):
        for x in range(16):
            px, py = x + 0.5, y + 0.5
            if (px - 8) ** 2 + (py - 4.2) ** 2 <= 7.4**2 and (
                px - 8
            ) ** 2 + (py - 11.8) ** 2 <= 7.4**2:
                b.pixel(x, y, PAPER)
    _disc(b, 8.0, 8.0, 3.2, INK)
    _disc(b, 8.0, 8.0, 2.2, MEMORY[2])
    _disc(b, 8.0, 8.0, 1.2, MEMORY[4])
    b.pixels([(11, 7), (11, 8)], PAPER_DIM)
    _tidy(a)
    return Asset(a, "icon_memory", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_match")
def icon_match() -> Asset:
    """A pair of mint leaves: matching pairs, one stem each."""
    rows = _grid(
        "................",
        "................",
        "..AAA......AAA..",
        ".AAAAa....AAAAa.",
        ".AAAAa....AAAAa.",
        "..AAAa....AAAa..",
        "...AAa....AAa...",
        "....Aa....Aa....",
        "....P......P....",
        "....P......P....",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    )
    return _glyph(rows, {"A": MATCH[3], "a": MATCH[2], "P": PAPER}, "icon_match")


@asset("ui/icon_focus")
def icon_focus() -> Asset:
    """Amber bullseye with four touch ticks."""
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    _disc(b, 8.0, 8.0, 6.0, FOCUS[2])
    _band(b, 8.0, 8.0, 3.4, 4.9, PAPER_DIM)
    _disc(b, 8.0, 8.0, 3.4, FOCUS[2])
    _disc(b, 8.0, 8.0, 1.7, GOLD[4])
    b.rect(7, 1, 2, 1, FOCUS[2])
    b.rect(7, 14, 2, 1, FOCUS[2])
    b.rect(1, 7, 1, 2, FOCUS[2])
    b.rect(14, 7, 1, 2, FOCUS[2])
    _tidy(a)
    return Asset(a, "icon_focus", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_streak")
def icon_streak() -> Asset:
    """Paper flame with an amber tongue: daily streak."""
    rows = _grid(
        "................",
        "........PP......",
        ".......PPPP.....",
        "......PPP.......",
        ".....PPPPP......",
        ".....PPPPP......",
        "....PPPPPP......",
        "...PPPPPPP......",
        "...PPPPPPPP.....",
        "..PPPPPPPPPP....",
        "..PPPPPPPPPP....",
        "..PPPPPPPPPP....",
        "...PPPPPPPPP....",
        "....PPPPPPP.....",
        ".....PPPPP......",
        "................",
    )
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    b.pixel_map(rows, {"P": PAPER})
    core = [(7, 5), (8, 5), (7, 6), (8, 6), (6, 7), (7, 7), (8, 7)]
    core += [(6, 8), (7, 8), (8, 8), (9, 8)]
    core += [(5, 9), (6, 9), (7, 9), (8, 9), (9, 9)]
    core += [(5, 10), (6, 10), (7, 10), (8, 10), (9, 10), (10, 10)]
    core += [(5, 11), (6, 11), (7, 11), (8, 11), (9, 11), (10, 11)]
    core += [(6, 12), (7, 12), (8, 12), (9, 12)]
    core += [(6, 13), (7, 13), (8, 13)]
    b.pixels(core, FOCUS[2])
    b.pixels([(7, 10), (8, 10), (7, 11), (8, 11), (7, 12), (8, 12)], FOCUS[3])
    _tidy(a)
    return Asset(a, "icon_streak", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_leaf")
def icon_leaf() -> Asset:
    """Paper leaf with a darker midrib."""
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    _almond(b, (4.0, 12.5), (12.0, 3.5), 3.3, PAPER, power=0.55)
    _almond(b, (5.6, 11.2), (11.0, 4.4), 0.7, PAPER_DIM)
    _tidy(a)
    return Asset(a, "icon_leaf", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_energy")
def icon_energy() -> Asset:
    """Paper droplet: one try left."""
    rows = _grid(
        "................",
        ".......PP.......",
        "......PPPP......",
        "......PPPP......",
        ".....PPPPPP.....",
        ".....PPPPPP.....",
        "....PPPPPPPP....",
        "....PPPPPPPP....",
        "...PPPPPPPPPP...",
        "...PPPPPPPPPP...",
        "....PPPPPPPP....",
        "....PPPPPPPP....",
        ".....PPPPPP.....",
        "......PPPP......",
        ".......PP.......",
        "................",
    )
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    b.pixel_map(rows, {"P": PAPER})
    b.pixels([(6, 4), (6, 5), (7, 4)], STAR)
    b.pixels([(10, 9), (10, 10), (11, 10), (10, 11), (9, 12)], PAPER_DIM)
    _tidy(a)
    return Asset(a, "icon_energy", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_sound")
def icon_sound() -> Asset:
    """Paper speaker with two calm arcs."""
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    b.rect(2, 7, 3, 4, PAPER)
    b.poly([(4, 7), (4, 10), (8, 12), (8, 5)], PAPER)
    for y in range(16):
        for x in range(10, 16):
            dx, dy = x + 0.5 - 8.0, y + 0.5 - 8.0
            d = math.hypot(dx, dy)
            if 3.6 <= d < 5.0 or 6.2 <= d < 7.6:
                b.pixel(x, y, PAPER)
    b.pixels([(2, 10), (3, 10), (8, 12), (8, 11)], PAPER_DIM)
    _tidy(a)
    return Asset(a, "icon_sound", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_pause")
def icon_pause() -> Asset:
    """Two paper pause bars with a shaded right edge."""
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    b.rect(4, 3, 3, 9, PAPER)
    b.rect(9, 3, 3, 9, PAPER)
    b.rect(6, 3, 1, 9, PAPER_DIM)
    b.rect(11, 3, 1, 9, PAPER_DIM)
    return Asset(a, "icon_pause", anchor=(8, 8), scale_class=UI)


@asset("ui/icon_cursor")
def icon_cursor() -> Asset:
    """Paper pointing hand used as a soft cursor."""
    rows = _grid(
        "................",
        "................",
        ".......PP.......",
        "......PPPP......",
        "......PPPP......",
        "......PPPP......",
        "......PPPPP.....",
        "..PPPPPPPPPP....",
        ".PPPPPPPPPPPP...",
        ".PPPPPPPPPPPP...",
        ".PPPPPPPPPPPP...",
        "..PPPPPPPPPP....",
        "...PPPPPPPP.....",
        "....PPPPPP......",
        ".....PPPP.......",
        "................",
    )
    a = Art(16, 16, layers=("glyph",))
    b = a["glyph"]
    b.pixel_map(rows, {"P": PAPER})
    b.pixels(
        [(11, 7), (12, 8), (12, 9), (12, 10), (11, 11), (10, 12), (9, 13), (10, 6)],
        PAPER_DIM,
    )
    _tidy(a)
    return Asset(a, "icon_cursor", anchor=(8, 8), scale_class=UI)


# --------------------------------------------------------------------------- #
# runes
# --------------------------------------------------------------------------- #


def _rune_core(brush, x: int, y: int) -> None:
    """The single mint accent every rune carries."""
    brush.rect(x, y, 2, 2, GLOW[2])


@asset("ui/rune_sheet")
def rune_sheet() -> Asset:
    """Six association glyphs: leaf, moon, drop, spiral, star, eye."""
    a = Art(16, 16, layers=("glyph",), frames=6)

    # 1 leaf
    b = a["glyph", 1]
    _almond(b, (4.5, 12.5), (11.5, 4.0), 3.1, PAPER, power=0.55)
    _almond(b, (5.6, 11.4), (10.7, 4.9), 0.7, PAPER_DIM)
    _rune_core(b, 7, 8)

    # 2 moon
    b = a["glyph", 2]
    _crescent(b, 7.6, 8.0, 5.6, (3.4, 0.6), PAPER)
    _rune_core(b, 10, 6)

    # 3 drop
    b = a["glyph", 3]
    b.pixel_map(
        _grid(
            "................",
            ".......PP.......",
            "......PPPP......",
            "......PPPP......",
            ".....PPPPPP.....",
            ".....PPPPPP.....",
            "....PPPPPPPP....",
            "....PPPPPPPP....",
            "...PPPPPPPPPP...",
            "...PPPPPPPPPP...",
            "....PPPPPPPP....",
            "....PPPPPPPP....",
            ".....PPPPPP.....",
            "......PPPP......",
            ".......PP.......",
            "................",
        ),
        {"P": PAPER},
    )
    _rune_core(b, 7, 7)

    # 4 spiral: squared coil, opening at the lower left
    b = a["glyph", 4]
    b.rect(4, 3, 9, 1, PAPER)  # top
    b.rect(4, 4, 1, 6, PAPER)  # outer left
    b.rect(12, 4, 1, 9, PAPER)  # outer right
    b.rect(3, 12, 10, 1, PAPER)  # bottom (reaches past the left edge)
    b.rect(4, 9, 7, 1, PAPER)  # inner bottom
    b.rect(10, 5, 1, 5, PAPER)  # inner right
    b.rect(7, 5, 4, 1, PAPER)  # inner top
    b.rect(7, 6, 1, 2, PAPER)  # core hook
    _rune_core(b, 8, 6)

    # 5 star
    b = a["glyph", 5]
    b.pixel_map(
        _grid(
            "................",
            "................",
            ".......P........",
            ".......P........",
            "......PPP.......",
            "......PPP.......",
            "..P...PPP...P...",
            "..PPPPPPPPPPP...",
            "..PPPPPPPPPPP...",
            "..P...PPP...P...",
            "......PPP.......",
            "......PPP.......",
            ".......P........",
            ".......P........",
            "................",
            "................",
        ),
        {"P": PAPER},
    )
    _rune_core(b, 7, 6)

    # 6 eye
    b = a["glyph", 6]
    for y in range(16):
        for x in range(16):
            px, py = x + 0.5, y + 0.5
            if (px - 8) ** 2 + (py - 4.4) ** 2 <= 7.4**2 and (
                px - 8
            ) ** 2 + (py - 11.6) ** 2 <= 7.4**2:
                b.pixel(x, y, PAPER)
    _disc(b, 8.0, 8.0, 2.8, INK)
    b.rect(7, 7, 2, 2, GLOW[2])
    b.pixels([(6, 6), (6, 9)], PAPER_DIM)

    _tidy(a)
    return Asset(
        a,
        "rune_sheet",
        anchor=(8, 8),
        cols=6,
        scale_class=UI,
        tags=[Tag("all", 1, 6, 300)],
    )


# --------------------------------------------------------------------------- #
# orbs
# --------------------------------------------------------------------------- #


def _orb_frame(a: Art, frame: int, steps) -> None:
    body, gloss = a["body", frame], a["gloss", frame]
    for y in range(32):
        for x in range(32):
            dx, dy = x + 0.5 - 16.0, y + 0.5 - 16.0
            d = math.hypot(dx, dy)
            if d > 10.6:
                continue
            if d > 9.6:
                body.pixel(x, y, INK)  # 1 px ink rim, same on all four orbs
                continue
            lean = (dx * 0.58 + dy * 0.81) / 9.6
            if lean < -0.46:
                body.pixel(x, y, steps[3])
            elif lean < 0.14:
                body.pixel(x, y, steps[2])
            elif lean < 0.66:
                body.pixel(x, y, steps[1])
            else:
                body.pixel(x, y, steps[0])
            if d > 9.0 and lean < -0.2:
                body.pixel(x, y, steps[4])  # rim light on the lit edge
    _disc(gloss, 11.6, 10.2, 2.5, steps[4])
    gloss.pixel(8, 13, steps[3])
    gloss.pixel(14, 8, steps[3])
    a.ground_shadow(16, 28, 7, 2, SHADOW)


@asset("ui/orb")
def orb() -> Asset:
    """Four glowing orbs: violet, mint, amber, sky-blue."""
    a = Art(32, 32, layers=("shadow", "body", "gloss"), frames=4)
    for frame, steps in enumerate((MEMORY, MATCH, FOCUS, SKY), start=1):
        _orb_frame(a, frame, steps)
    _tidy(a)
    return Asset(
        a,
        "orb",
        anchor=(16, 16),
        cols=4,
        scale_class=UI,
        tags=[Tag("all", 1, 4, 300)],
    )


# --------------------------------------------------------------------------- #
# cards, target, moth
# --------------------------------------------------------------------------- #


@asset("ui/card_back")
def card_back() -> Asset:
    """Violet card back with a paper moon."""
    a = Art(24, 32, layers=("bg", "border", "mark"))
    a["bg"].rrect(0, 0, 24, 32, 3, MEMORY[1])
    a["border"].rrect(0, 0, 24, 32, 3, INK)
    a["border"].rrect(1, 1, 22, 30, 2, (0, 0, 0, 0))
    a["border"].rrect(2, 2, 20, 28, 2, MEMORY[3])
    a["border"].rrect(3, 3, 18, 26, 2, (0, 0, 0, 0))
    _crescent(a["mark"], 11.0, 15.0, 6.0, (3.2, -1.4), PAPER)
    a["mark"].rect(16, 8, 2, 2, PAPER_DIM)
    a["mark"].rect(7, 22, 2, 2, PAPER_DIM)
    _tidy(a)
    return Asset(a, "card_back", anchor=(12, 16), scale_class=UI)


@asset("ui/target")
def target() -> Asset:
    """Warm firefly target: the ring breathes outward over three frames."""
    a = Art(24, 24, layers=("glow", "ring", "core"), frames=3)
    pulse = ((3.4, 5.0, 5.0, 7.2), (4.4, 6.0, 7.2, 9.4), (5.4, 7.0, 9.4, 11.6))
    glow_steps = (GOLD[3], GOLD[2], GOLD[1])
    for frame, (inner, outer, glow_in, glow_out) in enumerate(pulse, start=1):
        glow = a["glow", frame]
        ring = a["ring", frame]
        _band(glow, 12.0, 12.0, glow_in, glow_out, glow_steps[frame - 1])
        _band(ring, 12.0, 12.0, inner, outer, FOCUS[3])
        _band(ring, 12.0, 12.0, inner + 0.6, outer, FOCUS[2])
        _band(ring, 12.0, 12.0, inner, outer - 0.6, FOCUS[3])
        core = a["core", frame]
        _disc(core, 12.0, 12.0, 2.2, FOCUS[2])
        _disc(core, 12.0, 12.0, 1.4, GOLD[4])
    # keep the core's own ink shadow so it stays separate from the bright ring
    for frame in range(1, 4):
        a["core", frame].pixel(12, 14, FOCUS[1])
    _tidy(a)
    return Asset(
        a,
        "target",
        anchor=(12, 12),
        cols=3,
        scale_class=UI,
        tags=[Tag("pulse", 1, 3, 140)],
    )


@asset("ui/moth")
def moth() -> Asset:
    """Dim slate moth distractor; two flutter frames, clearly duller than gold."""
    a = Art(24, 24, layers=("shadow", "body", "wings"), frames=2)
    a.ground_shadow(12, 21, 5, 2, SHADOW)
    for frame, lift in enumerate((0, -1), start=1):
        wings = a["wings", frame]
        body = a["body", frame]
        upper_l = [(11, 10), (4, 5 + lift), (1, 11), (10, 13)]
        upper_r = [(12, 10), (19, 5 + lift), (22, 11), (13, 13)]
        lower_l = [(10, 13), (4, 15 + lift), (7, 20), (11, 16)]
        lower_r = [(13, 13), (19, 15 + lift), (16, 20), (12, 16)]
        for shape in (upper_l, upper_r, lower_l, lower_r):
            wings.poly(shape, INK)
        for shape in (upper_l, upper_r, lower_l, lower_r):
            inner = [(x + (1 if x < 12 else -1), y + 1) for x, y in shape]
            wings.poly(inner, MOTH_WING)
        # a little shading on the lower half of each wing
        wings.pixel(5, 12, MOTH_SHADE)
        wings.pixel(5, 13, MOTH_SHADE)
        wings.pixel(18, 12, MOTH_SHADE)
        wings.pixel(18, 13, MOTH_SHADE)
        body.rect(10, 9 + lift, 3, 9, INK)
        body.rect(11, 10 + lift, 1, 7, MOTH_SHADE)
        body.pixel(11, 8 + lift, MOTH_WING)
    _tidy(a)
    return Asset(
        a,
        "moth",
        anchor=(12, 12),
        cols=2,
        scale_class=UI,
        tags=[Tag("flutter", 1, 2, 180)],
    )


# --------------------------------------------------------------------------- #
# emblem and app icon
# --------------------------------------------------------------------------- #


@asset("ui/emblem")
def emblem() -> Asset:
    """Circular emblem with a sprout, used by the title screen."""
    a = Art(32, 32, layers=("ring", "sprout", "fx"))
    ring = a["ring"]
    _band(ring, 16.0, 16.0, 12.2, 14.4, PAPER_DIM)
    for y in range(32):
        for x in range(32):
            dx, dy = x + 0.5 - 16.0, y + 0.5 - 16.0
            d = math.hypot(dx, dy)
            if 12.2 <= d < 14.4 and -2.7 <= math.atan2(dy, dx) <= -1.1:
                ring.pixel(x, y, GLOW[3])  # moonlit upper arc

    sprout = a["sprout"]
    sprout.rect(15, 14, 2, 10, PAPER)
    sprout.rect(16, 14, 1, 10, PAPER_DIM)
    _almond(sprout, (16.0, 16.0), (8.0, 11.0), 3.2, MATCH[3])
    _almond(sprout, (16.0, 16.0), (24.0, 11.0), 3.2, MATCH[2])
    _almond(sprout, (16.0, 15.0), (9.4, 12.2), 0.9, MATCH[1])
    sprout.rect(15, 11, 2, 2, MOON)

    fx = a["fx"]
    fx.rect(9, 8, 2, 2, GLOW[3])
    fx.rect(22, 7, 2, 2, GLOW[2])
    fx.rect(20, 22, 2, 2, GLOW[3])

    a.outline("sprout", INK)
    a.outline("ring", INK)
    _tidy(a)
    return Asset(a, "emblem", anchor=(16, 16), scale_class=UI)


@asset("ui/app_icon")
def app_icon() -> Asset:
    """64x64 project icon: indigo ground, emblem, small moon and stars."""
    a = Art(64, 64, layers=("full",))
    b = a["full"]
    b.rrect(0, 0, 64, 64, 14, NIGHT[2])
    b.rrect(1, 1, 62, 62, 13, NIGHT[1])
    b.rrect(2, 2, 60, 60, 12, NIGHT[2])
    _disc(b, 32.0, 36.0, 24.0, mix(NIGHT[2], MEMORY[1], 0.45))

    # emblem ring, lit from the upper left
    _band(b, 32.0, 36.0, 18.4, 21.2, PAPER_DIM)
    for y in range(64):
        for x in range(64):
            dx, dy = x + 0.5 - 32.0, y + 0.5 - 36.0
            d = math.hypot(dx, dy)
            if 18.4 <= d < 21.2 and -2.75 <= math.atan2(dy, dx) <= -1.05:
                b.pixel(x, y, GLOW[3])

    # sprout: ink keyline underneath, paper stem, mint leaves
    b.rect(29, 30, 5, 20, INK)
    b.rect(30, 30, 3, 19, PAPER)
    b.rect(32, 30, 1, 19, PAPER_DIM)
    _almond(b, (32.0, 34.0), (18.0, 25.0), 6.2, INK)
    _almond(b, (32.0, 34.0), (46.0, 25.0), 6.2, INK)
    _almond(b, (32.0, 34.0), (18.5, 25.5), 5.0, MATCH[3])
    _almond(b, (32.0, 34.0), (45.5, 25.5), 5.0, MATCH[2])
    _almond(b, (32.0, 32.0), (20.8, 26.6), 1.6, MATCH[1])
    b.rect(30, 27, 3, 3, MOON)

    # moon and stars in the upper right
    _crescent(b, 49.0, 12.0, 5.6, (3.2, -1.6), MOON)
    b.rect(12, 14, 2, 2, STAR)
    b.rect(20, 8, 2, 2, STAR)
    b.rect(52, 33, 2, 2, STAR)

    _tidy(a)
    return Asset(a, "app_icon", anchor=(0, 0), scale_class=UI)
