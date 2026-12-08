"""Lane: world — night-garden backgrounds, ground tiles and garden props.

    python art/build.py world

The hub draws bg_sky, bg_far, bg_near at (0,0) in that order. The visible
horizon sits at y=232; the ground strip starts at y=280 and props stand on
y=312. Every plate is 640x360, every tile 16x16.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from artkit import Art, Asset, Tag, mix, rgba  # noqa: E402

from palette import (  # noqa: E402
    FAR,
    FOCUS,
    GLOW,
    GOLD,
    GRASS,
    INK,
    LEAF,
    MATCH,
    MEMORY,
    MIST,
    MOON,
    NEAR,
    PAPER,
    SHADOW,
    SKY_LOW,
    SKY_MID,
    SKY_TOP,
    SOIL,
    STAR,
    STONE,
    WATER,
    WOOD,
)
from registry import asset  # noqa: E402

W, H = 640, 360
GROUND = 312


# -- integer pixel buffer ------------------------------------------------


class Plate:
    """A plain pixel grid; ``None`` is transparent."""

    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = w, h
        self.rows = [[None] * w for _ in range(h)]

    def set(self, x: int, y: int, colour) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.rows[y][x] = colour

    def get(self, x: int, y: int):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.rows[y][x]
        return None

    def has(self, x: int, y: int) -> bool:
        return self.get(x, y) is not None

    def wrap(self, x: int, y: int, colour) -> None:
        self.set(x % self.w, y % self.h, colour)

    def fill(self, colour) -> None:
        for row in self.rows:
            for i in range(self.w):
                row[i] = colour

    def rect(self, x0: int, y0: int, x1: int, y1: int, colour) -> None:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, colour)

    def ellipse(self, cx: int, cy: int, rx: int, ry: int, colour) -> None:
        lim = rx * rx * ry * ry
        for y in range(cy - ry, cy + ry + 1):
            dy = y - cy
            for x in range(cx - rx, cx + rx + 1):
                dx = x - cx
                if dx * dx * ry * ry + dy * dy * rx * rx <= lim:
                    self.set(x, y, colour)

    def image(self) -> Image.Image:
        img = Image.new("RGBA", (self.w, self.h))
        img.putdata([rgba(c) if c is not None else (0, 0, 0, 0) for row in self.rows for c in row])
        return img


def _h(x: int, y: int, seed: int = 0) -> int:
    """Deterministic 32-bit hash for noise fields."""
    n = (x * 73856093) ^ (y * 19349663) ^ (seed * 83492791)
    n &= 0xFFFFFFFF
    n = ((n ^ (n >> 15)) * 2654435761) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) & 0xFFFFFFFF
    return n


def _vnoise(x: int, y: int, cells: int = 4, seed: int = 0) -> float:
    """Wrapped value noise on a 16 px period, 0..1."""
    fx = x * cells / 16.0
    fy = y * cells / 16.0
    ix, iy = math.floor(fx), math.floor(fy)
    tx, ty = fx - ix, fy - iy
    tx = tx * tx * (3 - 2 * tx)
    ty = ty * ty * (3 - 2 * ty)

    def node(cx: int, cy: int) -> float:
        return _h(cx % cells, cy % cells, seed) / 4294967295.0

    a, b = node(ix, iy), node(ix + 1, iy)
    c, d = node(ix, iy + 1), node(ix + 1, iy + 1)
    top = a + (b - a) * tx
    bot = c + (d - c) * tx
    return top + (bot - top) * ty


def _in_ellipse(x: int, y: int, cx: int, cy: int, rx: int, ry: int) -> bool:
    dx, dy = x - cx, y - cy
    return dx * dx * ry * ry + dy * dy * rx * rx <= rx * rx * ry * ry


def _ink(img: Image.Image, colour=INK) -> Image.Image:
    """One-pixel keyline just outside the opaque silhouette."""
    alpha = img.getchannel("A")
    grown = alpha.filter(ImageFilter.MaxFilter(3))
    ring = ImageChops.subtract(grown, alpha)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(colour, (0, 0, img.width, img.height), ring)
    return out


def _paste(a: Art, layer: str, img: Image.Image, frame: int = 1) -> None:
    a[layer, frame].paste(img)


# -- sky -----------------------------------------------------------------

SKY_BANDS = (
    (44, mix(SKY_TOP, INK, 0.35)),
    (96, SKY_TOP),
    (140, mix(SKY_TOP, SKY_MID, 0.50)),
    (176, mix(SKY_TOP, SKY_MID, 0.85)),
    (202, mix(SKY_MID, SKY_LOW, 0.42)),
    (220, mix(SKY_MID, SKY_LOW, 0.78)),
    (232, mix(SKY_LOW, MIST, 0.22)),
    (244, mix(SKY_LOW, MIST, 0.26)),
    (256, mix(SKY_LOW, MIST, 0.14)),
    (268, mix(SKY_LOW, SKY_TOP, 0.28)),
    (280, mix(SKY_LOW, SKY_TOP, 0.62)),
    (338, mix(SKY_TOP, INK, 0.55)),
    (361, mix(SKY_TOP, SKY_MID, 0.28)),
)

MOON_C = (470, 70)
MOON_R = 17

STILL_STARS = (
    # bright crosses
    (206, 30, 3), (330, 58, 3), (404, 20, 3), (128, 96, 3), (256, 132, 3),
    (372, 98, 3), (548, 128, 3), (60, 176, 3),
    # medium
    (168, 46, 2), (284, 22, 2), (352, 168, 2), (430, 148, 2), (496, 40, 2),
    (566, 74, 2), (610, 168, 2), (232, 96, 2), (96, 232, 2), (300, 196, 2),
    (152, 214, 2), (408, 216, 2), (516, 196, 2),
    # dim
    (46, 58, 1), (244, 60, 1), (386, 62, 1), (452, 96, 1), (532, 100, 1),
    (588, 32, 1), (74, 130, 1), (184, 160, 1), (262, 174, 1), (452, 182, 1),
    (616, 108, 1), (34, 200, 1), (352, 120, 1), (112, 148, 1),
)


def _sky_colour(y: int):
    for end, colour in SKY_BANDS:
        if y < end:
            return colour
    return SKY_BANDS[-1][1]


def _sky_wave(x: int) -> int:
    return int(round(1.5 * math.sin(x / 61.0) + 1.0 * math.sin(x / 151.0 + 1.2)))


@asset("world/bg_sky")
def bg_sky():
    a = Art(W, H, layers=("sky", "stars", "moon", "haze"))

    sky = Plate(W, H)
    lookup = {}
    for y in range(H):
        for off in range(-3, 4):
            lookup[(y, off)] = _sky_colour(min(H - 1, max(0, y + off)))
    for x in range(W):
        wave = _sky_wave(x)
        col = sky.rows
        for y in range(H):
            col[y][x] = lookup[(y, wave)]
    _paste(a, "sky", sky.image())

    # moon: disc plus banded halo mixed with the sky beneath it
    moon = Plate(W, H)
    mcx, mcy = MOON_C
    for y in range(mcy - 44, mcy + 45):
        for x in range(mcx - 44, mcx + 45):
            dist = math.isqrt((x - mcx) ** 2 + (y - mcy) ** 2)
            if dist > 44:
                continue
            if dist <= MOON_R:
                continue
            if dist <= MOON_R + 4:
                t = 0.24
            elif dist <= MOON_R + 8:
                t = 0.14
            elif dist <= MOON_R + 14:
                t = 0.08
            elif dist <= MOON_R + 21:
                t = 0.04
            else:
                t = 0.018
            base = sky.get(x, y)
            if base is not None:
                moon.set(x, y, mix(base, MOON, t))
    for y in range(mcy - MOON_R, mcy + MOON_R + 1):
        for x in range(mcx - MOON_R, mcx + MOON_R + 1):
            dx, dy = x - mcx, y - mcy
            if dx * dx + dy * dy > MOON_R * MOON_R:
                continue
            if dx * dx + dy * dy >= (MOON_R - 2) ** 2 and dx + dy > 3:
                moon.set(x, y, mix(MOON, MIST, 0.34))
            else:
                moon.set(x, y, MOON)
    moon.rect(mcx - 7, mcy - 6, mcx - 3, mcy - 3, mix(MOON, SKY_MID, 0.15))
    moon.rect(mcx - 8, mcy - 2, mcx - 6, mcy - 1, mix(MOON, SKY_MID, 0.13))
    moon.rect(mcx + 2, mcy + 3, mcx + 5, mcy + 5, mix(MOON, SKY_MID, 0.13))
    _paste(a, "moon", moon.image())

    stars = Plate(W, H)
    for sx, sy, kind in STILL_STARS:
        if kind == 3:
            stars.rect(sx - 1, sy, sx + 1, sy, STAR)
            stars.rect(sx, sy - 1, sx, sy + 1, STAR)
            stars.set(sx, sy, PAPER)
        elif kind == 2:
            stars.rect(sx, sy, sx + 1, sy + 1, mix(STAR, SKY_MID, 0.22))
        else:
            stars.set(sx, sy, mix(STAR, SKY_TOP, 0.42))
            stars.set(sx + 1, sy, mix(STAR, SKY_TOP, 0.42))
    _paste(a, "stars", stars.image())

    haze = Plate(W, H)
    for x in range(W):
        wob = _sky_wave(x) + int(round(1.4 * math.sin(x / 23.0 + 0.4)))
        y0 = 232 + wob
        haze.rect(x, y0 - 2, x, y0 - 1, mix(MIST, MOON, 0.035))
        haze.rect(x, y0, x, y0 + 1, mix(MIST, MOON, 0.085))
        haze.rect(x, y0 + 2, x, y0 + 4, mix(MIST, MOON, 0.03))
    _paste(a, "haze", haze.image())

    return Asset(a, "bg_sky", anchor=(0, 0))


# -- distant hills -------------------------------------------------------


def _crest_far(x: int) -> int:
    amp = 6.0 * math.sin(x / 71.0 + 0.6) + 4.0 * math.sin(x / 29.0 + 2.2) + 2.0 * math.sin(x / 13.0 + 0.3)
    return max(204, min(230, 219 - int(round(amp))))


def _crest_near(x: int) -> int:
    amp = 5.0 * math.sin(x / 57.0 + 1.9) + 3.0 * math.sin(x / 26.0 + 0.4) + 2.0 * math.sin(x / 11.0 + 1.1)
    return max(240, min(262, 251 - int(round(amp))))


@asset("world/bg_far")
def bg_far():
    a = Art(W, H, layers=("hills", "mist"))
    hills = Plate(W, H)

    far_crest = [_crest_far(x) for x in range(W)]
    near_crest = [_crest_near(x) for x in range(W)]

    for x in range(W):
        y0 = far_crest[x]
        for y in range(y0, H):
            d = y - y0
            if d == 0:
                colour = FAR[2]
            elif d <= 2:
                colour = mix(FAR[1], FAR[2], 0.45)
            elif d <= 16:
                colour = FAR[1]
            elif d <= 28:
                colour = mix(FAR[1], FAR[0], 0.55)
            else:
                colour = FAR[0]
            hills.set(x, y, colour)
        # sparse moonlit flecks along the far crest
        if _h(x, 0, 3) % 41 == 0:
            hills.set(x, y0, mix(FAR[2], FAR[1], 0.35))

    for x in range(W):
        y0 = near_crest[x]
        for y in range(y0, H):
            d = y - y0
            if d == 0:
                colour = mix(FAR[0], FAR[2], 0.30)
            elif d <= 4:
                colour = FAR[0]
            elif d <= 18:
                colour = mix(FAR[0], INK, 0.22)
            else:
                colour = mix(FAR[0], INK, 0.38)
            hills.set(x, y, colour)
        if _h(x, 7, 9) % 29 == 0:
            hills.set(x, y0, mix(FAR[0], FAR[2], 0.55))
    _paste(a, "hills", hills.image())

    mist = Plate(W, H)
    # thin haze where the far range meets the near one
    for x in range(W):
        band = 227 + int(round(2.0 * math.sin(x / 53.0 + 1.3)))
        for y in range(band, band + 8):
            base = hills.get(x, y)
            if base is None:
                continue
            mist.set(x, y, mix(base, MIST, 0.10 if y < band + 4 else 0.15))
    # low mist at the base of the near range
    for x in range(W):
        edge = 256 + int(round(2.6 * math.sin(x / 48.0 + 0.7) + 1.6 * math.sin(x / 17.0 + 2.0)))
        for y in range(max(240, edge), H):
            base = hills.get(x, y)
            if base is None:
                continue
            d = y - edge
            if d < 5:
                t = 0.14
            elif d < 12:
                t = 0.22
            else:
                t = 0.30
            if 262 <= y <= 266 and math.sin(x / 71.0 + 0.9) > 0.15:
                t += 0.05
            mist.set(x, y, mix(base, MIST, min(0.36, t)))
    _paste(a, "mist", mist.image())

    return Asset(a, "bg_far", anchor=(0, 0))


# -- near tree-line ------------------------------------------------------


def _blob(plate: Plate, cx: int, cy: int, rx: int, ry: int, colour, seed: int, bite: float = 0.30, zone: float = 0.58) -> None:
    """Ragged ellipse; the outer band loses blocks so the edge reads as leaves."""
    lim = rx * rx * ry * ry
    for y in range(cy - ry, cy + ry + 1):
        dy = y - cy
        for x in range(cx - rx, cx + rx + 1):
            dx = x - cx
            e = dx * dx * ry * ry + dy * dy * rx * rx
            if e > lim:
                continue
            if e > lim * zone and _h(x // 2, y // 2, seed) % 100 < bite * 100:
                continue
            plate.set(x, y, colour)


def _trunk(plate: Plate, bx: int, tx: int, wb: int, wt: int, top: int, body, dark, lit, seed: int) -> None:
    """Tapered trunk from the bottom edge up to ``top``."""
    for y in range(max(0, top), H):
        t = (H - 1 - y) / (H - 1 - top)
        cx = int(round(bx + (tx - bx) * t))
        w = max(3, int(round(wb + (wt - wb) * t)))
        x0 = cx - w // 2
        for i in range(w):
            if i == 0:
                colour = lit
            elif i >= w - 2:
                colour = dark
            else:
                colour = body
            plate.set(x0 + i, y, colour)
        if _h(y // 6, seed, 3) % 4 == 0:
            plate.set(x0 + w - 2, y, dark)
        if _h(y // 11, seed, 8) % 3 == 0:
            plate.set(x0 + 2, y, dark)


LEFT_CANOPY = (
    (10, 12, 54, 44, 3), (62, 4, 48, 36, 11), (106, 24, 40, 32, 19),
    (44, 46, 42, 32, 5), (-4, 60, 38, 36, 23), (94, 58, 34, 26, 7),
    (22, 84, 32, 26, 13), (128, 74, 26, 21, 2), (64, 78, 28, 22, 17),
    (38, 112, 24, 19, 29), (90, 104, 22, 17, 31), (118, 106, 17, 13, 33),
    (12, 136, 20, 15, 35), (66, 130, 18, 14, 39), (96, 130, 13, 11, 40),
    (38, 142, 15, 12, 41),
)

RIGHT_CANOPY = (
    (630, 8, 52, 44, 37), (580, 14, 44, 36, 41), (640, 54, 40, 34, 43),
    (594, 54, 36, 28, 47), (556, 74, 25, 21, 53), (624, 90, 30, 24, 59),
    (586, 90, 25, 21, 61), (562, 110, 19, 16, 67), (608, 120, 21, 17, 71),
    (640, 130, 19, 15, 73), (578, 138, 14, 12, 79),
)

def _tuft(plate: Plate, cx: int, base: int, body, lit) -> None:
    """Spiky grass clump; tips lean and vary so the strip never reads as a fence."""
    for i in range(-4, 5):
        h = 7 - abs(i) + _h(cx + i, 3, 77) % 3
        x = cx + i
        for y in range(base - h, base + 1):
            plate.set(x, y, body)
        plate.set(x, base - h, lit)
        plate.set(x, base - h + 1, lit)


BUSHES = (
    (8, 334, 32, 26, 67), (46, 326, 29, 25, 71), (80, 336, 29, 25, 73),
    (112, 328, 25, 21, 79), (142, 338, 21, 17, 83), (168, 346, 15, 12, 87),
    (480, 346, 15, 12, 89), (508, 338, 21, 17, 97), (538, 328, 25, 21, 101),
    (572, 332, 29, 25, 103), (610, 324, 29, 25, 107), (646, 330, 27, 23, 109),
)

TUFTS = ((226, 356), (250, 352), (280, 349), (312, 353), (344, 350), (378, 354), (404, 350), (430, 355))

FIREFLIES = ((96, 292, GOLD), (166, 258, GLOW), (518, 264, GOLD), (598, 302, GLOW), (44, 244, GOLD))


def _mass(plate: Plate, blobs, body, lit, dark, bite: float = 0.18, zone: float = 0.60) -> None:
    """Union of ragged blobs: flat body, leaf-cluster arcs, moonlit top edge."""
    mask = Plate(W, H)
    for cx, cy, rx, ry, seed in blobs:
        lim = rx * rx * ry * ry
        for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
            dy = y - cy
            for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
                dx = x - cx
                e = dx * dx * ry * ry + dy * dy * rx * rx
                if e > lim:
                    continue
                if e > lim * zone and _h(x // 2, y // 2, seed) % 100 < bite * 100:
                    continue
                mask.set(x, y, 1)

    # A bitten edge can strand a 1px island; drop lone cells so no speck survives.
    for y in range(H):
        row = mask.rows[y]
        for x in range(W):
            if row[x] is None:
                continue
            if not (mask.has(x - 1, y) or mask.has(x + 1, y) or mask.has(x, y - 1) or mask.has(x, y + 1)):
                mask.set(x, y, None)

    for y in range(H):
        row = mask.rows[y]
        for x in range(W):
            if row[x] is not None:
                plate.set(x, y, body)

    # leaf-cluster separations: the inner edge of every blob, lower-right side
    for cx, cy, rx, ry, seed in blobs:
        lim = rx * rx * ry * ry
        for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
            dy = y - cy
            for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
                dx = x - cx
                e = dx * dx * ry * ry + dy * dy * rx * rx
                if e <= lim * 0.62 or e > lim or not mask.has(x, y):
                    continue
                if dx + dy < -2:
                    continue
                if _h(x, y, seed + 5) % 8 == 0:
                    continue
                plate.set(x, y, dark)

    # moonlit upper rim, broken so it never reads as a wire
    for y in range(H):
        for x in range(W):
            if not mask.has(x, y):
                continue
            if not mask.has(x, y - 1):
                if _h(x, y, 31) % 9 != 0:
                    plate.set(x, y, lit)
            elif not mask.has(x, y - 2) and not mask.has(x - 1, y - 1) and _h(x, y, 37) % 2 == 0:
                plate.set(x, y, mix(lit, body, 0.45))
            elif not mask.has(x, y + 1) or not mask.has(x + 1, y):
                plate.set(x, y, dark)


@asset("world/bg_near")
def bg_near():
    a = Art(W, H, layers=("trunks", "canopy", "foliage", "fx"))

    trunk_body = mix(NEAR[1], NEAR[2], 0.40)
    trunk_dark = NEAR[0]
    trunk_lit = mix(NEAR[2], NEAR[3], 0.22)

    trunks = Plate(W, H)
    for bx, tx, wb, wt, top, seed in (
        (24, 30, 20, 12, 0, 1),
        (66, 61, 9, 6, 30, 2),
        (612, 604, 22, 13, 0, 3),
        (566, 572, 9, 6, 26, 4),
    ):
        _trunk(trunks, bx, tx, wb, wt, top, trunk_body, trunk_dark, trunk_lit, seed)
    # root flares
    for cx, half, base in ((24, 18, 336), (612, 20, 336), (66, 9, 348), (566, 9, 348)):
        for i in range(half):
            y0 = base + i
            for y in range(y0, min(H, y0 + 1 + (half - i))):
                trunks.set(cx - half + i, y, trunk_body)
                trunks.set(cx + half - i, y, trunk_body)
    _paste(a, "trunks", trunks.image())

    canopy = Plate(W, H)
    _mass(canopy, LEFT_CANOPY + RIGHT_CANOPY, NEAR[1], mix(NEAR[1], NEAR[2], 0.55), NEAR[0])
    # a few moonlit leaf tips inside the lit band
    for y in range(H):
        for x in range(W):
            if canopy.get(x, y) == mix(NEAR[1], NEAR[2], 0.55) and _h(x, y, 21) % 47 == 0:
                canopy.set(x, y, mix(NEAR[2], NEAR[3], 0.28))
    _paste(a, "canopy", canopy.image())

    foliage = Plate(W, H)
    _mass(foliage, BUSHES, NEAR[1], mix(NEAR[1], NEAR[2], 0.60), NEAR[0], bite=0.22, zone=0.62)
    tuft_body = mix(GRASS[1], NEAR[1], 0.45)
    tuft_lit = mix(GRASS[2], NEAR[2], 0.35)
    for cx, base in TUFTS:
        _tuft(foliage, cx, base, tuft_body, tuft_lit)
    _paste(a, "foliage", foliage.image())

    fx = Plate(W, H)
    for x, y, base in FIREFLIES:
        colour = mix(base[3], NEAR[1], 0.35)
        fx.rect(x, y, x + 1, y + 1, colour)
        fx.set(x - 1, y + 1, mix(base[2], NEAR[1], 0.30))
    _paste(a, "fx", fx.image())

    return Asset(a, "bg_near", anchor=(0, 0))
