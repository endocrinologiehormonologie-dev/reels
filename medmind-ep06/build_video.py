#!/usr/bin/env python3
"""Ep06 v2: modern SFX port + synthesized music bed (~13%) + Aria voiceover mix + MP4 encode."""
import json, glob, os, subprocess
import numpy as np, soundfile as sf
import imageio_ffmpeg

SR = 44100
tl = json.load(open("tts/timeline.json"))
TOTAL = tl["TOTAL"]
vo_pre, sr_pre = sf.read("assets/voiceover.mp3")
assert sr_pre == SR
N = max(int((TOTAL + 0.5) * SR), len(vo_pre))
mix = np.zeros(N)

def add(sig, t):
    i = int(t * SR)
    j = min(i + len(sig), N)
    if i < N:
        mix[i:j] += sig[:j - i]

def env(n, vol, att=0.008, decay=4.5):
    e = vol * np.exp(-decay * np.arange(n) / n)
    na = max(1, int(att * SR))
    e[:na] = e[:na] * np.linspace(0, 1, na)
    return e

def tone(freq, dur, vol, kind="sine", slide=0.0, decay=4.5):
    n = int(dur * SR); t = np.arange(n) / SR
    f = freq + slide * (t / dur)
    s = np.sin(2 * np.pi * f * t)
    if kind == "square": s = np.sign(s)
    elif kind == "tri": s = 2 * np.abs(2 * ((f * t) % 1) - 1) - 1
    return s * env(n, vol, decay=decay)

def noise(dur, vol, fc=900, decay=4.5):
    n = int(dur * SR)
    rng = np.random.default_rng(48271 + int(fc))
    x = rng.random(n) * 2 - 1
    a = min(0.95, fc / (SR / 2) * 2)
    lp = np.empty(n); last = 0.0
    for i in range(n):
        last = (1 - a) * last + a * x[i]
        lp[i] = last
    return lp * env(n, vol, decay=decay)

def kick():
    n = int(0.38 * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-9 * t) + 42
    return np.sin(2 * np.pi * f * t) * np.exp(-7 * t) * 0.85

def arp(notes, step, long=False):
    out_len = int((step * len(notes) + (0.5 if long else 0.35) + 0.3) * SR)
    out = np.zeros(out_len)
    for k, f in enumerate(notes):
        d0 = 0.5 if long else 0.35
        s = tone(f, d0, 0.2 if long else 0.16, decay=5.5)
        s[:int(0.28 * SR)] += tone(f * 2, 0.28, 0.05, decay=5.5)
        i = int(k * step * SR)
        out[i:i + len(s)] += s[:max(0, len(out) - i)][:len(s)] if i < len(out) else np.zeros(0)
    return out

def whoosh(t): add(noise(0.4, 0.20, 600), t)
def slam(t): add(kick() * 0.9, t)
def tick(t): add(noise(0.02, 0.10, 6000, decay=8), t); add(tone(1800, 0.05, 0.09, decay=7), t)
def alarm(t):
    add(tone(740, 0.16, 0.28, "square", decay=3), t)
    add(tone(740, 0.16, 0.28, "square", decay=3), t + 0.18)
    add(tone(494, 0.24, 0.24, "square", decay=3), t + 0.36)
def stamp(t): add(kick(), t); add(tone(58, 0.45, 0.5, "sine", -24, decay=3.5), t)
def riser(t): add(tone(280, 0.9, 0.09, "tri", 900, decay=0.8), t)
def pop(t): add(tone(380, 0.09, 0.18, "sine", 520, decay=6), t)
def chime(t): add(arp([523.25, 659.25, 783.99, 1046.5], 0.06), t)
def final_chime(t): add(arp([392, 493.88, 587.33, 783.99], 0.09, long=True), t)

GAIN = 0.55

whoosh(0.1); slam(tl["t1"]); pop(tl["t1"] + 0.75); stamp(tl["t1"] + 1.1)
for q in tl["qs"]:
    whoosh(q["qStart"]); slam(q["tQ"] + 0.2)
    for lt in q["letters"].values(): slam(lt)
    pop(q["tC"])
    for k in range(1, 11): tick(q["tC"] + q["drain"] * k / 10 - 0.02)
    alarm(q["tC"] + q["drain"])
    riser(q["reveal"] - 0.95)
    stamp(q["reveal"] + 0.05)
    for k in range(5): pop(q["reveal"] + 0.12 + k * 0.09)
    chime(q["reveal"] + 0.3)
whoosh(tl["score_start"]); stamp(tl["t18"] + 0.6); pop(tl["t18"] + 0.78); pop(tl["t18"] + 0.96)
riser(tl["t18"] + 0.5); final_chime(tl["t18"] + 1.4)
pop(tl["t19"] + 0.4); final_chime(tl["t19"] + 0.85)

sfx_mix = mix * GAIN

# ---------------- music bed (synth-pop loop, 124 BPM, Am-F-C-G) ----------------
def music_bed(total_s):
    n = int(total_s * SR)
    out = np.zeros(n)
    bpm = 124.0; beat = 60.0 / bpm; bar = 4 * beat
    chords = [
        (220.00, 261.63, 329.63),   # Am
        (174.61, 220.00, 261.63),   # F
        (261.63, 329.63, 392.00),   # C
        (196.00, 246.94, 293.66),   # G
    ]
    def place(sig, t):
        i = int(t * SR)
        if i >= n: return
        j = min(i + len(sig), n)
        out[i:j] += sig[:j - i]
    def kick_hit():
        m = int(0.30 * SR); t = np.arange(m) / SR
        f = 105 * np.exp(-10 * t) + 44
        return np.sin(2 * np.pi * f * t) * np.exp(-9 * t) * 0.5
    def hat():
        m = int(0.045 * SR)
        rng = np.random.default_rng(int(9000 + m))
        return rng.random(m) * 2 - 1 * 0  # placeholder replaced below
    def hat_hit():
        m = int(0.045 * SR)
        rng = np.random.default_rng(7000 + m)
        x = rng.random(m) * 2 - 1
        return x * np.exp(-30 * np.arange(m) / m) * 0.055
    def clap_hit():
        m = int(0.12 * SR)
        rng = np.random.default_rng(3000 + m)
        x = rng.random(m) * 2 - 1
        a = 0.85
        lp = np.empty(m); last = 0.0
        for i in range(m):
            last = (1 - a) * last + a * x[i]
            lp[i] = last
        return lp * np.exp(-16 * np.arange(m) / m) * 0.16
    def pluck(f):
        m = int(0.22 * SR); t = np.arange(m) / SR
        s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-9 * t)
        return s * 0.075
    def pad(chord, dur):
        m = int(dur * SR); t = np.arange(m) / SR
        s = np.zeros(m)
        for f in chord:
            s += np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 1.005 * t) \
                 + 0.25 * np.sin(2 * np.pi * f * 2 * t) + 0.12 * np.sin(2 * np.pi * f * 3 * t)
        e = np.ones(m)
        na = int(0.25 * SR); nr = int(0.35 * SR)
        e[:na] = np.linspace(0, 1, na); e[-nr:] = np.linspace(1, 0, nr)
        return s * e * 0.028

    bar_i = 0; t = 0.0
    while t < total_s - 0.05:
        chord = chords[bar_i % 4]
        place(pad(chord, min(bar + 0.02, total_s - t)), t)
        for b in range(4): place(kick_hit(), t + b * beat)
        place(clap_hit(), t + beat); place(clap_hit(), t + 3 * beat)
        for e8 in range(8): place(hat_hit(), t + e8 * beat / 2 + beat / 4)
        tones = [chord[0], chord[2], chord[0] * 2, chord[1]]
        for s16 in range(16):
            place(pluck(tones[s16 % 4]), t + s16 * beat / 4)
        bar_i += 1; t += bar
    fade = int(1.5 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out

music = music_bed(TOTAL + 0.4)
mpeak = np.abs(music).max()
music *= (0.088 / mpeak)   # ~10% of voiceover peak

mix = sfx_mix
vo = vo_pre
mix[:len(vo)] += vo
mix[:len(music)] += music[:len(mix)]
peak = np.abs(mix).max()
if peak > 0.97: mix *= 0.97 / peak
sf.write("final_mix.wav", mix.astype(np.float32), SR)
print(f"final_mix.wav: {len(mix)/SR:.2f}s peak {np.abs(mix).max():.2f} "
      f"(music RMS share {np.sqrt(np.mean(music**2))/np.sqrt(np.mean(mix**2)):.2f})")

frames = sorted(glob.glob("/workspace/render_frames_ep06/frame_*.jpg"))
print("frames:", len(frames))
if len(frames) < 4700 and os.environ.get("SKIP_PARTIAL") == "1":
    print("partial frames - encode skipped")
    raise SystemExit(0)
ff = imageio_ffmpeg.get_ffmpeg_exe()
cmd = [ff, "-y", "-framerate", "30", "-start_number", "0",
       "-i", "/workspace/render_frames_ep06/frame_%05d.jpg",
       "-i", "final_mix.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
       "-shortest", "MedMind_Daily_Episode_06_Beat_The_Clock.mp4"]
r = subprocess.run(cmd, capture_output=True, text=True)
print("ffmpeg exit:", r.returncode)
if r.returncode != 0:
    print(r.stderr[-1500:])
else:
    print("MP4 size:", os.path.getsize("MedMind_Daily_Episode_06_Beat_The_Clock.mp4") // 1024, "KB")
