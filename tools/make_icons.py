"""Derive platform icons from the 64 px app icon.

    python tools/make_icons.py

Writes (all committed, so exporting needs no Python):
    assets/ui/app_icon.ico        Windows executable icon (16..256, PNG entries)
    assets/ui/app_icon_192.png    Android legacy launcher icon
    assets/ui/app_icon_fg_432.png Android adaptive foreground
    assets/ui/app_icon_bg_432.png Android adaptive background

Every size is resampled with NEAREST so the pixel art stays crisp.
"""

from __future__ import annotations

import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "ui" / "app_icon.png"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
NIGHT = (27, 26, 51, 255)


def resize(image: Image.Image, size: int) -> Image.Image:
    return image.resize((size, size), Image.NEAREST)


def write_ico(path: Path, base: Image.Image) -> None:
    """Write a PNG-compressed ICO; Pillow's writer would blur with LANCZOS."""
    frames = [resize(base, size) for size in ICO_SIZES]
    payloads = []
    for frame in frames:
        buffer = path.parent / "_tmp_icon.png"
        frame.save(buffer, format="PNG")
        payloads.append(buffer.read_bytes())
    buffer.unlink()

    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entries = b""
    for size, payload in zip(ICO_SIZES, payloads):
        entries += struct.pack(
            "<BBBBHHII",
            size % 256,
            size % 256,
            0,
            0,
            1,
            32,
            len(payload),
            offset,
        )
        offset += len(payload)
    path.write_bytes(header + entries + b"".join(payloads))


def main() -> int:
    base = Image.open(SRC).convert("RGBA")
    if base.size != (64, 64):
        raise SystemExit(f"expected a 64x64 app icon, got {base.size}")

    write_ico(ROOT / "assets" / "ui" / "app_icon.ico", base)

    resize(base, 192).save(ROOT / "assets" / "ui" / "app_icon_192.png")

    foreground = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    art = resize(base, 192)
    foreground.alpha_composite(art, ((432 - art.width) // 2, (432 - art.height) // 2))
    foreground.save(ROOT / "assets" / "ui" / "app_icon_fg_432.png")

    Image.new("RGBA", (432, 432), NIGHT).save(ROOT / "assets" / "ui" / "app_icon_bg_432.png")
    print("icons: app_icon.ico, app_icon_192.png, app_icon_fg_432.png, app_icon_bg_432.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
