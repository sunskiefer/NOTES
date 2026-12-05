/* NOTES engine: chord, drone, pad and motif generator for Force / MPC OS (mpc-vst-plugins wrapper).
 * MIDI only: render() writes silence. Notes leave on ALSA sequencer ports ("NOTES": OUT 1..OUT 6 and CLOCK CV) because MPC OS
 * ignores a plugin's VST MIDI output. libasound is opened at run time. Timing comes from the host song position each block; with the
 * host stopped, PLAY (or a held pad, with PADS PLAY on) runs everything on an internal clock at TEMPO. */
#include <alsa/asoundlib.h>
#include <dlfcn.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "engine.h"
#include "params_gen.h"

#define NEVT 1024
#define NPORT 7            /* OUT 1..6 + CLOCK CV */
#define PORT_ALL 6         /* part port value "ALL" */
#define PORT_CV 7          /* event port: the clock-out port */
#define NTXT (P_tx_st32 - P_tx_m1pat + 1)
#define TEXT_QUIET 22050   /* frames (0.5 s) without a control moving before the text readouts are redrawn */
#define TAP_GUARD 8820     /* frames (0.2 s): a tap button fires once, whatever the host repeats inside that time */

typedef struct { double t; int port, ch, note, vel; } evt_t;      /* vel 0 = note off */
typedef struct { unsigned char v[16]; unsigned char len; } upat_t;
typedef struct { unsigned char v[32]; unsigned char len; } urhy_t;
typedef struct { unsigned char len; unsigned char st[16][3]; } cseq_t;
typedef struct { int n, port, ch[8], note[8]; } sound_t;

typedef struct {
    float v[NPAR];
    long long lastfire[NPAR];
    long long now;                /* frames since the plugin started */
    int rev;
    char tcache[NTXT][64]; int tdirty; long long quiet;   /* text is refreshed once the hands are off the controls */
    void *lib; snd_seq_t *seq; int aport[NPORT];
    int (*f_open)(snd_seq_t **, const char *, int, int);
    int (*f_name)(snd_seq_t *, const char *);
    int (*f_port)(snd_seq_t *, const char *, unsigned, unsigned);
    int (*f_out)(snd_seq_t *, snd_seq_event_t *);
    int (*f_close)(snd_seq_t *);
    double ppq_int, last_end, bpm, lastgt;
    int have_end, was_active, hostrun;
    evt_t ev[NEVT]; int nev;
    int cur_deg, cur_type, chord_dirty, chord_changes;
    int cs_step_now; double cs_origin;
    sound_t pad, dr;
    int mw;
    unsigned char heldkey[128]; int held;       /* pads / keys held down (PADS PLAY) */
    long mstep[2]; int mpidx[2], mseen[2];      /* last step / pattern position each motif played */
    upat_t upat[20]; urhy_t urhy[20]; cseq_t cseq[8];
} V;

static unsigned hash32(unsigned a, unsigned b, unsigned c, unsigned d) {
    unsigned h = a * 0x9E3779B1u ^ (b + 0x7F4A7C15u) * 0x85EBCA6Bu ^ (c + 0x165667B1u) * 0xC2B2AE35u ^ (d + 0x27D4EB2Fu) * 0x9E3779B9u;
    h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
    return h;
}
static float hf(unsigned a, unsigned b, unsigned c, unsigned d) { return (hash32(a, b, c, d) & 0xFFFFFF) / 16777216.0f; }
static int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
static int idx_of(const char *k) { for (int i = 0; i < NPAR; i++) if (!strcmp(VPD[i].key, k)) return i; return -1; }
static void setv(V *x, int i, float val) {
    if (val < VPD[i].min) val = VPD[i].min;
    if (val > VPD[i].max) val = VPD[i].max;
    if (x->v[i] != val) { x->v[i] = val; x->rev++; x->tdirty = 1; }
}
static void setd(V *x, int i, float val) { if (x->v[i] != val) { x->v[i] = val; x->rev++; } }   /* a display value: no text depends on it */
static int I(V *x, int p) { return (int)(x->v[p] + (x->v[p] < 0 ? -0.5f : 0.5f)); }

/* ---- MIDI output ---- */
static void alsa_open(V *x) {
    x->lib = dlopen("libasound.so.2", RTLD_NOW);
    if (!x->lib) return;
    x->f_open = dlsym(x->lib, "snd_seq_open");
    x->f_name = dlsym(x->lib, "snd_seq_set_client_name");
    x->f_port = dlsym(x->lib, "snd_seq_create_simple_port");
    x->f_out = dlsym(x->lib, "snd_seq_event_output_direct");
    x->f_close = dlsym(x->lib, "snd_seq_close");
    if (!x->f_open || !x->f_name || !x->f_port || !x->f_out) return;
    if (x->f_open(&x->seq, "default", SND_SEQ_OPEN_OUTPUT, 0) < 0) { x->seq = NULL; return; }
    x->f_name(x->seq, "NOTES");
    static const char *const NM[NPORT] = { "OUT 1", "OUT 2", "OUT 3", "OUT 4", "OUT 5", "OUT 6", "CLOCK CV" };
    for (int i = 0; i < NPORT; i++)
        x->aport[i] = x->f_port(x->seq, NM[i], SND_SEQ_PORT_CAP_READ | SND_SEQ_PORT_CAP_SUBS_READ,
                                SND_SEQ_PORT_TYPE_MIDI_GENERIC | SND_SEQ_PORT_TYPE_APPLICATION);
}
static void out1(V *x, int ap, snd_seq_event_t *e) {
    if (ap < 0) return;
    snd_seq_ev_set_source(e, ap); snd_seq_ev_set_subs(e); snd_seq_ev_set_direct(e);
    x->f_out(x->seq, e);
}
static void send_raw(V *x, int port, int type, int ch, int a, int b) {   /* type 0 note off, 1 note on, 2 controller */
    if (!x->seq) return;
    int lo = port == PORT_ALL ? 0 : port, hi = port == PORT_ALL ? 5 : port;
    if (port == PORT_CV) lo = hi = 6;
    if (lo < 0 || hi > 6) return;
    for (int p = lo; p <= hi; p++) {
        snd_seq_event_t e; snd_seq_ev_clear(&e);
        if (type == 1) snd_seq_ev_set_noteon(&e, ch & 15, a & 127, b);
        else if (type == 0) snd_seq_ev_set_noteoff(&e, ch & 15, a & 127, 0);
        else snd_seq_ev_set_controller(&e, ch & 15, a, b);
        out1(x, x->aport[p], &e);
    }
}
static void send_midi(V *x, int port, int ch, int note, int vel) { send_raw(x, port, vel > 0 ? 1 : 0, ch, note, vel); }
static void push(V *x, double t, int port, int ch, int note, int vel) {
    if (x->nev >= NEVT) return;
    x->ev[x->nev++] = (evt_t){ t, port, ch, note, vel };
}
static void flush_due(V *x, double upto, int all) {
    for (int pass = 0; pass < 2; pass++) {
        for (;;) {
            int best = -1;
            for (int i = 0; i < x->nev; i++) {
                int isoff = x->ev[i].vel == 0;
                if ((pass == 0) != isoff) continue;
                if (!all && x->ev[i].t >= upto) continue;
                if (best < 0 || x->ev[i].t < x->ev[best].t) best = i;
            }
            if (best < 0) break;
            if (pass == 0 || !all) send_midi(x, x->ev[best].port, x->ev[best].ch, x->ev[best].note, x->ev[best].vel);
            x->ev[best] = x->ev[--x->nev];
        }
    }
}
static void sound_kill(V *x, sound_t *s) {
    for (int i = 0; i < s->n; i++) send_midi(x, s->port, s->ch[i], s->note[i], 0);
    s->n = 0;
}
static void silence(V *x) {   /* send every pending note-off, drop pending note-ons; end the pad and drone */
    int n = 0;
    for (int i = 0; i < x->nev; i++) if (x->ev[i].vel == 0) x->ev[n++] = x->ev[i];
    x->nev = n;
    flush_due(x, 0, 1);
    sound_kill(x, &x->pad); sound_kill(x, &x->dr);
}
static void panic(V *x) {
    silence(x);
    memset(x->heldkey, 0, sizeof x->heldkey); x->held = 0;
    for (int p = 0; p < 7; p++) for (int c = 0; c < 16; c++) { send_raw(x, p, 2, c, 123, 0); send_raw(x, p, 2, c, 120, 0); }
}

/* ---- scale and chord helpers ---- */
static int scale_n(V *x) { return MODE_N[clampi(I(x, P_mode), 0, NMODE - 1)]; }
static int scale_pitch(V *x, int i) {
    int m = clampi(I(x, P_mode), 0, NMODE - 1), n = MODE_N[m];
    int o = i >= 0 ? i / n : -((-i + n - 1) / n), r = i - o * n;
    return MODE_IV[m][r] + 12 * o;
}
static int midi_of(V *x, int idx, int oct) { return clampi(12 * (oct + 1) + I(x, P_key) + scale_pitch(x, idx), 0, 127); }
static int chord_tones(V *x, int *out, int deg, int type, int inversion) {
    int n = CH_N[type], sn = scale_n(x), t[8];
    for (int j = 0; j < n; j++) t[j] = deg + CH_ST[type][j];
    for (int r = 0; r < inversion && r < n; r++) { int low = 0; for (int j = 1; j < n; j++) if (t[j] < t[low]) low = j; t[low] += sn; }
    for (int j = 0; j < n; j++) out[j] = t[j];
    return n;
}
static int vel_curve(V *x, int v) {
    float f = v / 127.0f;
    int c = I(x, P_vcurve);
    if (c == 1) f = sqrtf(f); else if (c == 2) f = f * f;
    f *= x->v[P_vel_scale] / 100.0f;
    return clampi((int)(f * 127.0f + 0.5f), 1, 127);
}

/* ---- banks ---- */
static const unsigned char *pat_data(V *x, int slot, int *len) {
    if (slot <= 20) { *len = FAC_PATLEN[slot - 1]; return FAC_PAT[slot - 1]; }
    *len = x->upat[slot - 21].len; return x->upat[slot - 21].v;
}
static const unsigned char *rhy_data(V *x, int slot, int *len) {
    if (slot <= 20) { *len = FAC_RHYLEN[slot - 1]; return FAC_RHY[slot - 1]; }
    *len = x->urhy[slot - 21].len; return x->urhy[slot - 21].v;
}
static void banks_default(V *x) {
    for (int i = 0; i < 20; i++) {
        memcpy(x->upat[i].v, FAC_PAT[i], 16); x->upat[i].len = FAC_PATLEN[i];
        memcpy(x->urhy[i].v, FAC_RHY[i], 32); x->urhy[i].len = FAC_RHYLEN[i];
    }
    for (int i = 0; i < 8; i++) {
        memset(&x->cseq[i], 0, sizeof x->cseq[i]);
        x->cseq[i].len = FAC_CSLEN[i];
        for (int s = 0; s < FAC_CSLEN[i]; s++) for (int k = 0; k < 3; k++) x->cseq[i].st[s][k] = FAC_CSEQ[i][s][k];
    }
}

/* ---- Perlin source ---- */
static float noise2(unsigned seed, float px, float py) {
    int xi = (int)floorf(px), yi = (int)floorf(py);
    float fx = px - xi, fy = py - yi;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    float a = hf(seed, xi, yi, 1), b = hf(seed, xi + 1, yi, 1), c = hf(seed, xi, yi + 1, 1), d = hf(seed, xi + 1, yi + 1, 1);
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy;
}
static float perlin(V *x, double k) {   /* k = position along the path; returns 0..1 */
    float zoom = 0.25f + x->v[P_pl_zoom] / 127.0f * 2.0f;
    float px = x->v[P_pl_x] * 0.1f + (float)k * (0.02f + x->v[P_pl_spc] / 127.0f * 0.5f), py = x->v[P_pl_y] * 0.1f;
    int oct = 1 + (int)(x->v[P_pl_ruff] / 127.0f * 3.0f + 0.5f);
    float amp = 1, sum = 0, norm = 0, f = zoom, pers = 0.2f + 0.7f * x->v[P_pl_pers] / 127.0f;
    for (int o = 0; o < oct; o++) { sum += amp * noise2(77 + o, px * f, py * f); norm += amp; amp *= pers; f *= 2; }
    float r = sum / norm;
    return r < 0 ? 0 : r > 1 ? 1 : r;
}
/* ---- modulation ---- */
static float tri(double ph) { ph -= floor(ph); return (float)(ph < 0.5 ? ph * 4 - 1 : 3 - ph * 4); }
static float lfo_val(V *x, int n, double t) {
    double per = LFO_BEATS[clampi(I(x, P_lfo1_rate + (n - 1) * 2), 0, 7)];
    double ph = t / per; ph -= floor(ph);
    switch (I(x, P_lfo1_shape + (n - 1) * 2)) {
    case 0: return (float)sin(ph * 6.283185307);
    case 1: return tri(ph);
    case 2: return (float)(ph * 2 - 1);
    case 3: return ph < 0.5 ? 1.0f : -1.0f;
    default: return hf(900 + n, (unsigned)floor(t / per), 0, 0) * 2 - 1;
    }
}
static float vnoise1(unsigned seed, double t) {
    int i = (int)floor(t); float f = (float)(t - i); f = f * f * (3 - 2 * f);
    float a = hf(seed, i, 0, 5), b = hf(seed, i + 1, 0, 5);
    return (a + (b - a) * f) * 2 - 1;
}
static float msrc(V *x, int s, double t) {
    switch (s) {
    case 1: return lfo_val(x, 1, t);
    case 2: return lfo_val(x, 2, t);
    case 3: return lfo_val(x, 3, t);
    case 4: return perlin(x, t) * 2 - 1;
    case 5: return vnoise1(11, t / 6.0);
    case 6: return vnoise1(23, t / 28.0);
    case 7: { double ph = t / 4.0; ph -= floor(ph); return (float)(ph * 2 - 1); }
    case 8: return hf(31, (unsigned)x->chord_changes, 0, 0) * 2 - 1;
    case 9: return tri(t / 32.0);
    case 10: return x->mw / 127.0f;
    default: return 0;
    }
}
static float moddst(V *x, int dst, double t) {
    float sum = 0;
    for (int i = 0; i < 8; i++) {
        if (I(x, P_ms1_dst + i * 3) != dst) continue;
        int s = I(x, P_ms1_src + i * 3);
        if (!s) continue;
        sum += x->v[P_ms1_amt + i * 3] / 100.0f * msrc(x, s, t);
    }
    return sum;
}

/* ---- effective chord ---- */
static void apply_chord_state(V *x, double t, double t1) {
    if (I(x, P_cs_on)) {
        int slot = clampi(I(x, P_cs_slot) - 1, 0, 7);
        cseq_t *c = &x->cseq[slot];
        double total = 0;
        for (int s = 0; s < c->len; s++) total += (c->st[s][2] ? c->st[s][2] : 1) * 4.0;
        if (c->len > 0 && total > 0) {
            double pos = fmod(t - x->cs_origin, total); if (pos < 0) pos += total;
            double acc = 0; int st = 0;
            for (int s = 0; s < c->len; s++) { acc += (c->st[s][2] ? c->st[s][2] : 1) * 4.0; if (pos < acc) { st = s; break; } }
            int d = clampi(c->st[st][0] - 1, 0, 6), ty = clampi(c->st[st][1], 0, NCHORD - 1);
            if (d != x->cur_deg || ty != x->cur_type || st != x->cs_step_now) { x->cur_deg = d; x->cur_type = ty; x->cs_step_now = st; x->chord_dirty = 1; }
            return;
        }
    }
    int d = clampi(I(x, P_degree) - 1, 0, 6), ty = clampi(I(x, P_ctype), 0, NCHORD - 1);
    /* QUANTIZE: with the host transport running, a new chord waits for the next beat. Played from the pads it is immediate. */
    if (I(x, P_quant) && x->hostrun && x->cur_deg >= 0 && x->cur_type >= 0 && floor(t1) <= floor(t)) return;
    if (d != x->cur_deg || ty != x->cur_type) { x->cur_deg = d; x->cur_type = ty; x->chord_dirty = 1; }
}

/* ---- held voice sets (pad, drone) ---- */
static void sound_off(V *x, sound_t *s, double t) {
    for (int i = 0; i < s->n; i++) push(x, t, s->port, s->ch[i], s->note[i], 0);
    s->n = 0;
}
static void sound_on(V *x, sound_t *s, double t, int port, int ch0, int nch, const int *notes, int n, int vel) {
    s->port = port; s->n = 0;
    for (int i = 0; i < n && i < 8; i++) {
        int ch = (ch0 + (nch > 1 ? i % nch : 0)) & 15;   /* POLY CHAIN: each next note goes to the next channel, round robin */
        s->note[s->n] = notes[i]; s->ch[s->n] = ch; s->n++;
        push(x, t + 1e-6, port, ch, notes[i], vel);
    }
}
static void pad_notes(V *x, int *notes, int *n, double t) {
    int idx[8], cnt = chord_tones(x, idx, x->cur_deg, x->cur_type, I(x, P_invert)), voices = I(x, P_pad_voices), sn = scale_n(x);
    int spread = clampi((int)(x->v[P_pad_spread] + 100.0f * moddst(x, 10, t)), 0, 100);
    int oct = I(x, P_pad_oct), m = 0;
    for (int j = 0; j < voices && m < 8; j++) {
        int i = idx[j % cnt] + sn * (j / cnt) + sn * ((j * spread) / 100);
        notes[m++] = midi_of(x, i, oct);
    }
    *n = m;
}
static void drone_notes(V *x, int *notes, int *n) {
    int root = I(x, P_dr_follow) == 0 ? x->cur_deg : 0, sn = scale_n(x), oct = I(x, P_dr_oct), m = 0;
    switch (I(x, P_dr_type)) {
    case 0: notes[m++] = midi_of(x, root, oct); break;
    case 1: notes[m++] = midi_of(x, root, oct); notes[m++] = midi_of(x, root + 4, oct); break;
    case 2: notes[m++] = midi_of(x, root, oct); notes[m++] = midi_of(x, root, oct + 1); break;
    case 3: notes[m++] = midi_of(x, root + 4, oct); break;
    default: notes[m++] = midi_of(x, root, oct); notes[m++] = midi_of(x, root + 4, oct); notes[m++] = midi_of(x, root + sn, oct); break;
    }
    *n = m;
}
static void retrigger_pad(V *x, double t) {
    int notes[8], n = 0;
    sound_off(x, &x->pad, t);
    if (!I(x, P_pad_on)) return;
    pad_notes(x, notes, &n, t);
    int vel = vel_curve(x, clampi(I(x, P_pad_vel) + (int)(63 * moddst(x, 9, t)), 1, 127));
    sound_on(x, &x->pad, t, I(x, P_pad_port), I(x, P_pad_ch) - 1, 1 + I(x, P_polychain), notes, n, vel);
    if (I(x, P_pad_mode) == 1) {   /* restrike: the notes end at the gate point */
        double len = RESTRIKE_BEATS[clampi(I(x, P_pad_restrike), 0, 4)] * x->v[P_pad_gate] / 100.0;
        for (int i = 0; i < x->pad.n; i++) push(x, t + len, x->pad.port, x->pad.ch[i], x->pad.note[i], 0);
        x->pad.n = 0;
    }
}
static void retrigger_drone(V *x, double t) {
    int notes[8], n = 0;
    sound_off(x, &x->dr, t);
    if (!I(x, P_dr_on)) return;
    drone_notes(x, notes, &n);
    int vel = vel_curve(x, clampi(I(x, P_dr_vel) + (int)(63 * moddst(x, 11, t)), 1, 127));
    sound_on(x, &x->dr, t, I(x, P_dr_port), I(x, P_dr_ch) - 1, 1, notes, n, vel);
}

/* ---- motifs ---- */
#define MB(m) ((m) ? P_m2_on : P_m1_on)
#define MQ(m, k) (MB(m) + ((k) - P_m1_on))
static int euclid_bit(int steps, int pulses, int rot, int i) {   /* the pattern for (steps, pulses), turned right by rot steps */
    steps = clampi(steps, 1, 32); pulses = clampi(pulses, 1, steps);
    i = (((i - rot) % steps) + steps) % steps;
    return (EUCLID[steps][pulses] >> i) & 1;
}
static int rhy_len(V *x, int m) {
    if (I(x, MQ(m, P_m1_mode)) != 0) return clampi(I(x, MQ(m, P_m1_steps)), 1, 32);
    int len; rhy_data(x, clampi(I(x, MQ(m, P_m1_rhy)), 1, 40), &len);
    return len < 1 ? 1 : len;
}
static int rhy_at(V *x, int m, int part) {   /* level of step `part` of the motif's rhythm: 0 rest, 1..127, 128 tie */
    if (I(x, MQ(m, P_m1_mode)) != 0)
        return euclid_bit(I(x, MQ(m, P_m1_steps)), I(x, MQ(m, P_m1_pulses)), I(x, MQ(m, P_m1_rot)), part) ? 127 : 0;
    int len; const unsigned char *r = rhy_data(x, clampi(I(x, MQ(m, P_m1_rhy)), 1, 40), &len);
    return part < 32 ? r[part] : 0;
}
static int rhy_level(V *x, int m, long n, long *hits_before) {
    int len = rhy_len(x, m), per = 0, part = (int)(n % len); long hb = 0;
    for (int i = 0; i < len; i++) { int v = rhy_at(x, m, i); if (v && v != 128) per++; }
    for (int i = 0; i < part; i++) { int v = rhy_at(x, m, i); if (v && v != 128) hb++; }
    *hits_before = hb + (n / len) * per;
    return rhy_at(x, m, part);
}
static int tie_extra(V *x, int m, long n) {
    int len = rhy_len(x, m), c = 0;
    for (int i = 1; i < len; i++) { if (rhy_at(x, m, (int)((n + i) % len)) == 128) c++; else break; }
    return c;
}
static void fire_motif(V *x, int m, long n, double t_step, double rate) {
    long hb; int lvl = rhy_level(x, m, n, &hb);
    x->mstep[m] = n; x->mseen[m] = 1;
    if (lvl == 0 || lvl == 128) return;
    double ts = t_step;
    if ((n & 1) && x->v[P_swing] > 50) ts += (x->v[P_swing] - 50.0) / 50.0 * rate * 0.5;
    float hum = x->v[P_human] / 100.0f;
    float pr = x->v[MQ(m, P_m1_prob)] / 100.0f + moddst(x, m ? 6 : 5, ts);
    if (hf(4000 + m, (unsigned)n, 3, 1) >= pr) return;
    int plen, slot = clampi(I(x, MQ(m, P_m1_pat)), 1, 40);
    const unsigned char *pd = pat_data(x, slot, &plen);
    int pl = I(x, MQ(m, P_m1_plen)); if (pl > 0 && pl < plen) plen = pl;
    if (plen < 1) plen = 1;
    long k = hb; int idx;
    switch (I(x, MQ(m, P_m1_dir))) {
    case 1: idx = plen - 1 - (int)(k % plen); break;
    case 2: { int per = plen > 1 ? 2 * plen - 2 : 1, q = (int)(k % per); idx = q < plen ? q : per - q; break; }
    case 3: idx = (int)(hash32(61 + m, (unsigned)k, 9, 2) % (unsigned)plen); break;
    default: idx = (int)(k % plen); break;
    }
    x->mpidx[m] = idx;
    int val = pd[idx];
    int pt = I(x, P_pl_target);
    if (pt == 3 || pt == m + 1) val = (int)(perlin(x, (double)k) * I(x, P_pl_range));
    if (x->v[MQ(m, P_m1_mut)] > 0 && hf(5000 + m, (unsigned)k, 1, 7) * 100.0f < x->v[MQ(m, P_m1_mut)])
        val += (int)(hash32(6, (unsigned)k, m, 3) % 5) - 2;
    val += (int)floorf(moddst(x, m ? 13 : 12, ts) * 7.0f + 0.5f);
    if (I(x, P_inv_dir)) val = -val;
    int root = I(x, MQ(m, P_m1_follow)) == 0 ? x->cur_deg : 0;
    int oct = I(x, MQ(m, P_m1_oct)) + (int)floorf(moddst(x, m ? 8 : 7, ts) * 2.0f + 0.5f);
    int note = clampi(midi_of(x, root + val, clampi(oct, 0, 8)) + I(x, MQ(m, P_m1_trans)), 0, 127);
    float vf = lvl / 127.0f * x->v[MQ(m, P_m1_vel)] + 63.0f * moddst(x, m ? 2 : 1, ts);
    if (hum > 0) vf += (hf(7000 + m, (unsigned)n, 5, 5) - 0.5f) * hum * 40.0f;
    int vel = vel_curve(x, clampi((int)vf, 1, 127));
    double gate = rate * (x->v[MQ(m, P_m1_gate)] / 100.0) * (1.0 + moddst(x, m ? 4 : 3, ts));
    if (gate < rate * 0.05) gate = rate * 0.05;
    gate += tie_extra(x, m, n) * rate;
    if (hum > 0) ts += (hf(8000 + m, (unsigned)n, 2, 2) - 0.5) * hum * 0.04;
    if (ts < t_step) ts = t_step;
    int port = I(x, MQ(m, P_m1_port)), ch = I(x, MQ(m, P_m1_ch)) - 1;
    push(x, ts, port, ch, note, vel);
    push(x, ts + gate, port, ch, note, 0);
}

static void play_range(V *x, double t0, double t1) {
    apply_chord_state(x, t0, t1);
    int chord_changed = x->chord_dirty;
    if (chord_changed) { x->chord_dirty = 0; x->chord_changes++; x->rev++; }
    /* pad */
    if (I(x, P_pad_on)) {
        if (I(x, P_pad_mode) == 0) { if (chord_changed || x->pad.n == 0) retrigger_pad(x, t0); }
        else {
            double per = RESTRIKE_BEATS[clampi(I(x, P_pad_restrike), 0, 4)], nb = ceil(t0 / per - 1e-9) * per;
            if (chord_changed) retrigger_pad(x, t0);
            else if (nb >= t0 && nb < t1) retrigger_pad(x, nb);
        }
    } else if (x->pad.n) sound_off(x, &x->pad, t0);
    /* drone */
    if (I(x, P_dr_on)) {
        int due = x->dr.n == 0 || (chord_changed && I(x, P_dr_follow) == 0) || (I(x, P_dr_retrig) == 1 && floor(t1 / 4.0) > floor(t0 / 4.0));
        if (due) retrigger_drone(x, t0);
    } else if (x->dr.n) sound_off(x, &x->dr, t0);
    /* motifs */
    for (int m = 0; m < 2; m++) {
        if (!I(x, MB(m))) { x->mseen[m] = 0; continue; }
        double rate = RATE_BEATS[clampi(I(x, MQ(m, P_m1_rate)), 0, 7)];
        long n0 = (long)floor(t0 / rate) - 1, n1 = (long)floor(t1 / rate) + 1;
        if (n0 < 0) n0 = 0;
        for (long n = n0; n <= n1; n++) {
            double ts = n * rate;
            if ((n & 1) && x->v[P_swing] > 50) ts += (x->v[P_swing] - 50.0) / 50.0 * rate * 0.5;
            if (ts < t0 || ts >= t1) continue;
            fire_motif(x, m, n, n * rate, rate);
        }
    }
    /* clock out */
    if (I(x, P_cv_on)) {
        static const int PPQ[4] = { 1, 2, 4, 24 }, DIV[6] = { 1, 2, 4, 8, 16, 32 };
        double per = (double)DIV[clampi(I(x, P_cv_div), 0, 5)] / PPQ[clampi(I(x, P_cv_ppq), 0, 3)];
        long k0 = (long)ceil(t0 / per - 1e-9), k1 = (long)ceil(t1 / per - 1e-9);
        for (long k = k0; k < k1; k++) {
            double ts = k * per;
            push(x, ts, PORT_CV, I(x, P_cv_ch) - 1, 60, 100);
            push(x, ts + (per * 0.5 < 0.02 ? per * 0.5 : 0.02), PORT_CV, I(x, P_cv_ch) - 1, 60, 0);
        }
    }
}

/* ---- editors ---- */
static void ed_sync(V *x) {
    int len;
    int sl = clampi(I(x, P_pe_slot), 1, 40), st = clampi(I(x, P_pe_step), 1, 16);
    const unsigned char *p = pat_data(x, sl, &len);
    setv(x, P_pe_len, len); setv(x, P_pe_val, p[st - 1]);
    sl = clampi(I(x, P_re_slot), 1, 40); st = clampi(I(x, P_re_step), 1, 32);
    const unsigned char *r = rhy_data(x, sl, &len);
    setv(x, P_re_len, len);
    int v = r[st - 1];
    setv(x, P_re_val, v == 0 ? 0 : v == 128 ? 16 : clampi(v / 8, 1, 15));
}
static void ed_write(V *x, int what) {
    /* Slots 1-20 are fixed. Turning VALUE or LENGTH on one copies it into the COPY TO user slot, moves the editor there
     * and makes the change in the copy, so the knobs and Q-Links always do something. */
    if (what == 0) {
        int sl = clampi(I(x, P_pe_slot), 1, 40), nv = I(x, P_pe_val), nl = clampi(I(x, P_pe_len), 1, 16);
        if (sl <= 20) {
            int d = clampi(I(x, P_pe_dst), 21, 40);
            memcpy(x->upat[d - 21].v, FAC_PAT[sl - 1], 16);
            setv(x, P_pe_slot, d); sl = d;
        }
        upat_t *u = &x->upat[sl - 21];
        u->v[clampi(I(x, P_pe_step), 1, 16) - 1] = (unsigned char)nv; u->len = (unsigned char)nl;
    } else {
        int sl = clampi(I(x, P_re_slot), 1, 40), lv = I(x, P_re_val), nl = clampi(I(x, P_re_len), 1, 32);
        if (sl <= 20) {
            int d = clampi(I(x, P_re_dst), 21, 40);
            memcpy(x->urhy[d - 21].v, FAC_RHY[sl - 1], 32);
            setv(x, P_re_slot, d); sl = d;
        }
        urhy_t *u = &x->urhy[sl - 21];
        u->v[clampi(I(x, P_re_step), 1, 32) - 1] = (unsigned char)(lv == 0 ? 0 : lv == 16 ? 128 : lv >= 15 ? 127 : lv * 8);
        u->len = (unsigned char)nl;
    }
}
static void cs_sync(V *x) {
    cseq_t *c = &x->cseq[clampi(I(x, P_cs_slot), 1, 8) - 1];
    int st = clampi(I(x, P_cs_step), 1, 16) - 1;
    setv(x, P_cs_len, c->len ? c->len : 1);
    setv(x, P_cs_deg, c->st[st][0] ? c->st[st][0] : 1); setv(x, P_cs_type, c->st[st][1]); setv(x, P_cs_bars, c->st[st][2] ? c->st[st][2] : 1);
}
static void cs_write(V *x) {
    cseq_t *c = &x->cseq[clampi(I(x, P_cs_slot), 1, 8) - 1];
    int st = clampi(I(x, P_cs_step), 1, 16) - 1;
    c->len = (unsigned char)clampi(I(x, P_cs_len), 1, 16);
    c->st[st][0] = (unsigned char)I(x, P_cs_deg); c->st[st][1] = (unsigned char)I(x, P_cs_type); c->st[st][2] = (unsigned char)I(x, P_cs_bars);
}

static void set_view(V *x, int v) {
    v = clampi(v, 0, NVIEWS - 1);
    if (I(x, P_view) != v) { x->v[P_view] = (float)v; x->v[P_in_sec] = v > 0; x->rev++; x->tdirty = 1; x->quiet = TEXT_QUIET; }
    if (v == V_PAT || v == V_RHY) ed_sync(x);
    if (v == V_CSEQ) cs_sync(x);
}
static void action(V *x, int k) {
    /* one tap, one step: whatever the host repeats within TAP_GUARD of the first is ignored */
    if (x->now - x->lastfire[k] < TAP_GUARD) return;
    x->lastfire[k] = x->now;
    x->tdirty = 1; x->quiet = TEXT_QUIET;      /* a tap is over at once: redraw the text now */
    if (k >= P_go_chords && k <= P_go_rhy) { set_view(x, 1 + k - P_go_chords); return; }
    if (k >= P_st_tap1 && k <= P_st_tap32) {
        int n = 1 + k - P_st_tap1, v = I(x, P_view);
        if (v == V_RHY) { setv(x, P_re_step, n); ed_sync(x); }
        else if (v == V_PAT && n <= 16) { setv(x, P_pe_step, n); ed_sync(x); }
        else if (v == V_CSEQ && n <= 16) { setv(x, P_cs_step, n); cs_sync(x); }
        x->rev++;
        return;
    }
    switch (k) {
    case P_nav_zoom: set_view(x, 0); break;
    case P_nav_prev: { int v = I(x, P_view) - 1; set_view(x, v < 1 ? NVIEWS - 1 : v); break; }
    case P_nav_next: { int v = I(x, P_view) + 1; set_view(x, v >= NVIEWS ? 1 : v); break; }
    case P_panic: panic(x); break;
    case P_cs_restart: x->cs_origin = x->lastgt; x->chord_dirty = 1; break;
    case P_cs_clear: { cseq_t *c = &x->cseq[clampi(I(x, P_cs_slot), 1, 8) - 1]; memset(c, 0, sizeof *c); c->len = 1; c->st[0][0] = 1; c->st[0][2] = 1; cs_sync(x); break; }
    case P_pe_prev: setv(x, P_pe_step, I(x, P_pe_step) <= 1 ? 16 : I(x, P_pe_step) - 1); ed_sync(x); break;
    case P_pe_next: setv(x, P_pe_step, I(x, P_pe_step) >= 16 ? 1 : I(x, P_pe_step) + 1); ed_sync(x); break;
    case P_re_prev: setv(x, P_re_step, I(x, P_re_step) <= 1 ? 32 : I(x, P_re_step) - 1); ed_sync(x); break;
    case P_re_next: setv(x, P_re_step, I(x, P_re_step) >= 32 ? 1 : I(x, P_re_step) + 1); ed_sync(x); break;
    case P_pe_copy: { int len, s = clampi(I(x, P_pe_slot), 1, 40), d = clampi(I(x, P_pe_dst), 21, 40) - 21;
        const unsigned char *p = pat_data(x, s, &len); memmove(x->upat[d].v, p, 16); x->upat[d].len = (unsigned char)len;
        setv(x, P_pe_slot, d + 21); ed_sync(x); break; }
    case P_re_copy: { int len, s = clampi(I(x, P_re_slot), 1, 40), d = clampi(I(x, P_re_dst), 21, 40) - 21;
        const unsigned char *p = rhy_data(x, s, &len); memmove(x->urhy[d].v, p, 32); x->urhy[d].len = (unsigned char)len;
        setv(x, P_re_slot, d + 21); ed_sync(x); break; }
    case P_pe_clear: { int s = I(x, P_pe_slot); if (s > 20) { memset(x->upat[s - 21].v, 0, 16); ed_sync(x); } break; }
    case P_re_clear: { int s = I(x, P_re_slot); if (s > 20) { memset(x->urhy[s - 21].v, 0, 32); ed_sync(x); } break; }
    case P_pe_use1: setv(x, P_m1_pat, I(x, P_pe_slot)); break;
    case P_pe_use2: setv(x, P_m2_pat, I(x, P_pe_slot)); break;
    case P_re_use1: setv(x, P_m1_rhy, I(x, P_re_slot)); setv(x, P_m1_mode, 0); break;
    case P_re_use2: setv(x, P_m2_rhy, I(x, P_re_slot)); setv(x, P_m2_mode, 0); break;
    default: break;
    }
    x->rev++;
}

/* ---- pads / keyboard / CC ---- */
static void kb_note(V *x, int note) {
    note += I(x, P_kbtrans);
    int pc = ((note % 12) + 12) % 12, mode = I(x, P_kbmode);
    static const int WHITE[12] = { 1, 0, 2, 0, 3, 4, 0, 5, 0, 6, 0, 7 };
    int deg = WHITE[pc];
    if (mode == 1 || mode == 4) {
        if (deg) { setv(x, P_degree, deg); if (mode == 4) setv(x, P_ctype, ((note / 12) % NCHORD + NCHORD) % NCHORD); }
        else if (I(x, P_kbblack) == 0 && mode == 1) {
            static const int BT[12] = { 0, 1, 0, 2, 0, 0, 4, 0, 5, 0, 0, 0 };   /* C# sus2, D# sus4, F# 7th, G# 9th, A# triad */
            setv(x, P_ctype, BT[pc]);
        } else if (I(x, P_kbblack) == 1 && mode == 1) { setv(x, P_degree, WHITE[(pc + 11) % 12]); setv(x, P_ctype, 4); }
    } else if (mode == 2) {
        int rel = ((pc - I(x, P_key)) % 12 + 12) % 12, m = clampi(I(x, P_mode), 0, NMODE - 1);
        for (int i = 0; i < MODE_N[m] && i < 7; i++) if (MODE_IV[m][i] == rel) { setv(x, P_degree, i + 1); break; }
    } else if (mode == 3) {
        setv(x, P_key, pc); x->chord_dirty = 1;
    }
}
static void midi(void *i, const uint8_t *m, int n) {
    V *x = i;
    if (n < 3) return;
    int st = m[0] & 0xf0, ch = (m[0] & 15) + 1;
    if (st == 0xB0) {
        if (m[1] == 1) x->mw = m[2];
        if (!I(x, P_cc_on)) return;
        int cc = m[1];
        for (int p = 0; p < NPAR; p++) {
            if (VPD[p].cc != cc) continue;
            int v = m[2];
            if (p == P_tempo) setv(x, p, v * 2);
            else if (p == P_cs_slot) { setv(x, p, 1 + v * 8 / 128); cs_sync(x); x->chord_dirty = 1; }
            else if (VPD[p].nopts) setv(x, p, (float)(v * VPD[p].nopts / 128));
            else setv(x, p, (float)(VPD[p].min + floor((v / 127.0) * (VPD[p].max - VPD[p].min) + 0.5)));
            if (p == P_key || p == P_mode || p == P_invert || p == P_pad_on || p == P_dr_on) x->chord_dirty = 1;
            break;
        }
        return;
    }
    int kc = I(x, P_kbch);
    if (kc != 0 && kc != ch) return;
    int note = m[1] & 127;
    if (st == 0x90 && m[2]) {
        if (I(x, P_kbmode) > 0) kb_note(x, note);
        if (!x->heldkey[note]) { x->heldkey[note] = 1; x->held++; }
        x->rev++;
    } else if (st == 0x80 || (st == 0x90 && !m[2])) {
        if (x->heldkey[note]) { x->heldkey[note] = 0; if (x->held > 0) x->held--; }
        x->rev++;
    }
}

/* ---- state chunk ---- */
static void hexput(char **p, const unsigned char *d, int n) { static const char H[] = "0123456789abcdef"; for (int i = 0; i < n; i++) { *(*p)++ = H[d[i] >> 4]; *(*p)++ = H[d[i] & 15]; } }
static int hexval(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : 0; }
static int hexget(const char **p, unsigned char *d, int n) { for (int i = 0; i < n; i++) { if (!(*p)[0] || !(*p)[1]) return 0; d[i] = (unsigned char)(hexval((*p)[0]) * 16 + hexval((*p)[1])); *p += 2; } return 1; }
static int state_save(V *x, char *b, int n) {
    if (n < 4000) return 0;
    char *p = b; *p++ = 'N'; *p++ = '1'; *p++ = '|';
    for (int i = 0; i < 20; i++) { hexput(&p, &x->upat[i].len, 1); hexput(&p, x->upat[i].v, 16); }
    for (int i = 0; i < 20; i++) { hexput(&p, &x->urhy[i].len, 1); hexput(&p, x->urhy[i].v, 32); }
    for (int i = 0; i < 8; i++) { hexput(&p, &x->cseq[i].len, 1); hexput(&p, &x->cseq[i].st[0][0], 48); }
    *p = 0; return (int)(p - b);
}
static void state_load(V *x, const char *s) {
    if (strncmp(s, "N1|", 3)) return;
    s += 3;
    upat_t up[20]; urhy_t ur[20]; cseq_t cq[8];
    for (int i = 0; i < 20; i++) { if (!hexget(&s, &up[i].len, 1) || !hexget(&s, up[i].v, 16)) return; }
    for (int i = 0; i < 20; i++) { if (!hexget(&s, &ur[i].len, 1) || !hexget(&s, ur[i].v, 32)) return; }
    for (int i = 0; i < 8; i++) { if (!hexget(&s, &cq[i].len, 1) || !hexget(&s, &cq[i].st[0][0], 48)) return; }
    for (int i = 0; i < 20; i++) { if (up[i].len < 1 || up[i].len > 16 || ur[i].len < 1 || ur[i].len > 32) return; }
    for (int i = 0; i < 8; i++) if (cq[i].len > 16) return;
    memcpy(x->upat, up, sizeof up); memcpy(x->urhy, ur, sizeof ur); memcpy(x->cseq, cq, sizeof cq);
    ed_sync(x); cs_sync(x); x->rev++; x->tdirty = 1; x->quiet = TEXT_QUIET;
}

/* ---- engine interface ---- */
static void text_refresh(V *x);
static void disp_refresh(V *x);
static void *create(const char *dir) {
    (void)dir;
    V *x = calloc(1, sizeof(V));
    if (!x) return NULL;
    for (int i = 0; i < NPAR; i++) { x->v[i] = VPD[i].def; x->lastfire[i] = -1000000; }
    x->cur_deg = -1; x->cur_type = -1;
    banks_default(x);
    for (int i = 0; i < NPORT; i++) x->aport[i] = -1;
    alsa_open(x);
    ed_sync(x); cs_sync(x);
    text_refresh(x); disp_refresh(x);
    return x;
}
static void destroy(void *i) {
    V *x = i;
    if (!x) return;
    silence(x);
    if (x->seq && x->f_close) x->f_close(x->seq);
    if (x->lib) dlclose(x->lib);
    free(x);
}
static void set_any(V *x, int p, float f);
static void ql_set(V *x, int q, float f) {
    int t = VIEW_QL[clampi(I(x, P_view), 0, NVIEWS - 1)][q];
    if (t < 0) return;
    f = f < 0 ? 0 : f > 1 ? 1 : f;
    set_any(x, t, VPD[t].min + floorf(f * (VPD[t].max - VPD[t].min) + 0.5f));
}
static void set_any(V *x, int p, float f) {
    if (VPD[p].kind == 3) return;
    if (VPD[p].kind == 4) { ql_set(x, p - P_ql1, f); return; }
    if (VPD[p].kind == 2) { if (f >= 0.5f) action(x, p); return; }
    if (p == P_view) { set_view(x, (int)(f + 0.5f)); return; }
    if (p == P_in_sec || (p >= P_d_deg && p <= P_mv8)) return;
    float old = x->v[p];
    if (f < VPD[p].min) f = VPD[p].min;
    if (f > VPD[p].max) f = VPD[p].max;
    x->v[p] = f;
    if (old == f) return;
    x->rev++; x->tdirty = 1; x->quiet = 0;
    if (p == P_pe_slot || p == P_pe_step || p == P_re_slot || p == P_re_step) ed_sync(x);
    else if (p == P_pe_val || p == P_pe_len) ed_write(x, 0);
    else if (p == P_re_val || p == P_re_len) ed_write(x, 1);
    else if (p == P_cs_slot || p == P_cs_step) { cs_sync(x); if (p == P_cs_slot) x->chord_dirty = 1; }
    else if (p == P_cs_len || p == P_cs_deg || p == P_cs_type || p == P_cs_bars) { cs_write(x); x->chord_dirty = 1; }
    if (p == P_pad_on && f < 0.5f) sound_kill(x, &x->pad);
    if (p == P_dr_on && f < 0.5f) sound_kill(x, &x->dr);
    if (p == P_key || p == P_mode || p == P_invert || p == P_pad_oct || p == P_pad_voices || p == P_pad_spread || p == P_pad_on || p == P_dr_on ||
        p == P_dr_oct || p == P_dr_type || p == P_dr_follow || p == P_polychain || p == P_pad_ch || p == P_dr_ch || p == P_pad_port || p == P_dr_port ||
        p == P_cs_on) x->chord_dirty = 1;
    if (p == P_run && f < 0.5f && !x->hostrun) silence(x);
}
static void set_param(void *i, const char *k, const char *val) {
    V *x = i;
    if (!strcmp(k, "state")) { state_load(x, val); return; }
    int p = idx_of(k);
    if (p >= 0) set_any(x, p, (float)atof(val));
}

/* ---- text ---- */
static void display(V *x, int t, char *b, int n) {   /* value text of a parameter (Q-Link screens) */
    int v = I(x, t);
    if (VPD[t].nopts) snprintf(b, n, "%s", OPT_TXT[VPD[t].ooff + clampi(v, 0, VPD[t].nopts - 1)]);
    else snprintf(b, n, "%d", v);
}
static void pat_name(int slot, char *b, int n) {
    if (slot <= 20) snprintf(b, n, "%d %s", slot, PATTERN_NAME[slot - 1]); else snprintf(b, n, "%d USER %d", slot, slot - 20);
}
static void rhy_name(int slot, char *b, int n) {
    if (slot <= 20) snprintf(b, n, "%d %s", slot, RHYTHM_NAME[slot - 1]); else snprintf(b, n, "%d USER %d", slot, slot - 20);
}
static int mod_used(V *x) { int c = 0; for (int s = 0; s < 8; s++) if (I(x, P_ms1_src + s * 3) && I(x, P_ms1_dst + s * 3)) c++; return c; }
static int step_text(V *x, int s, char *b, int n) {   /* tile s (0-based) of the page on screen; the playhead and the selected step are pictures */
    int v = I(x, P_view), len;
    if (v == V_RHY) {
        const unsigned char *d = rhy_data(x, clampi(I(x, P_re_slot), 1, 40), &len);
        if (s >= len) return snprintf(b, n, " ");
        if (d[s] == 0) return snprintf(b, n, ".");
        if (d[s] == 128) return snprintf(b, n, "TIE");
        return snprintf(b, n, "%d", clampi(d[s] / 8, 1, 15));
    }
    if (v == V_PAT) {
        const unsigned char *d = pat_data(x, clampi(I(x, P_pe_slot), 1, 40), &len);
        if (s >= 16 || s >= len) return snprintf(b, n, " ");
        return snprintf(b, n, "%d", d[s]);
    }
    if (v == V_M1 || v == V_M1X || v == V_M2 || v == V_M2X) {
        int m = (v == V_M2 || v == V_M2X); len = rhy_len(x, m);
        if (s >= 16 || s >= len) return snprintf(b, n, " ");
        int lv = rhy_at(x, m, s);
        if (lv == 0) return snprintf(b, n, ".");
        if (lv == 128) return snprintf(b, n, "TIE");
        return snprintf(b, n, "%d", clampi(lv / 8, 1, 15));
    }
    if (v == V_CSEQ) {
        cseq_t *c = &x->cseq[clampi(I(x, P_cs_slot), 1, 8) - 1];
        if (s >= 16 || s >= c->len) return snprintf(b, n, " ");
        return snprintf(b, n, "%s", DEG_NAME[clampi(c->st[s][0], 1, 7) - 1]);
    }
    return snprintf(b, n, " ");
}
static int ov_text(V *x, int vk, char *b, int n) {
    switch (vk) {
    case V_CHORDS: return snprintf(b, n, "%s %s", KEY_NAME[clampi(I(x, P_key), 0, 11)], MODE_NAME[clampi(I(x, P_mode), 0, NMODE - 1)]);
    case V_PAD: return snprintf(b, n, "%s", I(x, P_pad_on) ? "ON" : "OFF");
    case V_DRONE: return snprintf(b, n, "%s", I(x, P_dr_on) ? "ON" : "OFF");
    case V_M1: case V_M2: { int m = vk == V_M2; return snprintf(b, n, "%s %s", I(x, MB(m)) ? "ON" : "OFF", RATE_NAME[clampi(I(x, MQ(m, P_m1_rate)), 0, 7)]); }
    case V_M1X: case V_M2X: { int m = vk == V_M2X;
        if (I(x, MQ(m, P_m1_mode))) return snprintf(b, n, "EUCLID %d/%d", I(x, MQ(m, P_m1_pulses)), I(x, MQ(m, P_m1_steps)));
        return snprintf(b, n, "CH %d", I(x, MQ(m, P_m1_ch))); }
    case V_CSEQ: return snprintf(b, n, "%s", I(x, P_cs_on) ? "ON" : "OFF");
    case V_PERLIN: return snprintf(b, n, "%s", OPT_TXT[VPD[P_pl_target].ooff + clampi(I(x, P_pl_target), 0, 3)]);
    case V_MOD: return snprintf(b, n, "%d IN USE", mod_used(x));
    case V_CLOCK: return snprintf(b, n, "TEMPO %d", I(x, P_tempo));
    case V_SET: return snprintf(b, n, "%s", OPT_TXT[VPD[P_vcurve].ooff + clampi(I(x, P_vcurve), 0, 2)]);
    case V_PAT: case V_RHY: return snprintf(b, n, "40 SLOTS");
    default: return snprintf(b, n, " ");
    }
}
static int text_param(V *x, int p, char *b, int n) {
    char t1[40];
    if (p >= P_tx_st1 && p <= P_tx_st32) return step_text(x, p - P_tx_st1, b, n);
    if (p >= P_tx_ov_chords && p <= P_tx_ov_rhy) return ov_text(x, 1 + p - P_tx_ov_chords, b, n);
    switch (p) {
    case P_tx_m1pat: pat_name(clampi(I(x, P_m1_pat), 1, 40), t1, sizeof t1); return snprintf(b, n, "PAT %s", t1);
    case P_tx_m2pat: pat_name(clampi(I(x, P_m2_pat), 1, 40), t1, sizeof t1); return snprintf(b, n, "PAT %s", t1);
    case P_tx_m1rhy: case P_tx_m2rhy: { int m = p == P_tx_m2rhy;
        if (I(x, MQ(m, P_m1_mode))) return snprintf(b, n, "EUCLID %d IN %d", I(x, MQ(m, P_m1_pulses)), I(x, MQ(m, P_m1_steps)));
        rhy_name(clampi(I(x, MQ(m, P_m1_rhy)), 1, 40), t1, sizeof t1); return snprintf(b, n, "RHYTHM %s", t1); }
    case P_tx_csname: return snprintf(b, n, "%d %s  STEP %d/%d", I(x, P_cs_slot), CSEQ_NAME[clampi(I(x, P_cs_slot), 1, 8) - 1], I(x, P_cs_step), I(x, P_cs_len));
    case P_tx_clk: return snprintf(b, n, "%s", I(x, P_sync) ? "FORCE PLAYING: FORCE TEMPO" : "ALWAYS THE TEMPO KNOB");
    case P_tx_pe_name: { int s = clampi(I(x, P_pe_slot), 1, 40); pat_name(s, t1, sizeof t1); return snprintf(b, n, "%s  %s", t1, s <= 20 ? "FIXED" : "USER"); }
    case P_tx_re_name: { int s = clampi(I(x, P_re_slot), 1, 40); rhy_name(s, t1, sizeof t1); return snprintf(b, n, "%s  %s", t1, s <= 20 ? "FIXED" : "USER"); }
    case P_tx_used: {
        int rh = I(x, P_view) == V_RHY, slot = I(x, rh ? P_re_slot : P_pe_slot);
        int a = I(x, rh ? P_m1_rhy : P_m1_pat) == slot && !(rh && I(x, P_m1_mode)), c = I(x, rh ? P_m2_rhy : P_m2_pat) == slot && !(rh && I(x, P_m2_mode));
        if (!a && !c) return snprintf(b, n, "NOT IN USE");
        return snprintf(b, n, "USED BY%s%s", a ? " MOTIF 1" : "", c ? " MOTIF 2" : ""); }
    default: return snprintf(b, n, " ");
    }
}
static int get_param(void *i, const char *k, char *b, int n) {
    V *x = i;
    if (!strcmp(k, "display_rev")) return snprintf(b, n, "%d", x->rev);
    if (!strcmp(k, "state")) return state_save(x, b, n);
    char base[48]; size_t kl = strlen(k); int suffix = 0;
    if (kl > 8 && !strcmp(k + kl - 8, "_display")) { suffix = 1; kl -= 8; }
    else if (kl > 5 && !strcmp(k + kl - 5, "_name")) { suffix = 2; kl -= 5; }
    if (kl >= sizeof base) return 0;
    memcpy(base, k, kl); base[kl] = 0;
    int p = idx_of(base);
    if (p < 0) return 0;
    if (VPD[p].kind == 4) {
        int t = VIEW_QL[clampi(I(x, P_view), 0, NVIEWS - 1)][p - P_ql1];
        if (suffix == 2) return snprintf(b, n, "%s", t >= 0 ? VPD[t].name : "-");
        if (suffix == 1) { if (t < 0) return snprintf(b, n, " "); display(x, t, b, n); return (int)strlen(b); }
        if (t < 0) return snprintf(b, n, "0");
        float span = VPD[t].max - VPD[t].min;
        return snprintf(b, n, "%g", span > 0 ? (x->v[t] - VPD[t].min) / span : 0.0f);
    }
    if (suffix == 2) return 0;
    if (suffix == 1) { display(x, p, b, n); return (int)strlen(b); }
    if (VPD[p].kind == 3) return snprintf(b, n, "%s", x->tcache[p - P_tx_m1pat]);
    if (p == P_view) return snprintf(b, n, "%d", I(x, P_view));
    if (p == P_in_sec) return snprintf(b, n, "%d", I(x, P_view) > 0 ? 1 : 0);
    if (VPD[p].kind == 2) return snprintf(b, n, "0");
    return snprintf(b, n, "%g", x->v[p]);
}
static void text_refresh(V *x) {
    for (int p = P_tx_m1pat; p <= P_tx_st32; p++) text_param(x, p, x->tcache[p - P_tx_m1pat], 64);
    x->tdirty = 0;
}
/* what the pictures and meters show: the chord now sounding, play state, clock source, playhead, selected step, mod levels */
static void disp_refresh(V *x) {
    int v = I(x, P_view), ph = 0, cur = 0, len;
    setd(x, P_d_deg, x->was_active && x->cur_deg >= 0 ? x->cur_deg : clampi(I(x, P_degree) - 1, 0, 6));
    setd(x, P_d_type, x->was_active && x->cur_type >= 0 ? x->cur_type : I(x, P_ctype));
    setd(x, P_d_play, x->was_active ? 1 : 0);
    setd(x, P_d_src, x->hostrun ? 1 : 0);
    if (v == V_RHY) {
        int slot = clampi(I(x, P_re_slot), 1, 40); rhy_data(x, slot, &len); if (len < 1) len = 1;
        cur = I(x, P_re_step);
        for (int m = 0; m < 2; m++) if (x->was_active && x->mseen[m] && I(x, MQ(m, P_m1_mode)) == 0 && I(x, MQ(m, P_m1_rhy)) == slot) ph = 1 + (int)(x->mstep[m] % len);
    } else if (v == V_PAT) {
        int slot = clampi(I(x, P_pe_slot), 1, 40);
        cur = I(x, P_pe_step);
        for (int m = 0; m < 2; m++) if (x->was_active && x->mseen[m] && I(x, MQ(m, P_m1_pat)) == slot) ph = 1 + x->mpidx[m];
    } else if (v == V_M1 || v == V_M1X || v == V_M2 || v == V_M2X) {
        int m = (v == V_M2 || v == V_M2X);
        if (x->was_active && x->mseen[m]) { ph = 1 + (int)(x->mstep[m] % rhy_len(x, m)); if (ph > 16) ph = 0; }
    } else if (v == V_CSEQ) {
        cur = I(x, P_cs_step);
        if (x->was_active && I(x, P_cs_on)) ph = 1 + x->cs_step_now;
    }
    setd(x, P_ph, clampi(ph, 0, 32)); setd(x, P_cur, clampi(cur, 0, 32));
    if (v == V_MOD) for (int s = 0; s < 8; s++) {
        int src = I(x, P_ms1_src + s * 3), dst = I(x, P_ms1_dst + s * 3);
        float f = src && dst && x->was_active ? x->v[P_ms1_amt + s * 3] / 100.0f * msrc(x, src, x->lastgt) : 0;
        setd(x, P_mv1 + s, 16 + clampi((int)floorf(f * 16.0f + 0.5f), -16, 16));
    }
}
static void render(void *i, int16_t *o, int f) { (void)i; memset(o, 0, (size_t)f * 4); }

static void song_pos(void *i, double ppq, double bpm, int playing, int frames) {
    V *x = i;
    x->now += frames; x->quiet += frames;
    if (x->tdirty && x->quiet >= TEXT_QUIET) text_refresh(x);
    int host = I(x, P_sync) == 1 && playing && ppq >= 0 && bpm > 0;
    /* TEMPO FROM = FORCE: follow the Force's position and tempo. TEMPO FROM = TEMPO KNOB: own clock at TEMPO; the Force's
     * play button still starts and stops it, but its tempo is not used. PLAY and a held pad run the own clock in both. */
    int own_go = I(x, P_sync) == 0 && playing;
    int active = host || own_go || I(x, P_run) || (I(x, P_padplay) && x->held > 0);
    double tempo = host ? bpm : x->v[P_tempo];
    double t0, t1;
    if (host != x->hostrun) { x->hostrun = host; x->rev++; if (x->was_active) { silence(x); x->have_end = 0; x->cur_deg = x->cur_type = -1; } }
    x->bpm = tempo;
    if (!active) {
        if (x->was_active) { silence(x); x->was_active = 0; x->have_end = 0; x->mseen[0] = x->mseen[1] = 0; x->rev++; }
        flush_due(x, 1e18, 0);
        disp_refresh(x);
        return;
    }
    if (host) t0 = ppq; else { if (!x->was_active || !x->have_end) x->ppq_int = 0; t0 = x->ppq_int; }
    t1 = t0 + frames * tempo / 60.0 / 44100.0;
    if (!x->was_active) { x->was_active = 1; x->cs_origin = t0; x->cur_deg = -1; x->cur_type = -1; x->chord_dirty = 1; x->pad.n = x->dr.n = 0; x->rev++; }
    else if (x->have_end && (t0 < x->last_end - 1.0 || t0 > x->last_end + 1.0)) { silence(x); x->cs_origin = t0; x->chord_dirty = 1; }
    x->have_end = 1;
    x->lastgt = t0;
    play_range(x, t0, t1);
    flush_due(x, t1, 0);
    x->last_end = t1;
    if (!host) x->ppq_int = t1;
    disp_refresh(x);
}

static const mpc_engine_t ENGINE = { create, destroy, midi, set_param, get_param, render, NULL, song_pos };
const mpc_engine_t *mpc_engine(void) { return &ENGINE; }
