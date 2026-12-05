#!/usr/bin/env python3
"""Generate vst/presets.json: factory presets (every stored parameter set)."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notes_spec as S
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SKIP_PREFIX = ("pe_", "re_", "ql", "tx_", "go_", "nav_", "d_", "mv", "st_tap")
SKIP = {"view", "in_sec", "run", "panic", "ph", "cur", "cs_len", "cs_step", "cs_deg", "cs_type", "cs_bars", "cs_restart", "cs_clear"}
MOODS = ["Glass", "Harbour", "Ember", "Lantern", "Meadow", "Static", "Tide", "Orbit", "Dusk", "Fern"]
N = 160
def mk(n):
    r = random.Random(4200 + n)
    v = {p["key"]: p["default"] for p in S.P}
    fam = n % 10
    mode = [0, 5, 1, 3, 4, 8, 2, 9, 10, 6][fam] if r.random() < .75 else r.randrange(len(S.MODES))
    v["key"] = r.randrange(12); v["mode"] = mode
    v["tempo"] = r.choice([70, 78, 84, 92, 100, 108, 116, 122, 128, 136, 144]); v["sync"] = 1
    v["degree"] = r.choice([1, 1, 1, 4, 5, 6]); v["ctype"] = r.choice([0, 0, 1, 2, 3, 4, 5, 6])
    v["invert"] = r.choice([0, 0, 1, 2])
    v["pad_on"] = 1; v["pad_voices"] = r.choice([3, 4, 4, 5, 6]); v["pad_spread"] = r.choice([0, 20, 35, 50, 70]); v["pad_oct"] = r.choice([2, 3, 3, 4])
    v["pad_vel"] = r.choice([60, 72, 84, 96]); v["pad_mode"] = r.choice([0, 0, 0, 1]); v["pad_restrike"] = r.choice([0, 1, 2, 3, 4]); v["pad_gate"] = r.choice([70, 90, 98])
    v["dr_on"] = 1 if r.random() < .8 else 0; v["dr_oct"] = r.choice([1, 2, 2, 3]); v["dr_type"] = r.randrange(5); v["dr_vel"] = r.choice([60, 70, 80]); v["dr_follow"] = r.choice([0, 0, 1]); v["dr_retrig"] = r.choice([0, 0, 1])
    for m in (1, 2):
        s = "m%d_" % m
        v[s + "on"] = 1 if (m == 1 or r.random() < .55) else 0
        v[s + "pat"] = r.randrange(1, 21); v[s + "rhy"] = r.choice([2, 3, 9, 10, 13, 14, 15, 16, 17, 18, 20, 5, 6, 7, 8, 11, 12])
        v[s + "rate"] = r.choice([3, 5, 5, 5, 6, 2, 4]); v[s + "oct"] = r.choice([3, 4, 4, 5, 5, 6]) if m == 1 else r.choice([4, 5, 5, 6])
        v[s + "gate"] = r.choice([40, 55, 70, 90]); v[s + "vel"] = r.choice([84, 96, 108, 120]); v[s + "prob"] = r.choice([100, 100, 90, 75])
        v[s + "mode"] = 1 if r.random() < .18 else 0; v[s + "steps"] = r.choice([8, 12, 16, 16]); v[s + "pulses"] = r.choice([3, 5, 5, 7, 9]); v[s + "rot"] = r.randrange(4)
        v[s + "follow"] = r.choice([0, 0, 0, 1]); v[s + "dir"] = r.choice([0, 0, 0, 1, 2, 3]); v[s + "plen"] = r.choice([0, 0, 0, 6, 8])
        v[s + "trans"] = r.choice([0, 0, 0, 12, -12, 7]); v[s + "mut"] = r.choice([0, 0, 10, 25])
        v[s + "port"] = 0
    v["m1_ch"] = 3; v["m2_ch"] = 4; v["pad_ch"] = 1; v["dr_ch"] = 2
    if r.random() < .35: v["cs_on"] = 1; v["cs_slot"] = r.randrange(1, 9)
    v["pl_target"] = r.choice([0, 0, 0, 1, 2, 3]); v["pl_x"] = r.randrange(128); v["pl_y"] = r.randrange(128); v["pl_zoom"] = r.randrange(20, 100)
    v["pl_spc"] = r.randrange(10, 80); v["pl_ruff"] = r.randrange(10, 90); v["pl_pers"] = r.randrange(30, 90); v["pl_range"] = r.choice([5, 7, 9, 12])
    for i in (1, 2, 3):
        v["lfo%d_shape" % i] = r.randrange(5); v["lfo%d_rate" % i] = r.randrange(8)
    for i in range(1, 9): v["ms%d_src" % i] = 0; v["ms%d_dst" % i] = 0; v["ms%d_amt" % i] = 0
    used = r.sample(range(1, 9), r.choice([2, 2, 3, 4]))
    dsts = [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13]
    for i in used:
        v["ms%d_src" % i] = r.randrange(1, 10); v["ms%d_dst" % i] = r.choice(dsts); v["ms%d_amt" % i] = r.choice([-60, -35, 20, 30, 45, 60])
    v["swing"] = r.choice([50, 50, 54, 58, 62]); v["human"] = r.choice([0, 8, 15, 25])
    v["cv_on"] = 0; v["cv_ch"] = 1; v["cv_ppq"] = 1; v["cv_div"] = 0
    v["vcurve"] = r.choice([0, 0, 1]); v["quant"] = 1; v["polychain"] = 0; v["padplay"] = 1; v["inv_dir"] = 0; v["vel_scale"] = 100; v["cc_on"] = 1
    v["kbmode"] = 2; v["kbch"] = 0; v["kbblack"] = r.randrange(3); v["kbtrans"] = 0;
    return {"name": ("%s %s %02d" % (S.MODES[mode][0].title(), MOODS[(n // 10) % 10], n + 1))[:24], "values": v}
def main():
    want = [p["key"] for p in S.P if p["kind"] in ("val", "opt") and p["key"] not in SKIP and not p["key"].startswith(SKIP_PREFIX)]
    out = []
    for n in range(N):
        pr = mk(n); v = pr["values"]
        out.append({"name": pr["name"], "values": {k: v[k] for k in want}})
    json.dump({"presets": out}, open(os.path.join(ROOT, "vst", "presets.json"), "w"))
    print(len(out), "presets;", len(want), "params each")
if __name__ == "__main__": main()
