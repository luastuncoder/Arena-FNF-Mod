# MOONWAKE: Dead Air

An original Friday Night Funkin' mod starter for Psych Engine. At a flooded midnight boardwalk, Boyfriend tunes into the lighthouse radio and challenges Morrow, its moth-faced keeper, to eerie, buoyant late-night duels.

**Songs:** “Tidebound,” “Static Bloom,” and “Last Transmission.” The mood moves from nocturnal swing to warped signal noise and a bittersweet dawn finale.

**Stage:** The Drowned Dial — a lighthouse broadcast booth above a submerged pier, lit by a rotating beam and flickering radio lamps.

## Psych Engine compatibility

This mod is organized for **Psych Engine 0.6.3** conventions: `pack.json` at the mod root, character definitions in `characters/`, images in `images/`, stage metadata/Lua in `stages/`, charts in `data/<song-slug>/`, audio in `songs/<song-slug>/`, and week registration under `weeks/`. The character and stage schemas follow upstream examples in [`example_mods/`](https://github.com/ShadowMario/FNF-PsychEngine/tree/0.6.3/example_mods) and the 0.6.3 preload assets/loaders. See [PLAYTEST.md](PLAYTEST.md) for installation checks, engine references, and a first-run checklist.

The project includes Morrow's Sparrow atlas/config and composed/strained health-icon strip; custom Mods/Story Mode menu art and Morrow's Story Mode portrait; The Drowned Dial stage images and Lua mood lighting; a Dead Air week; and 32-bar charts with `Inst.ogg` / `Voices.ogg` stems. Tempo/feel: Tidebound (112 BPM nocturnal swing), Static Bloom (136 BPM warped 16ths), Last Transmission (96 BPM bittersweet half-time). The checked-in Voices tracks are still wordless synthetic demos; the generator can instead render chart-aligned BF and lower-register Morrow phrases from a local BF SF2 using FluidSynth, but these are vocal timbres, not lyric performances.

## Regenerate / validate

- Demo songs, charts, and week: install `scripts/requirements-music.txt`, then run `python3 scripts/generate_moonwake_music.py`. Without a soundfont, the script explicitly falls back to wordless synthetic demo vocals.
- BF soundfont vocals: install FluidSynth, then pass a local path with `python3 scripts/generate_moonwake_music.py --soundfont "/path/to/FNF Base Game BF Soundfont Pack.sf2"`, or set `MOONWAKE_SOUNDFONT=/local/path/to/file.sf2`. `FLUIDSYNTH_BIN` can select the executable; optional `MOONWAKE_BF_BANK`, `MOONWAKE_BF_PROGRAM`, `MOONWAKE_MORROW_BANK`, and `MOONWAKE_MORROW_PROGRAM` select presets (program numbers are zero-based). SF2/SF3 files are ignored by Git and must remain local; the connected Drive copy was too large for this workspace's 100 MiB transfer cap.
- Imported character/stage art: install `scripts/requirements-art.txt`, then run `python3 scripts/generate_moonwake_art.py --morrow-sheet <poses.png> --icon-sheet <icons.png> --stage-sheet <stage.png>`.
- Menu artwork from the imported assets: run `python3 scripts/generate_moonwake_menu_art.py` to create `pack.png`, the custom week background, Morrow's menu portrait, and both current/legacy Psych health-icon filenames.
- Static references: run `python3 scripts/validate_moonwake.py` (Python standard library only).

The source art sheets are not checked in. The pose sheet's baked checkerboard is keyed to alpha and disconnected crop fragments are discarded. The current pose atlas has one still per animation; smooth frame-to-frame animation cannot be authored without additional pose frames. The stage sheet is flattened with labeled reference cards; `sky.png` is the full-scene backplate and the other named stage images are aligned overlapping patches, not recovered object-separated layers. `stages/drowned-dial.design.json` retains art notes; `stages/drowned-dial.json` is the Psych Engine `StageData` configuration.
