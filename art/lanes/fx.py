"""fx lane: spark, ripple, bloom, focus_ring and motes.

Every effect is emissive, so it lights itself: the upper-left arc of a ring is
its bright lip. Hard pixels only, no resampling. ``SOFT`` is the lane's single
translucent alpha and the only non-opaque value in these sheets — artkit warns
when a sheet carries more than one translucent level.

Soft edges come from ``_halo``: a 1-2 px aura derived from the hard shape, never
a filled disc. A disc at alpha 128 reads as a dull coin over the night garden; an
aura that hugs the silhouette reads as light.
"""

from __future__ import annotations

import math

from artkit import Art, Asset, Tag, hex_of, rgba
from palette import CLAY, FOCUS, GLOW, GOLD, MEMORY
from registry import asset

SOFT = 128  # the one allowed translucent alpha in this lane


def soft(color, a: int = SOFT):
    """The same warm colour at the lane's single soft alpha."""
    r, g, b, _ = rgba(color)
    return (r, g, b, a)


# -- geometry helpers (per-pixel tests: whole pixels, never resampled) --------


def _fill_pts(w: int, h: int, radius: float) -> list[tuple[int, int]]:
    """Disc of whole pixels around the exact canvas centre."""
    cx2, cy2 = w - 1, h - 1
    hi = (2 * radius + 0.6) ** 2
    return [
        (x, y)
        for y in range(h)
        for x in range(w)
        if (2 * x - cx2) ** 2 + (2 * y - cy2) ** 2 <= hi
    ]


def _band_pts(
    w: int,
    h: int,
    radius: float,
    thickness: float = 1.0,
    skip: int = 0,
    segments: int = 24,
) -> list[tuple[int, int]]:
    """Ring band of whole pixels.

    ``skip`` dashes the band along its circumference (never across a scanline),
    so a dissolving ring keeps contiguous arcs instead of single specks.
    """
    cx2, cy2 = w - 1, h - 1
    lo = max(0.0, 2 * radius - thickness) ** 2
    hi = (2 * radius + thickness) ** 2
    pts = []
    for y in range(h):
        dy = 2 * y - cy2
        for x in range(w):
            dx = 2 * x - cx2
            d2 = dx * dx + dy * dy
            if not (lo <= d2 <= hi):
                continue
            if skip:
                seg = int((math.atan2(dy, dx) + math.pi) / (2 * math.pi) * segments) % segments
                if seg % skip == 0:
                    continue
            pts.append((x, y))
    return pts


def _upper_left(w: int, h: int, pts, tight: bool = False):
    """The arc facing the light, so a ring reads as lit, not as an outline."""
    cx2, cy2 = w - 1, h - 1
    edge = -2 if tight else 2
    return [(x, y) for x, y in pts if (2 * x - cx2) + (2 * y - cy2) < edge]


def _petal_pts(w: int, h: int, ux: float, uy: float, r0: float, r1: float, half: float):
    """Oriented petal: pixels whose projection along (ux, uy) lands in r0..r1."""
    cx, cy = (w - 1) / 2, (h - 1) / 2
    out = []
    for y in range(h):
        for x in range(w):
            dx, dy = x - cx, y - cy
            along = dx * ux + dy * uy
            if r0 <= along <= r1 and abs(-dx * uy + dy * ux) <= half:
                out.append((x, y, along))
    return out


def _connected(pts, w: int, h: int) -> list[tuple[int, int]]:
    """Bridge pixels that would be 4-way isolated: stairs in thin rings.

    Adds the missing neighbour toward the canvas centre, which is where a ring's
    slack belongs, so no single-pixel stair is left unconnected.
    """
    have = set(pts)
    out = set(pts)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    for x, y in sorted(have):
        if any((x + dx, y + dy) in have for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            continue
        options = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            qx, qy = x + dx, y + dy
            if 0 <= qx < w and 0 <= qy < h:
                options.append(((qx - cx) ** 2 + (qy - cy) ** 2, qx, qy))
        for _, qx, qy in sorted(options):
            if (qx, qy) not in have:
                out.add((qx, qy))
                have.add((qx, qy))
                break
    return sorted(out)


def _draw(a: Art, layer: str, frame: int, pts, color) -> None:
    a[layer, frame].pixels(_connected(pts, a.w, a.h), color)


def _halo(a: Art, frame: int, depth: int, color, src: str = "spark", dst: str = "glow") -> None:
    """Soft aura grown outward from a finished layer: the lane's soft edge.

    Every aura pixel touches either the shape or the previous aura ring, so the
    result is connected and can never leave a stray speck.
    """
    img = a[src, frame].image
    px = img.load()
    solid = {(x, y) for y in range(a.h) for x in range(a.w) if px[x, y][3]}
    edge = set(solid)
    halo: set[tuple[int, int]] = set()
    for _ in range(depth):
        grown = {
            (x + dx, y + dy)
            for x, y in edge
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        }
        grown = {(x, y) for x, y in grown if 0 <= x < a.w and 0 <= y < a.h}
        halo |= grown - solid
        edge |= grown
    a[dst, frame].pixels(sorted(halo), color)


def _blk(brush, x: int, y: int, color, size: int = 2) -> None:
    """Square block: keeps every spark pixel attached to a neighbour."""
    brush.box(x, y, x + size - 1, y + size - 1, color)


def _ember(brush, x: int, y: int, body, lit, tint) -> None:
    """2x2 ember: warm body, lit corner, one cool pixel - reads at 1x."""
    _blk(brush, x, y, body)
    brush.pixel(x, y, lit)
    brush.pixel(x + 1, y + 1, tint)


# -- assets ------------------------------------------------------------------


@asset("fx/spark")
def spark() -> Asset:
    """Gold/mint burst on a correct answer: a star grows, breaks, fades."""
    a = Art(16, 16, layers=("glow", "spark"), frames=4)

    # f1 - a small warm seed of light, not a flash
    s1 = a["spark", 1]
    s1.pixels([(7, 7), (8, 7), (7, 8), (8, 8)], GOLD[4])
    s1.pixels([(7, 5), (8, 5), (7, 10), (8, 10), (5, 7), (5, 8), (10, 7), (10, 8)], GOLD[3])
    _halo(a, 1, 1, soft(GOLD[3]))

    # f2 - widest light: pale core, four thick limbs, mint on the lit tips
    s2 = a["spark", 2]
    s2.pixels([(7, 4), (8, 4), (7, 5), (8, 5), (7, 6), (8, 6),
               (4, 7), (4, 8), (5, 7), (5, 8), (6, 7), (6, 8)], GOLD[3])
    s2.pixels([(7, 9), (8, 9), (7, 10), (8, 10), (7, 11), (8, 11),
               (9, 7), (9, 8), (10, 7), (10, 8), (11, 7), (11, 8)], GOLD[2])
    s2.pixels([(7, 7), (8, 7)], GOLD[4])
    s2.pixels([(7, 8), (8, 8)], GOLD[3])
    s2.pixels([(7, 4), (8, 4), (4, 7), (4, 8)], GLOW[3])
    _halo(a, 2, 1, soft(GOLD[3]))

    # f3 - the centre empties, four embers fly out
    s3 = a["spark", 3]
    s3.pixels([(7, 6), (8, 6), (7, 9), (8, 9), (6, 7), (6, 8), (9, 7), (9, 8)], GOLD[2])
    for x, y in ((3, 3), (11, 3), (3, 11), (11, 11)):
        _ember(s3, x, y, GOLD[3], GOLD[4], GLOW[3])
    _halo(a, 3, 1, soft(GOLD[2]))

    # f4 - last four embers, mint-tinted, no centre left
    s4 = a["spark", 4]
    for x, y in ((1, 1), (12, 1), (1, 12), (12, 12)):
        _ember(s4, x, y, GLOW[2], GOLD[3], GLOW[4])

    return Asset(
        a,
        "spark",
        anchor=(8, 8),
        cols=4,
        tags=[Tag("burst", 1, 4, 70, direction="once")],
        palette=[hex_of(GOLD[2]), hex_of(GOLD[3]), hex_of(GOLD[4]), hex_of(GLOW[2]),
                 hex_of(GLOW[3]), hex_of(GLOW[4])],
        meta={"play": "once", "anchor_note": "centre of the burst"},
    )


@asset("fx/ripple")
def ripple() -> Asset:
    """Soft clay ring on a miss: one wave out, dimming as it goes."""
    a = Art(24, 24, layers=("ring",), frames=3)

    # f1 - compact and solid: the answer landed softly
    p1 = _band_pts(24, 24, 4.9, 1.8)
    _draw(a, "ring", 1, p1, CLAY[2])
    a["ring", 1].pixels(_upper_left(24, 24, p1), CLAY[3])
    a["ring", 1].pixels([(9, 6), (8, 7), (7, 8)], CLAY[4])

    # f2 - the wave widens and thins; a haze trails behind it
    p2 = _band_pts(24, 24, 7.7, 1.2)
    _draw(a, "ring", 2, p2, CLAY[2])
    a["ring", 2].pixels(_upper_left(24, 24, p2), CLAY[3])
    _draw(a, "ring", 2, _band_pts(24, 24, 9.0, 1.0), soft(CLAY[2]))

    # f3 - thin, translucent, almost gone
    p3 = _band_pts(24, 24, 10.3, 1.0, skip=16, segments=48)
    _draw(a, "ring", 3, p3, soft(CLAY[3]))
    a["ring", 3].pixels(_upper_left(24, 24, p3, tight=True), soft(CLAY[4]))

    return Asset(
        a,
        "ripple",
        anchor=(12, 12),
        cols=3,
        tags=[Tag("fade", 1, 3, 90)],
        palette=[hex_of(CLAY[2]), hex_of(CLAY[3]), hex_of(CLAY[4])],
        meta={"play": "loop", "anchor_note": "centre of the ring"},
    )


@asset("fx/bloom")
def bloom() -> Asset:
    """Growth celebration: a violet flower opens, light and motes escape."""
    a = Art(32, 32, layers=("glow", "petal", "mote"), frames=4)
    axial = ((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0))
    diag = ((0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707))

    def petals(frame: int, dirs, r0: float, r1: float, half: float) -> None:
        """Three tones along the petal: dark root, mid blade, bright tip."""
        brush = a["petal", frame]
        for ux, uy in dirs:
            for x, y, along in _petal_pts(32, 32, ux, uy, r0, r1, half):
                t = (along - r0) / max(0.001, r1 - r0)
                brush.pixel(x, y, MEMORY[2] if t < 0.34 else (MEMORY[4] if t > 0.72 else MEMORY[3]))

    def core(frame: int, size: int) -> None:
        """Mint heart: lit top-left, mid body, shaded lower-right."""
        x0 = 15 - (size - 1) // 2
        _blk(a["petal", frame], x0, x0, GLOW[3], size=size)
        a["petal", frame].pixel(x0, x0, GLOW[4])
        a["petal", frame].pixel(x0 + size - 1, x0 + size - 1, GLOW[2])

    def mote(frame: int, x: int, y: int, body, lit) -> None:
        _blk(a["mote", frame], x, y, body)
        a["mote", frame].pixel(x, y, lit)

    # f1 - a closed bud with the light still inside it
    petals(1, axial, 1.2, 3.2, 1.2)
    core(1, 3)
    _halo(a, 1, 1, soft(MEMORY[2]), src="petal")

    # f2 - four petals tip out, mint heart brightens
    petals(2, axial, 1.4, 5.2, 1.7)
    petals(2, diag, 1.6, 3.6, 1.0)
    core(2, 3)
    _halo(a, 2, 1, soft(MEMORY[2]), src="petal")

    # f3 - eight petals, the mote layer wakes up
    petals(3, axial, 2.2, 7.2, 1.9)
    petals(3, diag, 2.0, 5.4, 1.3)
    core(3, 2)
    _halo(a, 3, 2, soft(MEMORY[2]), src="petal")
    mote(3, 15, 4, GOLD[3], GOLD[4])
    mote(3, 16, 27, GLOW[3], GLOW[4])

    # f4 - petals detach and drift out, motes leave in the diagonals
    petals(4, axial, 4.8, 8.6, 1.5)
    petals(4, diag, 4.0, 6.8, 1.0)
    core(4, 2)
    _halo(a, 4, 2, soft(MEMORY[2]), src="petal")
    for x, y, body, lit in ((7, 7, GOLD[3], GOLD[4]), (24, 7, GLOW[3], GLOW[4]),
                            (7, 24, GLOW[3], GLOW[4]), (24, 24, GOLD[3], GOLD[4])):
        mote(4, x, y, body, lit)

    return Asset(
        a,
        "bloom",
        anchor=(16, 16),
        cols=4,
        tags=[Tag("bloom", 1, 4, 110, direction="once")],
        palette=[hex_of(MEMORY[2]), hex_of(MEMORY[3]), hex_of(MEMORY[4]), hex_of(GLOW[2]),
                 hex_of(GLOW[3]), hex_of(GLOW[4]), hex_of(GOLD[3]), hex_of(GOLD[4])],
        meta={"play": "once", "anchor_note": "flower centre"},
    )


@asset("fx/focus_ring")
def focus_ring() -> Asset:
    """Amber ring around a focused target: it sprouts at the target and pulses out."""
    a = Art(48, 48, layers=("ring", "glow"), frames=3)

    def lock(frame: int, radius: float, thickness: float, body, lip) -> None:
        pts = _band_pts(48, 48, radius, thickness)
        _draw(a, "ring", frame, pts, body)
        a["ring", frame].pixels(_upper_left(48, 48, pts), lip)

    # f1 - tight and thick: reads as "this one is focused"
    lock(1, 11.0, 1.9, FOCUS[2], FOCUS[3])
    _halo(a, 1, 1, soft(FOCUS[2]), src="ring")

    # f2 - the wave leaves the target
    lock(2, 16.4, 1.5, FOCUS[2], FOCUS[3])
    _halo(a, 2, 1, soft(FOCUS[2]), src="ring")

    # f3 - wide, thin, translucent: dissolving for the loop back
    pts = _band_pts(48, 48, 20.6, 1.0)
    _draw(a, "ring", 3, pts, soft(FOCUS[2]))
    a["ring", 3].pixels(_upper_left(48, 48, pts, tight=True), soft(FOCUS[3]))
    _halo(a, 3, 1, soft(FOCUS[2]), src="ring")

    return Asset(
        a,
        "focus_ring",
        anchor=(24, 24),
        cols=3,
        tags=[Tag("pulse", 1, 3, 140)],
        palette=[hex_of(FOCUS[2]), hex_of(FOCUS[3])],
        meta={"play": "loop", "anchor_note": "target centre"},
    )


@asset("fx/motes")
def motes() -> Asset:
    """One drifting light speck, two frames: warm core, soft halo, faint trail."""
    a = Art(8, 8, layers=("mote",), frames=2)

    # f1 - a soft plus of light, one trailing pixel behind it
    a["mote", 1].pixels([(2, 4), (4, 4), (3, 3), (3, 5), (2, 5)], soft(GOLD[3]))
    a["mote", 1].pixels([(3, 4)], GOLD[4])

    # f2 - one pixel up and right; the old place is the trail
    a["mote", 2].pixels([(3, 3), (5, 3), (4, 2), (4, 4)], soft(GOLD[3]))
    a["mote", 2].pixels([(4, 3)], GOLD[4])
    a["mote", 2].pixels([(3, 4)], soft(GOLD[2]))

    return Asset(
        a,
        "motes",
        anchor=(4, 4),
        cols=2,
        tags=[Tag("drift", 1, 2, 400)],
        palette=[hex_of(GOLD[2]), hex_of(GOLD[3]), hex_of(GOLD[4])],
        meta={"play": "loop", "anchor_note": "speck centre"},
    )
