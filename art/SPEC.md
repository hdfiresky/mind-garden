# Mind Garden — art contract

Base canvas **640×360**, 16 px tile grid, **1× world density**, UI at native
size (a few 2× detail assets are marked). Game: calm, non-competitive brain
training. Mood: a moonlit garden you tend; warm ink lines, mint lantern light,
violet memory, amber focus. Nothing loud, nothing punishing.

Read `art/palette.py` before drawing. Import ramps from it; never edit it.

## Shared rules

- Transparent background unless the asset is a background or a solid tile.
- One keyline colour family: `INK` or the darkest step of the asset's ramp.
  Never pure `#000000`; the only semi-transparent colour is `SHADOW`.
- Light from the upper left. Shade the lower right.
- Integer shapes only, no anti-aliasing, no gradient dithering except `MIST`.
- Ground shadow under anything that stands or floats low.
- Anchor is the pivot: bottom-centre for world props and characters, `(0,0)`
  for backgrounds, centre for orbs/targets/runes.
- Every asset writes `.aseprite` + `.png` + `.json` through
  `python art/build.py <lane>`. Never hand-write the PNG.
- Before reporting done: `artkit check <asset or folder> --strict` and
  `artkit preview <png> --frame WxH --frame-scale 4` (or `--contact`), then
  **look at the preview image** and fix at most two passes.

## Lane: chars — `art/lanes/chars.py` → `assets/chars/`

| key | size | frames | tags | anchor | layers |
| --- | --- | --- | --- | --- | --- |
| `chars/guide` | 20×24 | 4 | idle 1-4, 200 ms, loop | 10,24 | shadow, body, halo, face |
| `chars/sapling` | 32×48 | 5 | stage1..stage5, 1 frame each | 16,48 | shadow, soil, stem, leaves, bloom, fx |
| `chars/critter` | 12×12 | 2 | flutter 1-2, 260 ms | 6,12 | shadow, body, wing |

- **guide** — "Lumen", a floating lantern spirit: round mint body, small calm
  face, leaf-like wings, warm core. Idle = 1 px bob, halo breathes. Must read at
  1× against a dark background.
- **sapling** — the player's mind-tree, five growth stages. Stage 1 a shoot with
  two seed leaves; 2 a stem with leaves; 3 taller with buds; 4 a young tree with
  violet and mint buds; 5 a full canopy with a soft glow. Each stage must be
  visibly different at 1×; keep the same soil mound and anchor.
- **critter** — a firefly/moth for ambient flutter; tiny, warm, two wing frames.

## Lanes: world, tiles, props, decor

| lane | file | output |
| --- | --- | --- |
| world | `art/lanes/world.py` | `assets/world/bg_*.png` |
| tiles | `art/lanes/tiles.py` | `assets/tiles/` |
| props | `art/lanes/props.py` | `assets/world/` (stations) |
| decor | `art/lanes/decor.py` | `assets/world/` (small props) |

| key | size | frames | tags | anchor | layers |
| --- | --- | --- | --- | --- | --- |
| `world/bg_sky` | 640×360 | 1 | — | 0,0 | sky, stars, moon, haze |
| `world/bg_far` | 640×360 | 1 | — | 0,0 | hills, mist |
| `world/bg_near` | 640×360 | 1 | — | 0,0 | trunks, canopy, foliage, fx |
| `tiles/ground_top` | 16×16 | 1 | — | 0,0 | base, detail, overlay |
| `tiles/ground_fill` | 16×16 | 1 | — | 0,0 | base, detail, overlay |
| `tiles/path` | 16×16 | 1 | — | 0,0 | base, detail |
| `tiles/water` | 16×16 | 2 | flow 1-2, 600 ms | 0,0 | base, detail, glint |
| `world/pond` | 48×32 | 1 | — | 24,32 | shadow, water, rim, lily, fx |
| `world/shrine` | 32×40 | 1 | — | 16,40 | shadow, base, detail, glow |
| `world/lantern` | 16×32 | 2 | flicker 1-2, 450 ms | 8,32 | shadow, post, glow, lamp |
| `world/bench` | 32×16 | 1 | — | 16,16 | shadow, base, detail |
| `world/flower_a` | 16×16 | 1 | — | 8,16 | shadow, stem, bloom |
| `world/flower_b` | 16×16 | 1 | — | 8,16 | shadow, stem, bloom |
| `world/stone` | 16×16 | 1 | — | 8,16 | shadow, base |

- **bg_sky** — deep indigo gradient (banded steps, no dither), moon upper-right
  with halo, sparse stars, horizon haze. The hub draws all three bg layers at
  (0,0); keep the horizon around y=232 and leave the bottom 80 px calm so the
  ground strip reads.
- **bg_far** — two ranges of rolling hills, cool violet-grey, mist at the base.
- **bg_near** — darker tree-line framing the left and right edges, bushes along
  the bottom, transparent sky above y≈200. Must not fight the stations.
- **tiles** — tileable 16×16; grass crown on `ground_top` (grass only on top
  rows so vertical stacking works), packed soil with pebbles on `ground_fill`,
  dirt path with small stones on `path`. `water` frames shift only the glints.
- **pond** — words/match station: oval stone-rimmed pond, lily pad, reflection.
- **shrine** — focus station: small stone shrine, amber lamp in the niche.
- **lantern** — recall station: wooden post, violet lantern, warm inner glow.
- Props sit on the ground line at their anchor and read at 1×.

## Lane: ui — `art/lanes/ui.py` → `assets/ui/`

| key | size | frames | tags | anchor | layers |
| --- | --- | --- | --- | --- | --- |
| `ui/panel` | 24×24 | 1 | — | 0,0 | bg, border, content |
| `ui/button` | 64×24 | 3 | idle, hover, pressed (1 frame each) | 0,0 | base, border, gloss |
| `ui/icon_memory` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_match` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_focus` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_streak` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_leaf` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_energy` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_sound` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_pause` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/icon_cursor` | 16×16 | 1 | — | 8,8 | glyph |
| `ui/rune_sheet` | 16×16 | 6 | all 1-6 | 8,8 | glyph |
| `ui/orb` | 32×32 | 4 | all 1-4 | 16,16 | shadow, body, gloss |
| `ui/card_back` | 24×32 | 1 | — | 12,16 | bg, border, mark |
| `ui/target` | 24×24 | 3 | pulse 1-3, 140 ms | 12,12 | glow, ring, core |
| `ui/moth` | 24×24 | 2 | flutter 1-2, 180 ms | 12,12 | shadow, body, wings |
| `ui/emblem` | 32×32 | 1 | — | 16,16 | ring, sprout, fx |
| `ui/app_icon` | 64×64 | 1 | — | 0,0 | full |

- **panel** — 24×24 nine-slice, 8 px margins: dark indigo fill, 1 px paper-warm
  border, 1 px inner ink shadow. Must stretch cleanly to 200×120.
- **button** — 64×24 nine-slice, 8 px margins. Idle = deep green-grey, hover =
  warmer + 1 px light rim, pressed = darker and 1 px down. Text is drawn by
  Godot, so keep the centre calm and dark enough for paper text.
- **icons** — 16×16 paper-warm glyphs with a coloured accent per skill:
  memory violet lantern/eye, match mint leaf/pair, focus amber target/sun.
  Utility icons paper-warm.
- **orb** — four glowing orbs: violet, mint, amber, sky-blue. Same silhouette,
  different ramp; 32×32 with 1 px ink rim and a top-left gloss.
- **rune_sheet** — six distinct association glyphs (leaf, moon, drop, spiral,
  star, eye), paper light, readable at 16 px.
- **card_back** — 24×32 violet card with a simple sprout/moon mark.
- **target** — warm golden firefly ring for the focus game, pulse 1→3.
- **moth** — dim slate moth distractor, clearly duller than the target.
- **emblem** — circular emblem with a sprout for the title and app icon.
- **app_icon** — 64×64 detail: indigo ground, emblem, small moon; project icon.

## Lane: fx — `art/lanes/fx.py` → `assets/fx/`

| key | size | frames | tags | anchor | layers |
| --- | --- | --- | --- | --- | --- |
| `fx/spark` | 16×16 | 4 | burst 1-4, 70 ms | 8,8 | glow, spark |
| `fx/ripple` | 24×24 | 3 | fade 1-3, 90 ms | 12,12 | ring |
| `fx/bloom` | 32×32 | 4 | bloom 1-4, 110 ms | 16,16 | glow, petal, mote |
| `fx/focus_ring` | 48×48 | 3 | pulse 1-3, 140 ms | 24,24 | ring, glow |
| `fx/motes` | 8×8 | 2 | drift 1-2, 400 ms | 4,4 | mote |

- **spark** — small gold/mint burst on a correct answer; expands, fades.
- **ripple** — soft clay ring on a miss; no harsh flash.
- **bloom** — growth celebration: petals + light, good for stage-up.
- **focus_ring** — amber ring used around a focused target; pulses out.
- **motes** — one drifting light speck, two frames.
