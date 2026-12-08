"""Mind Garden — character lane.

    python art/build.py chars

Writes ``assets/chars/{guide,sapling,critter}.{png,json,aseprite}``.
Only this module may write that folder.

Light comes from the upper left on every asset; keylines are INK or the
darkest step of the asset's own ramp. The only semi-transparent colour used
is SHADOW, as a ground contact ellipse.
"""

from __future__ import annotations

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from artkit import Art, Asset, Tag, rgba

from palette import (
    FOCUS,
    GLOW,
    GOLD,
    GRASS,
    INK,
    LEAF,
    MATCH,
    MEMORY,
    SHADOW,
    SOIL,
    WOOD,
)
from registry import asset

# --------------------------------------------------------------------- tools


def shaded(
    br,
    x: int,
    y: int,
    w: int,
    h: int,
    steps,
    shape: str = "ellipse",
    radius: int = 3,
    at: tuple[float, float] = (-0.30, -0.34),
    cuts: tuple[float, float, float] = (0.30, 0.66, 0.90),
) -> None:
    """Fill a shape in four light bands from the upper left; never spills.

    ``steps`` is (deep, dark, base, light) — index 0 sits furthest from the
    light point. Only exact ramp entries are written, so the palette holds.
    """
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    if shape == "ellipse":
        draw.ellipse([0, 0, w - 1, h - 1], fill=255)
    else:
        draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    m = mask.load()
    px = br.image.load()
    lx = (w - 1) / 2 + at[0] * w
    ly = (h - 1) / 2 + at[1] * h
    far = max(
        ((cx - lx) ** 2 + (cy - ly) ** 2) ** 0.5 for cx in (0, w - 1) for cy in (0, h - 1)
    ) or 1.0
    for j in range(h):
        for i in range(w):
            if not m[i, j]:
                continue
            t = ((i - lx) ** 2 + (j - ly) ** 2) ** 0.5 / far
            band = 0 if t > cuts[2] else 1 if t > cuts[1] else 2 if t > cuts[0] else 3
            x0, y0 = x + i, y + j
            if 0 <= x0 < br.art.w and 0 <= y0 < br.art.h:
                px[x0, y0] = rgba(steps[band])


def union_ring(a: Art, sources, dst: str, frame: int, color, grow: int = 1) -> None:
    """Paint a ``grow`` px keyline just outside the union of ``sources``' alpha."""
    union = a[sources[0], frame].image.getchannel("A")
    for name in sources[1:]:
        union = ImageChops.lighter(union, a[name, frame].image.getchannel("A"))
    band = ImageChops.subtract(union.filter(ImageFilter.MaxFilter(2 * grow + 1)), union)
    a[dst, frame].image.paste(rgba(color), (0, 0, a.w, a.h), band)


def stem(br, x: int, y: int, h: int, wide: int = 2, lit=GRASS[2], dark=GRASS[1]) -> None:
    """A trunk: lit left column, shaded right column; it is too thin for ink."""
    br.rect(x, y, wide, h, lit)
    br.rect(x + wide - 1, y, 1, h, dark)


# --------------------------------------------------------------------- guide

GUIDE_BOB = (0, 1, 1, 0)  # 1 px bob: low, high, high, low
GUIDE_HALO = (  # the crown light breathes: wider and higher on frames 2-3
    ((8, 2), (9, 2), (10, 2), (11, 2), (8, 3), (11, 3)),
    ((8, 1), (9, 1), (10, 1), (11, 1), (7, 2), (8, 2), (9, 2), (10, 2), (11, 2), (12, 2)),
    ((8, 1), (9, 1), (10, 1), (11, 1), (7, 2), (8, 2), (9, 2), (10, 2), (11, 2), (12, 2)),
    ((8, 2), (9, 2), (10, 2), (11, 2), (8, 3), (11, 3)),
)


@asset("chars/guide")
def guide() -> Asset:
    """Lumen: a floating lantern spirit. Mint body, warm core, leaf wings."""
    a = Art(20, 24, layers=("shadow", "body", "halo", "face"), frames=4)
    a.ground_shadow(10, 22, 5, 1, SHADOW)

    for f, o in enumerate(GUIDE_BOB, start=1):
        body = a["body", f]

        # leaf wings, held out to the sides behind the lantern body
        body.poly([(5, 11 + o), (2, 10 + o), (1, 13 + o), (5, 14 + o)], MATCH[2])
        body.poly([(14, 11 + o), (17, 10 + o), (18, 13 + o), (14, 14 + o)], MATCH[2])
        body.pixels([(2, 10 + o), (3, 11 + o)], MATCH[3])  # lit upper edge
        body.pixels([(2, 13 + o), (3, 13 + o)], MATCH[1])  # shaded lower edge
        body.pixels([(16, 13 + o), (17, 13 + o)], MATCH[1])

        # lantern body
        shaded(
            body, 5, 6 + o, 10, 10, (GLOW[0], GLOW[1], GLOW[2], GLOW[3]),
            at=(-0.24, -0.30), cuts=(0.20, 0.62, 0.92),
        )
        body.pixel(7, 7 + o, GLOW[4])  # specular

        # warm core: a diamond ember, not a disc
        body.pixels([(10, 12 + o), (9, 13 + o), (11, 13 + o), (10, 14 + o)], GOLD[3])
        body.pixel(10, 13 + o, GOLD[4])

        # calm tiny face
        face = a["face", f]
        face.pixel(7, 9 + o, INK)
        face.pixel(12, 9 + o, INK)
        face.pixels([(9, 11 + o), (10, 11 + o)], INK)

        halo = a["halo", f]
        halo.pixels(GUIDE_HALO[f - 1], GOLD[2] if f in (1, 4) else GOLD[4])

    a.outline("body", INK)

    return Asset(
        a,
        "guide",
        anchor=(10, 24),
        tags=[Tag("idle", 1, 4, 200)],
        cols=4,
    )


# ------------------------------------------------------------------- sapling

CANOPY = (LEAF[1], LEAF[1], LEAF[2], LEAF[3])
SOIL_TONES = (SOIL[0], SOIL[1], SOIL[2], SOIL[3])
VIOLET = (MEMORY[1], MEMORY[2], MEMORY[2], MEMORY[3])
MINT = (GLOW[0], GLOW[1], GLOW[2], GLOW[3])
SOIL_TOP = 42  # every stage plants into the same mound


def mound(a: Art, f: int) -> None:
    """The same soil mound and grass tufts on every frame."""
    s = a["soil", f]
    shaded(s, 5, 42, 22, 5, SOIL_TONES, shape="rrect", radius=2, at=(-0.30, -0.50))
    s.pixels([(7, 41), (7, 42)], GRASS[2])
    s.pixels([(24, 41), (24, 42)], GRASS[1])


def stage1(a: Art, f: int) -> None:
    stem(a["stem", f], x=15, y=33, h=9, wide=2, lit=LEAF[2], dark=LEAF[1])
    leaves = a["leaves", f]
    shaded(leaves, 10, 31, 6, 4, CANOPY)
    shaded(leaves, 16, 32, 6, 3, CANOPY)


def stage2(a: Art, f: int) -> None:
    stem(a["stem", f], x=15, y=26, h=16, wide=2, lit=LEAF[2], dark=LEAF[1])
    leaves = a["leaves", f]
    shaded(leaves, 9, 29, 7, 4, CANOPY)
    shaded(leaves, 16, 27, 7, 4, CANOPY)
    shaded(leaves, 10, 34, 6, 3, CANOPY)
    shaded(leaves, 16, 32, 7, 3, CANOPY)


def stage3(a: Art, f: int) -> None:
    st = a["stem", f]
    stem(st, x=15, y=24, h=18, wide=2, lit=GRASS[2], dark=GRASS[1])
    st.line(15, 33, 12, 30, GRASS[2], width=2)  # twig, upper left
    st.line(16, 29, 19, 26, GRASS[1], width=2)  # twig, lower right
    leaves = a["leaves", f]
    shaded(leaves, 10, 27, 6, 4, CANOPY)
    shaded(leaves, 17, 29, 6, 3, CANOPY)
    shaded(leaves, 12, 21, 7, 4, CANOPY)
    bloom = a["bloom", f]
    shaded(bloom, 13, 19, 4, 4, VIOLET)  # top bud
    shaded(bloom, 9, 26, 3, 3, VIOLET)  # left bud
    shaded(bloom, 18, 24, 3, 3, MINT)  # right bud


def stage4(a: Art, f: int) -> None:
    stem(a["stem", f], x=14, y=24, h=18, wide=3, lit=WOOD[2], dark=WOOD[1])
    leaves = a["leaves", f]
    shaded(leaves, 8, 14, 10, 8, CANOPY)
    shaded(leaves, 14, 10, 11, 10, CANOPY)
    shaded(leaves, 18, 16, 8, 8, CANOPY)
    shaded(leaves, 6, 19, 9, 7, CANOPY)
    shaded(leaves, 12, 18, 10, 7, CANOPY)
    bloom = a["bloom", f]
    shaded(bloom, 10, 13, 3, 3, VIOLET)
    shaded(bloom, 20, 18, 3, 3, VIOLET)
    shaded(bloom, 16, 9, 3, 3, MINT)
    shaded(bloom, 7, 20, 2, 2, MINT)


def stage5(a: Art, f: int) -> None:
    st = a["stem", f]
    stem(st, x=13, y=26, h=16, wide=4, lit=WOOD[2], dark=WOOD[1])
    st.rect(11, 40, 10, 2, WOOD[1])  # root flare
    st.rect(12, 40, 4, 1, WOOD[2])
    leaves = a["leaves", f]
    shaded(leaves, 4, 11, 11, 9, CANOPY)
    shaded(leaves, 10, 5, 12, 11, CANOPY)
    shaded(leaves, 18, 6, 11, 10, CANOPY)
    shaded(leaves, 3, 17, 10, 8, CANOPY)
    shaded(leaves, 13, 13, 13, 11, CANOPY)
    shaded(leaves, 19, 15, 10, 9, CANOPY)
    shaded(leaves, 9, 20, 11, 8, CANOPY)
    bloom = a["bloom", f]
    shaded(bloom, 7, 10, 3, 3, VIOLET)
    shaded(bloom, 17, 5, 3, 3, VIOLET)
    shaded(bloom, 24, 13, 3, 3, VIOLET)
    shaded(bloom, 12, 9, 2, 2, MINT)
    shaded(bloom, 20, 15, 3, 3, MINT)
    shaded(bloom, 6, 21, 2, 2, MINT)
    fx = a["fx", f]
    fx.pixel(14, 8, GLOW[3])  # light held inside the canopy
    fx.pixel(15, 8, GLOW[2])
    fx.pixels([(2, 9), (2, 10)], GLOW[2])  # drifting motes, 2 px so never orphaned
    fx.pixels([(29, 17), (29, 18)], GLOW[2])
    fx.pixels([(6, 3), (7, 3)], GOLD[4])
    fx.pixels([(23, 25), (24, 25)], GOLD[4])


STAGES = (stage1, stage2, stage3, stage4, stage5)


@asset("chars/sapling")
def sapling() -> Asset:
    """The mind-tree, five stages. Same mound and anchor on every frame."""
    a = Art(32, 48, layers=("shadow", "soil", "stem", "leaves", "bloom", "fx"), frames=5)
    a.ground_shadow(16, 46, 12, 2, SHADOW)
    for f, stage in enumerate(STAGES, start=1):
        mound(a, f)
        stage(a, f)

    a.outline("soil", INK)
    a.outline("leaves", INK)

    return Asset(
        a,
        "sapling",
        anchor=(16, 48),
        tags=[Tag(f"stage{i}", i, i, 200, direction="once") for i in range(1, 6)],
        cols=5,
    )


# ------------------------------------------------------------------- critter

CRITTER_COLORS = {
    "w": FOCUS[3],  # wing, lit paper edge
    "W": FOCUS[4],  # wing rim
    "b": FOCUS[2],  # body rim, amber
    "l": GOLD[3],  # lantern abdomen
}


@asset("chars/critter")
def critter() -> Asset:
    """A warm firefly; two wing positions, barely bigger than the shadow."""
    a = Art(12, 12, layers=("shadow", "body", "wing"), frames=2)
    a.ground_shadow(6, 10, 3, 1, SHADOW)

    body_rows = (
        "....bbbb....",
        "....bllb....",
        "....bllb....",
        ".....bb.....",
    )
    up_rows = (
        "..Ww....Ww..",
        ".wwww..wwww.",
    )
    out_rows = (
        "Wwww....wwwW",
        ".ww......ww.",
    )
    for f, wing_rows, wy in ((1, up_rows, 2), (2, out_rows, 4)):
        a["body", f].pixel_map(body_rows, CRITTER_COLORS, (0, 4))
        a["wing", f].pixel_map(wing_rows, CRITTER_COLORS, (0, wy))
        a["body", f].pixel(5, 5, GOLD[4])  # the abdomen light

    union_ring(a, ("body", "wing"), "wing", 1, INK)
    union_ring(a, ("body", "wing"), "wing", 2, INK)

    return Asset(
        a,
        "critter",
        anchor=(6, 12),
        tags=[Tag("flutter", 1, 2, 260)],
        cols=2,
    )
