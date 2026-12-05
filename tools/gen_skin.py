#!/usr/bin/env python3
"""Generate the NOTES skin art + layout.conf (python3 tools/gen_skin.py). Needs Pillow, numpy, scipy, Inter fonts.
Every baked label is measured against its key or box here; the run stops if one does not fit."""
import os, re, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
import knob_render
import notes_spec as S
ART = os.path.join(ROOT, "skin", "art"); os.makedirs(ART, exist_ok=True)
for f in os.listdir(ART): os.remove(os.path.join(ART, f))
W, H = 1280, 628
BG = (31, 31, 32); HEAD = (10, 10, 10); RED = (224, 58, 46); LINE = (96, 96, 98); TXT = (236, 234, 230); DIM = (176, 175, 172)
OFF = (58, 58, 60); BOX = (12, 12, 13); TILE = (22, 22, 23)
FB = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
F = {n: ImageFont.truetype(FB, n) for n in (26, 30, 34, 40)}
f26, f30, f40 = F[26], F[30], F[40]
def tw(t, f): return f.getlength(t)
def fit(what, t, f, w):
    if tw(t, f) > w: raise SystemExit("label does not fit: %s %r is %d px, room %d px" % (what, t, tw(t, f), w))
def live_fit(what, t, px, w):          # host-drawn text (Titillium SemiBold): about 0.6 em per glyph
    if len(t) * 0.6 * px > w: raise SystemExit("live text does not fit: %s %r needs %d px, room %d px" % (what, t, len(t) * 0.6 * px, w))
NAME = {p["key"]: p["short"] for p in S.P}
COLX = lambda j: 16 + j * 210
def spanw(n): return n * 198 + (n - 1) * 12
STEP_Y0, STEP_PITCH, STEP_W, STEP_GAP = 288, 62, 72, 6     # every page's step tiles sit here, so one set of markers serves them all

class Page:
    def __init__(s, n, title):
        s.n = n; s.alb = Image.new('RGB', (W, H), BG); s.da = ImageDraw.Draw(s.alb)
        s.hm = Image.new('F', (W, H), 0.0); s.dh = ImageDraw.Draw(s.hm); s.texts = []; s.ctl = []; s.knobs = []
        s.da.rectangle([0, 0, W, 54], fill=HEAD); s.dh.rectangle([0, 0, W, 54], fill=-4.0)
        if n: fit("page title", title, f30, 228); s.T(316, 27, title, f30, TXT, 'lm')
        else: s.T(20, 27, title, f40, TXT, 'lm')
    def T(s, x, y, t, f, fill=TXT, a='mm'): s.texts.append((x, y, t, f, fill, a))
    def box(s, x, y, w, h, r=8, fill=BOX):
        s.dh.rounded_rectangle([x, y, x + w, y + h], r, fill=-8.0); s.da.rounded_rectangle([x, y, x + w, y + h], r, fill=fill)
    def add(s, kind, key, x, y, w, h, label="", label_on=None, font=None, **kw):
        d = dict(kind=kind, key=key, x=x, y=y, w=w, h=h, label=label, label_on=label_on or label, font=font or f26); d.update(kw); s.ctl.append(d)
    def finish(s, on):
        alb = s.alb.copy(); da = ImageDraw.Draw(alb); hm = s.hm.copy(); dh = ImageDraw.Draw(hm); tx = list(s.texts)
        for c in s.ctl:
            if c['kind'] not in ('toggle', 'button'): continue
            b = [c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']]
            da.rounded_rectangle(b, 8, fill=RED if on else OFF); dh.rounded_rectangle(b, 8, fill=14.0)
            tx.append((c['x'] + c['w'] / 2, c['y'] + c['h'] / 2, c['label_on'] if on else c['label'], c['font'], (255, 255, 255) if on else TXT, 'mm'))
        a = np.asarray(alb).astype(float) / 255
        red = np.all(np.asarray(alb) == np.array(RED), axis=2).astype(float)
        glow = ndi.gaussian_filter(red, 9)[..., None] * np.array([.9, .12, .08]) * 0.55
        h = ndi.gaussian_filter(np.asarray(hm).astype(float), 2.2)
        gy, gx = np.gradient(h); nx, ny = -gx * 1.1, -gy * 1.1; nl = np.sqrt(nx * nx + ny * ny + 1); nx, ny, nz = nx / nl, ny / nl, 1 / nl
        L = np.array([0, -.5, .866]); L /= np.linalg.norm(L); Hh = L + np.array([0, 0, 1.]); Hh /= np.linalg.norm(Hh)
        ndl = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1); ndh = np.clip(nx * Hh[0] + ny * Hh[1] + nz * Hh[2], 0, 1)
        flat = (.33 + .10) + .52 * L[2]; shade = ((.33 + .10 * nz) + .52 * ndl) / flat; spec = .10 * ndh ** 38 - .10 * (Hh[2] ** 38)
        sh = ndi.shift(ndi.gaussian_filter(np.clip(h, 0, None) / 14, 5), (5, 0), order=1)
        out = a * shade[..., None] + spec[..., None] * .9
        out = out * (1 - .45 * np.clip(sh, 0, 1)[..., None] * (h < 1)[..., None]) + glow
        img = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)); d = ImageDraw.Draw(img)
        d.line([0, 54, W, 54], fill=LINE, width=2)
        for x, y, t, f, fill, an in tx: d.text((x, y), t, font=f, fill=fill, anchor=an)
        return img

def opts_of(key): return S.BY[key]["opts"]
def build():
    pages = []
    p = Page(0, "NOTES")
    for i, (go, title, tx) in enumerate(S.OVERVIEW):
        r, c = divmod(i, 5); x = 16 + c * 252; y = 70 + r * 186; w, h = 240, 172
        p.dh.rounded_rectangle([x, y, x + w, y + h], 10, fill=12.0); p.da.rounded_rectangle([x, y, x + w, y + h], 10, fill=OFF)
        f = next(F[n] for n in (40, 34, 30, 26) if tw(title, F[n]) <= w - 20)
        p.T(x + w / 2, y + 50, title, f, TXT)
        p.box(x + 10, y + 100, w - 20, 56, 8)
        p.add('ro', tx, x + 10, y + 100, w - 20, 56, tsize=26); p.add('tile', go, x, y, w, h)
    pages.append(p)
    for n in range(1, len(S.VIEWS)):
        vk = S.VKEY[n]; p = Page(n, S.VIEWS[n]); cfg = S.PAGES[vk]; p.knobs = list(cfg["knobs"]); p.vk = vk
        y = STEP_Y0; srow = 0
        for row in cfg["rows"]:
            if row[0] == "steps":
                assert y == STEP_Y0 + srow * STEP_PITCH, "step tiles must be the first rows of a page"
                first, cnt = row[1], row[2]
                for j in range(cnt):
                    x = 16 + j * (STEP_W + STEP_GAP)
                    p.box(x, y + 8, STEP_W, 44, 6, TILE)
                    p.add('ro', "tx_st%d" % (first + j), x, y + 8, STEP_W, 44, tsize=26)
                    if vk in ("PAT", "RHY", "CSEQ"): p.add('tile', "st_tap%d" % (first + j), x, y + 8, STEP_W, 44)
                y += STEP_PITCH; srow += 1
            elif row[0] == "pop":
                for j, key in enumerate(row[1]):
                    x = COLX(j); nm = NAME[key]
                    fit("box name on " + vk, nm, f26, 198); p.T(x + 99, y + 15, nm, f26, DIM)
                    p.box(x, y + 30, 198, 62)
                    for o in opts_of(key): live_fit("option of " + key, o, 28, 198 - 16)
                    p.add('popup', key, x, y + 30, 198, 62, tsize=28)
                y += 100
            elif row[0] == "keys":
                j = 0
                for kind, key, label, lon, span in row[1]:
                    x = COLX(j); w = spanw(span)
                    if kind == 'ro': p.box(x, y, w, 62); p.add('ro', key, x, y, w, 62, tsize=30)
                    else:
                        for t in (label, lon or label): fit("key on " + vk, t, f26, w - 16)
                        p.add(kind, key, x, y, w, 62, label, lon, f26)
                    j += span
                y += 70
            elif row[0] == "mod":
                for b in range(2):
                    for r_, (tag, kind) in enumerate((("SRC", "src"), ("DST", "dst"), ("NOW", "now"))):
                        yy = y + (b * 3 + r_) * 56; lab = "%s %d-%d" % (tag, b * 4 + 1, b * 4 + 4)
                        fit("mod row name", lab, f26, 126); p.T(16, yy + 25, lab, f26, DIM, 'lm')
                        for j in range(4):
                            i = b * 4 + j + 1; x = 150 + j * 280
                            if kind == "now": p.add('meter', "mv%d" % i, x, yy + 3, 270, 44)
                            else:
                                key = "ms%d_%s" % (i, kind)
                                for o in opts_of(key): live_fit("option of " + key, o, 28, 270 - 16)
                                p.box(x, yy, 270, 50); p.add('popup', key, x, yy, 270, 50, tsize=28)
                y += 6 * 56
        assert y <= H, (vk, y)
        pages.append(p)
    return pages

def knob_strip():
    """64 frames, 126 px each, transparent outside the knob and its soft shadow (no square behind it)"""
    cache = "/tmp/notes_knob_rgba.png"
    if os.path.exists(cache): return Image.open(cache)
    st = Image.new('RGBA', (126, 126 * 64), (0, 0, 0, 0))
    for i in range(64):
        ang = -135 + 270 * i / 63; ims = []
        for bg in (0.0, 1.0):
            knob_render.BG = np.array([bg, bg, bg]); ims.append(np.asarray(knob_render.render((225 / 255, 225 / 255, 233 / 255), ang).resize((116, 116), Image.LANCZOS)).astype(float) / 255)
        alpha = np.clip(1 - (ims[1] - ims[0]).mean(axis=2), 0, 1)
        rgb = np.where(alpha[..., None] > 1e-3, ims[0] / np.maximum(alpha[..., None], 1e-3), 0)
        fr = Image.fromarray((np.clip(np.dstack([rgb, alpha]), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
        st.paste(fr, (5, 126 * i + 5))
    st.save(cache); return st

def small(w, h, text, on, bgc=HEAD, font=f26):
    im = Image.new('RGB', (w, h), bgc); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 6, fill=RED if on else (34, 34, 36))
    fit("header picture", text, font, w - 8)
    d.text((w / 2, h / 2), text, font=font, fill=(255, 255, 255) if on else DIM, anchor='mm'); return im

def main():
    pages = build()
    knob_strip().save(os.path.join(ART, "knob.png"))
    Image.new('RGBA', (8, 8), (0, 0, 0, 0)).save(os.path.join(ART, "clear.png"))
    conf = ["label_scale=1.7", "scale_names=1", "art_css=art.css", "theme_bg=%02x%02x%02x" % BG,
            "qlinks_track = " + ",".join("ql%d" % i for i in range(1, 17)), "", "[tab NOTES]"]
    navs = [("nav_zoom", "OVERVIEW", 8, 8, 164), ("nav_prev", "◄", 178, 8, 62), ("nav_next", "►", 246, 8, 62)]
    for key, lab, x, y, w in navs:
        fit("nav key", lab, f26, w - 8)
        for on in (False, True):
            im = Image.new('RGB', (w, 38), HEAD); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, 37], 6, fill=RED if on else OFF)
            d.text((w / 2, 19), lab, font=f26, fill=(255, 255, 255) if on else TXT, anchor='mm'); im.save(os.path.join(ART, "%s%s.png" % (key, "_on" if on else "")))
    rows = ["id,page,type,key,x,y,w,h,printed_label,label_px"]; nid = 0
    LM = os.path.join(ROOT, "skin", "layout_map"); os.makedirs(LM, exist_ok=True); fnt = ImageFont.truetype(FB, 18)
    for p in pages:
        off = p.finish(False); on = p.finish(True)
        off.save(os.path.join(ART, "bg%d.png" % p.n)); wh = "when=view:%d" % p.n
        conf.append('art file=art/bg%d.png fit=stretch %s' % (p.n, wh))
        items = []
        if p.n:
            nk = len(p.knobs); cw = W / max(6, nk); bw = 212 if nk <= 6 else int(cw) - 4
            for i, k in enumerate(p.knobs):
                if len(NAME[k]) > int(bw / (0.55 * 35.7)): raise SystemExit("knob name does not fit: %s %r in %d px" % (k, NAME[k], bw))
                cx = int(cw * i + cw / 2)
                conf.append('knob cx=%d cy=%d r=58 label="%s" key=%s strip=art/knob.png frames=64 bw=%d %s' % (cx, 120, NAME[k], k, bw, wh))
                items.append(("knob", k, cx - 58, 62, 116, 116, NAME[k], 36))
        for c in p.ctl:
            cx = c['x'] + c['w'] // 2; cy = c['y'] + c['h'] // 2; k = c['key']
            items.append((c['kind'], k, c['x'], c['y'], c['w'], c['h'], c['label'], c.get('tsize', 26)))
            if c['kind'] == 'tile':
                conf.append('button cx=%d cy=%d w=%d h=%d ns=0 label="" key=%s img=art/clear.png img_on=art/clear.png %s' % (cx, cy, c['w'], c['h'], k, wh))
            elif c['kind'] == 'ro':
                conf.append('readout cx=%d cy=%d w=%d h=%d label="" key=%s tsize=%d tcolor=ece9e3 %s' % (cx, cy, c['w'] - 8, c['h'] - 8, k, c['tsize'], wh))
            elif c['kind'] == 'popup':
                conf.append('popup cx=%d cy=%d w=%d h=%d label="" key=%s options="%s" tsize=%d tcolor=ece9e3 %s' % (cx, cy, c['w'] - 8, c['h'] - 8, k, ",".join(opts_of(k)), c['tsize'], wh))
            elif c['kind'] == 'meter':
                conf.append('meter cx=%d cy=%d w=%d h=%d key=%s strip=art/meter.png frames=33 %s' % (cx, cy, c['w'], c['h'], k, wh))
            else:
                nm = "p%d_%s" % (p.n, k); bx = (c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h'])
                off.crop(bx).save(os.path.join(ART, nm + ".png")); on.crop(bx).save(os.path.join(ART, nm + "_on.png"))
                conf.append('%s cx=%d cy=%d w=%d h=%d ns=0 label="" key=%s img=art/%s.png img_on=art/%s_on.png %s' % (c['kind'], cx, cy, c['w'], c['h'], k, nm, nm, wh))
        conf.append("")
        ov = off.copy(); d = ImageDraw.Draw(ov)
        for kind, key, x, y, w, h, lab, px in items:
            nid += 1; d.rectangle([x, y, x + w, y + h], outline=(0, 255, 255), width=2); d.text((x + 4, y + 2), str(nid), font=fnt, fill=(255, 255, 0))
            rows.append('%d,%d,%s,%s,%d,%d,%d,%d,"%s",%d' % (nid, p.n, kind, key, x, y, w, h, lab.replace('"', ''), px))
        ov.save(os.path.join(LM, "overlay_page%d.png" % p.n))
    for key, lab, x, y, w in navs:
        conf.append('button cx=%d cy=%d w=%d h=38 ns=0 label="" key=%s img=art/%s.png img_on=art/%s_on.png when=in_sec:1' % (x + w // 2, y + 19, w, key, key, key))
    # header pictures: which parts are on, the chord now sounding, play state, clock source (values the engine sets: no screen rebuild)
    hx = 556
    def picture(key, w, labels, lit):
        nonlocal hx
        files = []
        for i, t in enumerate(labels):
            fn = "h_%s_%d.png" % (key, i); small(w, 38, t, lit(i)).save(os.path.join(ART, fn)); files.append("art/" + fn)
        conf.append('picture x=%d y=8 w=%d h=38 key=%s files="%s" fit=stretch' % (hx, w, key, ",".join(files))); hx += w + 6
    for key, t in (("pad_on", "PAD"), ("dr_on", "DRN"), ("m1_on", "M1"), ("m2_on", "M2")): picture(key, 76, [t, t], lambda i: i == 1)
    picture("d_deg", 64, S.DEGREES, lambda i: False)
    picture("d_type", 116, [c[0] for c in S.CHORDS], lambda i: False)
    picture("d_play", 84, ["STOP", "PLAY"], lambda i: i == 1)
    picture("d_src", 104, ["KNOB", "FORCE"], lambda i: i == 1)
    assert hx - 6 <= W - 8, hx
    # markers over the step tiles: selected step (white bar above the tile), playhead (red bar below it)
    for nm, col in (("cur", (240, 240, 240)), ("ph", RED)):
        im = Image.new('RGB', (STEP_W, 6), BG); ImageDraw.Draw(im).rounded_rectangle([2, 0, STEP_W - 3, 5], 3, fill=col); im.save(os.path.join(ART, nm + ".png"))
        for k in range(1, 33):
            r, j = divmod(k - 1, 16); x = 16 + j * (STEP_W + STEP_GAP); y = STEP_Y0 + r * STEP_PITCH + (1 if nm == "cur" else 54)
            conf.append('art file=art/%s.png x=%d y=%d w=%d h=6 fit=stretch when=%s:%d' % (nm, x, y, STEP_W, nm, k))
    # the mod matrix level meter: 33 frames, centre = no change
    ms = Image.new('RGB', (270, 44 * 33), BG); d = ImageDraw.Draw(ms)
    for i in range(33):
        y0 = 44 * i; d.rounded_rectangle([0, y0 + 2, 269, y0 + 41], 6, fill=BOX)
        v = (i - 16) / 16.0; x1 = 135 + v * 125
        if i != 16: d.rectangle([min(135, x1), y0 + 10, max(135, x1), y0 + 33], fill=RED)
        d.rectangle([134, y0 + 6, 136, y0 + 37], fill=(200, 200, 200))
    ms.save(os.path.join(ART, "meter.png"))
    conf.append('qlinks "NOTES" = ' + ",".join("ql%d" % i for i in range(1, 17)))
    open(os.path.join(ROOT, 'skin', 'art.css'), 'w').write(':root { --seg-size: 26px; }\n.seg-tx { font-weight: 700; letter-spacing: 0; }\n')
    conf = [re.sub(r"\b(cy|y)=(\d+)", lambda m: "%s=%d" % (m.group(1), int(m.group(2)) + 86), l) for l in conf]
    open(os.path.join(ROOT, "skin", "layout.conf"), "w").write("\n".join(conf) + "\n")
    open(os.path.join(LM, "controls.csv"), "w").write("\n".join(rows) + "\n")
    print("skin ok:", len(conf), "layout lines; every label measured")
if __name__ == "__main__": main()
