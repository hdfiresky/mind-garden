"""Lane: tiles — 16x16 ground, soil, path and water tiles.

    python art/build.py tiles

Every tile is a solid 16x16 world-density cell. Detail is placed away from the
left/right edge columns (or drawn through ``_wrap``) so a 3x3 block reads as one
continuous surface, and the crown on ``ground_top`` lives only in the top rows
so ground rows can be stacked underneath it.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from artkit import Art, Asset, Tag  # noqa: E402

from palette import GRASS, SOIL, STONE, WATER, WOOD  # noqa: E402
from registry import asset  # noqa: E402

W = H = 16

# -- role colours: palette ramp steps only -------------------------------
SOIL_BODY = SOIL[2]
SOIL_DARK = SOIL[1]
SOIL_DEEP = SOIL[0]  # darkest ramp step: used as the keyline tone

GRASS_BODY = GRASS[2]
GRASS_LIT = GRASS[3]
GRASS_SHADE = GRASS[1]

STONE_BODY = STONE[2]
STONE_DARK = STONE[1]

WOOD_BODY = WOOD[2]
WOOD_DARK = WOOD[1]

WATER_BODY = WATER[1]
WATER_DARK = WATER[0]
WATER_LIT = WATER[2]
WATER_GLINT = WATER[3]


def _wrap(brush, x: int, y: int, colour) -> None:
    """Pixel at wrapped tile coordinates, so edge-crossing detail continues."""
    brush.pixel(x % W, y % H, colour)


def _tile(name: str, art: Art, **options) -> Asset:
    return Asset(art, name, anchor=(0, 0), meta={"tile": True}, **options)


# -- ground_top ----------------------------------------------------------
# grass crown silhouette: first and last grass row per column.
GRASS_TOP = (2, 2, 1, 1, 2, 1, 0, 1, 2, 2, 2, 0, 1, 2, 2, 2)
GRASS_BOT = (5, 6, 5, 5, 5, 6, 6, 5, 5, 5, 5, 6, 5, 5, 6, 5)
GRASS_LIT_X = (6, 7, 11)  # moonlit tips only, broken so no lit wire

# soil clumps (packed earth, not confetti): each an L of 2-3 pixels
TOP_CLUMPS = (
    ((11, 9), (12, 9)),
    ((7, 13), (8, 13)),
    ((13, 11), (13, 12)),
    ((2, 14), (3, 14)),
)


@asset("tiles/ground_top")
def ground_top():
    a = Art(W, H, layers=("base", "detail", "overlay"))
    base, detail, overlay = a["base"], a["detail"], a["overlay"]

    # column by column: nothing above the crown, soil below it
    for x in range(W):
        top, bot = GRASS_TOP[x], GRASS_BOT[x]
        for y in range(top, bot + 1):
            if y == bot:
                colour = GRASS_SHADE
            elif y == top and x in GRASS_LIT_X:
                colour = GRASS_LIT
            else:
                colour = GRASS_BODY
            base.pixel(x, y, colour)
        for y in range(bot + 1, H):
            base.pixel(x, y, SOIL_BODY)

    # two blade separations so the crown is not a flat green band
    for x, y in ((9, 2), (9, 3), (8, 4)):
        base.pixel(x, y, GRASS_SHADE)

    # one pebble and a few packed clods in the soil
    detail.pixel(3, 10, STONE_BODY)  # moonlit corner
    detail.pixel(4, 10, STONE_DARK)
    detail.pixel(4, 11, SOIL_DEEP)  # contact shadow, lower right
    for clump in TOP_CLUMPS:
        for x, y in clump:
            detail.pixel(x, y, SOIL_DARK)

    # shade the soil under the hanging grass fringe
    for x in range(W):
        if GRASS_BOT[x] >= 6:
            overlay.pixel(x, GRASS_BOT[x] + 1, SOIL_DEEP)

    return _tile("ground_top", a)


# -- ground_fill ---------------------------------------------------------
# pebbles: two 2x2 stones, one moonlit corner pixel each, shadow lower right
FILL_STONES = (
    ((3, 4), STONE_BODY), ((4, 4), STONE_DARK),
    ((3, 5), STONE_DARK), ((4, 5), SOIL_DEEP),
    ((11, 10), STONE_BODY), ((12, 10), STONE_DARK),
    ((11, 11), STONE_DARK), ((12, 11), SOIL_DEEP),
)
FILL_CLUMPS = (
    ((1, 8), (2, 8), (2, 9)),
    ((9, 13), (10, 13), (10, 14)),
    ((13, 6), (14, 6), (14, 7)),
)


@asset("tiles/ground_fill")
def ground_fill():
    a = Art(W, H, layers=("base", "detail", "overlay"))
    base, detail, overlay = a["base"], a["detail"], a["overlay"]

    base.fill(SOIL_BODY)
    for (x, y), colour in FILL_STONES:
        detail.pixel(x, y, colour)
    for clump in FILL_CLUMPS:
        for x, y in clump:
            detail.pixel(x, y, SOIL_DARK)
    # packed scuff on top, so the surface is not a flat field
    for x, y in ((5, 11), (6, 11), (6, 12)):
        overlay.pixel(x, y, SOIL_DARK)

    return _tile("ground_fill", a)


# -- path ----------------------------------------------------------------
# small stones: (x, y, colour); packed dust marks: (x, y)
PATH_STONES = (
    ((4, 3), STONE_BODY), ((5, 3), STONE_DARK), ((5, 4), WOOD_DARK),
    ((10, 8), STONE_BODY), ((11, 8), STONE_DARK), ((11, 9), WOOD_DARK),
    ((2, 12), STONE_DARK), ((2, 13), WOOD_DARK),
    ((13, 4), STONE_DARK), ((13, 5), WOOD_DARK),
)
PATH_PACK = ((6, 6), (7, 6), (12, 12), (13, 12), (4, 8))


@asset("tiles/path")
def path():
    a = Art(W, H, layers=("base", "detail"))
    base, detail = a["base"], a["detail"]

    base.fill(WOOD_BODY)
    for (x, y), colour in PATH_STONES:
        detail.pixel(x, y, colour)
    for x, y in PATH_PACK:
        detail.pixel(x, y, WOOD_DARK)

    return _tile("path", a)


# -- water ---------------------------------------------------------------
# calm strokes in the base water: lighter swells and darker troughs
WATER_SWELLS = ((2, 9), (3, 9), (4, 9), (10, 4), (11, 4), (6, 13), (7, 13))
WATER_TROUGHS = ((12, 9), (13, 9), (3, 2))
# glint heads: each draws a bright pixel and a dim tail to its right.
# Only these move between frames; base and detail are identical.
WATER_GLINTS = (
    ((3, 4), (11, 10), (7, 7)),
    ((4, 4), (12, 10), (8, 7)),
)


@asset("tiles/water")
def water():
    a = Art(W, H, layers=("base", "detail", "glint"), frames=2)

    for frame in (1, 2):
        a["base", frame].fill(WATER_BODY)
        for x, y in WATER_SWELLS:
            a["detail", frame].pixel(x, y, WATER_LIT)
        for x, y in WATER_TROUGHS:
            a["detail", frame].pixel(x, y, WATER_DARK)
        for x, y in WATER_GLINTS[frame - 1]:
            _wrap(a["glint", frame], x, y, WATER_GLINT)
            _wrap(a["glint", frame], x + 1, y, WATER_LIT)

    return _tile("water", a, tags=[Tag("flow", 1, 2, 600)])
