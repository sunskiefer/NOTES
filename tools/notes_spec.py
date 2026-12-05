"""NOTES: single source of truth. Everything else (params.json, params_gen.h, layout.conf, presets.json, skin art) is generated from here."""
from factory_data import PATTERNS, RHYTHMS, EUCLID

KEYS = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
MODES = [("MAJOR",[0,2,4,5,7,9,11]),("DORIAN",[0,2,3,5,7,9,10]),("PHRYGIAN",[0,1,3,5,7,8,10]),("LYDIAN",[0,2,4,6,7,9,11]),
         ("MIXOLYDIAN",[0,2,4,5,7,9,10]),("MINOR",[0,2,3,5,7,8,10]),("LOCRIAN",[0,1,3,5,6,8,10]),("HUNG MINOR",[0,2,3,6,7,8,11]),
         ("HARM MINOR",[0,2,3,5,7,8,11]),("PENT MINOR",[0,3,5,7,10]),("WHOLE TONE",[0,2,4,6,8,10]),("DIM 7",[0,3,6,9]),
         ("AUGMENTED",[0,4,8]),("TRITONES",[0,6])]
CHORDS = [("TRIAD",[0,2,4]),("SUS2",[0,1,4]),("SUS4",[0,3,4]),("6TH",[0,2,4,5]),("7TH",[0,2,4,6]),("9TH",[0,2,4,6,8]),
          ("ADD9",[0,2,4,8]),("POWER",[0,4]),("OPEN",[0,4,7])]
DEGREES = ["I","II","III","IV","V","VI","VII"]
RATES = [("1/1",4.0),("1/2",2.0),("1/4",1.0),("1/8",0.5),("1/8T",1/3),("1/16",0.25),("1/16T",1/6),("1/32",0.125)]
RESTRIKE = [("1 BAR",4.0),("2 BARS",8.0),("4 BARS",16.0),("2 BEATS",2.0),("1 BEAT",1.0)]
CLK_PPQ = ["1","2","4","24"]
CLK_DIV = ["1:1","1:2","1:4","1:8","1:16","1:32"]
PORTS = ["OUT 1","OUT 2","OUT 3","OUT 4","OUT 5","OUT 6","ALL"]
DRONE_TYPES = ["ROOT","ROOT+5TH","ROOT+OCT","5TH","ROOT 5 OCT"]
DIRS = ["FORWARD","REVERSE","PING PONG","RANDOM"]
OFFON = ["off","on"]
LFO_SHAPES = ["SINE","TRIANGLE","SAW","SQUARE","S+HOLD"]
LFO_RATES = [("16 BARS",64.0),("8 BARS",32.0),("4 BARS",16.0),("2 BARS",8.0),("1 BAR",4.0),("1/2",2.0),("1/4",1.0),("1/8",0.5)]
MOD_SRC = ["OFF","LFO 1","LFO 2","LFO 3","PERLIN","WALK","DRIFT","BAR RAMP","CHORD DICE","SLOW TRI","MOD WHEEL"]
MOD_DST = ["OFF","M1 VEL","M2 VEL","M1 GATE","M2 GATE","M1 PROB","M2 PROB","M1 OCT","M2 OCT","PAD VEL","PAD SPREAD","DRONE VEL","M1 STEP","M2 STEP"]
KB_MODES = ["OFF","WHITE KEYS","IN KEY","SET KEY","OCT TYPE"]
KB_BLACK = ["TYPES","SHARPS","OFF"]
PL_TARGET = ["OFF","MOTIF 1","MOTIF 2","BOTH"]
FOLLOW = ["CHORD","KEY"]
RMODE = ["RHYTHM","EUCLID"]
SYNC = ["TEMPO KNOB","FORCE"]
VCURVE = ["LINEAR","SOFT","HARD"]
PAD_MODE = ["SUSTAIN","RESTRIKE"]
DR_RETRIG = ["CHANGE","BAR"]
POLYCHAIN = ["OFF","2 CH","3 CH","4 CH"]

RHYTHM_NAMES = ["Block","Heartbeat","Hammer","Even Eight","Quarter Push","Long Wave","Climb","Triplet Roll","Skip Step","Rain",
  "Waltz Drive","Odd Eleven","Stagger","Offbeat Echo","Quintet","Sextet","Septet","Octet Gap","Nonet","Decade"]
PATTERN_NAMES = ["Staircase","Twin Steps","Down Run","Triad Loop","Wander Up","Arpeggio Rise","Hub","Rolling Climb","Deep Walk","Two Rungs",
  "Bounce","Echo Lift","Wide Leaps","Pulse Tones","Cluster","Gentle Ascent","High Drift","Skyline","Full Sweep","Summit"]
CHORD_SEQ_NAMES = ["Slow Rise","Plain Loop","Fourth Fall","Minor Turn","Wander Home","Lift Off","Quiet Room","Drift Away"]
CHORD_SEQS = [
 [(1,0,2),(4,0,2),(5,0,2),(1,0,2)], [(1,0,1),(5,0,1),(6,0,1),(4,0,1)], [(1,0,2),(4,0,1),(7,0,1),(3,0,2),(6,0,2)],
 [(6,0,2),(4,0,2),(1,0,2),(5,0,2)], [(1,4,2),(2,4,2),(5,4,2),(1,4,2)], [(1,1,2),(4,2,2),(5,1,2),(1,2,2)],
 [(1,5,4),(4,5,4)], [(1,3,2),(6,3,2),(2,3,2),(5,3,2)]]

P = []
def add(key, name, kind="val", mn=0, mx=1, df=0, opts=None, unit=None, cc=None, short=None, **kw):
    d = dict(key=key, name=name, kind=kind, min=mn, max=mx, default=df, opts=opts, unit=unit, cc=cc, short=short or name); d.update(kw); P.append(d)
def knob(key, name, mn, mx, df, unit=None, cc=None, short=None): add(key, name, "val", mn, mx, df, unit=unit, cc=cc, short=short)
def opt(key, name, opts, df=0, cc=None, short=None): add(key, name, "opt", opts=opts, df=df, cc=cc, short=short)
def tog(key, name, df=0, cc=None): add(key, name, "opt", opts=OFFON, df=df, cc=cc)
def mom(key, name, nav=False): add(key, name, "mom", nav=nav)
def txt(key, name): add(key, name, "str")

# ---------------- clock first: parameter 0 must be an ordinary control (the host toggles parameter 0 by itself) ----------------
knob("tempo", "TEMPO", 10, 300, 120, cc=72)
tog("run", "PLAY", 0, cc=90)
opt("sync", "TEMPO FROM", SYNC, 1)
knob("swing", "SWING", 50, 75, 50, "%")
knob("human", "HUMANIZE", 0, 100, 0, "%", cc=59, short="HUMAN")
tog("cv_on", "CLOCK OUT", 0, cc=61)
knob("cv_ch", "CLOCK CH", 1, 16, 1, short="CLK CH")
opt("cv_ppq", "CLOCK PPQ", CLK_PPQ, 1, cc=62)
opt("cv_div", "CLOCK DIVIDE", CLK_DIV, 0, cc=63, short="CLOCK DIV")
# ---------------- navigation (engine-owned view; 0 = overview) ----------------
VIEWS = ["OVERVIEW","CHORDS","PAD","DRONE","MOTIF 1","M1 MORE","MOTIF 2","M2 MORE","CHORD SEQ","PERLIN / LFO","MOD MATRIX","CLOCK / OUT","SETTINGS","PATTERNS","RHYTHMS"]
VKEY = ["OV","CHORDS","PAD","DRONE","M1","M1X","M2","M2X","CSEQ","PERLIN","MOD","CLOCK","SET","PAT","RHY"]
add("view", "VIEW", "opt", opts=["OVERVIEW"]+["PAGE %d"%i for i in range(1, len(VIEWS))], df=0)
mom("nav_zoom", "OVERVIEW", nav=True); mom("nav_prev", "PREV PAGE", nav=True); mom("nav_next", "NEXT PAGE", nav=True)
NAV_GO = ["go_" + k.lower() for k in VKEY[1:]]
for i, k in enumerate(NAV_GO): mom(k, "GO " + VIEWS[i + 1], nav=True)
add("in_sec", "IN SECTION", "opt", opts=["OVERVIEW", "SECTION"], df=0)

# ---------------- chords / key ----------------
opt("key", "KEY", KEYS, 0, cc=73)
opt("mode", "MODE", [m[0] for m in MODES], 0, cc=74)
knob("degree", "DEGREE", 1, 7, 1, cc=26)
opt("ctype", "CHORD TYPE", [c[0] for c in CHORDS], 0, cc=27)
knob("invert", "ROTATOR", 0, 3, 0)
opt("kbmode", "PADS / KEYS MODE", KB_MODES, 2, short="KEYS MODE")
knob("kbch", "KB CH", 0, 16, 0, cc=56)
opt("kbblack", "BLACK KEYS", KB_BLACK, 0, cc=57)
knob("kbtrans", "KB TRANS", -12, 12, 0)
tog("padplay", "PADS PLAY", 1)
mom("panic", "PANIC")
# ---------------- PAD ----------------
tog("pad_on", "PAD", 1, cc=85)
knob("pad_ch", "PAD CH", 1, 16, 1, cc=18)
opt("pad_port", "PAD PORT", PORTS, 0, cc=19)
knob("pad_oct", "PAD OCT", 1, 7, 3, cc=28)
knob("pad_voices", "PAD VOICES", 1, 6, 4, cc=29, short="VOICES")
knob("pad_spread", "PAD SPREAD", 0, 100, 30, "%", cc=30, short="SPREAD")
knob("pad_vel", "PAD VEL", 1, 127, 80, cc=31)
opt("pad_mode", "PAD MODE", PAD_MODE, 0)
opt("pad_restrike", "RESTRIKE", [r[0] for r in RESTRIKE], 0)
knob("pad_gate", "PAD GATE", 10, 100, 95, "%")
opt("polychain", "POLY CHAIN", POLYCHAIN, 0, cc=67)
# ---------------- DRONE ----------------
tog("dr_on", "DRONE", 1, cc=86)
knob("dr_ch", "DRONE CH", 1, 16, 2, cc=20)
opt("dr_port", "DRONE PORT", PORTS, 0, cc=21)
knob("dr_oct", "DRONE OCT", 1, 6, 2, cc=32)
opt("dr_type", "DRONE TYPE", DRONE_TYPES, 0, cc=33)
knob("dr_vel", "DRONE VEL", 1, 127, 70, cc=34)
opt("dr_follow", "DRONE ROOT", FOLLOW, 0)
opt("dr_retrig", "RETRIGGER", DR_RETRIG, 0)
# ---------------- MOTIFS ----------------
for m in (1, 2):
    s = "m%d_" % m; o = 35 if m == 1 else 43
    tog(s+"on", "MOTIF %d" % m, 1 if m == 1 else 0, cc=87 if m == 1 else 88)
    knob(s+"ch", "M%d CH" % m, 1, 16, 2 + m, cc=22 if m == 1 else 24)
    opt(s+"port", "M%d PORT" % m, PORTS, 0, cc=23 if m == 1 else 25)
    knob(s+"pat", "M%d PATTERN" % m, 1, 40, m, cc=o, short="PATTERN")
    knob(s+"rhy", "M%d RHYTHM" % m, 1, 40, 3 if m == 1 else 9, cc=o+1, short="RHYTHM")
    opt(s+"rate", "M%d RATE" % m, [r[0] for r in RATES], 5 if m == 1 else 3, cc=o+2)
    knob(s+"oct", "M%d OCT" % m, 1, 7, 4 if m == 1 else 5, cc=o+3, short="OCTAVE")
    knob(s+"gate", "M%d GATE" % m, 5, 200, 60, "%", cc=91 if m == 1 else 92, short="GATE")
    knob(s+"vel", "M%d VEL" % m, 1, 127, 100, cc=o+5, short="VELOCITY")
    knob(s+"prob", "M%d PROB" % m, 0, 100, 100, "%", cc=o+6, short="CHANCE")
    opt(s+"mode", "M%d MODE" % m, RMODE, 0, cc=o+7)
    knob(s+"steps", "EUCLID STEPS", 1, 32, 16, short="E STEPS")
    knob(s+"pulses", "EUCLID PULSES", 1, 32, 7, short="E BEATS")
    knob(s+"rot", "EUCLID ROTATE", 0, 31, 0, short="E ROTATE")
    opt(s+"follow", "M%d FOLLOW" % m, FOLLOW, 0)
    opt(s+"dir", "M%d DIRECTION" % m, DIRS, 0, short="M%d DIR" % m)
    knob(s+"plen", "PATTERN LEN", 0, 16, 0, short="PAT LEN")
    knob(s+"trans", "M%d TRANSPOSE" % m, -12, 12, 0, short="TRANS")
    knob(s+"mut", "M%d MUTATE" % m, 0, 100, 0, "%", short="MUTATE")
# ---------------- chord sequencer ----------------
tog("cs_on", "CHORD SEQ", 0)
knob("cs_slot", "SEQ SLOT", 1, 8, 1, cc=89)
knob("cs_len", "SEQ LENGTH", 1, 16, 4, short="SEQ LEN")
knob("cs_step", "STEP", 1, 16, 1)
knob("cs_deg", "STEP DEGREE", 1, 7, 1, short="DEGREE")
opt("cs_type", "STEP TYPE", [c[0] for c in CHORDS], 0)
knob("cs_bars", "STEP BARS", 1, 8, 2, short="BARS")
mom("cs_restart", "RESTART")
mom("cs_clear", "CLEAR SEQ")
# ---------------- perlin ----------------
opt("pl_target", "PERLIN TARGET", PL_TARGET, 0, short="PERLIN TO")
knob("pl_x", "PERLIN X", 0, 127, 20, cc=102, short="PL X"); knob("pl_y", "PERLIN Y", 0, 127, 40, cc=103, short="PL Y")
knob("pl_zoom", "ZOOM", 0, 127, 50, cc=104); knob("pl_spc", "SPACING", 0, 127, 30, cc=105, short="SPACE")
knob("pl_ruff", "ROUGHNESS", 0, 127, 40, cc=106, short="ROUGH"); knob("pl_pers", "PERSISTENCE", 0, 127, 60, cc=107, short="PERSIST")
knob("pl_range", "PERLIN RANGE", 1, 14, 7, short="RANGE")
# ---------------- modulation ----------------
for i in (1, 2, 3):
    opt("lfo%d_shape" % i, "LFO %d SHAPE" % i, LFO_SHAPES, i - 1)
    opt("lfo%d_rate" % i, "LFO %d RATE" % i, [r[0] for r in LFO_RATES], 2 + i)
MSDEF = {1: (1, 1, 50), 2: (5, 12, 40)}
for i in range(1, 9):
    sd = MSDEF.get(i, (0, 0, 0))
    opt("ms%d_src" % i, "SLOT %d SOURCE" % i, MOD_SRC, sd[0], short="SRC %d" % i)
    opt("ms%d_dst" % i, "SLOT %d DEST" % i, MOD_DST, sd[1], short="DST %d" % i)
    knob("ms%d_amt" % i, "SLOT %d AMOUNT" % i, -100, 100, sd[2], "%", short="AMT %d" % i)
# ---------------- settings ----------------
opt("vcurve", "VELOCITY CURVE", VCURVE, 0, cc=65, short="VEL CURVE")
tog("quant", "QUANTIZE", 1, cc=66)
tog("inv_dir", "INVERT", 0, cc=69)
knob("vel_scale", "VELOCITY SCALE", 10, 200, 100, "%", cc=68, short="VEL SCALE")
tog("cc_on", "CC CONTROL", 1)
# ---------------- pattern / rhythm editors (data lives in the engine; saved in the plugin state) ----------------
knob("pe_slot", "PATTERN SLOT", 1, 40, 21, short="PAT SLOT")
knob("pe_step", "PATTERN STEP", 1, 16, 1, short="STEP")
knob("pe_val", "STEP VALUE", 0, 40, 0, short="VALUE")
knob("pe_len", "PATTERN LENGTH", 1, 16, 8, short="LENGTH")
knob("pe_dst", "COPY TO USER", 21, 40, 21, short="COPY TO")
mom("pe_copy", "COPY PATTERN"); mom("pe_clear", "CLEAR PATTERN"); mom("pe_prev", "STEP LEFT"); mom("pe_next", "STEP RIGHT")
mom("pe_use1", "PATTERN TO MOTIF 1"); mom("pe_use2", "PATTERN TO MOTIF 2")
knob("re_slot", "RHYTHM SLOT", 1, 40, 21, short="RHY SLOT")
knob("re_step", "RHYTHM STEP", 1, 32, 1, short="STEP")
knob("re_val", "STEP LEVEL", 0, 16, 0, short="LEVEL")
knob("re_len", "RHYTHM LENGTH", 1, 32, 16, short="LENGTH")
knob("re_dst", "COPY TO USER", 21, 40, 21, short="COPY TO")
mom("re_copy", "COPY RHYTHM"); mom("re_clear", "CLEAR RHYTHM"); mom("re_prev", "STEP LEFT"); mom("re_next", "STEP RIGHT")
mom("re_use1", "RHYTHM TO MOTIF 1"); mom("re_use2", "RHYTHM TO MOTIF 2")
for i in range(1, 33): mom("st_tap%d" % i, "STEP TILE %d" % i)
# ---------------- status text (polled) ----------------
TXT = ["tx_m1pat","tx_m1rhy","tx_m2pat","tx_m2rhy","tx_csname","tx_clk","tx_pe_name","tx_re_name","tx_used"] + ["tx_ov_" + k.lower() for k in VKEY[1:]] + ["tx_st%d" % i for i in range(1, 33)]
for k in TXT: txt(k, k[3:].upper())
# ---------------- display values the engine sets (shown as pictures and meters: they follow the music without a screen rebuild) ----------------
STEPN = ["-"] + [str(i) for i in range(1, 33)]
add("d_deg", "NOW DEGREE", "opt", opts=DEGREES, df=0, disp=True)
add("d_type", "NOW CHORD", "opt", opts=[c[0] for c in CHORDS], df=0, disp=True)
add("d_play", "NOW PLAYING", "opt", opts=["STOP", "PLAY"], df=0, disp=True)
add("d_src", "NOW CLOCK", "opt", opts=["KNOB", "FORCE"], df=0, disp=True)
add("ph", "PLAYHEAD", "opt", opts=STEPN, df=0, disp=True)
add("cur", "SELECTED STEP", "opt", opts=STEPN, df=0, disp=True)
for i in range(1, 9): add("mv%d" % i, "SLOT %d NOW" % i, "val", 0, 32, 16, disp=True)
for i in range(1, 17): add("ql%d" % i, "Q-LINK %d" % i, "ql", 0, 1, 0)
KEYLIST = [p["key"] for p in P]
BY = {p["key"]: p for p in P}

# ---------------- pages ----------------
# rows: ("pop", [keys]) selection boxes with their name above; ("keys", [(kind, key, label, label_on, span)]) tap keys / readouts;
#       ("steps", first, count) step tiles; ("mod",) the mod matrix grid
def K(kind, key, label="", lon=None, span=1): return (kind, key, label, lon, span)
PAGES = {
 "CHORDS": dict(knobs=["degree","invert","kbch","kbtrans","tempo"],
    rows=[("pop", ["key","mode","ctype","kbmode","kbblack"]),
          ("keys", [K("toggle","padplay","PADS PLAY","PADS ON"), K("button","panic","PANIC")])]),
 "PAD": dict(knobs=["pad_oct","pad_voices","pad_spread","pad_vel","pad_gate","pad_ch"],
    rows=[("pop", ["pad_port","pad_mode","pad_restrike","polychain"]), ("keys", [K("toggle","pad_on","PAD OFF","PAD ON")])]),
 "DRONE": dict(knobs=["dr_oct","dr_vel","dr_ch"],
    rows=[("pop", ["dr_port","dr_type","dr_follow","dr_retrig"]), ("keys", [K("toggle","dr_on","DRONE OFF","DRONE ON")])]),
 "M1": dict(knobs=["m1_pat","m1_rhy","m1_oct","m1_vel","m1_gate","m1_prob"],
    rows=[("steps", 1, 16), ("pop", ["m1_rate","m1_mode","m1_dir","m1_follow","m1_port"]),
          ("keys", [K("toggle","m1_on","MOTIF OFF","MOTIF ON"), K("ro","tx_m1pat",span=2), K("ro","tx_m1rhy",span=3)])]),
 "M1X": dict(knobs=["m1_ch","m1_steps","m1_pulses","m1_rot","m1_plen","m1_trans","m1_mut"], rows=[("steps", 1, 16)]),
 "M2": dict(knobs=["m2_pat","m2_rhy","m2_oct","m2_vel","m2_gate","m2_prob"],
    rows=[("steps", 1, 16), ("pop", ["m2_rate","m2_mode","m2_dir","m2_follow","m2_port"]),
          ("keys", [K("toggle","m2_on","MOTIF OFF","MOTIF ON"), K("ro","tx_m2pat",span=2), K("ro","tx_m2rhy",span=3)])]),
 "M2X": dict(knobs=["m2_ch","m2_steps","m2_pulses","m2_rot","m2_plen","m2_trans","m2_mut"], rows=[("steps", 1, 16)]),
 "CSEQ": dict(knobs=["cs_slot","cs_len","cs_step","cs_deg","cs_bars"],
    rows=[("steps", 1, 16), ("pop", ["cs_type"]),
          ("keys", [K("toggle","cs_on","SEQ OFF","SEQ ON"), K("button","cs_restart","RESTART"), K("button","cs_clear","CLEAR SEQ"), K("ro","tx_csname",span=3)])]),
 "PERLIN": dict(knobs=["pl_x","pl_y","pl_zoom","pl_spc","pl_ruff","pl_pers","pl_range"],
    rows=[("pop", ["pl_target","lfo1_shape","lfo1_rate","lfo2_shape","lfo2_rate","lfo3_shape"]), ("pop", ["lfo3_rate"])]),
 "MOD": dict(knobs=["ms%d_amt" % i for i in range(1, 9)], rows=[("mod",)]),
 "CLOCK": dict(knobs=["tempo","swing","human","cv_ch"],
    rows=[("pop", ["sync","cv_ppq","cv_div"]),
          ("keys", [K("toggle","run","PLAY","PLAYING"), K("toggle","cv_on","CLOCK OUT","CLOCK ON"), K("button","panic","PANIC"), K("ro","tx_clk",span=3)])]),
 "SET": dict(knobs=["vel_scale"],
    rows=[("pop", ["vcurve"]), ("keys", [K("toggle","quant","QUANTIZE","QUANT ON"), K("toggle","inv_dir","INVERT","INVERT ON"), K("toggle","cc_on","CC OFF","CC ON")])]),
 "PAT": dict(knobs=["pe_slot","pe_step","pe_val","pe_len","pe_dst"],
    rows=[("steps", 1, 16),
          ("keys", [K("button","pe_prev","STEP ◄"), K("button","pe_next","STEP ►"), K("button","pe_copy","COPY"), K("button","pe_clear","CLEAR"), K("button","pe_use1","TO MOTIF 1"), K("button","pe_use2","TO MOTIF 2")]),
          ("keys", [K("ro","tx_pe_name",span=3), K("ro","tx_used",span=3)])]),
 "RHY": dict(knobs=["re_slot","re_step","re_val","re_len","re_dst"],
    rows=[("steps", 1, 16), ("steps", 17, 16),
          ("keys", [K("button","re_prev","STEP ◄"), K("button","re_next","STEP ►"), K("button","re_copy","COPY"), K("button","re_clear","CLEAR"), K("button","re_use1","TO MOTIF 1"), K("button","re_use2","TO MOTIF 2")]),
          ("keys", [K("ro","tx_re_name",span=3), K("ro","tx_used",span=3)])]),
}
def page_keys(vk):
    """the page's controls in Q-Link order: knobs first, then selection boxes and on/off keys"""
    pg = PAGES[vk]; out = list(pg["knobs"])
    for r in pg["rows"]:
        if r[0] == "pop": out += r[1]
        elif r[0] == "keys": out += [k[1] for k in r[1] if k[0] == "toggle"]
        elif r[0] == "mod": out += ["ms1_src", "ms1_dst", "ms2_src", "ms2_dst", "ms3_src", "ms3_dst", "ms4_src", "ms4_dst"]
    seen = []
    for k in out:
        if k not in seen: seen.append(k)
    return seen[:16]
QL = {0: ["tempo","key","mode","degree","ctype","pad_vel","dr_vel","m1_vel","m2_vel"]}
for i, vk in enumerate(VKEY[1:], 1): QL[i] = page_keys(vk)
OVERVIEW = [("go_" + VKEY[i].lower(), VIEWS[i], "tx_ov_" + VKEY[i].lower()) for i in range(1, len(VIEWS))]
