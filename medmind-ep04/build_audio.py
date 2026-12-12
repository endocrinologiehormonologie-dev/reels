import json, subprocess, os
import numpy as np
import soundfile as sf

SR = 44100
DUR = 139.4
CUTS = [16.06, 37.27, 59.13, 82.47, 105.13]   # after option D of each question
INSERT = 3.0                                   # 3-2-1 countdown, 1 s each

FF = os.environ.get("FFMPEG")
if not os.path.exists("work/vo44.wav"):
    subprocess.run([FF, "-y", "-v", "error", "-i", "assets/voiceover.mp3",
                    "-ar", str(SR), "-ac", "1", "work/vo44.wav"], check=True)
vo, sr = sf.read("work/vo44.wav")
assert sr == SR
vo = vo.astype(np.float64)
if vo.ndim > 1:
    vo = vo.mean(axis=1)

def out_time(t):
    return t + INSERT * sum(1 for c in CUTS if t >= c)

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
    if nr > 0: e[-nr:] *= np.linspace(1, 0, nr)
    return s * e

def place(buf, snd, t, gain=1.0):
    i = int(t * SR)
    j = min(i + len(snd), len(buf))
    if i < len(buf):
        buf[i:j] += snd[:j - i] * gain

rng = np.random.default_rng(11)
n = int(DUR * SR)

# ---------- MUSIC BED: light upbeat (plucks + soft kick + hats + warm pad) ----------
BPM = 104.0
beat = 60.0 / BPM
music = np.zeros(n)

kick = adsr(tone(120, 0.16, 1.0, decay=0.035, harmonics=((1, 1.0), (2, 0.25))) * 0.9, a=0.001, r=0.1)
hat = adsr((rng.normal(0, 1, int(0.045 * SR)) -
            np.convolve(rng.normal(0, 1, int(0.045 * SR)), np.ones(6) / 6, mode="same")) * 0.4,
           a=0.001, r=0.03)
pluck_notes = [261.63, 329.63, 392.0, 440.0, 523.25, 440.0, 392.0, 329.63]

def pluck(f):
    d = 0.42
    s = tone(f, d, 1.0, decay=0.13, harmonics=((1, 1.0), (2, 0.28), (3, 0.12), (4.01, 0.06)))
    return adsr(s, a=0.004, r=0.2)

PL = {f: pluck(f) for f in pluck_notes}

t0 = 0.0
step = 0
while t0 < DUR - 1:
    bar = int(step // 8) % 4
    if step % 4 == 0:
        place(music, kick, t0, 0.55)
    if step % 2 == 1:
        place(music, hat, t0, 0.16)
    if step % 8 in (0, 2, 3, 5, 6):
        f = pluck_notes[(step * 3 + bar) % len(pluck_notes)]
        place(music, PL[f], t0, 0.30)
    t0 += beat / 2
    step += 1

pad = np.zeros(n)
chords = [(130.81, 164.81, 196.0), (146.83, 174.61, 220.0), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]
seg = 4 * beat * 2
k = 0
while k * seg < DUR:
    ch = chords[k % 4]
    ns = int(min(seg + 0.5, DUR - k * seg + 0.5) * SR)
    ts = np.arange(ns) / SR
    s = np.zeros(ns)
    for f in ch:
        for det in (0.998, 1.0, 1.003):
            s += 0.33 * np.sin(2 * np.pi * f * det * ts + rng.uniform(0, 6.28))
    e = np.ones(ns)
    na = int(0.8 * SR); nr = int(0.8 * SR)
    e[:na] = np.linspace(0, 1, na); e[-nr:] = np.linspace(1, 0, nr)
    i = int(k * seg * SR)
    j = min(i + ns, n)
    pad[i:j] += (s * e)[:j - i]
    k += 1
pad *= 0.035

music = music * 0.9 + pad
music[:int(1.5 * SR)] *= np.linspace(0, 1, int(1.5 * SR))
music[-int(3.0 * SR):] *= np.linspace(1, 0, int(3.0 * SR))

# duck music under narration
words = []
for seg_ in json.load(open("transcript_raw.json")):
    for w in seg_["words"]:
        words.append((out_time(w["s"]), out_time(w["e"])))
mask = np.zeros(n)
for s_, e_ in words:
    i, j = max(0, int((s_ - 0.25) * SR)), min(n, int((e_ + 0.35) * SR))
    mask[i:j] = 1.0
k = np.exp(-np.arange(int(0.15 * SR)) / (0.05 * SR))
duck = np.convolve(mask, k / k.sum(), mode="same")
music *= (0.32 + 0.68 * (1 - duck))
music *= 0.55

# ---------- SFX ----------
def sweep(dur=0.6, amp=0.5, up=True):
    n_ = int(dur * SR); t = np.arange(n_) / SR
    f = np.linspace(220, 950, n_) if up else np.linspace(950, 220, n_)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.hanning(n_)
    who = rng.normal(0, 1, n_)
    who = who - np.convolve(who, np.ones(40) / 40, mode="same")
    return amp * (s * 0.7 + who * np.hanning(n_) * 0.5)

def pop():
    return adsr(tone(560, 0.10, 0.6, decay=0.025, harmonics=((1, 1.0), (2.7, 0.4))), a=0.002, r=0.05)

def tick():
    return adsr(tone(1320, 0.05, 0.5, decay=0.008, harmonics=((1, 1.0), (2.0, 0.3))), a=0.001, r=0.03)

def ding():
    n_ = int(1.1 * SR); t = np.arange(n_) / SR
    s = np.zeros(n_)
    for f, a_, d in [(880, 0.5, 0.45), (1174.66, 0.4, 0.5), (1760, 0.28, 0.4)]:
        s += a_ * np.sin(2 * np.pi * f * t) * np.exp(-t / d)
    return adsr(s * 0.8, a=0.004, r=0.3)

mix = np.zeros(n)
mix += music

SCENE_STARTS = [4.85, 26.00, 49.85, 75.30, 100.35, 127.40]
for b in SCENE_STARTS:
    place(mix, sweep(0.6, 0.45), b - 0.25, 0.5)
place(mix, sweep(0.6, 0.4), 0.05, 0.4)

QUESTIONS = [
    dict(opts=[9.04, 10.90, 12.62, 14.48], cd=16.06, rev=19.46),
    dict(opts=[31.22, 33.24, 35.14, 38.02], cd=40.27, rev=43.56),
    dict(opts=[56.36, 58.64, 60.82, 62.60], cd=65.13, rev=68.32),
    dict(opts=[83.80, 85.78, 87.98, 89.40], cd=91.47, rev=94.76),
    dict(opts=[109.88, 111.60, 113.34, 115.34], cd=117.13, rev=120.48),
]
for q in QUESTIONS:
    for o in q["opts"]:
        place(mix, pop(), o - 0.08, 0.8)
    for k_ in range(3):
        place(mix, tick(), q["cd"] + 0.06 + k_, 0.85)
    place(mix, sweep(0.5, 0.3, up=False), q["rev"] - 0.18, 0.35)
    place(mix, ding(), q["rev"], 0.75)

place(mix, sweep(0.7, 0.45), 127.2, 0.5)
place(mix, ding(), 128.1, 0.45)

# ---------- NARRATION ----------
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

# timing map for the renderer
timeline = dict(
    dur=DUR,
    scenes=dict(intro_end=4.85, q=[26.00, 49.85, 75.30, 100.35], outro_start=127.40),
    questions=[
        dict(n=1, title=4.94, opts=[9.04, 10.90, 12.62, 14.48], cd=16.06, rev=19.46, expl=20.1),
        dict(n=2, title=26.42, opts=[31.22, 33.24, 35.14, 38.02], cd=40.27, rev=43.56, expl=44.2),
        dict(n=3, title=50.24, opts=[56.36, 58.64, 60.82, 62.60], cd=65.13, rev=68.32, expl=69.0),
        dict(n=4, title=75.70, opts=[83.80, 85.78, 87.98, 89.40], cd=91.47, rev=94.76, expl=95.4),
        dict(n=5, title=100.76, opts=[109.88, 111.60, 113.34, 115.34], cd=117.13, rev=120.48, expl=121.1),
    ],
    outro=dict(start=127.40, line1=128.12, line2=130.60, disclaimer=133.4, end=DUR),
)
json.dump(timeline, open("timeline.json", "w"), indent=1)
print("wrote timeline.json")
