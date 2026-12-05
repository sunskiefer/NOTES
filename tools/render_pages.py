#!/usr/bin/env python3
"""Render every page of the NOTES skin to a PNG, with real knob frames, labels and the text the plugin shows,
using a factory preset's values.  Output: docs/images/page_XX_name.png  (run from the repo root)."""
import json, os, re, shlex, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import notes_spec as S
import factory_data as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "skin")
OUT = os.path.join(ROOT, "docs", "images")
FB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
def font(px): return ImageFont.truetype(FB, int(px))

PRESET = sys.argv[1] if len(sys.argv) > 1 else "Lydian Glass 01"
params = {p["key"]: p for p in json.load(open(os.path.join(ROOT, "vst", "params.json")))["params"]}
pres = {p["name"]: p["values"] for p in json.load(open(os.path.join(ROOT, "vst", "presets.json")))["presets"]}
vals = {k: p.get("default", 0) for k, p in params.items()}
vals.update(pres[PRESET])

hdr = open(os.path.join(ROOT, "src", "params_gen.h")).read()
def names(tag):
    m = re.search(tag + r"\[\d+\]\s*=\s*\{(.*?)\};", hdr, re.S)
    return re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)) if m else []
PN, RN, CN = names("PATTERN_NAME"), names("RHYTHM_NAME"), names("CSEQ_NAME")
MODES = [m[0] for m in S.MODES]
RATES = [r[0] for r in S.RATES]
KEYS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def pname(s): return "%d %s" % (s, PN[s - 1]) if s <= 20 else "%d USER %d" % (s, s - 20)
def rname(s): return "%d %s" % (s, RN[s - 1]) if s <= 20 else "%d USER %d" % (s, s - 20)
def V(k, d=0): return int(vals.get(k, d))
def optname(k):
    p = params.get(k, {})
    o = p.get("options")
    return o[max(0, min(V(k), len(o) - 1))] if o else str(V(k))

def step_cells(view):
    if view in (13,):   # patterns page
        d, n = F.PATTERNS[max(0, min(V("pe_slot", 1), 20) - 1)]
        return [str(d[i]) if i < n else " " for i in range(16)]
    if view in (14,):
        d, n = F.RHYTHMS[max(0, min(V("re_slot", 1), 20) - 1)]
        return [("TIE" if d[i] == 128 else "." if d[i] == 0 else str(max(1, min(15, d[i] // 8)))) if i < n else " " for i in range(32)]
    if view in (4, 5, 6, 7):
        m = 1 if view in (6, 7) else 0
        d, n = F.RHYTHMS[max(0, min(V("m%d_rhy" % (m + 1), 1), 20) - 1)]
        return [("TIE" if d[i] == 128 else "." if d[i] == 0 else str(max(1, min(15, d[i] // 8)))) if i < n else " " for i in range(16)]
    if view == 8:
        seq = ["I", "VI", "IV", "V", "I", "III", "IV", "V"]
        return [seq[i % 8] if i < 8 else " " for i in range(16)]
    return [" "] * 32

def text_for(key, view):
    if key.startswith("tx_st"):
        c = step_cells(view); i = int(key[5:]) - 1
        return c[i] if i < len(c) else " "
    ov = {
        "chords": "%s %s" % (KEYS[V("key")], MODES[V("mode")]), "pad": "ON" if V("pad_on") else "OFF", "drone": "ON" if V("dr_on") else "OFF",
        "m1": "%s %s" % ("ON" if V("m1_on") else "OFF", RATES[V("m1_rate")]), "m2": "%s %s" % ("ON" if V("m2_on") else "OFF", RATES[V("m2_rate")]),
        "m1x": ("EUCLID %d/%d" % (V("m1_pulses"), V("m1_steps"))) if V("m1_mode") else "CH %d" % V("m1_ch"),
        "m2x": ("EUCLID %d/%d" % (V("m2_pulses"), V("m2_steps"))) if V("m2_mode") else "CH %d" % V("m2_ch"),
        "cseq": "ON" if V("cs_on") else "OFF", "perlin": optname("pl_target"),
        "mod": "%d IN USE" % sum(1 for s in range(1, 9) if V("ms%d_src" % s) and V("ms%d_dst" % s)),
        "clock": "TEMPO %d" % V("tempo"), "set": optname("vcurve"), "pat": "40 SLOTS", "rhy": "40 SLOTS"}
    if key.startswith("tx_ov_"): return ov.get(key[6:], " ")
    if key == "tx_m1pat": return "PAT " + pname(V("m1_pat", 1))
    if key == "tx_m2pat": return "PAT " + pname(V("m2_pat", 1))
    if key in ("tx_m1rhy", "tx_m2rhy"):
        m = "m1" if key == "tx_m1rhy" else "m2"
        return ("EUCLID %d IN %d" % (V(m + "_pulses"), V(m + "_steps"))) if V(m + "_mode") else "RHYTHM " + rname(V(m + "_rhy", 1))
    if key == "tx_csname": return "%d %s  STEP %d/%d" % (V("cs_slot", 1), CN[max(1, min(V("cs_slot", 1), 8)) - 1], V("cs_step", 1), V("cs_len", 8))
    if key == "tx_clk": return "FORCE PLAYING: FORCE TEMPO" if V("sync") else "ALWAYS THE TEMPO KNOB"
    if key == "tx_pe_name": s = max(1, min(V("pe_slot", 1), 40)); return "%s  %s" % (pname(s), "FIXED" if s <= 20 else "USER")
    if key == "tx_re_name": s = max(1, min(V("re_slot", 1), 40)); return "%s  %s" % (rname(s), "FIXED" if s <= 20 else "USER")
    if key == "tx_used":
        rh = view == 14; slot = V("re_slot" if rh else "pe_slot", 1)
        a = V("m1_rhy" if rh else "m1_pat", 1) == slot and not (rh and V("m1_mode")); c = V("m2_rhy" if rh else "m2_pat", 1) == slot and not (rh and V("m2_mode"))
        return "NOT IN USE" if not (a or c) else "USED BY" + (" MOTIF 1" if a else "") + (" MOTIF 2" if c else "")
    return " "

Y0 = 86   # layout.conf y values are measured from below the Force title row; the background image starts there
def parse(line):
    t = shlex.split(line)
    a = dict(x.split("=", 1) for x in t[1:] if "=" in x)
    for k in ("cy", "y"):
        if k in a and t[0] != "art": a[k] = str(int(a[k]) - Y0)
    return t[0], a

def fmt(key):
    p = params.get(key, {})
    if "options" in p: return optname(key)
    return str(V(key))

def img(path):
    return Image.open(os.path.join(SK, path)).convert("RGBA")

def centre(im, d, cx, cy, text, px, fill):
    f = font(px)
    # shrink to fit the box width if needed
    w = d.textlength(text, font=f)
    d.text((cx, cy), text, font=f, fill=fill, anchor="mm")

lines = [l.strip() for l in open(os.path.join(SK, "layout.conf")) if l.strip() and not l.startswith(("#", "[", "qlinks")) and "=" in l.split()[0] + " "]
lines = [l for l in open(os.path.join(SK, "layout.conf")).read().splitlines() if l.split(" ")[0] in ("art", "knob", "popup", "button", "toggle", "readout", "picture", "meter")]

os.makedirs(OUT, exist_ok=True)
for view in range(len(S.VIEWS)):
    im = Image.new("RGBA", (1280, 628), (31, 31, 32, 255))
    d = ImageDraw.Draw(im)
    for l in lines:
        kind, a = parse(l)
        w = a.get("when", "")
        if kind == "picture":
            pass
        elif w != "view:%d" % view and not (kind == "art" and w == ""):
            continue
        if kind == "art":
            if a["file"].startswith("art/bg"):
                im.alpha_composite(img(a["file"]).resize((1280, 628)))
        elif kind == "knob":
            cx, cy = int(a["cx"]), int(a["cy"]); key = a["key"]; p = params[key]
            fr = round((V(key) - p["min"]) / max(1, p["max"] - p["min"]) * 63)
            st = img(a["strip"]); fw = st.size[0]
            k = st.crop((0, fr * fw, fw, fr * fw + fw))
            im.alpha_composite(k, (cx - fw // 2, cy - fw // 2))
            centre(im, d, cx, cy + int(a.get("r", 58)) + 22, a["label"], 30, (224, 224, 228))
            centre(im, d, cx, cy + int(a.get("r", 58)) + 58, fmt(key), 32, (236, 233, 227))
        elif kind == "popup":
            centre(im, d, int(a["cx"]), int(a["cy"]), fmt(a["key"]), int(a.get("tsize", 28)) * 0.9, (236, 233, 227))
        elif kind in ("button", "toggle"):
            f = a.get("img_on") if (kind == "toggle" and V(a["key"])) else a.get("img")
            if f and "clear" not in f:
                b = img(f); im.alpha_composite(b, (int(a["cx"]) - b.size[0] // 2, int(a["cy"]) - b.size[1] // 2))
        elif kind == "readout":
            t = text_for(a["key"], view)
            if t.strip():
                px = int(a.get("tsize", 26)) * 0.95
                f = font(px)
                while d.textlength(t, font=f) > int(a["w"]) - 8 and px > 12: px -= 1; f = font(px)
                d.text((int(a["cx"]), int(a["cy"])), t, font=f, fill=(236, 233, 227), anchor="mm")
        elif kind == "picture":
            fs = a["files"].split(",")
            key = a["key"]
            i = max(0, min(V(key), len(fs) - 1))
            if key in ("d_play",): i = 1
            b = img(fs[i]).resize((int(a["w"]), int(a["h"]))); im.alpha_composite(b, (int(a["x"]), int(a["y"])))
        elif kind == "meter":
            st = img(a["strip"]); fw, fh = st.size[0], st.size[1] // int(a["frames"])
            fr = 16 + (hash(a["key"]) % 9)
            m = st.crop((0, fr * fh, fw, fr * fh + fh)); im.alpha_composite(m, (int(a["cx"]) - fw // 2, int(a["cy"]) - fh // 2))
    name = "page_%02d_%s.png" % (view, S.VKEY[view].lower())
    im.convert("RGB").save(os.path.join(OUT, name))
    print(name)
