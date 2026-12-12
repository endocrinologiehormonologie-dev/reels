"""MedMind Daily — Episode 05: Emergency Space Quiz.

Cinematic dark futuristic renderer (1080x1920 @ 30 fps).
Phases: deep-space intro (star travel -> logo approach -> HUD assembly),
five question scenes (depth entrance, option pops, 3-2-1 holographic
countdown, teal reveal + explanation), particle transitions, brand outro.

Render:  FFMPEG=<ffmpeg> python3 render.py
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
TL = json.load(open("timeline.json"))
DUR = float(TL["dur"])
N = int(DUR * FPS)
QS = TL["questions"]
OUTRO = TL["outro"]

NAVY = (6, 19, 33)
MID = (10, 30, 52)
DEEP = (16, 45, 74)
TEAL = (22, 125, 145)
TEAL_HI = (36, 208, 198)
AQUA = (73, 217, 207)
ICE = (243, 247, 252)
DIM = (110, 170, 188)
WARN = (255, 138, 122)

SAFE_TOP = 268
SAFE_BOT = 1344
MX = 90
CW = W - 2 * MX
CX = W // 2

CONTENT = {
    "titles": [
        "You twisted your ankle. What first?",
        "A bone is sticking out. What should you do?",
        "A shoulder looks out of place. What should you do?",
        "A fall from a ladder, with neck pain. What should you do?",
        "New arm cast. Which sign is an emergency?",
    ],
    "opts": [
        ["Run it off", "Apply heat", "Rest and ice", "Massage hard"],
        ["Push it back", "Cover and call 911", "Scrub it", "Walk to the car"],
        ["Pop it back", "Swing the arm", "Stretch it", "Support it, get care"],
        ["Keep still, call 911", "Sit them up", "Turn the head", "Give water"],
        ["Mild itching", "Slight ache that eases", "Numb or blue fingers", "Dry cast"],
    ],
    "correct": [2, 1, 3, 0, 2],
    "expl": [
        "Ice in a cloth, 15-20 minutes. Can't bear weight? Get checked.",
        "Clean cloth. Press around the bone, never on it.",
        "Forcing it back can cause more damage.",
        "Move them only if in immediate danger.",
        "Possible poor blood flow or nerve pressure. Get emergency care now.",
    ],
}
INTRO_TITLE = "WOULD YOU KNOW WHAT TO DO?"
OUT_LINES = ["HOW MANY DID YOU GET RIGHT?", "COMMENT YOUR SCORE!",
             "FOLLOW MEDMIND DAILY FOR MORE QUIZZES"]
DISCLAIMER = "For education only. Not medical advice."

FF = os.environ.get("FFMPEG") or os.path.expanduser(
    "~/.local/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2")

# ---------------- fonts ----------------
def F(name, sz):
    return ImageFont.truetype(f"fonts/Poppins-{name}.ttf", sz)

F_Q = F("Bold", 47)
F_OPT = F("SemiBold", 36)
F_LET = F("Bold", 32)
F_PROG = F("Bold", 30)
F_EXPL = F("Medium", 34)
F_TAG = F("Bold", 24)
F_INTRO = F("ExtraBold", 66)
F_COUNT = F("ExtraBold", 240)
F_OUT1 = F("ExtraBold", 54)
F_OUT2 = F("Bold", 46)
F_DISC = F("Regular", 26)
F_CHIP = F("Bold", 26)

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

def in_out(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def out_back(x, s=1.6):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2

# ---------------- static background ----------------
def build_bg():
    yy = np.linspace(0, 1, H)[:, None]
    xx = np.linspace(0, 1, W)[None, :]
    top = np.array([4, 10, 20], dtype=float)
    midc = np.array(MID, dtype=float)
    deep = np.array(DEEP, dtype=float)
    g = yy ** 1.4
    arr = top[None, None, :] * (1 - g)[..., None] + deep[None, None, :] * g[..., None]
    arr = arr * np.ones((H, W, 1))
    # horizontal cool band (galactic haze)
    band = np.exp(-((yy - 0.42) / 0.16) ** 2)
    arr += (np.array([10, 34, 48])[None, None, :] * band[..., None])
    # center glow behind content
    r2 = ((xx - 0.5) * 1.0) ** 2 + ((yy - 0.42) * 1.35) ** 2
    glow = np.exp(-r2 / 0.09)
    arr += (np.array([8, 40, 46]) [None, None, :] * glow[..., None])
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    # vignette
    vig = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(vig)
    dv.ellipse([-W * 0.35, -H * 0.25, W * 1.35, H * 1.25], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 120))
    base = img.convert("RGBA")
    base.putalpha(Image.fromarray(np.full((H, W), 255, np.uint8)))
    inv = vig.point(lambda p: 255 - p)
    dark.putalpha(inv.point(lambda p: int(p * 0.5)))
    base.alpha_composite(dark)
    return base

BG = build_bg()

def build_grid():
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    vpx, vpy = CX, int(H * 0.46)
    for i in range(-14, 15):
        a = i * 0.09
        d.line([vpx, vpy, vpx + a * W * 1.6, H * 1.45], fill=(73, 217, 207, 26), width=2)
    for k in range(1, 13):
        t = (k / 12) ** 2.2
        y = vpy + t * (H * 1.45 - vpy)
        d.line([0, y, W, y], fill=(73, 217, 207, 30), width=2)
    return g.filter(ImageFilter.GaussianBlur(0.6))

GRID = build_grid()

def build_beams():
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    for (x0, wd, a) in ((-300, 260, 26), (W - 160, 200, 20)):
        poly = [(x0, -200), (x0 + wd, -200), (x0 + wd + 620, H + 200), (x0 + 620, H + 200)]
        d.polygon(poly, fill=(73, 217, 207, a))
    return b.filter(ImageFilter.GaussianBlur(90))

BEAMS = build_beams()

# ---------------- stars ----------------
RNG = np.random.default_rng(42)
STARS = []
for layer, (cnt, sp, sz) in enumerate(((70, 0.35, 1.0), (46, 0.7, 1.6), (26, 1.25, 2.4))):
    for _ in range(cnt):
        STARS.append((RNG.uniform(-1.15, 1.15), RNG.uniform(-1.15, 1.15),
                      RNG.uniform(0.05, 3.0), sp, sz, layer))

def star_sprite(r, col):
    s = Image.new("RGBA", (r * 2 + 2, r * 2 + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    d.ellipse([0, 0, r * 2, r * 2], fill=col + (235,))
    if r >= 2:
        g = s.filter(ImageFilter.GaussianBlur(r * 0.8))
        base = Image.new("RGBA", s.size, (0, 0, 0, 0))
        base.alpha_composite(g)
        base.alpha_composite(s)
        return base
    return s

STAR_SPR = {(r, c): star_sprite(r, c) for r in (1, 2, 3, 4) for c in (ICE, AQUA)}

# transition speed profile: gentle cruise with boosts at scene boundaries
BOUND = [QS[i]["title"] - 0.7 for i in range(1, 5)] + [OUTRO["start"]]
def cam_speed(t):
    s = 0.055
    for b in BOUND:
        s += 0.30 * math.exp(-((t - b) / 0.55) ** 2)
    if t > OUTRO["start"] + 2:
        s = 0.02
    return s

CAMZ = np.cumsum([cam_speed(i / FPS) for i in range(N)]) / FPS

def draw_stars(frame, fi, alpha_scale=1.0):
    cz = CAMZ[fi]
    cz_next = CAMZ[min(fi + 2, N - 1)]
    t = fi / FPS
    v = (cz_next - cz) * FPS
    f = 620.0
    for (x0, y0, z0, sp, sz, layer) in STARS:
        z = (z0 - cz * sp) % 3.0 + 0.10
        sx = CX + x0 * f / z
        sy = H * 0.42 + y0 * f / z
        if not (-80 <= sx <= W + 80 and -80 <= sy <= H + 80):
            continue
        depth = clamp(1.6 - z / 1.6)
        r = max(1, int(round(sz * (1.9 - z * 0.45))))
        col = AQUA if (layer == 2 and (x0 * 7 + y0 * 13) % 5 < 1.6) else ICE
        spr = STAR_SPR.get((min(r, 4), col))
        if spr is None:
            spr = STAR_SPR[(min(r, 4), ICE)]
        a = int(230 * depth * alpha_scale)
        if a <= 3:
            continue
        sp2 = spr if a >= 235 else _fade(spr, a)
        frame.alpha_composite(sp2, (int(sx - spr.width / 2), int(sy - spr.height / 2)))
        if v * sp > 0.55:
            # radial streak (motion blur feel)
            L = min(90, (v * sp - 0.4) * 60)
            dx, dy = sx - CX, sy - H * 0.42
            n_ = math.hypot(dx, dy) + 1e-6
            x2, y2 = sx + dx / n_ * L, sy + dy / n_ * L
            frame.alpha_composite(_fade(STAR_SPR[(1, col)], int(120 * depth * alpha_scale)),
                                  (0, 0)) if False else None
            d = ImageDraw.Draw(frame)
            d.line([sx, sy, x2, y2], fill=col + (int(90 * depth * alpha_scale),), width=1)

_fa_cache = {}
def _fade(spr, a):
    key = (id(spr), a // 8)
    im = _fa_cache.get(key)
    if im is None:
        im = spr.copy()
        al = im.split()[3].point(lambda p: p * (a // 8) * 8 // 255)
        im.putalpha(al)
        if len(_fa_cache) > 400:
            _fa_cache.clear()
        _fa_cache[key] = im
    return im

# ---------------- sprite helpers ----------------
def glow_sprite(radius, color, alpha=110):
    s = radius * 2
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(radius, 0, -1):
        a = int(alpha * (1 - i / radius) ** 2)
        d.ellipse([radius - i, radius - i, radius + i, radius + i], fill=color + (a,))
    return im

def tracked_text(text, font, color, tracking=6, glow=None):
    wds = [font.getlength(c) for c in text]
    tw = int(sum(wds) + tracking * (len(text) - 1)) + 8
    asc, desc = font.getmetrics()
    im = Image.new("RGBA", (tw, asc + desc + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4
    for c, cw in zip(text, wds):
        d.text((x, 4), c, font=font, fill=color + (255,))
        x += cw + tracking
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(6))
        col = Image.new("RGBA", im.size, glow + (0,))
        col.putalpha(g.split()[3])
        base = Image.new("RGBA", im.size, (0, 0, 0, 0))
        base.alpha_composite(col)
        base.alpha_composite(im)
        return base
    return im

_txt_cache = {}
def text_sprite(text, font, color, tracking=0, glow=None):
    key = (text, id(font), color, tracking, glow)
    im = _txt_cache.get(key)
    if im is None:
        im = tracked_text(text, font, color, tracking, glow) if tracking else _plain(text, font, color, glow)
        if len(_txt_cache) > 300:
            _txt_cache.clear()
        _txt_cache[key] = im
    return im

def _plain(text, font, color, glow):
    dummy = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    lines = text.split("\n")
    wds = [dummy.textlength(l, font=font) for l in lines]
    asc, desc = font.getmetrics()
    im = Image.new("RGBA", (int(max(wds)) + 16, (asc + desc + 8) * len(lines)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((8, i * (asc + desc + 8) + 2), l, font=font, fill=color + (255,))
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(5))
        col = Image.new("RGBA", im.size, glow + (0,))
        col.putalpha(g.split()[3])
        base = Image.new("RGBA", im.size, (0, 0, 0, 0))
        base.alpha_composite(col)
        base.alpha_composite(im)
        return base
    return im

def wrap_lines(text, font, maxw):
    dummy = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if dummy.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines

def glass_panel(w_, h_, rad=30, fill=(13, 36, 60, 165), border=AQUA, ba=95, top_light=True):
    im = Image.new("RGBA", (w_ + 8, h_ + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=rad, fill=fill)
    d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=rad, outline=border + (ba,), width=3)
    if top_light:
        d.rounded_rectangle([4, 4, 4 + w_, 4 + 26], radius=rad, fill=(73, 217, 207, 14))
    # corner ticks
    for (cx_, cy_, sx_, sy_) in ((10, 10, 1, 1), (4 + w_ - 10, 10, -1, 1),
                                 (10, 4 + h_ - 10, 1, -1), (4 + w_ - 10, 4 + h_ - 10, -1, -1)):
        d.line([cx_, cy_, cx_ + sx_ * 18, cy_], fill=AQUA + (150,), width=3)
        d.line([cx_, cy_, cx_, cy_ + sy_ * 18], fill=AQUA + (150,), width=3)
    return im

def paste_sc(frame, spr, cx_, cy_, scale=1.0, alpha=255, scene_scale=1.0,
             scene_c=(CX, 800), scene_alpha=1.0):
    """paste sprite centred at (cx_,cy_) with per-sprite alpha and scene transform"""
    s = scale * scene_scale
    a = int(alpha * scene_alpha)
    if a <= 2 or s <= 0.01:
        return
    if abs(s - 1.0) > 0.004:
        nw, nh = max(1, int(spr.width * s)), max(1, int(spr.height * s))
        spr2 = spr.resize((nw, nh), Image.BILINEAR)
    else:
        spr2 = spr
    spr2 = spr2 if a >= 250 else _fade(spr2, a)
    px, py = scene_c[0] + (cx_ - scene_c[0]) * scene_scale - spr2.width / 2, \
             scene_c[1] + (cy_ - scene_c[1]) * scene_scale - spr2.height / 2
    frame.alpha_composite(spr2, (int(px), int(py)))

def load_logo():
    lg = Image.open("assets/logo_rgba.png").convert("RGBA")
    return lg

LOGO = load_logo()
WATERMARK = LOGO.copy()
WATERMARK.thumbnail((150, 74), Image.LANCZOS)
wm_a = WATERMARK.split()[3].point(lambda p: int(p * 0.42))
WATERMARK.putalpha(wm_a)

LOGO_GLOW = None
def logo_with_glow(scale_h):
    global LOGO_GLOW
    lg = LOGO.copy()
    lh = scale_h
    lw = int(lg.width * lh / lg.height)
    lg = lg.resize((lw, lh), Image.LANCZOS)
    g = lg.filter(ImageFilter.GaussianBlur(14))
    tint = Image.new("RGBA", lg.size, (73, 217, 207, 0))
    tint.putalpha(g.split()[3])
    out = Image.new("RGBA", (lg.width + 120, lg.height + 120), (0, 0, 0, 0))
    out.alpha_composite(tint, (60, 60))
    out.alpha_composite(tint, (60, 60))
    out.alpha_composite(lg, (60, 60))
    return out

# ---------------- illustrations ----------------
ILL = {i: Image.open(f"assets/ill_q{i}.png").convert("RGBA") for i in range(1, 6)}
for i in ILL:
    ILL[i].thumbnail((700, 380), Image.LANCZOS)

ICON = {}
for q in range(1, 6):
    for c in "abcd":
        ic = Image.open(f"assets/icon_q{q}_{c}.png").convert("RGBA")
        ic.thumbnail((52, 52), Image.LANCZOS)
        ICON[(q, c)] = ic

CHECK = None
def build_check():
    im = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, 92, 92], fill=(6, 40, 44, 255), outline=ICE + (255,), width=4)
    d.line([(26, 50), (42, 66), (70, 32)], fill=ICE + (255,), width=9, joint="curve")
    return im
CHECK = build_check()

# option card sprites (cached per state)
_card_cache = {}
def option_card(qn, k, state):
    key = (qn, k, state)
    im = _card_cache.get(key)
    if im is not None:
        return im
    w_, h_ = CW, 86
    im = Image.new("RGBA", (w_ + 8, h_ + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if state == "correct":
        d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=24, fill=(20, 96, 104, 235))
        d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=24, outline=AQUA + (255,), width=4)
        d.rounded_rectangle([4, 4, 4 + w_, 4 + 30], radius=24, fill=(120, 240, 230, 26))
    elif state == "hint":
        d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=24, fill=(16, 44, 72, 205))
        d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=24, outline=(120, 190, 205, 70), width=2)
    else:
        d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=24, fill=(13, 36, 60, 175))
        d.rounded_rectangle([4, 4, 4 + w_, 4 + h_], radius=24, outline=AQUA + (80,), width=2)
    # letter chip
    chx, chy = 30, 4 + h_ // 2
    ch_col = TEAL_HI if state == "correct" else TEAL
    d.rounded_rectangle([chx - 26, chy - 26, chx + 26, chy + 26], radius=16,
                        fill=ch_col + (235,) if state == "correct" else (16, 45, 74, 235),
                        outline=AQUA + ((200,) if state == "correct" else (110,)), width=2)
    f = F_LET
    d.text((chx, chy - 2), "ABCD"[k], font=f, fill=ICE + (255,), anchor="mm")
    # icon
    icon = ICON.get((qn, "abcd"[k]))
    if icon is not None:
        im.alpha_composite(icon, (78, 4 + h_ // 2 - icon.height // 2))
    tx = 150
    col = ICE
    d.text((tx, chy - 2), CONTENT["opts"][qn - 1][k], font=F_OPT, fill=col + (255,), anchor="lm")
    if len(_card_cache) > 60:
        _card_cache.clear()
    _card_cache[key] = im
    return im

def light_sweep(w_, h_):
    im = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(w_):
        a = int(120 * math.exp(-((i - w_ * 0.5) / (w_ * 0.16)) ** 2))
        d.line([i, 0, i, h_], fill=(190, 255, 250, a))
    return im

# countdown number sprites
CNT = {n: text_sprite(str(n), F_COUNT, ICE, glow=AQUA) for n in (1, 2, 3)}

# particles
PART_RNG = np.random.default_rng(7)
PARTS = [(PART_RNG.uniform(0, W), PART_RNG.uniform(SAFE_TOP, SAFE_BOT),
          PART_RNG.uniform(0, 6.28), PART_RNG.uniform(0.4, 1.0)) for _ in range(26)]
PART_GLOW = [glow_sprite(r, AQUA, 120) for r in (5, 8, 12)]

def drift_particles(frame, t):
    for (x0, y0, ph, sp) in PARTS:
        x = (x0 + 14 * math.sin(t * 0.22 * sp + ph)) % W
        y = y0 + 10 * math.sin(t * 0.31 * sp + ph * 1.7)
        r = PART_GLOW[int(ph * 3) % 3]
        a = 55 + 45 * math.sin(t * 0.9 * sp + ph)
        if a <= 4:
            continue
        frame.alpha_composite(_fade(r, int(a)), (int(x - r.width / 2), int(y - r.height / 2)))

def transition_particles(frame, t, p, mode, seed):
    rng = np.random.default_rng(seed)
    n_ = 46
    for i in range(n_):
        x0 = rng.uniform(90, W - 90)
        y0 = rng.uniform(SAFE_TOP + 10, SAFE_BOT - 10)
        if mode == "out":      # scene dissolves: elements rush to centre, shrink
            e = out_cubic(p)
            x = x0 + (CX - x0) * e
            y = y0 + (800 - y0) * e
            a = int(200 * (1 - e * 0.85))
            s = 1.0 - 0.6 * e
        else:                  # next scene condenses from particles
            e = out_cubic(p)
            x = CX + (x0 - CX) * e
            y = 800 + (y0 - 800) * e
            a = int(200 * (1 - (1 - e) * 0.9))
            s = 0.4 + 0.6 * e
        r = PART_GLOW[i % 3]
        spr = r if s >= 0.95 else r.resize((max(2, int(r.width * s)),) * 2, Image.BILINEAR)
        frame.alpha_composite(_fade(spr, a), (int(x - spr.width / 2), int(y - spr.height / 2)))

def full_sweep(frame, t, start, dur=0.55):
    p = (t - start) / dur
    if not 0 <= p <= 1:
        return
    x = int(-300 + p * (W + 600))
    band = light_sweep(260, H)
    frame.alpha_composite(_fade(band, 70), (x - 130, 0))

# ---------------- question scene ----------------
IMG_PANEL = glass_panel(760, 430, rad=30)
EXPL_PANEL = glass_panel(900, 300, rad=26)
PROG_CHIP = glass_panel(210, 56, rad=16, fill=(13, 36, 60, 190), ba=70, top_light=False)
IMG_SLOT_Y = 725          # centre of image panel
OPT_Y0 = 958              # top of first option card
OPT_H = 98                # pitch

def scene_window(i):
    t0 = QS[i]["title"] - 0.7
    t1 = QS[i + 1]["title"] - 0.75 if i < 4 else OUTRO["start"] + 0.15
    return t0, t1

def render_question(frame, i, t):
    q = QS[i]
    t0, t1 = scene_window(i)
    # scene-level transform (depth zoom in/out)
    tin = clamp((t - t0) / 0.9)
    tout = clamp((t - (t1 - 0.7)) / 0.7)
    sc_scale = (1.32 - 0.32 * out_cubic(tin)) * (1 + 0.24 * in_out(tout))
    sc_alpha = out_cubic(tin) * (1 - in_out(tout))
    sc_c = (CX, 806)
    if sc_alpha <= 0.01:
        return

    # ---- progress chip ----
    pa = clamp((t - t0) / 0.5)
    paste_sc(frame, PROG_CHIP, CX - CW // 2 + 105, 322, scale=0.9 + 0.1 * out_back(pa),
             alpha=255 * pa, scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
    prog = text_sprite(f"0{i+1} / 05", F_PROG, ICE)
    paste_sc(frame, prog, CX - CW // 2 + 105, 322, alpha=255 * pa,
             scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
    barw = 560
    bx = CX - CW // 2 + 240
    d = ImageDraw.Draw(frame)
    x1 = bx + (bx - CX) * sc_scale
    y1 = 322 + (322 - sc_c[1]) * sc_scale
    fill = barw * (i + clamp((t - q["title"]) / max(0.4, (t1 - q["title"])))) / 5
    d.rounded_rectangle([x1, y1 - 3, x1 + barw * sc_scale, y1 + 3], radius=3,
                        fill=(73, 217, 207, int(60 * pa * sc_alpha)))
    d.rounded_rectangle([x1, y1 - 3, x1 + fill * sc_scale, y1 + 3], radius=3,
                        fill=(73, 217, 207, int(200 * pa * sc_alpha)))

    # ---- watermark (non-essential branding) ----
    wm = WATERMARK if sc_alpha >= 250 else _fade(WATERMARK, int(255 * sc_alpha))
    frame.alpha_composite(wm, (W - MX - wm.width, 118))

    # ---- question text ----
    lines = wrap_lines(CONTENT["titles"][i], F_Q, CW - 60)
    tsp = text_sprite("\n".join(lines), F_Q, ICE, glow=(22, 125, 145))
    qa = clamp((t - q["title"] + 0.35) / 0.6)
    paste_sc(frame, tsp, CX, 400, alpha=255 * qa,
             scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)

    # ---- image panel / countdown / explanation slot ----
    img_a = clamp((t - (q["title"] + 0.15)) / 0.7) * (1 - clamp((t - (q["cd"] - 0.25)) / 0.4))
    push = 1.0 + 0.13 * (1 - out_cubic(clamp((t - (q["title"] + 0.15)) / 1.3)))
    zoom = 1.0 + 0.05 * clamp((t - q["title"]) / max(1e-3, (q["cd"] - q["title"])))
    paste_sc(frame, IMG_PANEL, CX, IMG_SLOT_Y, alpha=255 * clamp((t - t0) / 0.6),
             scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
    ill = ILL[i + 1]
    iw = int(ill.width * push * zoom)
    ih = int(ill.height * push * zoom)
    ills = ill.resize((iw, ih), Image.BILINEAR) if abs(push * zoom - 1) > 0.003 else ill
    paste_sc(frame, ills, CX, IMG_SLOT_Y, alpha=255 * img_a,
             scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)

    # countdown
    if q["cd"] - 0.2 <= t <= q["cd"] + 3.2:
        n_ = 3 - int(t - q["cd"])
        p = (t - q["cd"]) % 1.0
        if n_ >= 1:
            num = CNT[n_]
            pulse = 0.9 + 0.14 * out_cubic(min(1.0, p * 3.2)) - 0.06 * p
            na = clamp(p * 6) * (1 - clamp((p - 0.86) / 0.14))
            paste_sc(frame, num, CX, IMG_SLOT_Y, scale=pulse, alpha=255 * na,
                     scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
            d2 = ImageDraw.Draw(frame)
            cx_ = CX + (CX - sc_c[0]) * sc_scale
            cy_ = IMG_SLOT_Y + (IMG_SLOT_Y - sc_c[1]) * sc_scale
            r_ = 250 * sc_scale * (1 + 0.03 * math.sin(t * 6))
            col = AQUA + (int(170 * na * sc_alpha),)
            d2.arc([cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_], -90, -90 + 360 * (1 - p),
                   fill=col, width=6)
            r2_ = r_ + 26
            d2.arc([cx_ - r2_, cy_ - r2_, cx_ + r2_, cy_ + r2_], -90, -90 + 360 * (1 - p) * 0.5,
                   fill=(73, 217, 207, int(70 * na * sc_alpha)), width=3)

    # explanation panel
    ea = clamp((t - (q["expl"] - 0.25)) / 0.6) * (1 - tout * 0.0)
    if ea > 0:
        ey = IMG_SLOT_Y + 34 * (1 - out_cubic(ea))
        paste_sc(frame, EXPL_PANEL, CX, ey, alpha=255 * ea,
                 scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
        elines = wrap_lines(CONTENT["expl"][i], F_EXPL, CW - 150)
        esp = text_sprite("\n".join(elines), F_EXPL, ICE)
        paste_sc(frame, esp, CX + 30, ey, alpha=255 * ea,
                 scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
        d3 = ImageDraw.Draw(frame)
        ex0 = CX - CW // 2 + 40 + (CX - sc_c[0]) * 0  # accent bar (inside panel coords)
        bx0 = CX + (-CW // 2 + 40 - 0) * sc_scale
        by0 = ey + (-110) * sc_scale
        by1 = ey + (110) * sc_scale
        d3.rounded_rectangle([bx0, by0, bx0 + 6 * sc_scale, by1], radius=3,
                             fill=(73, 217, 207, int(220 * ea * sc_alpha)))

    # ---- options ----
    rev_p = clamp((t - q["rev"]) / 0.45)
    for k in range(4):
        oa = clamp((t - q["opts"][k]) / 0.5)
        if oa <= 0:
            continue
        correct = (k == CONTENT["correct"][i])
        y = OPT_Y0 + k * OPT_H + OPT_H // 2 - 8
        card = option_card(i + 1, k, "correct" if correct and rev_p > 0 else "base")
        if correct and 0 < rev_p:
            card = option_card(i + 1, k, "correct")
        pop = 0.86 + 0.14 * out_back(oa)
        a = 255 * oa
        if not correct and rev_p > 0:
            a *= 1 - 0.62 * out_cubic(rev_p)
        paste_sc(frame, card, CX, y, scale=pop, alpha=a,
                 scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
        # light sweep on correct
        if correct and 0 < rev_p <= 1.4:
            sw = light_sweep(220, 90)
            sx = CX - CW // 2 + int(((rev_p - 0.1) / 0.9) * (CW + 240)) - 110
            paste_sc(frame, sw, sx, y, alpha=170 * clamp(1.6 - rev_p),
                     scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)
        # check icon
        if correct and rev_p > 0.25:
            ca = clamp((t - (q["rev"] + 0.25)) / 0.35)
            paste_sc(frame, CHECK, W - MX - 70, y, scale=0.5 + 0.5 * out_back(ca),
                     alpha=255 * ca, scene_scale=sc_scale, scene_c=sc_c, scene_alpha=sc_alpha)

    # transition particles
    if tout > 0:
        transition_particles(frame, t, tout, "out", seed=100 + i)
    tin2 = clamp((t - t0) / 0.55)
    if tin2 < 1 and i > 0:
        transition_particles(frame, t, tin2, "in", seed=200 + i)

# ---------------- intro ----------------
INTRO_T = TL["intro"]

def render_intro(frame, t):
    # holographic structure in the distance (rotating rings + cross)
    p = clamp(t / 2.4)
    cy = 806
    d = ImageDraw.Draw(frame)
    for k in range(3):
        r_ = 120 + k * 90 + 70 * (1 - p)
        a_ = int(60 * p * (1 - 0.25 * k))
        ph = t * (0.5 + 0.12 * k)
        d.arc([CX - r_, cy - r_, CX + r_, cy + r_], ph * 40 % 360, ph * 40 % 360 + 120,
              fill=AQUA + (a_,), width=2)
        d.arc([CX - r_, cy - r_, CX + r_, cy + r_], ph * 40 % 360 + 180, ph * 40 % 360 + 260,
              fill=AQUA + (int(a_ * 0.6),), width=2)
    # energy wave after logo lands
    if t > 3.35:
        wp = (t - 3.35) / 0.9
        if wp <= 1:
            r_ = 40 + 560 * out_cubic(wp)
            d.ellipse([CX - r_, cy - r_ * 0.62, CX + r_, cy + r_ * 0.62],
                      outline=AQUA + (int(150 * (1 - wp)),), width=3)

    # logo approach
    la = clamp((t - INTRO_T["logo_in"]) / 0.5)
    if la > 0:
        lp = clamp((t - INTRO_T["logo_in"]) / (INTRO_T["logo_full"] - INTRO_T["logo_in"]))
        e = out_cubic(lp)
        scl = 0.22 + 0.78 * e
        lg = logo_with_glow(int(300 * scl))
        aa = int(255 * la * (1 - clamp((t - (INTRO_T["end"] + 0.1)) / 0.55)))
        y_logo = 700 - 60 * (1 - e)
        paste_sc(frame, lg, CX, y_logo, scale=1.0, alpha=aa,
                 scene_scale=1.0 + 0.16 * clamp((t - INTRO_T["end"] + 0.2) / 0.6),
                 scene_c=(CX, cy))

    # HUD title
    ta = clamp((t - INTRO_T["title"]) / 0.7)
    if ta > 0:
        tsp = tracked_text(INTRO_TITLE, F_INTRO, ICE, tracking=4, glow=TEAL)
        # split into two lines if too wide
        if tsp.width > CW:
            half = len(INTRO_TITLE) // 2
            cut = INTRO_TITLE.rfind(" ", 0, half + 6)
            tsp = tracked_text(INTRO_TITLE[:cut] + "\n" + INTRO_TITLE[cut + 1:], F_INTRO,
                               ICE, tracking=4, glow=TEAL)
        paste_sc(frame, tsp, CX, 1120, scale=0.9 + 0.1 * out_back(ta), alpha=255 * ta,
                 scene_scale=1.0 + 0.16 * clamp((t - INTRO_T["end"] + 0.2) / 0.6),
                 scene_c=(CX, cy))
        ub = clamp((t - INTRO_T["title"] - 0.4) / 0.5)
        if ub > 0:
            bw = int(560 * out_cubic(ub))
            d2 = ImageDraw.Draw(frame)
            yu = 1225
            d2.rounded_rectangle([CX - bw // 2, yu, CX + bw // 2, yu + 5], radius=2,
                                 fill=AQUA + (int(220 * ub),))
        # small "MEDMIND DAILY · EMERGENCY PROTOCOL" chip above title
        chip = tracked_text("EMERGENCY PROTOCOL 05", F_TAG, DIM, tracking=5)
        paste_sc(frame, chip, CX, 1020, alpha=200 * ta,
                 scene_scale=1.0 + 0.16 * clamp((t - INTRO_T["end"] + 0.2) / 0.6),
                 scene_c=(CX, cy))
    if t > INTRO_T["end"] - 0.2:
        transition_particles(frame, t, clamp((t - (INTRO_T["end"] - 0.15)) / 0.75), "in", seed=300)

# ---------------- outro ----------------
def render_outro(frame, t):
    t0 = OUTRO["start"]
    # particles gather to centre then release into logo
    if t < t0 + 1.0:
        transition_particles(frame, t, clamp((t - t0) / 1.0), "out", seed=900)
    # camera pull-away handled by cam_speed; soft glow bloom behind logo
    la = clamp((t - (t0 + 1.1)) / 0.8)
    if la > 0:
        e = out_back(la)
        lg = logo_with_glow(int(330 * (0.86 + 0.14 * e)))
        bloom = glow_sprite(300, TEAL, 60)
        paste_sc(frame, bloom, CX, 700, alpha=170 * la)
        paste_sc(frame, lg, CX, 700, scale=1.0, alpha=255 * la)
    lines = [(OUT_LINES[0], F_OUT1, OUTRO["line1"], 1020),
             (OUT_LINES[1], F_OUT2, OUTRO["line2"], 1118),
             (OUT_LINES[2], F_OUT2, OUTRO["line3"], 1204)]
    for txt, fnt, ts, y in lines:
        a = clamp((t - ts) / 0.55)
        if a <= 0:
            continue
        spr = tracked_text(txt, fnt, ICE, tracking=3, glow=TEAL)
        if spr.width > CW:
            spr = _plain("\n".join(wrap_lines(txt, fnt, CW - 40)), fnt, ICE, TEAL)
        paste_sc(frame, spr, CX, y, scale=0.92 + 0.08 * out_back(a), alpha=255 * a)
    da = clamp((t - OUTRO["disclaimer"]) / 0.6)
    if da > 0:
        ds = _plain(DISCLAIMER, F_DISC, DIM, None)
        paste_sc(frame, ds, CX, 1288, alpha=210 * da)
    if t > OUTRO["end"] - 3.6:
        transition_particles(frame, t, clamp((t - (OUTRO["end"] - 3.4)) / 2.2), "in", seed=950)

# ---------------- frame loop ----------------
def render_frame(fi):
    t = fi / FPS
    frame = BG.copy()
    # global fades
    g_in = clamp(t / 0.9)
    g_out = 1 - clamp((t - (DUR - 2.6)) / 2.4)
    ga = g_in * g_out
    frame.alpha_composite(_fade(BEAMS, int(150 + 40 * math.sin(t * 0.5))))
    frame.alpha_composite(GRID)
    draw_stars(frame, fi, alpha_scale=ga)
    drift_particles(frame, t)
    frame.alpha_composite(_fade(GRID, 60))

    if t < INTRO_T["end"] + 0.75:
        render_intro(frame, t)
    if OUTRO["start"] - 0.1 <= t:
        render_outro(frame, t)
    else:
        for i in range(5):
            t0, t1 = scene_window(i)
            if t0 - 0.2 <= t <= t1:
                render_question(frame, i, t)
                break
    full_sweep(frame, t, OUTRO["start"], 0.6)
    if ga < 0.999:
        black = Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - ga))))
        frame.alpha_composite(black)
    return frame.convert("RGB")

def main():
    if "--qc" in sys.argv:
        # contact sheet
        picks = []
        for i in range(5):
            q = QS[i]
            picks += [q["title"] - 0.35, q["title"] + 1.2, q["opts"][2] + 0.4,
                      q["cd"] + 1.5, q["rev"] + 0.7, q["expl"] + 1.4]
        picks += [0.6, 2.0, 3.0, 4.4, OUTRO["start"] + 0.5, OUTRO["line1"] + 0.6,
                  OUTRO["line3"] + 0.8, OUTRO["end"] - 3.0, OUTRO["end"] - 1.0]
        cols, rows = 6, 8
        th_w, th_h = 240, 427
        sheet = Image.new("RGB", (cols * th_w, rows * th_h), (0, 0, 0))
        for idx, ts in enumerate(sorted(picks)):
            fi = min(N - 1, max(0, int(ts * FPS)))
            fr = render_frame(fi).resize((th_w, th_h))
            sheet.paste(fr, ((idx % cols) * th_w, (idx // cols) * th_h))
        sheet.save("qc_sheet.jpg", quality=88)
        print("qc_sheet.jpg written")
        return

    os.makedirs("frames", exist_ok=True)
    cmd = [FF, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "final_mix.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
           "MedMind_Daily_Episode_05.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import time
    t_start = time.time()
    for fi in range(N):
        proc.stdin.write(render_frame(fi).tobytes())
        if fi % 300 == 0:
            print(f"frame {fi}/{N}  ({time.time()-t_start:.0f}s)", flush=True)
    proc.stdin.close()
    proc.wait()
    print("done", proc.returncode)

if __name__ == "__main__":
    main()
