"""Build every Mind Garden asset.

    python art/build.py            all lanes
    python art/build.py chars      one lane
    python art/build.py orb        every registered name containing "orb"

Lanes are owned by separate artists and write disjoint asset families:
    chars -> art/lanes/chars.py  assets/chars
    world -> art/lanes/world.py  assets/world (backgrounds)
    tiles -> art/lanes/tiles.py  assets/tiles
    props -> art/lanes/props.py  assets/world (stations)
    decor -> art/lanes/decor.py  assets/world (small props)
    ui    -> art/lanes/ui.py     assets/ui
    fx    -> art/lanes/fx.py     assets/fx

Every asset ships a layered .aseprite source, a PNG sheet and a JSON manifest.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from registry import REGISTRY  # noqa: E402

LANES = ("chars", "world", "tiles", "props", "decor", "ui", "fx")


def main(only: str | None = None) -> int:
    names = LANES if only is None or only not in LANES else (only,)
    for lane in names:
        importlib.import_module(f"lanes.{lane}")

    keys = [k for k in REGISTRY if only is None or only in LANES or only in k]
    if not keys:
        print(f"nothing matched {only!r}")
        return 1
    for key in keys:
        fn, options = REGISTRY[key]
        result = fn()
        folder = ROOT / "assets" / Path(key).parent
        written = result.save(folder, **{"aseprite": True, **options})
        print(f"{key}: {written['png']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
