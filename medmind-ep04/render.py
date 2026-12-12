import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
TL = json.load(open("timeline.json"))
DUR = TL["dur"]
N = int(DUR * FPS)

BG = (247, 251, 251)
NAVY = (0, 68, 102)
TEAL = (10, 171, 160)
TEAL_SOFT = (230, 246, 245)
WHITE = (255, 255, 255)
INK_SOFT = (90, 116, 133)

SAFE_TOP = int(0.14 * H)      # 268
SAFE_BOT = H - int(0.30 * H)  # 1344
MX = 90
CW = W - 2 * MX               # 900 content width

FDIR = "fonts/"
def F(name, sz):
    return ImageFont.truetype(FDIR + f"Poppins-{name}.ttf", sz)

F_Q     = F("Bold", 42)
F_OPT   = F("SemiBold", 34)
F_PROG  = F("Bold", 30)
F_LET   = F("Bold", 31)
F_EXPL  = F("Medium", 29)
F_COUNT = F("ExtraBold", 150)
F_CDBIG = F("ExtraBold", 230)
F_INTRO = F("ExtraBold", 92)
F_CHIP  = F("SemiBold", 30)
F_OUT1  = F("Bold", 52)
F_OUT2  = F("SemiBold", 44)
F_DISC  = F("Regular", 25)

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

def in_out(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def out_back(x, s=1.70158):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2

# ---------------- sprite helpers ----------------
def soft_shadow(w_, h_, rad, blur=22, alpha=60, dy=10):
    im = Image.new("RGBA", (w_ + blur * 4, h_ + blur * 4 + dy), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([blur * 2, blur * 2 + dy, blur * 2 + w_, blur * 2 + dy + h_],
                        radius=rad, fill=(30, 60, 80, alpha))
    return im.filter(ImageFilter.GaussianBlur(blur))

def card_sprite(w_, h_, rad, fill=WHITE, shadow=True, outline=None, ow=2):
    m = 44 if shadow else 0
    spr = Image.new("RGBA", (w_ + 2 * m, h_ + 2 * m), (0, 0, 0, 0))
    if shadow:
        sh = soft_shadow(w_, h_, rad)
        spr.alpha_composite(sh, (m - 44, m - 44))
    d = ImageDraw.Draw(spr)
    d.rounded_rectangle([m, m, m + w_, m + h_], radius=rad, fill=fill, outline=outline, width=ow)
    return spr, m

def wrap(text, fnt, maxw):
    words = text.split()
    lines, cur = [], ""
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d0.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines

def text_block(text, fnt, fill, maxw, align="center", lh_mult=1.28):
    lines = wrap(text, fnt, maxw)
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    ws = [d0.textlength(l, font=fnt) for l in lines]
    lh = int(fnt.size * lh_mult)
    tw = int(max(ws)) + 8
    th = lh * len(lines) + 8
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 4
    for l, lw_ in zip(lines, ws):
        x = (tw - lw_) / 2 if align == "center" else 0
        d.text((x, y), l, font=fnt, fill=fill)
        y += lh
    return im

def paste(dst, spr, xy, alpha=1.0, scale=1.0, anchor="center"):
    if alpha <= 0.004:
        return
    if scale != 1.0:
        nw, nh = max(1, int(spr.width * scale)), max(1, int(spr.height * scale))
        spr = spr.resize((nw, nh), Image.BILINEAR)
    if alpha < 0.995:
        spr = spr.copy()
        a = spr.getchannel("A").point(lambda v: int(v * alpha))
        spr.putalpha(a)
    x, y = xy
    if anchor == "center":
        x -= spr.width // 2
        y -= spr.height // 2
    elif anchor == "top":
        x -= spr.width // 2
    dst.paste(spr, (int(x), int(y)), spr)

def round_crop(im, rad, size):
    im = im.resize(size, Image.LANCZOS).convert("RGB")
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0], size[1]], radius=rad, fill=255)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out

def fit_cover(im, size):
    sw, sh = im.size
    tw, th = size
    sc = max(tw / sw, th / sh)
    nw, nh = int(sw * sc + 0.5), int(sh * sc + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return im.crop((x0, y0, x0 + tw, y0 + th))

def check_mark(size=54, color=WHITE, lw=12):
    s = size * 2
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p1 = (s * 0.20, s * 0.52)
    p2 = (s * 0.42, s * 0.74)
    p3 = (s * 0.82, s * 0.28)
    d.line([p1, p2], fill=color, width=lw * 2)
    d.line([p2, p3], fill=color, width=lw * 2)
    for p in (p1, p2, p3):
        r = lw
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color)
    return im.resize((size, size), Image.LANCZOS)

# ---------------- background ----------------
def make_shape_sprites():
    sprs = []
    c1 = Image.new("RGBA", (560, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(c1)
    d.ellipse([20, 20, 540, 540], outline=TEAL + (26,), width=10)
    sprs.append(("ring", c1))
    c2 = Image.new("RGBA", (360, 360), (0, 0, 0, 0))
    d = ImageDraw.Draw(c2)
    d.ellipse([30, 30, 330, 330], fill=(10, 171, 160, 14))
    sprs.append(("blob", c2))
    c3 = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(c3)
    d.rounded_rectangle([30, 95, 210, 145], radius=25, fill=(0, 68, 102, 15))
    sprs.append(("pill", c3))
    c4 = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(c4)
    d.line([(100, 40), (100, 160)], fill=(0, 68, 102, 18), width=14)
    d.line([(40, 100), (160, 100)], fill=(0, 68, 102, 18), width=14)
    sprs.append(("cross", c4))
    return sprs

SHAPES = make_shape_sprites()
SHAPE_BASE = [  # (sprite, base x, y, drift amp, speed, phase)
    (0, 820, 120, 26, 0.021, 0.0),
    (1, -60, 1450, 32, 0.016, 1.7),
    (2, 700, 1700, 24, 0.019, 3.1),
    (3, 130, 620, 20, 0.023, 4.2),
    (1, 760, 760, 30, 0.014, 2.4),
    (2, 60, 1040, 22, 0.017, 5.0),
    (3, 880, 1180, 26, 0.020, 1.1),
]

def draw_bg(frame, t):
    frame.paste(Image.new("RGB", (W, H), BG), (0, 0))
    for idx, bx, by, amp, spd, ph in SHAPE_BASE:
        spr = SHAPES[idx][1]
        x = bx + amp * math.sin(t * spd * 2 * math.pi + ph)
        y = by + amp * 0.6 * math.cos(t * spd * 1.7 * math.pi + ph * 1.3)
        frame.paste(spr, (int(x), int(y)), spr)

# ---------------- static assets ----------------
LOGO_ICON = Image.open("assets/logo_icon.png").convert("RGBA")
LOGO_FULL = Image.open("assets/logo_crop.png").convert("RGBA")

def watermark():
    ic = LOGO_ICON.copy()
    h_ = 56
    w_ = int(ic.width * h_ / ic.height)
    ic = ic.resize((w_, h_), Image.LANCZOS)
    a = ic.getchannel("A").point(lambda v: int(v * 0.6))
    ic.putalpha(a)
    return ic
WM = watermark()

# ---------------- question data ----------------
QDATA = [
    dict(n=1, prog="1/5",
         q="What is the longest bone in the human body?",
         opts=["Humerus", "Femur", "Tibia", "Fibula"], correct=1,
         img="assets/gen_q1_main.png", img_rev="assets/gen_q1_reveal.png",
         expl="The thigh bone is your longest bone.",
         icons=[f"assets/icon_q1_{c}.png" for c in "abcd"]),
    dict(n=2, prog="2/5",
         q="You think someone broke their arm. What should you do?",
         opts=["Pull it straight", "Massage it", "Keep it still", "Move it to test"], correct=2,
         img="assets/gen_q2_main.png", img_rev=None,
         expl="Keep it still and supported. Get medical care.",
         icons=[f"assets/icon_q2_{c}.png" for c in "abcd"]),
    dict(n=3, prog="3/5",
         q="A child's bone bends and cracks on one side. What is it?",
         opts=["Greenstick", "Shattered", "Spiral", "Compression"], correct=0,
         img="assets/gen_q3_main.png", img_rev="assets/gen_q3_reveal.png",
         expl="Children's bones are more flexible.",
         icons=[f"assets/icon_q3_{c}.png" for c in "abcd"]),
    dict(n=4, prog="4/5",
         q="After a fall, she can't stand. One leg looks shorter and turned outward. Most likely?",
         opts=["Sprained ankle", "Knee ligament tear", "Muscle cramp", "Broken hip"], correct=3,
         img="assets/gen_q4_main.png", img_rev=None,
         expl="Don't stand her up. Call 911.",
         icons=[f"assets/icon_q4_{c}.png" for c in "abcd"]),
    dict(n=5, prog="5/5",
         q="Pain near the thumb after a fall, but the first X-ray looks normal. Which bone could be broken?",
         opts=["Collarbone", "Scaphoid", "Elbow bone (ulna)", "Upper arm bone"], correct=1,
         img="assets/gen_q5_main.png", img_rev="assets/gen_q5_reveal.png",
         expl="Scaphoid breaks can hide at first. Follow up.",
         icons=[f"assets/icon_q5_{c}.png" for c in "abcd"]),
]

# ---------------- layout constants ----------------
Y_PILL   = 272
PILL_H   = 46
Y_QCARD  = 330
QCARD_H  = 196
Y_ILLU   = 538
ILLU_H   = 340
Y_OPT    = 892
OPT_H    = 80
OPT_GAP  = 12
Y_EXPL   = 1264
EXPL_H   = 80

# ---------------- sprite pre-render ----------------
def build_pill(prog):
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    tw = int(d0.textlength(prog, font=F_PROG))
    w_ = tw + 64
    spr, m = card_sprite(w_, PILL_H, PILL_H // 2, fill=NAVY)
    d = ImageDraw.Draw(spr)
    d.ellipse([m + 14, m + 13, m + 26, m + 25], fill=TEAL)
    d.text((m + 36, m + (PILL_H - F_PROG.size * 1.18) / 2), prog, font=F_PROG, fill=WHITE)
    return spr

def build_qcard(text):
    spr, m = card_sprite(CW, QCARD_H, 34, fill=NAVY)
    tb = text_block(text, F_Q, WHITE, CW - 96)
    spr.alpha_composite(tb, (m + int((CW - tb.width) / 2), m + int((QCARD_H - tb.height) / 2)))
    return spr

def build_illu(path):
    im = Image.open(path).convert("RGB")
    spr, m = card_sprite(CW, ILLU_H, 30)
    iw, ih = CW - 48, ILLU_H - 40
    sc = min(iw / im.width, ih / im.height)
    nw, nh = int(im.width * sc), int(im.height * sc)
    face = im.resize((nw, nh), Image.LANCZOS)
    face = round_crop(face, 22, (nw, nh))
    spr.alpha_composite(face, (m + (CW - nw) // 2, m + (ILLU_H - nh) // 2))
    return spr

def build_option_card(text, icon_path, correct=False):
    spr, m = card_sprite(CW, OPT_H, 26, fill=TEAL if correct else WHITE)
    d = ImageDraw.Draw(spr)
    bx = m + 16
    by = m + (OPT_H - 48) / 2
    if correct:
        d.ellipse([bx, by, bx + 48, by + 48], fill=WHITE)
        d.text((bx + 16, by + 5), text[0], font=F_LET, fill=TEAL)
        txt_col = WHITE
    else:
        d.ellipse([bx, by, bx + 48, by + 48], fill=NAVY)
        d.text((bx + 16, by + 5), text[0], font=F_LET, fill=WHITE)
        txt_col = NAVY
    d.text((bx + 74, m + (OPT_H - F_OPT.size * 1.25) / 2), text, font=F_OPT, fill=txt_col)
    ic = Image.open(icon_path).convert("RGBA")
    ih = 56
    iw = int(ic.width * ih / ic.height)
    ic = ic.resize((iw, ih), Image.LANCZOS)
    if correct:
        r, g, b = ic.split()[0], ic.split()[1], ic.split()[2]
        alpha = ic.getchannel("A")
        white_ic = Image.new("RGBA", ic.size, WHITE + (255,))
        white_ic.putalpha(alpha)
        ic = white_ic
    spr.alpha_composite(ic, (m + CW - 24 - iw, m + int((OPT_H - ih) / 2)))
    return spr

CHECK = check_mark(46)

def build_expl(text):
    spr, m = card_sprite(CW, EXPL_H, 24, fill=WHITE)
    d = ImageDraw.Draw(spr)
    d.rounded_rectangle([m, m, m + 10, m + EXPL_H], radius=5, fill=TEAL)
    tb = text_block(text, F_EXPL, NAVY, CW - 80, align="center", lh_mult=1.22)
    spr.alpha_composite(tb, (m + 24 + int((CW - 48 - tb.width) / 2), m + int((EXPL_H - tb.height) / 2)))
    return spr

class QuestionAssets:
    def __init__(self, q):
        self.q = q
        self.pill = build_pill(q["prog"])
        self.qcard = build_qcard(q["q"])
        self.illu = build_illu(q["img"])
        self.illu_rev = build_illu(q["img_rev"]) if q["img_rev"] else None
        self.opts = [build_option_card(t, ic) for t, ic in zip(q["opts"], q["icons"])]
        self.opt_correct = build_option_card(q["opts"][q["correct"]], q["icons"][q["correct"]], correct=True)
        self.expl = build_expl(q["expl"])

Q_ASSETS = [QuestionAssets(q) for q in QDATA]

# ---------------- countdown ----------------
def draw_countdown(frame, t, cd_start):
    lt = t - cd_start
    if lt < 0 or lt > 3.0:
        return
    num = 3 - int(lt)
    frac = lt - int(lt)
    cx, cy = W // 2, Y_ILLU + ILLU_H // 2
    R = 205
    S = 2 * R + 140
    spr = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cc = S // 2
    # soft radial haze: keeps the video visible behind the number
    haze = Image.new("L", (S, S), 0)
    dh = ImageDraw.Draw(haze)
    for i in range(R + 60, 0, -4):
        a_ = int(120 * (1 - i / (R + 60)) ** 1.6)
        dh.ellipse([cc - i, cc - i, cc + i, cc + i], fill=a_)
    white = Image.new("RGBA", (S, S), WHITE)
    spr.paste(white, (0, 0), haze)
    d = ImageDraw.Draw(spr)
    # ring track + sweeping teal arc
    d.ellipse([cc - R, cc - R, cc + R, cc + R], outline=WHITE + (200,), width=8)
    a1 = -90 + 360 * frac
    d.arc([cc - R + 10, cc - R + 10, cc + R - 10, cc + R - 10], -90, a1, fill=TEAL + (245,), width=18)
    # big floating number with white stroke for legibility
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    fnt = F_CDBIG
    tw = d0.textlength(str(num), font=fnt)
    tx, ty = cc - tw / 2, cc - fnt.size * 0.64
    d.text((tx, ty), str(num), font=fnt, fill=NAVY, stroke_width=12, stroke_fill=WHITE + (255,))
    pop = out_back(clamp(frac / 0.22))
    scale = 0.86 + 0.14 * pop
    fade = 1.0 - out_cubic(clamp((lt - 2.72) / 0.28))
    paste(frame, spr, (cx, cy), alpha=fade, scale=scale)

# ---------------- scene renderers ----------------
def scene_alpha(t, s, e, fin=0.35, fout=0.35):
    a = 1.0
    if t < s + fin:
        a *= out_cubic((t - s) / fin)
    if t > e - fout:
        a *= out_cubic((e - t) / fout)
    return clamp(a)

def render_intro(frame, t):
    e = TL["scenes"]["intro_end"]
    a = scene_alpha(t, 0.0, e, fin=0.4, fout=0.4)
    # logo icon
    if not hasattr(render_intro, "_ic"):
        icon_h = 300
        iw = int(LOGO_ICON.width * icon_h / LOGO_ICON.height)
        render_intro._ic = LOGO_ICON.resize((iw, icon_h), Image.LANCZOS)
    la = out_back(clamp((t - 0.15) / 0.6))
    bob = 6 * math.sin(t * 2.0)
    paste(frame, render_intro._ic, (W // 2, 500 + bob), alpha=a * clamp(la), scale=0.7 + 0.3 * la)
    # chip: 5 QUESTIONS
    ca = out_cubic(clamp((t - 0.75) / 0.45))
    if not hasattr(render_intro, "_chip"):
        d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        tw = int(d0.textlength("5 QUESTIONS", font=F_CHIP))
        chip_w, chip_h = tw + 74, 48
        chip = Image.new("RGBA", (chip_w + 8, chip_h + 8), (0, 0, 0, 0))
        dc = ImageDraw.Draw(chip)
        dc.rounded_rectangle([4, 4, 4 + chip_w, 4 + chip_h], radius=24, fill=NAVY)
        dc.ellipse([22, 4 + 17, 34, 4 + 29], fill=TEAL)
        dc.text((46, 4 + (chip_h - F_CHIP.size * 1.2) / 2), "5 QUESTIONS", font=F_CHIP, fill=WHITE)
        render_intro._chip = chip
    paste(frame, render_intro._chip, (W // 2, 712 + int((1 - ca) * 26)), alpha=a * ca)
    # big title
    ta = out_cubic(clamp((t - 1.05) / 0.55))
    if not hasattr(render_intro, "_txt"):
        render_intro._txt = text_block("Can you score 5/5?", F_INTRO, NAVY, 900)
    tb = render_intro._txt
    ty = 890 + int((1 - ta) * 40)
    paste(frame, tb, (W // 2, ty), alpha=a * ta)
    # teal underline below the text block
    if ta > 0:
        d = ImageDraw.Draw(frame)
        uy = ty + tb.height // 2 + 16
        uw = int(320 * ta)
        d.rounded_rectangle([W // 2 - uw // 2, uy, W // 2 + uw // 2, uy + 10], radius=5, fill=TEAL + (int(230 * a * ta),))

def render_question(frame, qi, t):
    A = Q_ASSETS[qi]
    q = QDATA[qi]
    T = TL["questions"][qi]
    scenes = TL["scenes"]
    s = 4.85 if qi == 0 else scenes["q"][qi - 1]
    e = scenes["q"][qi] if qi < 4 else scenes["outro_start"]
    ga = scene_alpha(t, s, e)
    rev = T["rev"]

    # watermark (quiz scenes only)
    frame.paste(WM, (MX + 2, SAFE_TOP + 12), WM)

    # progress pill
    pa = out_cubic(clamp((t - s - 0.05) / 0.4))
    paste(frame, A.pill, (W // 2, Y_PILL + PILL_H // 2), alpha=ga * pa)

    # question card
    qa = out_cubic(clamp((t - s - 0.1) / 0.5))
    slide = int((1 - qa) * 70)
    paste(frame, A.qcard, (W // 2 + slide, Y_QCARD + QCARD_H // 2), alpha=ga * qa)

    # illustration
    ia = out_cubic(clamp((t - s - 0.22) / 0.5))
    zoom = 1.0 + 0.05 * in_out(clamp((t - s) / max(e - s, 1)))
    if A.illu_rev is not None and t >= rev:
        swap = out_cubic(clamp((t - rev) / 0.5))
        paste(frame, A.illu, (W // 2, Y_ILLU + ILLU_H // 2), alpha=ga * ia * (1 - swap), scale=zoom)
        paste(frame, A.illu_rev, (W // 2, Y_ILLU + ILLU_H // 2), alpha=ga * ia * swap, scale=zoom)
    else:
        paste(frame, A.illu, (W // 2, Y_ILLU + ILLU_H // 2), alpha=ga * ia, scale=zoom)

    # options
    for i in range(4):
        oy = Y_OPT + i * (OPT_H + OPT_GAP) + OPT_H // 2
        ot = T["opts"][i] - 0.05
        oa = out_back(clamp((t - ot) / 0.4))
        if t < ot:
            continue
        if t >= rev:
            if i == q["correct"]:
                pulse = 1.0 + 0.06 * math.sin(clamp((t - rev) / 0.45) * math.pi)
                paste(frame, A.opt_correct, (W // 2, oy), alpha=ga, scale=pulse)
                ck = CHECK
                cks = ck.copy()
                cka = out_cubic(clamp((t - rev - 0.15) / 0.35))
                if cka > 0:
                    paste(frame, cks, (W // 2 + CW // 2 - 47, oy), alpha=ga * cka)
            else:
                fade = 1.0 - 0.68 * out_cubic(clamp((t - rev) / 0.45))
                paste(frame, A.opts[i], (W // 2, oy), alpha=ga * fade)
        else:
            paste(frame, A.opts[i], (W // 2, oy), alpha=ga * clamp(oa), scale=0.75 + 0.25 * oa)

    # explanation
    ea = out_cubic(clamp((t - T["expl"]) / 0.45))
    if ea > 0:
        paste(frame, A.expl, (W // 2, Y_EXPL + EXPL_H // 2 + int((1 - ea) * 34)), alpha=ga * ea)

    # countdown
    draw_countdown(frame, t, T["cd"])

def render_outro(frame, t):
    O = TL["outro"]
    ga = scene_alpha(t, O["start"], O["end"], fin=0.45, fout=0.0)
    fade_all = out_cubic(clamp((O["end"] - t) / 1.2)) if t > O["end"] - 1.2 else 1.0
    ga *= fade_all
    la = out_back(clamp((t - (O["start"] + 0.2)) / 0.7))
    bob = 5 * math.sin(t * 1.8)
    lw_ = 470
    lh_ = int(LOGO_FULL.height * lw_ / LOGO_FULL.width)
    lg = LOGO_FULL.resize((lw_, lh_), Image.LANCZOS)
    paste(frame, lg, (W // 2, 600 + bob), alpha=ga * clamp(la), scale=0.85 + 0.15 * la)
    a1 = out_cubic(clamp((t - O["line1"]) / 0.5))
    if not hasattr(render_outro, "_l1"):
        render_outro._l1 = text_block("How many did you get right? Comment your score!", F_OUT1, NAVY, 860)
    paste(frame, render_outro._l1, (W // 2, 950 + int((1 - a1) * 36)), alpha=ga * a1)
    a2 = out_cubic(clamp((t - O["line2"]) / 0.5))
    if not hasattr(render_outro, "_l2"):
        render_outro._l2 = text_block("Follow Medmind Daily for more quizzes", F_OUT2, TEAL, 860)
    paste(frame, render_outro._l2, (W // 2, 1120 + int((1 - a2) * 30)), alpha=ga * a2)
    a3 = out_cubic(clamp((t - O["disclaimer"]) / 0.5))
    if not hasattr(render_outro, "_l3"):
        render_outro._l3 = text_block("For education only. Not medical advice.", F_DISC, INK_SOFT, 860)
    paste(frame, render_outro._l3, (W // 2, 1300), alpha=ga * a3)

def render_frame(t):
    frame = Image.new("RGB", (W, H), BG)
    draw_bg(frame, t)
    scenes = TL["scenes"]
    if t < scenes["intro_end"]:
        render_intro(frame, t)
    for qi in range(5):
        s = 4.85 if qi == 0 else scenes["q"][qi - 1]
        e = scenes["q"][qi] if qi < 4 else scenes["outro_start"]
        if s <= t < e:
            render_question(frame, qi, t)
    if t >= scenes["outro_start"]:
        render_outro(frame, t)
    return frame

# ---------------- encode ----------------
def ffmpeg_proc():
    ff = os.environ.get("FFMPEG") or "ffmpeg"
    cmd = [ff, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "final_mix.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
           "MedMind_Daily_Episode_04.mp4"]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)

def main():
    lo = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    hi = int(sys.argv[2]) if len(sys.argv) > 2 else N
    if lo == 0 and hi == N:
        p = ffmpeg_proc()
        for i in range(N):
            t = i / FPS
            frame = render_frame(t)
            p.stdin.write(frame.tobytes())
            if i % 300 == 0:
                print(f"frame {i}/{N}", flush=True)
        p.stdin.close()
        p.wait()
        print("video done")
    else:
        for i in range(lo, hi):
            render_frame(i / FPS).save(f"work/frames/f{i:05d}.png")
    # QC sheet
    n_cells = 42
    cols, rows = 6, 7
    cw_, ch_ = 270, 480
    sheet = Image.new("RGB", (cols * cw_, rows * ch_), (30, 30, 30))
    for k in range(n_cells):
        i = int(k * (N - 1) / (n_cells - 1))
        fr = render_frame(i / FPS).resize((cw_, ch_), Image.LANCZOS)
        sheet.paste(fr, ((k % cols) * cw_, (k // cols) * ch_))
    sheet.save("qc_sheet.jpg", quality=88)
    print("qc sheet saved")

if __name__ == "__main__":
    main()
