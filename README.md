# NOTES
Inspired on NDLR, MIDI-only chord, drone, pad and motif generator with patterns, rhythms, a chord sequencer and a mod matrix.

For the Akai Force and MPC OS (VST2, ARMv7), by L'Cronx. It makes no sound itself: it plays your synths and drum tracks over its own MIDI ports.

**Status: 0.2.2, tested on the Akai Force.** Tested by the author on an Akai Force, MPC OS 3.9.1 (see tested.json). Not tested on any other device.

## What it does
- Key, 14 modes, 9 chord types, degree and rotator; pick chords from the Force pads or a keyboard (4 modes), or from the chord sequencer (8 sequences).
- Pad, drone and two motifs, each with its own channel and output port (OUT 1 to OUT 6, or ALL). POLY CHAIN spreads the pad's notes over 2 to 4 channels.
- Motifs run a pattern through a rhythm (40 slots each: 20 fixed, 20 you can edit, with step tiles and a playhead) or a euclid rhythm.
- PADS PLAY: hold a pad and everything that is switched on plays; the pad picks the chord.
- Perlin generator, 3 LFOs, 5 built-in modulators and an 8-slot mod matrix with a level meter per slot.
- TEMPO FROM: follow the Force's tempo, or run at its own tempo independent of the Force.
- Clock out on its own port for a CV/Gate track, CC control, 160 factory presets; your own presets use MPC's normal preset saving (no slot limit).
- An overview of tiles opens each page; the Q-Links follow the open page.

## Pages

All 15 pages of the plugin as they look on the Force (rendered from the skin with a factory preset):

![All 15 pages](docs/images/all_pages.png)

| | | |
|---|---|---|
| ![Overview](docs/images/page_00_ov.png) | ![Chords](docs/images/page_01_chords.png) | ![Motif 1](docs/images/page_04_m1.png) |
| ![Mod matrix](docs/images/page_10_mod.png) | ![Patterns](docs/images/page_13_pat.png) | ![Rhythms](docs/images/page_14_rhy.png) |

The images are made by `tools/render_pages.py`.

## MIDI output
MPC OS ignores MIDI that a plugin sends out, so NOTES opens its own MIDI ports: **OUT 1** to **OUT 6** and **CLOCK CV**. In MPC, open Preferences > MIDI,
enable **Track** on the ports you use, then choose them as the input of the tracks you want to play. See the [user guide](docs/USER_GUIDE.md).

## Install
Download `NOTES-0.2.2-mpc-armv7.zip` from the releases, unzip, and follow `INSTALL.md` inside (needs root shell access). **Tested on a Force, MPC OS 3.9.1.**

## Build
`tools/gen_params.py`, `tools/gen_skin.py` and `tools/gen_presets.py` generate the parameters, skin and presets from `tools/notes_spec.py`;
`build.sh` compiles the engine for ARMv7 and links it with the mpc-vst-plugins wrapper.

## Licence
PolyForm Noncommercial 1.0.0. See LICENSE. The wrapper it links with belongs to its authors under its own licence.
