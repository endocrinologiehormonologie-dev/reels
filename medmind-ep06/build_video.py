#!/usr/bin/env python3
"""Ep06 'Beat the Clock': numpy port of the page's Web Audio SFX + voiceover mix + MP4 encode."""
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

def env(n, vol, att=0.008):
    e = vol * np.exp(-4.5 * np.arange(n) / n)
    na = max(1, int(att * SR))
    e[:na] = np.linspace(0, vol, na) * e[:na] / max(e[:na].max(), 1e-9) * vol
    e[:na] = np.minimum(e[:na], vol)
    return e

def tone(freq, dur, vol, kind="sine", slide=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    f = freq + slide * (t / dur)
    s = np.sin(2 * np.pi * f * t)
    if kind == "square": s = np.sign(s)
    elif kind == "tri": s = 2 * np.abs(2 * ((f * t) % 1) - 1) - 1
    return s * env(n, vol)

def noise(dur, vol, fc=900):
    n = int(dur * SR)
    rng = np.random.default_rng(48271 + int(fc))
    x = rng.random(n) * 2 - 1
    lp = np.empty(n); last = 0.0
    a = 0.4
    for i in range(n):
        last = (1 - a) * last + a * x[i]
        lp[i] = last
    return lp * env(n, vol)

def whoosh(t): add(noise(0.45, 0.28, 700), t)
def slam(t): add(tone(150, 0.16, 0.5, "tri", -60), t); add(noise(0.08, 0.2, 300), t)
def tick(t): add(tone(1250, 0.05, 0.16, "square"), t)
def alarm(t):
    add(tone(660, 0.22, 0.34, "square"), t)
    add(tone(660, 0.22, 0.34, "square"), t + 0.24)
    add(tone(520, 0.3, 0.3, "square"), t + 0.5)
def stamp(t): add(tone(90, 0.22, 0.7, "sine", -30), t); add(noise(0.1, 0.3, 240), t)
def pop(t): add(tone(520, 0.1, 0.24, "sine", 300), t); add(noise(0.06, 0.14, 1200), t)
def chime(t):
    add(tone(660, 0.4, 0.3), t); add(tone(880, 0.45, 0.24), t + 0.07); add(tone(1320, 0.5, 0.16), t + 0.14)
def final_chime(t):
    add(tone(740, 0.5, 0.3), t); add(tone(990, 0.55, 0.22), t + 0.06); add(tone(1320, 0.6, 0.16), t + 0.12)

GAIN = 0.55

whoosh(0.1); slam(tl["t1"]); pop(tl["t1"] + 0.75); stamp(tl["t1"] + 1.1)
for q in tl["qs"]:
    whoosh(q["qStart"]); slam(q["tQ"] + 0.2)
    for lt in q["letters"].values(): slam(lt)
    pop(q["tC"])
    for k in range(1, 11): tick(q["tC"] + q["drain"] * k / 10 - 0.02)
    alarm(q["tC"] + q["drain"])
    stamp(q["reveal"] + 0.05)
    for k in range(5): pop(q["reveal"] + 0.12 + k * 0.09)
    chime(q["reveal"] + 0.3)
whoosh(tl["score_start"]); stamp(tl["t18"] + 0.6); pop(tl["t18"] + 0.78); pop(tl["t18"] + 0.96)
final_chime(tl["t18"] + 1.4)
pop(tl["t19"] + 0.4); final_chime(tl["t19"] + 0.85)

mix *= GAIN
vo = vo_pre
mix[:len(vo)] += vo
peak = np.abs(mix).max()
if peak > 0.97: mix *= 0.97 / peak
sf.write("final_mix.wav", mix.astype(np.float32), SR)
print(f"final_mix.wav: {len(mix)/SR:.2f}s peak {np.abs(mix).max():.2f}")

frames = sorted(glob.glob("/workspace/render_frames_ep06/frame_*.jpg"))
print("frames:", len(frames))
if len(frames) < 3990 and os.environ.get("SKIP_PARTIAL") == "1":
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
