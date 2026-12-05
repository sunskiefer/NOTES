# Changelog

## 0.2.2
Tested on an Akai Force, MPC OS 3.9.1 (2026-12-05).
- TEMPO FROM (was SYNC): FORCE follows the Force as before; TEMPO KNOB runs NOTES at its own tempo, independent of the Force, and the Force play button still starts and stops it.
- Header shows KNOB or FORCE for the clock in use.

## 0.2.1
Not yet tested on a Force.
- PATTERNS and RHYTHMS: turning VALUE / LEVEL or LENGTH on a fixed slot (1-20) now copies it to the COPY TO user slot and edits the copy, instead of snapping back.

## 0.2.0
Fixes from the first Force test of 0.1.1. Not yet tested on a Force.
- Dark grey and black panel.
- Every label is measured against its key or box when the skin is made; names sit clear of the boxes.
- Q-Links follow the open page, knobs first; page buttons are never on a Q-Link.
- One tap moves one page or one step. The page number is no longer parameter 0.
- Text readouts are redrawn only once the hands are off the controls, so a drag is not interrupted. Things that follow the music (chord, play state, clock source, playhead, selected step, mod levels) are pictures and meters.
- Header shows which parts are on, the chord sounding, PLAY/STOP and INT/HOST clock.
- Mod matrix: amount knobs for all 8 slots, a level meter per slot, two slots wired by default.
- POLY CHAIN spreads the pad's notes over 2 to 4 channels in turn, starting at the pad channel.
- PADS PLAY: hold a pad and everything that is switched on plays; the pad picks the chord.
- Rhythms and patterns: step tiles you can tap, playhead, TO MOTIF 1 / TO MOTIF 2, FIXED / USER; motifs start on rhythms with rests.
- New pages M1 MORE and M2 MORE (channel, euclid, pattern length, transpose, mutate).

## 0.1.1
Not yet tested on a Force.
- Euclid rhythms now give the exact step layout for every steps/pulses pair (all 528), every hit at full level; default 7 pulses.

## 0.1.0
First build. Not yet tested on a Force.
- Chord engine with key, 14 modes, 9 chord types, degree, rotator, keyboard control modes 1-4.
- Pad, drone, two motifs, 40 pattern slots and 40 rhythm slots (20 factory, 20 user each), rhythm and euclid modes.
- Chord sequencer with 8 editable sequences, Perlin generator, 3 LFOs, 5 built-in modulators and an 8-slot mod matrix.
- Six MIDI output ports plus a clock-out port, CC control, 160 factory presets.
