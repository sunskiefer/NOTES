# NOTES user guide

**Ports.** NOTES creates ALSA MIDI ports OUT 1 to OUT 6 and CLOCK CV. Enable them in the MPC MIDI preferences, then point a track's MIDI output at them. Each part (pad, drone, motif 1, motif 2) has a channel and a port; ALL sends to OUT 1 to 6 together. For CV, enable CLOCK CV and drive a Force CV track from it.

**Overview.** Tap a tile to open its page. OVERVIEW, left and right arrows in the header move between pages. The Q-Links follow the page.

**Pages.** CHORDS - PAD - DRONE - MOTIF 1 - M1 MORE - MOTIF 2 - M2 MORE - CHORD SEQ - PERLIN / LFO - MOD MATRIX - CLOCK / OUT - SETTINGS - PATTERNS - RHYTHMS.

**Header.** PAD, DRN, M1, M2 light when that part is on. Next to them: the chord sounding now, PLAY or STOP, and KNOB or FORCE (which clock is in use).

**Pads.** With PADS PLAY on (CHORDS page), hold a Force pad and everything that is switched on plays until you let go; the pad picks the chord (KEYS MODE). It works with the transport stopped.

**Keys mode.** WHITE KEYS: white keys pick the degree, black keys the chord type (or a 7th). IN KEY (default): the note picks the degree if it is in the key. SET KEY: the note sets the key. OCT TYPE: white keys pick the degree, the octave the chord type. KB CH 0 listens on every channel.

**Poly chain (PAD page).** OFF, or 2 to 4 channels: each next pad note goes to the next channel, starting at PAD CH.

**Tempo.** TEMPO FROM on CLOCK / OUT. FORCE: while the Force plays, NOTES follows the Force's position and tempo and the TEMPO knob is not used. TEMPO KNOB: NOTES runs at the TEMPO knob, independent of the Force's tempo; the Force play button still starts and stops it. PLAY and a held pad always use the TEMPO knob when the Force is stopped. The header shows KNOB or FORCE for the clock in use.

**Patterns and rhythms.** Slots 1-20 are fixed; 21-40 are yours. Use COPY to put a fixed one into a user slot, then tap a step tile and turn the value knob. TO MOTIF 1 / TO MOTIF 2 puts the slot on a motif. White bar: selected step. Red bar: step playing. Rhythm levels: 0 rest, 1-15 louder, 16 tie. User data is saved with the project.

**Playing.** Follows the host transport; with PLAY on and the host stopped it runs on its own clock at TEMPO. QUANTIZE makes keyboard and CC chord changes wait for the next beat.

**CC control (any channel, CC ON in SETTINGS).** 18-25 channel and port per part, 26 degree, 27 chord type, 28-34 pad and drone, 35-50 motifs, 56-57 keyboard, 59-69 humanize, clock out, velocity, 72 tempo, 73 key, 74 mode, 85-88 part on/off, 89 chord sequence, 90 play, 91-92 motif gate, 102-107 Perlin.

## Screenshots of every page

![Overview](images/page_00_ov.png)

![Chords](images/page_01_chords.png)

![Pad](images/page_02_pad.png)

![Drone](images/page_03_drone.png)

![Motif 1](images/page_04_m1.png)

![Motif 1 more](images/page_05_m1x.png)

![Motif 2](images/page_06_m2.png)

![Motif 2 more](images/page_07_m2x.png)

![Chord sequencer](images/page_08_cseq.png)

![Perlin and LFO](images/page_09_perlin.png)

![Mod matrix](images/page_10_mod.png)

![Clock and out](images/page_11_clock.png)

![Settings](images/page_12_set.png)

![Patterns](images/page_13_pat.png)

![Rhythms](images/page_14_rhy.png)

