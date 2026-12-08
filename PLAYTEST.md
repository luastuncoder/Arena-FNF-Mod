# MOONWAKE: Dead Air — Psych Engine playtest checklist

Target the **Psych Engine 0.6.3** mod layout. The folder structure follows upstream `example_mods/`: `pack.json` at the mod root, character JSONs in `characters/`, matching atlas/icon assets in `images/`, stage JSON/Lua in `stages/`, song charts in `data/<song-slug>/`, audio stems in `songs/<song-slug>/`, and week metadata/list in `weeks/`.

## Install and discover

- [ ] Copy the *contents* of this repository into one folder, e.g. `PsychEngine/mods/MOONWAKE-Dead-Air/`. Do not leave a second nested repository folder between `mods/` and `pack.json`.
- [ ] Start a MODS_ALLOWED Psych Engine build. Enable **MOONWAKE: Dead Air** from the Mods menu if it is not already active; `pack.json` sets `runsGlobally` to `false`, so the content is scoped to the enabled mod. `pack.png` should show the lighthouse/Morrow artwork rather than the question-mark fallback.
- [ ] In Story Mode, confirm **Dead Air** appears with the custom Drowned Dial background and Morrow menu portrait (not the default character fallback). If the week is missing, check `weeks/weekList.txt` for `weekMoonwake` and confirm both files are directly under the mod's `weeks/` directory.
- [ ] Confirm Tidebound, Static Bloom, and Last Transmission are listed in the week and Freeplay. Test Normal first; this slice only supplies the default chart for each. Check the Freeplay Morrow icon is full-size, not a stray pixel.
- [ ] On mobile builds, note that touchscreen buttons and any tap/finger indicators are client overlays. Hide/disable them in the client before judging the HUD screenshot; the mod does not inject those controls.

## Character and HUD

- [ ] Confirm Morrow appears as the opponent (not the fallback BF) and stands on the pier without being cut off. Check both the idle pose and the left/down/up/right sing animations.
- [ ] Deliberately miss notes and check the four `sing*miss` poses. Each atlas animation currently has one source frame, so it will switch poses rather than interpolate; do not expect smooth frame animation until additional source frames are supplied. Watch for wrong prefixes, clipped pose bounds, visible checker pixels, or foot drift between poses.
- [ ] Compare character scale, position, camera framing, and each directional offset. Make small edits in `characters/morrow.json` after recording the song, difficulty, animation, and desired offset.
- [ ] Confirm the opponent health icon loads through the current `images/icons/morrow.png` path (the legacy `icon-morrow.png` alias remains available); check both composed and strained cells as health crosses the midpoint. If the HUD image is missing or shifted, verify the `healthicon` ID and 300x150 two-cell strip.

## Stage and mood

- [ ] Confirm the stage JSON loads without warnings and Morrow/Boyfriend/GF placement feels grounded. Tune `defaultZoom`, the stage character positions, and camera offsets in `stages/drowned-dial.json` if framing is off.
- [ ] Inspect the lighthouse, radio booth, sea, and boardwalk edges during camera movement. The supplied stage source is flattened: `sky.png` is the authoritative full-scene backplate, while the other named region PNGs are overlapping patches rather than independently recovered object layers. Do not mistake this for true parallax separation.
- [ ] Tidebound should keep the beacon overlay near alpha **0.78**; Static Bloom should pulse between **0.30** and **0.78** on alternating beats; Last Transmission should hold near **1.0**. Confirm `stages/drowned-dial.lua` is loaded for all three charts.
- [ ] If the scenery is duplicated, hazy, or shows seams, test with only the backplate plus `lighting-fx.png`, then adjust the Lua layer list or request separate source-layer artwork.

## Audio and chart sync

- [ ] Play each song from start to finish. Confirm both `Inst.ogg` and `Voices.ogg` start together and remain in sync; checked-in vocals remain wordless synthetic demos, not BF-SF2 renders or final performances. To render chart-aligned phrases from your local soundfont, install FluidSynth and run `python3 scripts/generate_moonwake_music.py --soundfont /path/to/file.sf2` (or set `MOONWAKE_SOUNDFONT`).
- [ ] Check tempo/feel (112 BPM swing, 136 BPM glitch, 96 BPM half-time), sustains in Last Transmission, and both opponent/player sections. In this Psych 0.6.3 chart schema, direction lanes are `0..3`; `mustHitSection` determines which side owns them, while `4..7` explicitly flips a note to the other side.
- [ ] If hits consistently feel early/late, first check the engine's note-offset/audio settings; record the song, difficulty, and approximate drift before editing chart timestamps.
- [ ] Check the end of each song for a clean chart/audio ending and verify a retry or returning to menus does not leave stage sprites behind.

## Quick static check

From the mod root, run:

```sh
python3 scripts/validate_moonwake.py
```

This standard-library checker validates Psych Engine JSON fields, pack/week/menu art, Sparrow/icon and stage paths, week registration, chart lanes/grid, and Ogg Vorbis page checksums. It cannot replace a real playthrough.

## Upstream references used

- [Psych Engine 0.6.3 `example_mods/`](https://github.com/ShadowMario/FNF-PsychEngine/tree/0.6.3/example_mods)
- [Sample pack metadata](https://github.com/ShadowMario/FNF-PsychEngine/blob/0.6.3/example_mods/pack.json)
- [Week example and week list](https://github.com/ShadowMario/FNF-PsychEngine/tree/0.6.3/assets/preload/weeks)
- [Character JSON example](https://github.com/ShadowMario/FNF-PsychEngine/blob/0.6.3/assets/preload/characters/dad.json)
- [Stage JSON schema](https://github.com/ShadowMario/FNF-PsychEngine/blob/0.6.3/assets/preload/stages/stage.json)
- [Stage/Week loaders and Lua template](https://github.com/ShadowMario/FNF-PsychEngine/tree/0.6.3/source)
