#!/usr/bin/env python3
"""Synthesize SFX (port of the reel's Web Audio), mix with voiceover, encode final MP4."""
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

def env(n, vol, dur, attack=0.015):
    e = np.ones(n) * vol
    na = max(1, int(attack * SR))
    e[:na] = np.linspace(0.0001, vol, na)
    # exponential decay to ~0.0001 across duration
    decay = np.exp(np.linspace(0, np.log(0.0001 / vol), n))
    e = vol * decay
    e[:na] = np.linspace(0.0001, vol, na) * decay[:na]
    return e

def tone(freq, dur, vol, kind="sine"):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "square":
        s = np.sign(np.sin(2 * np.pi * freq * t))
    elif kind == "triangle":
        s = 2 * np.abs(2 * ((freq * t) % 1) - 1) - 1
    else:
        s = np.sin(2 * np.pi * freq * t)
    return s * env(n, vol, dur)

def noise_band(dur, vol, fc=900, q=0.8):
    n = int(dur * SR)
    rng = np.random.default_rng(48271)
    x = (rng.random(n) * 2 - 1) * np.sin(np.pi * np.arange(n) / n) * vol
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    bw = fc * q
    H = np.exp(-0.5 * ((f - fc) / (bw / 2)) ** 2)
    return np.fft.irfft(X * H, n)

def pop(t): add(tone(440, 0.12, 0.037), t); add(tone(660, 0.14, 0.025), t + 0.04)
def tick(t): add(tone(1150, 0.06, 0.034, "square"), t)
def clock(t): add(tone(880, 0.09, 0.044, "triangle"), t); add(tone(440, 0.10, 0.029), t + 0.02)
def chime(t):
    add(tone(660, 0.42, 0.049), t); add(tone(880, 0.46, 0.041), t + 0.07); add(tone(1320, 0.54, 0.029), t + 0.14)
def final_chime(t):
    add(tone(740, 0.50, 0.05), t); add(tone(990, 0.55, 0.04), t + 0.06); add(tone(1320, 0.62, 0.028), t + 0.12)
def whoosh(t, vol): add(noise_band(0.5, vol), t)

GAIN = 2.2  # SFX authored quiet; lift for the render mix

# ambience bed
n = N; tt = np.arange(n) / SR
amb = (np.sin(2 * np.pi * 54 * tt) + np.sin(2 * np.pi * 82 * tt)) * 0.011
ramp = np.ones(n)
r2 = int(2 * SR)
ramp[:r2] = np.linspace(0, 1, r2)
ramp[-r2:] = np.linspace(1, 0, r2)
mix += amb * ramp

whoosh(0.18, 0.09); pop(1.6)
for q in tl["qs"]:
    qs_ = q["qStart"]
    whoosh(qs_, 0.085); pop(qs_ + 0.55)
    for o in q["letters"].values(): tick(o - 0.12)
    for c in q["counts"]: clock(c)
    chime(q["reveal"] + 0.18)
whoosh(tl["score_start"], 0.085)
for d in (0.6, 0.9, 1.2): pop(tl["score_start"] + d)
final_chime(tl["outro_start"])

mix *= GAIN

vo = vo_pre
mix[:len(vo)] += vo
peak = np.abs(mix).max()
if peak > 0.97: mix *= 0.97 / peak
sf.write("final_mix.wav", mix.astype(np.float32), SR)
print(f"final_mix.wav: {len(mix)/SR:.2f}s peak {np.abs(mix).max():.2f}")

# encode
frames = sorted(glob.glob("/workspace/render_frames_ep05/frame_*.jpg"))
print("frames:", len(frames))
if len(frames) < 6300 and os.environ.get("SKIP_PARTIAL") == "1":
    print("partial frames - encode skipped")
    raise SystemExit(0)
ff = imageio_ffmpeg.get_ffmpeg_exe()
cmd = [ff, "-y", "-framerate", "30", "-start_number", "0",
       "-i", "/workspace/render_frames_ep05/frame_%05d.jpg",
       "-i", "final_mix.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
       "-shortest", "MedMind_Daily_Episode_05_Speed_Round_Quiz.mp4"]
r = subprocess.run(cmd, capture_output=True, text=True)
print("ffmpeg exit:", r.returncode)
if r.returncode != 0:
    print(r.stderr[-1500:])
else:
    print("MP4 size:", os.path.getsize("MedMind_Daily_Episode_05_Speed_Round_Quiz.mp4") // 1024, "KB")
