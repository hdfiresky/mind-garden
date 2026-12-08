# Mind Garden

A calm, personal brain-training garden for **Godot 4.7**. Three short rounds a
day - recall, pairing, focus - that adapt to you and remember what you missed.
There is no leaderboard and no fail state; the only score is whether your garden
grew.

Requirements: Godot 4.7+ to play. Rebuilding art or audio needs Python 3.10+
with `artkit` and Pillow installed; the game itself ships ready-to-run assets.

## Play

```powershell
godot --path .
```

Prebuilt downloads: [releases](https://github.com/hdfiresky/mind-garden/releases).

- **Begin practice**: click the button or press `Enter`.
- **Recall**: watch four lantern orbs flash, then tap the same order (mouse or
  `1`-`4`). A miss reveals the rest instead of ending the round.
- **Pairing**: turn two stones; matching runes stay lit. No timer.
- **Focus**: catch gold fireflies, let grey moths drift by. About half a minute.
- `Esc` pauses any round. `Leave practice` keeps progress from finished rounds.
- `M` mutes, `F11` toggles fullscreen. The window scales by whole numbers only.

## How it grows with you

- **Adaptive difficulty.** Each skill has a rating from 1 to 10. Rounds compare
  your accuracy with what that rating predicts and move the rating by a small
  amount, so the next round sits just past your current comfort.
- **Spaced repetition echoes.** The longest failed sequence and up to three
  missed rune pairs are saved and return at the start of the next session.
- **Streak and sapling.** Practising on consecutive days extends the streak; XP
  grows the sapling through five stages (one every 120 leaves).
- **Personal bests, never rankings.** The summary shows your own held
  percentage and best per skill.

Save file: `user://mind_garden_save.json`.

## Project layout

```
art/                 Python art pipeline (artkit): palette, registry, lanes
  lanes/chars.py     Lumen, sapling stages, firefly
  lanes/world.py     sky and parallax backgrounds
  lanes/tiles.py     ground, path and water tiles
  lanes/props.py     pond, shrine, lantern stations
  lanes/decor.py     bench, flowers, stones
  lanes/ui.py        panels, buttons, icons, runes, orbs, cards
  lanes/fx.py        spark, ripple, bloom, focus ring, motes
assets/              .aseprite source + PNG sheet + JSON manifest per asset
audio/               two loop tracks and 15 SFX (procedural, rebuildable)
scripts/             game logic and screens
scenes/Main.tscn     single entry scene; screens are built in code
tools/               headless tests, export/screenshot scripts, audio and icon generators
```

## Art

```powershell
python art/build.py            # all lanes
python art/build.py chars      # one lane
artkit check assets/ui --strict
artkit preview assets/ui/orb.png --frame 32x32 --frame-scale 4
```

Every asset ships a layered `.aseprite` source, a horizontal PNG sheet and a
JSON manifest (`anchor`, `tags`, frame size). The game reads the PNG at native
size with nearest filtering; the JSON documents intent for future edits.

## Audio

```powershell
python tools/make_audio.py
```

Deterministic, stdlib only: 22050 Hz mono 16-bit WAVs. The two music tracks loop
seamlessly; Godot's loop mode is set at runtime in `scripts/audio.gd`.

## Build a release

```powershell
python tools/make_icons.py                                # only when the app icon changes
powershell -ExecutionPolicy Bypass -File tools/export.ps1  # APK + EXE
```

`tools/export.ps1` writes `build/android/MindGarden-1.1.0-arm64-v8a.apk`
(arm64-v8a only, ~26 MB) and `build/windows/MindGarden.exe` (one self-contained
x86_64 binary, ~105 MB). The presets carry no signing key, so the APK is
exported unsigned and then signed with `apksigner` using the release key kept
outside the repository at
`%APPDATA%\Godot\keystores\mind-garden-release.keystore`, with its password in
the matching `.pass` file. `apksigner` reads the password through `file:`, so it
never reaches the repository, the console or a log.

## Verify

```powershell
powershell -ExecutionPolicy Bypass -File tools/test.ps1
powershell -ExecutionPolicy Bypass -File tools/screenshot.ps1 -Screen hub
powershell -ExecutionPolicy Bypass -File tools/screenshot.ps1 -Screen recall
```

`tools/test.ps1` runs the save/adaptation logic, the three round state machines,
a full session through `main.gd`, the audio import check and the art contract.
`--screen` accepts `title`, `hub`, `recall`, `match`, `focus`, `settle`, `results`; add a
`_ready` suffix for the start overlay or `_max` for maximum difficulty.
