"""Mind Garden — decor lane: the small props that dress the garden floor.

    python art/build.py decor

Writes ``assets/world/{bench,flower_a,flower_b,stone}.{png,json,aseprite}`` at
world density (1x). Each prop stands on the ground line at its bottom-centre
anchor: light from the upper left, one INK keyline, one SHADOW contact ellipse
(the only semi-transparent colour), colours drawn from palette ramps only.

Two drawing rules that matter at this size: an internal gap narrower than 3 px
is swallowed by the 1 px keyline, and a prop only reads at 1x when its mass and
its background differ in value before they differ in hue.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from artkit import Art, Asset  # noqa: E402

from palette import (  # noqa: E402
    GOLD,
    GRASS,
    INK,
    LEAF,
    MATCH,
    MEMORY,
    SHADOW,
    STONE,
    WOOD,
)
from registry import asset  # noqa: E402


# -- tiny helpers --------------------------------------------------------


def grid(br, rows, colors, origin=(0, 0)) -> None:
    """``pixel_map`` with the row width pinned to the widest row.

    A short row is the usual way a hand-written sprite goes wrong, so it is a
    build error here instead of a silently clipped shape.
    """
    width = max(len(r) for r in rows)
    for i, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"grid row {i} is {len(row)} px, expected {width}: {row!r}")
    br.pixel_map(rows, colors, origin=origin)


def band(*parts) -> str:
    """A row from ``(count, char)`` segments — the width cannot be miscounted."""
    return "".join(ch * n for n, ch in parts)


def stem(br, x: int, y: int, h: int, lit, dark) -> None:
    """A 2 px stem: lit left column, shaded right column (too thin to keyline)."""
    br.rect(x, y, 2, h, lit)
    br.rect(x + 1, y, 1, h, dark)


# -- bench ---------------------------------------------------------------

# Backless slat bench: three visible seat slats over two legs.
# 5 px of air under the seat so the keyline still leaves a gap.
BENCH_SEAT_TOP = band((2, "."), (26, "h"), (2, "w"), (2, "."))
BENCH_SEAT = band((2, "."), (28, "w"), (2, "."))
BENCH_SEAM = band((2, "."), (28, "s"), (2, "."))
BENCH_LEG = band((5, "."), (1, "w"), (2, "s"), (16, "."), (1, "w"), (2, "s"), (5, "."))

BENCH_ROWS = (
    band((32, ".")),
    band((32, ".")),
    BENCH_SEAT_TOP,
    BENCH_SEAT,
    BENCH_SEAM,
    BENCH_SEAT,
    BENCH_SEAM,
    BENCH_SEAT,
    BENCH_SEAM,
    BENCH_LEG,
    BENCH_LEG,
    BENCH_LEG,
    BENCH_LEG,
    BENCH_LEG,
    BENCH_LEG,
    band((32, ".")),
)


@asset("world/bench")
def bench() -> Asset:
    """A small warm wooden garden bench, 28 px of seat on a 32 px canvas."""
    a = Art(32, 16, layers=("shadow", "base", "detail"))
    a.ground_shadow(16, 14, 11, 2, SHADOW)

    grid(a["base"], BENCH_ROWS, {"h": WOOD[3], "w": WOOD[2], "s": WOOD[1]})
    a.outline("base", INK)

    d = a["detail"]
    d.pixels([(12, 5), (21, 5)], WOOD[3])      # grain catches the light
    d.pixel(2, 3, GRASS[1])                    # moss on the seat end
    d.pixel(3, 3, GRASS[2])

    return Asset(
        a,
        "bench",
        anchor=(16, 16),
        palette=[WOOD[3], WOOD[2], WOOD[1], GRASS[2], GRASS[1], INK, SHADOW],
    )


# -- flower_a: mint daisy ------------------------------------------------

# Flat, wide mint head: light petals (MATCH[3]) over a dark calyx, gold heart.
BLOOM_A = (
    "......Hhhp......",
    ".....Hhhhpp.....",
    "....HhpgGphp....",
    "....hhpGgppp....",
    ".....hhhhpp.....",
    "......mmmm......",
)


@asset("world/flower_a")
def flower_a() -> Asset:
    """Mint flower: wide round head, oval leaves, dark green stem."""
    a = Art(16, 16, layers=("shadow", "stem", "bloom"))
    a.ground_shadow(8, 15, 4, 1, SHADOW)

    s = a["stem"]
    s.ellipse(4, 10, 3, 3, MATCH[1])          # left leaf
    s.pixels([(5, 10), (4, 11)], MATCH[2])    # its moonlit edge
    s.ellipse(9, 12, 3, 3, MATCH[1])          # right leaf, lower
    s.pixels([(9, 12), (10, 12)], MATCH[2])
    stem(s, 7, 8, 8, MATCH[2], MATCH[1])

    grid(a["bloom"], BLOOM_A, {"H": MATCH[4], "h": MATCH[3], "p": MATCH[2],
                               "m": MATCH[1], "g": GOLD[3], "G": GOLD[2]}, origin=(0, 2))
    a.outline("bloom", INK)

    return Asset(
        a,
        "flower_a",
        anchor=(8, 16),
        palette=[MATCH[4], MATCH[3], MATCH[2], MATCH[1], GOLD[3], GOLD[2], INK, SHADOW],
    )


# -- flower_b: violet spike ---------------------------------------------

# A slim pointed violet bud — deliberately the opposite silhouette to the wide
# mint daisy: tall and narrow with a dark calyx instead of a round gold heart.
BLOOM_B = (
    ".......hp.......",
    "......hhp.......",
    ".....Hhhpp......",
    ".....Hhhpp......",
    "......hhp.......",
    "......hpp.......",
    ".....mmmmm......",
)


@asset("world/flower_b")
def flower_b() -> Asset:
    """Violet flower: tall petal spike over a stem with two narrow blades."""
    a = Art(16, 16, layers=("shadow", "stem", "bloom"))
    a.ground_shadow(8, 15, 5, 1, SHADOW)

    s = a["stem"]
    s.line(7, 12, 4, 15, LEAF[2])   # left blade, lit
    s.line(8, 12, 11, 15, LEAF[1])  # right blade, shaded
    stem(s, 7, 9, 7, LEAF[2], LEAF[1])

    grid(a["bloom"], BLOOM_B, {"H": MEMORY[4], "h": MEMORY[3], "p": MEMORY[2],
                               "m": MEMORY[1]}, origin=(0, 2))
    a.outline("bloom", INK)

    return Asset(
        a,
        "flower_b",
        anchor=(8, 16),
        palette=[MEMORY[4], MEMORY[3], MEMORY[2], MEMORY[1], LEAF[2], LEAF[1], INK, SHADOW],
    )


# -- stone ---------------------------------------------------------------

# Low asymmetric dome: lit rim upper left, moss cap, shade along the lower right.
STONE_ROWS = (
    "......gGhp......",
    "....hgGpppm.....",
    "...hhpppppm.....",
    "..hpppppppppm...",
    "..ppppppppppm...",
    "..pppppppppmm...",
    "...ppppppppm....",
    "...mppppppmm....",
)


@asset("world/stone")
def stone() -> Asset:
    """Mossy garden stone: low, uneven, calm."""
    a = Art(16, 16, layers=("shadow", "base"))
    a.ground_shadow(8, 14, 6, 2, SHADOW)

    grid(a["base"], STONE_ROWS, {"h": STONE[3], "p": STONE[2], "m": STONE[1],
                                 "g": GRASS[2], "G": GRASS[1]}, origin=(0, 6))
    b = a["base"]
    b.pixels([(8, 10), (9, 11)], STONE[1])   # one shallow crack
    b.pixels([(4, 12), (5, 12)], GRASS[1])   # moss creeping at the base
    b.pixel(4, 12, GRASS[2])
    a.outline("base", INK)

    return Asset(
        a,
        "stone",
        anchor=(8, 16),
        palette=[STONE[3], STONE[2], STONE[1], GRASS[2], GRASS[1], INK, SHADOW],
    )
