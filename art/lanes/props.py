"""Lane: props — the three hub station props.

    python art/build.py props

    world/pond     48x32   anchor 24,32   words / pairing station
    world/shrine   32x40   anchor 16,40   focus station
    world/lantern  16x32   anchor 8,32    recall station, flicker 1-2 @450 ms

Transparent, 1x world density, bottom-centre anchors. All three stand on the
ground line at y=296 in the hub, beside the 32x48 sapling and 16 px flowers.
Light comes from the upper left; keylines are INK; SHADOW is the only
translucent colour in this lane.
"""

from __future__ import annotations

import math

from artkit import Art, Asset, Tag, mix

from palette import (
    FOCUS,
    GOLD,
    GRASS,
    INK,
    MATCH,
    MEMORY,
    MOON,
    SHADOW,
    STONE,
    WATER,
    WOOD,
)
from registry import asset

Point = tuple[int, int]

# -- primitives -------------------------------------------------------------


def _ellipse(w: int, h: int, cx: float, cy: float, rx: float, ry: float) -> set[Point]:
    """Whole pixels whose centre lies inside the ellipse."""
    pts: set[Point] = set()
    for y in range(max(0, int(math.floor(cy - ry))), min(h, int(math.ceil(cy + ry)) + 1)):
        for x in range(max(0, int(math.floor(cx - rx))), min(w, int(math.ceil(cx + rx)) + 1)):
            dx = (x + 0.5 - cx) / rx
            dy = (y + 0.5 - cy) / ry
            if dx * dx + dy * dy <= 1.0:
                pts.add((x, y))
    return pts


def _grow(pts: set[Point]) -> set[Point]:
    """One pixel of 8-way growth (the ring a keyline or a halo occupies)."""
    out = set(pts)
    for x, y in pts:
        out.update(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
                    (x + 1, y + 1), (x + 1, y - 1), (x - 1, y + 1), (x - 1, y - 1)))
    return out


def _seg(ax: int, ay: int, bx: int, by: int) -> list[Point]:
    """4-connected pixel line, so a joint never leaves a floating speck."""
    pts: list[Point] = []
    x, y = ax, ay
    dx, dy = abs(bx - ax), abs(by - ay)
    sx = 1 if bx > ax else -1
    sy = 1 if by > ay else -1
    err = dx - dy
    while True:
        pts.append((x, y))
        if x == bx and y == by:
            return pts
        e2 = err * 2
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


def _paint(br, pts, colour) -> None:
    for x, y in pts:
        br.pixel(x, y, colour)


def _opaque(br) -> set[Point]:
    """Every painted pixel of one layer frame, as a point set."""
    px = br.image.load()
    w, h = br.art.w, br.art.h
    return {(x, y) for y in range(h) for x in range(w) if px[x, y][3]}


def _band(br, pts, steps, at=(-0.30, -0.36), cuts=(0.30, 0.64, 0.90)) -> None:
    """Fill a point set in four light bands from the upper left.

    ``steps`` is (deep, dark, base, light); index 3 sits nearest the light so a
    single light direction holds across the whole asset.
    """
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    lx = x0 + (x1 - x0) * (0.5 + at[0]) + 0.5
    ly = y0 + (y1 - y0) * (0.5 + at[1]) + 0.5
    far = max(math.hypot(x - lx, y - ly) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)))
    far = far or 1.0
    for x, y in pts:
        t = math.hypot(x - lx, y - ly) / far
        idx = 3 if t <= cuts[0] else 2 if t <= cuts[1] else 1 if t <= cuts[2] else 0
        br.pixel(x, y, steps[idx])


def _block(br, x0: int, y0: int, x1: int, y1: int, steps) -> None:
    """A flat stone block: base fill, moonlit top and left, shaded bottom right."""
    br.box(x0, y0, x1, y1, steps[2])
    br.box(x0, y0, x1, y0, steps[3])
    br.box(x0, y0, x0, y1 - 1, steps[3])
    br.box(x0, y1, x1, y1, steps[1])
    if y1 - y0 >= 2:
        br.box(x1, y0 + 1, x1, y1 - 1, steps[1])
    else:
        br.box(x1, y0, x1, y1, steps[1])


# -- pond: 48x32, anchor (24,32) -------------------------------------------

WATER_SHALLOW = mix(WATER[2], WATER[3], 0.45)
WATER_LINE = mix(WATER[3], WATER[2], 0.42)
WATER_DEEP = mix(WATER[0], WATER[1], 0.35)
WATER_DEEPEST = mix(WATER[0], WATER[1], 0.55)
REFL_WARM = mix(MOON, WATER[3], 0.18)
REFL_SOFT = mix(MOON, WATER[2], 0.42)


def _lily(shaded, pad: set[Point]) -> None:
    """One matte lily pad: lit top-left rim, shaded lower-right rim."""
    if not pad:
        return
    top: dict[int, int] = {}
    bot: dict[int, int] = {}
    for x, y in pad:
        top[x] = min(top.get(x, y), y)
        bot[x] = max(bot.get(x, y), y)
    left = min(x for x, _ in pad)
    right = max(x for x, _ in pad)
    for x, y in pad:
        if y == top[x] or x == left:
            shade = MATCH[3]
        elif y == bot[x] or x == right:
            shade = MATCH[1]
        else:
            shade = MATCH[2]
        shaded.pixel(x, y, shade)


@asset("world/pond")
def pond() -> Asset:
    """Oval stone-rimmed garden pond: still water, two pads, moon reflection."""
    w, h = 48, 32
    a = Art(w, h, layers=("shadow", "water", "rim", "lily", "fx"))

    surface = _ellipse(w, h, 24, 19.5, 18, 7)
    ring = _ellipse(w, h, 24, 20, 22, 10) - surface

    a.ground_shadow(24, 22, 20, 10, SHADOW)

    # still water: pale toward the far bank, deep against the near rim
    _band(a["water"], surface, (WATER_DEEPEST, WATER[1], WATER[2], WATER_SHALLOW),
          at=(-0.34, -0.40), cuts=(0.32, 0.66, 0.92))
    water = a["water"]
    for x, y in surface:
        if (x, y - 1) not in surface and (x < 26 or y < 20):
            water.pixel(x, y, WATER_LINE)   # moonlit waterline on the far lip
        if (x, y + 1) not in surface:
            water.pixel(x, y, WATER_DEEP)   # near bank holds the dark

    # stone rim: banded from the upper left, jointed into individual stones
    _band(a["rim"], ring, (STONE[1], STONE[1], STONE[2], STONE[3]),
          at=(-0.32, -0.38), cuts=(0.34, 0.64, 0.90))
    rim = a["rim"]
    for j in range(13):
        phi = 2 * math.pi * (j + 0.5) / 13
        ox, oy = round(24 + 22 * math.cos(phi)), round(20 + 10 * math.sin(phi))
        ix, iy = round(24 + 18 * math.cos(phi)), round(19.5 + 7 * math.sin(phi))
        for x, y in _seg(ox, oy, ix, iy):
            if (x, y) in ring:
                rim.pixel(x, y, INK)
    _paint(rim, _grow(ring) - ring, INK)

    # two pads, the big one notched and budding
    lily = a["lily"]
    _lily(lily, _ellipse(w, h, 14, 24, 4, 2))
    _lily(lily, _ellipse(w, h, 22, 17.5, 3, 1.5))
    lily.pixels(((16, 23), (15, 23)), MATCH[1])   # the pad's slit
    lily.pixel(15, 21, GOLD[4])
    lily.pixel(16, 21, GOLD[3])
    a.outline("lily", INK)

    # moon on the water: a broken ladder of light, upper right like the sky
    fx = a["fx"]
    for y, x0, x1, colour in (
        (13, 31, 32, REFL_WARM),
        (15, 30, 32, REFL_SOFT),
        (17, 31, 33, REFL_WARM),
        (19, 32, 34, REFL_SOFT),
        (21, 31, 32, REFL_WARM),
        (23, 30, 31, REFL_SOFT),
    ):
        for x in range(x0, x1 + 1):
            if (x, y) in surface:
                fx.pixel(x, y, colour)

    return Asset(a, "pond", anchor=(24, 32))


# -- shrine: 32x40, anchor (16,40) -----------------------------------------

SHRINE_STEPS = (STONE[0], STONE[1], STONE[2], STONE[3])
ROOF_ROWS = (
    (9, 14, 17), (10, 12, 19), (11, 10, 21), (12, 8, 23),
    (13, 6, 25), (14, 4, 27), (15, 4, 27),
)
FINIAL_ROWS = ((4, 15, 16), (5, 14, 17), (6, 13, 18), (7, 14, 17), (8, 14, 17))
NICHE_ROWS = ((19, 14, 17), (20, 13, 18)) + tuple((y, 12, 19) for y in range(21, 29))


@asset("world/shrine")
def shrine() -> Asset:
    """A small stone shrine; an amber lamp glows in the dark niche."""
    w, h = 32, 40
    a = Art(w, h, layers=("shadow", "base", "detail", "glow"))

    a.ground_shadow(16, 37, 14, 2, SHADOW)

    base = a["base"]

    # stepped stone cap, moonlit on the left slope, shaded on the right
    for y, x0, x1 in ROOF_ROWS:
        base.box(x0, y, x1, y, STONE[2])
        base.box(x0, y, x0 + 1 if x1 - x0 > 3 else x0, y, STONE[3])
        base.box(x1 - 1 if x1 - x0 > 3 else x1, y, x1, y, STONE[1])
    base.box(4, 14, 27, 14, STONE[3])   # eave top catches the moon
    base.box(4, 15, 27, 15, STONE[1])   # eave underside
    base.box(14, 9, 15, 9, STONE[4])    # ridge glint

    for y, x0, x1 in FINIAL_ROWS:
        base.box(x0, y, x1, y, STONE[2])
        base.pixel(x0, y, STONE[3])
        base.pixel(x1, y, STONE[1])

    # body: lit left wall, shaded right wall, eaves darken the top course
    base.box(7, 16, 24, 31, STONE[2])
    base.box(7, 16, 7, 31, STONE[3])
    base.box(24, 16, 24, 31, STONE[1])
    base.box(7, 16, 24, 16, STONE[1])
    base.box(7, 31, 24, 31, STONE[1])

    # plinth: neck, then two flaring steps
    _block(base, 9, 32, 22, 33, SHRINE_STEPS)
    _block(base, 6, 34, 25, 35, SHRINE_STEPS)
    _block(base, 4, 36, 27, 38, SHRINE_STEPS)

    a.outline("base", INK)

    detail = a["detail"]
    niche: set[Point] = set()
    for y, x0, x1 in NICHE_ROWS:
        for x in range(x0, x1 + 1):
            niche.add((x, y))
    _paint(detail, _grow(niche) - niche, STONE[1])   # carved reveal
    _paint(detail, niche, INK)                       # the opening itself

    # a standing lamp in the niche: stone foot, amber bowl, small flame
    lamp: set[Point] = set()

    def _lamp(x0: int, y0: int, x1: int, y1: int, colour) -> None:
        detail.box(x0, y0, x1, y1, colour)
        lamp.update((x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))

    _lamp(15, 27, 16, 28, STONE[2])   # foot
    detail.pixel(15, 27, STONE[3])
    _lamp(14, 26, 17, 26, FOCUS[1])   # bowl
    _lamp(14, 25, 17, 25, FOCUS[2])   # lit lip
    _lamp(15, 24, 16, 24, GOLD[3])    # flame
    _lamp(15, 23, 16, 23, GOLD[4])
    _lamp(15, 22, 15, 22, GOLD[3])    # tip

    # moss on the base corners, 2 px so it never reads as a speck
    detail.box(4, 36, 5, 36, GRASS[2])
    detail.box(26, 36, 27, 36, GRASS[2])

    # lamp light: warm bands inside the niche, shading off toward the arch
    glow = a["glow"]
    for x, y in niche - lamp:
        d = max(abs(x - 15.5), abs(y - 24.5))
        if d <= 2:
            glow.pixel(x, y, mix(FOCUS[0], INK, 0.28))
        elif d <= 4:
            glow.pixel(x, y, mix(FOCUS[0], INK, 0.58))
        else:
            glow.pixel(x, y, mix(FOCUS[0], INK, 0.80))

    return Asset(a, "shrine", anchor=(16, 40))


# -- lantern: 16x32, 2 frames, anchor (8,32) -------------------------------

POST_LIT = mix(WOOD[2], WOOD[3], 0.50)


def _lantern_post(a: Art) -> None:
    """The same post on every frame; only the lamp and its glow flicker."""
    for frame in (1, 2):
        post = a["post", frame]
        post.box(9, 6, 11, 29, WOOD[2])   # column
        post.box(9, 6, 9, 29, POST_LIT)   # moonlit left face
        post.box(11, 6, 11, 29, WOOD[1])  # shaded right face
        post.box(4, 6, 11, 6, WOOD[3])    # arm, lit top
        post.box(4, 7, 11, 7, WOOD[1])    # arm underside
        post.box(8, 28, 12, 29, WOOD[2])  # foot
        post.box(8, 28, 8, 29, WOOD[3])
        post.box(12, 28, 12, 29, WOOD[1])
    a.outline("post", INK)


@asset("world/lantern")
def lantern() -> Asset:
    """Slender post with a hanging violet lantern; the ember breathes."""
    w, h = 16, 32
    a = Art(w, h, layers=("shadow", "post", "glow", "lamp"), frames=2)

    a.ground_shadow(10, 30, 4, 1, SHADOW)
    _lantern_post(a)

    for frame in (1, 2):
        lamp = a["lamp", frame]
        lamp.box(5, 8, 7, 9, MEMORY[2])     # cap
        lamp.box(5, 8, 5, 9, MEMORY[3])
        lamp.box(7, 8, 7, 9, MEMORY[1])
        lamp.box(4, 10, 8, 10, MEMORY[1])   # brim, in shade under the cap
        lamp.pixel(4, 10, MEMORY[2])
        lamp.box(4, 11, 8, 15, MEMORY[2])   # glass
        lamp.box(4, 12, 4, 14, MEMORY[3])   # lit belly of the glass
        lamp.box(8, 11, 8, 15, MEMORY[1])   # shaded right edge
        lamp.box(4, 16, 8, 16, MEMORY[1])   # base ring
        lamp.box(5, 17, 7, 17, MEMORY[1])   # foot

        # ember: a small diamond, one row taller on the second frame
        lamp.box(5, 12, 6, 13, GOLD[3])
        lamp.pixel(5, 12, GOLD[4])
        if frame == 2:
            lamp.box(5, 14, 6, 14, GOLD[3])
            lamp.pixel(6, 13, GOLD[4])

        lamp_pts = _opaque(lamp)
        post_pts = _opaque(a["post", frame])

        # keyline on the lamp, except where it meets the post
        _paint(lamp, (_grow(lamp_pts) - lamp_pts) - post_pts, INK)

        # the lamp's spill on the wood above and beside it, never a ring
        glow = a["glow", frame]
        warm_arm = mix(WOOD[1], GOLD[3], 0.34 if frame == 2 else 0.20)
        warm_post = mix(POST_LIT, GOLD[3], 0.38 if frame == 2 else 0.24)
        for x in range(4, 9):
            glow.pixel(x, 7, warm_arm)
        for y in range(10, 17):
            glow.pixel(9, y, warm_post)

    return Asset(
        a,
        "lantern",
        anchor=(8, 32),
        tags=[Tag("flicker", 1, 2, 450)],
        cols=2,
    )
