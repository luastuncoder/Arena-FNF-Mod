# MOONWAKE: Dead Air

An original Friday Night Funkin' mod starter for Psych Engine. At a flooded midnight boardwalk, Boyfriend tunes into the lighthouse radio and challenges Morrow, its moth-faced keeper, to a set of eerie, buoyant late-night duels.

**Songs:** “Tidebound,” “Static Bloom,” and “Last Transmission.” The mood moves from playful nocturnal swing to warped signal noise and a bittersweet dawn finale.

**Stage concept:** The Drowned Dial — a lighthouse broadcast booth above a submerged pier, lit by a rotating beam and flickering radio lamps.

The repository includes Morrow's Psych Engine character config and Sparrow atlas, the composed/strained health-icon strip, and The Drowned Dial stage assets with Lua mood lighting. Three playable demo songs are included: “Tidebound” (112 BPM nocturnal swing), “Static Bloom” (136 BPM warped 16ths), and “Last Transmission” (96 BPM bittersweet half-time). Each has a 32-bar chart and standard `Inst.ogg` / `Voices.ogg` stems. The voices are generated wordless synth parts, intended as placeholders for final vocal performances.

Regenerate the deterministic demo tracks, charts, and week entry by installing `scripts/requirements-music.txt` and running `python3 scripts/generate_moonwake_music.py` from the repository root. The generator writes the `songs/`, `data/`, and `weeks/` assets. For source art re-import, install `scripts/requirements-art.txt` and run `python3 scripts/generate_moonwake_art.py --morrow-sheet <poses.png> --icon-sheet <icons.png> --stage-sheet <stage.png>`. The source sheets are not checked in; generated PNGs and Sparrow XML are. The pose sheet's checkerboard is keyed to alpha, and isolated crop fragments are discarded. The stage sheet is a flattened panorama plus labeled reference cards rather than separate source layers, so its PNGs are clean aligned region patches, not recovered original object layers; see `images/stages/drowned-dial/stage-preview.png` for the composite.
