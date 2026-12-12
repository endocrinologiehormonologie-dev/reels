import json, numpy as np, soundfile as sf

SR = 44100
DUR = 337.5
tf_ends = [50.58, 93.96, 136.30, 181.76, 233.14, 281.90]
INSERT = 4.0

def shift(t):
    return t + INSERT * sum(1 for e in tf_ends if e < t)

transcript = json.load(open("transcript.json"))
words = []
for seg in transcript:
    for w in seg["words"]:
        words.append((shift(w["s"]), shift(w["e"])))

vo, sr = sf.read("vo16k.wav")
assert sr == 16000
vo = vo.astype(np.float64)
vo44 = np.interp(np.arange(0, len(vo) * SR / 16000) / (SR / 16000), np.arange(len(vo)), vo)
vo = vo44

out = np.zeros(int((DUR + 1) * SR))
pos_o = 0.0  # output cursor in seconds
src_t = 0.0
for e in sorted(tf_ends):
    # copy source up to e
    n = int((e - src_t) * SR)
    i0 = int(pos_o * SR)
    out[i0:i0+n] = vo[int(src_t*SR):int(src_t*SR)+n]
    pos_o += (e - src_t)
    src_t = e
    # insert 4s silence
    pos_o += INSERT
    src_t = e
n = int((len(vo)/SR - src_t) * SR)
i0 = int(pos_o * SR)
out[i0:i0+n] = vo[int(src_t*SR):int(src_t*SR)+n]
narr = out[:int(DUR*SR)]
print("narration peak:", np.abs(narr).max().round(3), "len:", len(narr)/SR)

def env(sound, sr=SR):
    a = np.abs(sound)
    k = np.ones(64)/64
    return np.convolve(a, k, mode="same")

def tone(freq, dur, amp=1.0, decay=None, sr=SR, harmonics=((1,1.0),)):
    n = int(dur*sr); t = np.arange(n)/sr
    s = np.zeros(n)
    for mult, ha in harmonics:
        s += ha * np.sin(2*np.pi*freq*mult*t)
    if decay:
        s *= np.exp(-t/decay)
    return amp * s

def adsr(s, sr=SR, a=0.01, r=0.05):
    n = len(s); e = np.ones(n)
    na, nr = int(a*sr), int(r*sr)
    if na>0: e[:na] = np.linspace(0,1,na)
    if nr>0: e[-nr:] *= np.linspace(1,0,nr)
    return s*e

def place(buf, snd, t, gain=1.0):
    i = int(t*SR)
    j = min(i+len(snd), len(buf))
    if i < len(buf):
        buf[i:j] += snd[:j-i]*gain

mix = np.zeros(int(DUR*SR))

# ---------- MUSIC BED ----------
n = int(DUR*SR)
tt = np.arange(n)/SR
rng = np.random.default_rng(7)
# heartbeat: lub-dub pattern, 63 bpm
beat = np.zeros(n)
bpm = 63.0
period = 60.0/bpm
t0 = 0.0
thump = adsr(tone(52, 0.30, 1.0, decay=0.09, harmonics=((1,1.0),(2,0.35),(0.5,0.6))), r=0.12)
thump2 = adsr(tone(46, 0.26, 0.8, decay=0.07, harmonics=((1,1.0),(2,0.3),(0.5,0.5))), r=0.10)
while t0 < DUR-1:
    place(beat, thump, t0, 1.0)
    place(beat, thump2, t0+0.22, 0.85)
    t0 += period
beat *= 0.5
# soft pad: slow chord pads, Dm Bb F C, 8s each, detuned sines
pad = np.zeros(n)
chords = [(146.83,174.61,220.0),(116.54,146.83,174.61),(174.61,220.0,261.63),(130.81,164.81,196.0)]
seg = 8.0
k = 0
while k*seg < DUR:
    ch = chords[k % 4]
    ns = int(min(seg+1.0, DUR-k*seg+1.0)*SR)
    ts = np.arange(ns)/SR
    s = np.zeros(ns)
    for f in ch:
        for det in (0.997, 1.0, 1.004):
            s += 0.33*np.sin(2*np.pi*f*det*ts + rng.uniform(0,6.28))
    e = np.ones(ns)
    na = int(1.5*SR); nr = int(1.5*SR)
    e[:na] = np.linspace(0,1,na); e[-nr:] = np.linspace(1,0,nr)
    e *= (0.5 + 0.5*np.sin(2*np.pi*0.08*ts + k))
    i = int(k*seg*SR)
    j = min(i+ns, n)
    pad[i:j] += (s*e)[:j-i]
    k += 1
pad *= 0.045
# airy shimmer: filtered noise, very low
noise = rng.normal(0, 1, n)
b = np.cumsum(noise); b -= np.convolve(b, np.ones(4410)/4410, mode="same")  # crude lowpass diff
shimmer = (noise - np.convolve(noise, np.ones(220)/220, mode="same")) * 0.006
music = beat*0.30 + pad + shimmer
music[:int(2*SR)] *= np.linspace(0,1,int(2*SR))
music[-int(4*SR):] *= np.linspace(1,0,int(4*SR))

# duck music under narration
mask = np.zeros(n)
for s_, e_ in words:
    i, j = max(0,int((s_-0.20)*SR)), min(n,int((e_+0.30)*SR))
    mask[i:j] = 1.0
k = np.exp(-np.arange(int(0.12*SR))/ (0.04*SR))
duck = np.convolve(mask, k/k.sum(), mode="same")
duck = 0.30 + 0.70*(1-duck)   # 0.30 gain during speech
music *= duck
mix += music

# ---------- SFX ----------
def sweep(dur=0.7, amp=0.5, up=True):
    n_ = int(dur*SR); t = np.arange(n_)/SR
    f = np.linspace(180, 900, n_) if up else np.linspace(900, 180, n_)
    ph = 2*np.pi*np.cumsum(f)/SR
    s = np.sin(ph)*np.hanning(n_)
    who = rng.normal(0,1,n_)
    who = who - np.convolve(who, np.ones(40)/40, mode="same")
    s = s*0.7 + who*np.hanning(n_)*0.5
    return amp*s

def impact():
    n_ = int(1.6*SR); t = np.arange(n_)/SR
    s = np.sin(2*np.pi*(60*np.exp(-t*3))*n_**0 + 2*np.pi*48*t*np.exp(-t*1.5))
    s += 0.6*np.sin(2*np.pi*30*t)*np.exp(-t*2)
    crk = rng.normal(0,1,n_)*np.exp(-t*14)*0.8
    return adsr((s*0.9+crk)*0.9, r=0.4)

def pop():
    return adsr(tone(520, 0.10, 0.6, decay=0.025, harmonics=((1,1.0),(2.7,0.4))), a=0.002, r=0.05)

def tick():
    return adsr(tone(1250, 0.05, 0.5, decay=0.008, harmonics=((1,1.0),(2.0,0.3))), a=0.001, r=0.03)

def chime():
    n_ = int(1.1*SR); t = np.arange(n_)/SR
    s = np.zeros(n_)
    for f, a_, d in [(880,0.5,0.45),(1174.66,0.4,0.5),(1760,0.28,0.4)]:
        s += a_*np.sin(2*np.pi*f*t)*np.exp(-t/d)
    return adsr(s*0.8, a=0.004, r=0.3)

def riser(dur=1.2):
    n_ = int(dur*SR); t = np.arange(n_)/SR
    f = np.linspace(100, 700, n_)
    s = np.sin(2*np.pi*np.cumsum(f)/SR)*np.linspace(0.1,1,n_)**2
    return s*0.35

# hook impact + glitch at hook start
place(mix, impact(), 4.30, 0.9)
place(mix, riser(1.0), 3.4, 0.5)
place(mix, sweep(0.6, 0.4, up=True), 4.1, 0.6)

scene_bounds = [21.92, 69.46, 118.14, 165.22, 213.50, 272.70, 319.80]
for b in scene_bounds:
    place(mix, sweep(0.7, 0.5), b-0.15, 0.55)

q_data = {
 1: dict(title=22.42, opts=[38.60,41.64,43.78,47.32], tf=50.58, cd=50.58, rev=56.10),
 2: dict(title=69.82, opts=[86.72,89.22,92.62,94.94], tf=97.96, cd=97.96, rev=103.56),
 3: dict(title=118.48, opts=[128.38,131.00,134.00,137.34], tf=136.30+12-12, cd=144.30, rev=149.84),
 4: dict(title=165.64, opts=[172.68,174.42,178.16,180.98], tf=185.76, cd=193.76, rev=198.32),
 5: dict(title=213.92, opts=[226.80,229.90,233.92,237.96], tf=249.14, cd=249.14, rev=254.58),
 6: dict(title=272.88, opts=[282.06,284.92,287.70,290.38], tf=301.90, cd=301.90, rev=307.38),
}
# fix q3/q6 option shifts
q_data[3]["opts"] = [124.38+12,127.00+12,130.00+12,133.34+12]
q_data[6]["opts"] = [270.06+20,272.92+20,275.70+20,278.38+20]

for qi, d in q_data.items():
    for o in d["opts"]:
        place(mix, pop(), o-0.05, 0.8)
    for k_ in range(4):
        place(mix, tick(), d["cd"]+0.30+k_, 0.85)
    place(mix, chime(), d["rev"], 0.75)
    place(mix, sweep(0.5, 0.35), d["rev"]-0.2, 0.4)
    place(mix, impact(), d["cd"], 0.35)

# outro: gentle impact + shimmer
place(mix, impact(), 320.4, 0.6)
place(mix, chime(), 322.5, 0.5)

# ---------- FINAL ----------
narr_g = narr * 1.0
# light compression on narration
win = int(0.02*SR)
envn = np.convolve(np.abs(narr_g), np.ones(win)/win, mode="same")
gain = np.where(envn > 0.25, 0.82, 1.0)
k2 = np.convolve(gain, np.ones(int(0.05*SR))/int(0.05*SR), mode="same")
narr_g *= k2
mix += narr_g

peak = np.abs(mix).max()
if peak > 0.89:
    mix *= 0.89/peak
print("final peak:", np.abs(mix).max().round(3))

# stereo: slight width for music, narration centered
st = np.stack([mix, mix], axis=1)
music_only = music
st[:,0] += music_only*0.0
sf.write("final_mix.wav", st.astype(np.float32), SR)
print("wrote final_mix.wav", st.shape[0]/SR)
