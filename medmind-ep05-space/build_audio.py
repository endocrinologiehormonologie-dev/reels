"""Episode 05 audio: narration with 5 x 3 s countdown silences, space-ambient
music bed (ducked), cinematic SFX. Derives timeline.json for the renderer.
"""
import json, os, subprocess
import numpy as np
import soundfile as sf

SR = 44100
INSERT = 3.0

FF = os.environ.get("FFMPEG") or os.path.expanduser(
    "~/.local/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2")

os.makedirs("work", exist_ok=True)
if not os.path.exists("work/vo44.wav"):
    subprocess.run([FF, "-y", "-v", "error", "-i", "voiceover.mp3",
                    "-ar", str(SR), "-ac", "1", "work/vo44.wav"], check=True)
vo, sr = sf.read("work/vo44.wav")
assert sr == SR
vo = vo.astype(np.float64)
if vo.ndim > 1:
    vo = vo.mean(axis=1)

segs = json.load(open("transcript_raw.json"))

# ---------- locate question structure ----------
q_titles, q_opts, answers, expls = [], [], [], []
for s in segs:
    t = s["text"].strip().lower()
    if t.startswith("question"):
        q_titles.append(s["words"][0]["s"])
    elif t.startswith("a,") or t.startswith("a."):
        q_opts.append([s["words"][0]["s"]])
    elif t.startswith("b,") or t.startswith("b."):
        q_opts[-1].append(s["words"][0]["s"])
    elif t.startswith("c,") or t.startswith("c."):
        q_opts[-1].append(s["words"][0]["s"])
    elif t.startswith("d,") or t.startswith("d."):
        q_opts[-1].append(s["words"][0]["s"])
    elif t.startswith("the answer"):
        answers.append(s["start"])
assert len(q_titles) == 5 and all(len(o) == 4 for o in q_opts), (q_titles, q_opts)

# cut = midpoint of the pause after option D, before "The answer"
CUTS = []
for i in range(5):
    d_end = [s for s in segs if abs(s["start"] - q_opts[i][3]) < 0.5][0]["end"]
    CUTS.append(round((d_end + answers[i]) / 2, 3))

def out_time(t):
    return t + INSERT * sum(1 for c in CUTS if t >= c)

def cut_time(c):
    # output position where the silence inserted at source cut c begins
    return c + INSERT * sum(1 for p in CUTS if p < c)

# explanation start = first segment after each answer that isn't the answer itself
expls = []
for i in range(5):
    nxt = [s for s in segs if s["start"] > answers[i] + 0.2 and
           (i == 4 or s["start"] < q_titles[i + 1])]
    expls.append(nxt[0]["start"] if nxt else answers[i] + 1.0)

vo_end = segs[-1]["end"]
DUR = round(out_time(vo_end) + 5.5, 1)          # logo hold + fade tail

# ---------- narration assembly ----------
n_out = int((DUR + 1) * SR)
out = np.zeros(n_out)
pos_o = 0.0
src_t = 0.0
for c in CUTS:
    n = int((c - src_t) * SR)
    i0 = int(pos_o * SR)
    out[i0:i0 + n] = vo[int(src_t * SR):int(src_t * SR) + n]
    pos_o += (c - src_t) + INSERT
    src_t = c
n = len(vo) - int(src_t * SR)
i0 = int(pos_o * SR)
out[i0:i0 + n] = vo[int(src_t * SR):int(src_t * SR) + n]
narr = out[:int(DUR * SR)]
print("narration peak:", np.abs(narr).max().round(3), "len:", len(narr) / SR)

# ---------- synth helpers ----------
def tone(freq, dur, amp=1.0, decay=None, harmonics=((1, 1.0),)):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for m, a in harmonics:
        s += a * np.sin(2 * np.pi * freq * m * t)
    if decay:
        s *= np.exp(-t / decay)
    return amp * s

def adsr(s, a=0.01, r=0.05):
    n = len(s); e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na > 0: e[:na] = np.linspace(0, 1, na)
    if nr > 0: e[-nr:] = np.linspace(1, 0, nr)
    return s * e

def place(buf, snd, t, gain=1.0):
    i = int(t * SR)
    j = min(i + len(snd), len(buf))
    if i < len(buf):
        buf[i:j] += snd[:j - i] * gain

rng = np.random.default_rng(23)
n = int(DUR * SR)

# ---------- MUSIC: deep space ambience + slow piano-ish arp ----------
music = np.zeros(n)

# low drone
drone = np.zeros(n)
for f, a in ((55.0, 0.5), (110.0, 0.28), (164.81, 0.12)):
    lfo = 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * np.arange(n) / SR + rng.uniform(0, 6))
    drone += a * np.sin(2 * np.pi * f * np.arange(n) / SR + rng.uniform(0, 6)) * lfo
music += drone * 0.05

# slow pad, A minor journey
pad = np.zeros(n)
chords = [(110.0, 164.81, 220.0), (87.31, 130.81, 174.61),
          (98.0, 146.83, 196.0), (110.0, 164.81, 220.0)]
seg = 8.0
k = 0
while k * seg < DUR:
    ch = chords[k % 4]
    ns = int(min(seg + 1.0, DUR - k * seg + 1.0) * SR)
    ts = np.arange(ns) / SR
    s = np.zeros(ns)
    for f in ch:
        for det in (0.9975, 1.0, 1.0025):
            s += 0.3 * np.sin(2 * np.pi * f * det * ts + rng.uniform(0, 6.28))
    e = np.ones(ns)
    na = int(1.2 * SR); nr = int(1.2 * SR)
    if ns > na + nr:
        e[:na] = np.linspace(0, 1, na); e[-nr:] = np.linspace(1, 0, nr)
    i = int(k * seg * SR)
    j = min(i + ns, n)
    pad[i:j] += (s * e)[:j - i]
    k += 1
music += pad * 0.055

# sparse airy arp (every 2 s, soft bell)
def bell(f, dur=1.6):
    n_ = int(dur * SR); t = np.arange(n_) / SR
    s = np.zeros(n_)
    for m, a, d in ((1, 1.0, 0.5), (2.76, 0.3, 0.25), (5.4, 0.12, 0.12)):
        s += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d)
    return adsr(s * 0.5, a=0.004, r=0.5)

arp_notes = [440.0, 523.25, 659.26, 587.33, 440.0, 392.0, 523.25, 659.26]
t0 = 0.0
step = 0
while t0 < DUR - 2:
    place(music, bell(arp_notes[step % len(arp_notes)]), t0, 0.10)
    t0 += 2.0
    step += 1

# air shimmer (filtered noise, very low)
air = rng.normal(0, 1, n)
air = np.convolve(air, np.ones(220) / 220, mode="same")
music += air * 0.012

# duck music under narration
words = []
for s_ in segs:
    for w in s_["words"]:
        words.append((out_time(w["s"]), out_time(w["e"])))
mask = np.zeros(n)
for s_, e_ in words:
    i, j = max(0, int((s_ - 0.25) * SR)), min(n, int((e_ + 0.35) * SR))
    mask[i:j] = 1.0
k = np.exp(-np.arange(int(0.15 * SR)) / (0.05 * SR))
duck = np.convolve(mask, k / k.sum(), mode="same")
music *= (0.35 + 0.65 * (1 - duck))
music *= 0.62
music[:int(1.5 * SR)] *= np.linspace(0, 1, int(1.5 * SR))
music[-int(4.0 * SR):] *= np.linspace(1, 0, int(4.0 * SR))

# ---------- SFX ----------
def sweep(dur=0.7, amp=0.5, up=True):
    n_ = int(dur * SR); t = np.arange(n_) / SR
    f = np.linspace(160, 720, n_) if up else np.linspace(720, 160, n_)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.hanning(n_)
    who = rng.normal(0, 1, n_)
    who = who - np.convolve(who, np.ones(60) / 60, mode="same")
    return amp * (s * 0.65 + who * np.hanning(n_) * 0.55)

def shimmer(dur=1.2, amp=0.3):
    n_ = int(dur * SR); t = np.arange(n_) / SR
    s = np.zeros(n_)
    for f in (1567.98, 2093.0, 2637.02):
        s += 0.3 * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / 0.4)
    return adsr(s * amp, a=0.02, r=0.6)

def pop():
    return adsr(tone(620, 0.10, 0.6, decay=0.025, harmonics=((1, 1.0), (2.7, 0.4))), a=0.002, r=0.05)

def tick():
    return adsr(tone(1180, 0.06, 0.5, decay=0.010, harmonics=((1, 1.0), (2.0, 0.3))), a=0.001, r=0.04)

def sub_tick():
    return adsr(tone(180, 0.18, 0.8, decay=0.06, harmonics=((1, 1.0), (0.5, 0.7))), a=0.002, r=0.1)

def ding():
    n_ = int(1.4 * SR); t = np.arange(n_) / SR
    s = np.zeros(n_)
    for f, a_, d in [(880, 0.5, 0.5), (1174.66, 0.38, 0.55), (1760, 0.25, 0.4)]:
        s += a_ * np.sin(2 * np.pi * f * t) * np.exp(-t / d)
    return adsr(s * 0.8, a=0.004, r=0.4)

mix = np.zeros(int(DUR * SR))
mix += music

# scene sweeps: intro, each question, outro
SCENES = [0.05] + [out_time(t) - 0.7 for t in q_titles] + [out_time(115.08) - 0.7]
for b in SCENES:
    place(mix, sweep(0.8, 0.4), max(0.02, b), 0.5)
place(mix, shimmer(1.6, 0.4), 0.3, 0.5)

# per-question: option pops, countdown sub-tick + tick, reveal sweep + chime
QUESTIONS = []
for i in range(5):
    QUESTIONS.append(dict(
        n=i + 1,
        title=out_time(q_titles[i]),
        opts=[out_time(o) for o in q_opts[i]],
        cd=cut_time(CUTS[i]),
        rev=out_time(answers[i]),
        expl=out_time(expls[i]),
    ))
for q in QUESTIONS:
    for o in q["opts"]:
        place(mix, pop(), o - 0.08, 0.75)
    for k_ in range(3):
        place(mix, sub_tick(), q["cd"] + 0.05 + k_, 0.9)
        place(mix, tick(), q["cd"] + 0.05 + k_, 0.8)
    place(mix, sweep(0.5, 0.28, up=False), q["rev"] - 0.2, 0.35)
    place(mix, ding(), q["rev"], 0.7)

OUTRO = out_time(115.08)
place(mix, shimmer(2.0, 0.4), OUTRO + 0.6, 0.5)
place(mix, sweep(0.9, 0.4), OUTRO + 5.2, 0.45)

# ---------- narration ----------
narr_g = narr.copy()
win = int(0.02 * SR)
envn = np.convolve(np.abs(narr_g), np.ones(win) / win, mode="same")
gain = np.where(envn > 0.25, 0.85, 1.0)
k2 = np.convolve(gain, np.ones(int(0.05 * SR)) / int(0.05 * SR), mode="same")
narr_g *= k2
narr_g *= 1.35
mix += narr_g

peak = np.abs(mix).max()
if peak > 0.89:
    mix *= 0.89 / peak
print("final peak:", np.abs(mix).max().round(3))

st = np.stack([mix, mix], axis=1)
sf.write("final_mix.wav", st.astype(np.float32), SR)
print("wrote final_mix.wav", st.shape[0] / SR)

# countdown window QC
for q in QUESTIONS:
    i0, i1 = int(q["cd"] * SR), int((q["cd"] + 3.0) * SR)
    r = np.abs(narr[i0:i1]).max() if i1 < len(narr) else 0
    print(f'Q{q["n"]} cd@{q["cd"]:.2f} narr_max={r:.3f}')

timeline = dict(
    dur=DUR,
    cuts=CUTS,
    intro=dict(end=out_time(q_titles[0]) - 0.7,
               title=out_time(2.52), logo_in=1.1, logo_full=2.3),
    questions=QUESTIONS,
    outro=dict(start=OUTRO, line1=OUTRO + 0.15, line2=OUTRO + 1.6,
               line3=OUTRO + 3.4, disclaimer=OUTRO + 5.2, end=DUR),
)
json.dump(timeline, open("timeline.json", "w"), indent=1)
print("wrote timeline.json")
