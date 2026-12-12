import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
DUR = 337.5
N = int(DUR * FPS)
A = "assets/"
NAVY = (8, 22, 41); DEEP = (16, 45, 74); TEAL = (22, 125, 145); AQUA = (73, 217, 207); ICE = (243, 247, 252)
GREEN = (46, 204, 113); RED = (255, 82, 82)

def font_mont(sz): 
    f = ImageFont.truetype("fonts/Montserrat.ttf", sz); f.set_variation_by_name("ExtraBold"); return f
def font_inter(sz, w="Medium"):
    f = ImageFont.truetype("fonts/Inter.ttf", sz); f.set_variation_by_name(w); return f

F_TITLE = font_mont(46); F_BADGE = font_mont(30); F_Q = font_inter(33, "Medium")
F_OPT = font_inter(26, "Medium"); F_BIG = font_mont(88); F_HOOK2 = font_mont(54)
F_RULE = font_mont(42); F_COUNT = font_mont(200); F_TF = font_mont(64)
F_CHIP = font_mont(24); F_EXPL = font_inter(30, "Regular")
F_SCORE = font_mont(62); F_FOLLOW = font_mont(50); F_FOOT = font_inter(25, "Regular")
F_MINI = font_mont(22)

# ---------- geometry helpers ----------
def rr(draw, box, rad, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=rad, fill=fill, outline=outline, width=width)

def wrap_text(text, fnt, maxw, draw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=fnt) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    return lines

def glow_sprite(radius, color, alpha=110):
    s = radius*2
    im = Image.new("RGBA", (s, s), (0,0,0,0))
    d = ImageDraw.Draw(im)
    for i in range(radius, 0, -2):
        a = int(alpha * (1 - i/radius)**2)
        d.ellipse([radius-i, radius-i, radius+i, radius+i], fill=color+(a,))
    return im

def soft_shadow_rounded(w_, h_, rad, blur=18, color=(0,0,0), alpha=140):
    im = Image.new("RGBA", (w_+blur*2, h_+blur*2), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([blur, blur, blur+w_, blur+h_], radius=rad, fill=color+(alpha,))
    return im.filter(ImageFilter.GaussianBlur(blur/2))

def text_sprite(text, fnt, fill, pad=6):
    d0 = ImageDraw.Draw(Image.new("RGB", (8,8)))
    lines = text if isinstance(text, list) else [text]
    ws = [d0.textlength(l, font=fnt) for l in lines]
    w_ = int(max(ws)) + pad*2; h_ = int(len(lines) * (fnt.size + 10)) + pad*2
    im = Image.new("RGBA", (w_, h_), (0,0,0,0))
    d = ImageDraw.Draw(im)
    y = pad
    for l, lw in zip(lines, ws):
        d.text(((w_-lw)/2, y), l, font=fnt, fill=fill)
        y += fnt.size + 10
    return im

# ---------- background ----------
def make_bg():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        f_ = y / H
        r_ = int(NAVY[0] + (DEEP[0]-NAVY[0]) * (0.35*math.sin(f_*3.14)) + f_*4)
        g_ = int(NAVY[1] + (DEEP[1]-NAVY[1]) * (0.35*math.sin(f_*3.14)) + f_*5)
        b_ = int(NAVY[2] + (DEEP[2]-NAVY[2]) * (0.35*math.sin(f_*3.14)) + f_*8)
        d.line([(0, y), (W, y)], fill=(r_, g_, b_))
    # aqua glow top and bottom accents
    ov = Image.new("RGBA", (W, H), (0,0,0,0))
    do = ImageDraw.Draw(ov)
    do.ellipse([-300, -350, W+300, 350], fill=TEAL+(36,))
    do.ellipse([-200, H-400, W+200, H+300], fill=(10, 60, 80, 50))
    ov = ov.filter(ImageFilter.GaussianBlur(120))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    # vignette
    v = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(v)
    dv.ellipse([-W*0.25, -H*0.15, W*1.25, H*1.15], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(200))
    dark = Image.new("RGBA", (W, H), (3, 8, 16, 255))
    im = Image.composite(im, dark, v).convert("RGB")
    return im.convert("RGBA")

BG = make_bg()

# ---------- logo watermark ----------
lg = Image.open("/mnt/vibefs/uploads/df9fc923-4141-4d1f-b82d-34da029ed0b7/y0t4phw4-logo-transparent.png").convert("RGB")
la = np.array(lg).astype(np.int16)
lum = la.mean(axis=2)
alpha = np.clip(255 - lum, 0, 255).astype(np.uint8)
alpha[alpha < 28] = 0
lg_rgba = np.dstack([la.astype(np.uint8), alpha])
WM_SRC = Image.fromarray(lg_rgba, "RGBA")
wm_w = 150; wm_h = int(WM_SRC.height * wm_w / WM_SRC.width)
WM = WM_SRC.resize((wm_w, wm_h), Image.LANCZOS)
WM.putalpha(WM.getchannel("A").point(lambda v: int(v*0.62)))
wm_pos = (W - wm_w - 36, 46)

FULL_LOGO = Image.open("/mnt/vibefs/uploads/df9fc923-4141-4d1f-b82d-34da029ed0b7/ieSHRfqn-logo.jpg").convert("RGB")

# ---------- ECG ----------
def ecg_profile(u):
    """u in [0,1) one cardiac cycle: P bump, QRS spike, T bump."""
    if u < 0.12: return -0.10 * math.sin(math.pi * u/0.12)
    if u < 0.18: return 0.0
    if u < 0.22: return 0.22 * (u-0.18)/0.04
    if u < 0.26: return 0.22 - 1.25*(u-0.22)/0.04
    if u < 0.30: return -1.03 + 1.45*(u-0.26)/0.04
    if u < 0.34: return 0.42 - 0.42*(u-0.30)/0.04
    if u < 0.52: return 0.0
    if u < 0.68: return -0.22 * math.sin(math.pi*(u-0.52)/0.16)
    return 0.0

def draw_ecg(draw, x0, x1, y, amp, phase, step=6, width=3, color=AQUA, glow=None):
    pts = []
    n_ = int((x1-x0)/step)+1
    for i in range(n_):
        x = x0 + i*step
        u = ((x - x0)/(x1-x0) * 2.2 + phase) % 1.0
        pts.append((x, y + ecg_profile(u)*amp))
    if glow:
        draw.line(pts, fill=glcolor, width=width+5)
    draw.line(pts, fill=color, width=width)
    return pts

glcolor = (73, 217, 207, 70)

# ---------- question data ----------
QS = [
 dict(n=1, title="AORTIC DISSECTION", title_ts=22.42, q_ts=25.16,
  qtext="A 62-year-old suddenly develops severe chest pain radiating to the back. His blood pressure is different in each arm. He is hemodynamically stable. What's the best diagnostic imaging test?",
  opts=[("A","Transthoracic echocardiography",38.60),("B","Chest X-ray",41.64),
        ("C","CT angiography of the aorta",43.78),("D","Exercise stress test",47.32)],
  tf=50.14, tf_end=50.58, cd=50.58, rev=56.10, expl_end=68.96, correct=2,
  expl="It rapidly identifies the location and extent of the dissection. Remember, this is a life-threatening vascular emergency.",
  chips=["CT ANGIOGRAPHY","LOCATION + EXTENT","VASCULAR EMERGENCY"],
  img="q1_main.jpg", icons=["q1a_sq.png","q1b_sq.png","q1c_sq.png","q1d_sq.png"], scene=(21.92,69.46)),
 dict(n=2, title="SEVERE ASTHMA", title_ts=69.82, q_ts=72.84,
  qtext="A patient with severe asthma arrives in the emergency department. He can only speak a few words at a time. Now, his chest becomes almost silent on auscultation. What's the most concerning interpretation?",
  opts=[("A","His asthma is improving",86.72),("B","Impending respiratory failure",89.22),
        ("C","Simple anxiety",92.62),("D","Mild bronchospasm",94.94)],
  tf=97.48, tf_end=97.96, cd=97.96, rev=103.56, expl_end=117.64, correct=1,
  expl="A silent chest in a severely distressed patient can indicate critically reduced airflow. This is a medical emergency requiring immediate escalation of treatment.",
  chips=["NORMAL AIRFLOW","VS","CRITICALLY REDUCED AIRFLOW"],
  img="q2_main.jpg", icons=["q2a_sq.png","q2b_sq.png","q2c_sq.png","q2d_sq.png"], scene=(69.46,118.14)),
 dict(n=3, title="UPPER GI BLEEDING", title_ts=118.48, q_ts=121.56,
  qtext="A 58-year-old presents with massive vomiting of blood. His blood pressure is 80 over 50, and his heart rate is 130. What's the immediate priority?",
  opts=[("A","Hemodynamic resuscitation",132.38),("B","Urgent outpatient endoscopy",135.00),
        ("C","Oral proton pump inhibitors",138.00),("D","Abdominal ultrasound",141.34)],
  tf=143.82, tf_end=144.30, cd=144.30, rev=149.84, expl_end=164.72, correct=0,
  expl="Secure IV access, begin appropriate blood-based resuscitation when indicated, and activate the emergency bleeding team. Endoscopy follows after initial stabilization.",
  chips=["IV ACCESS","HEMODYNAMIC SUPPORT","BLEEDING CONTROL"],
  img="q3_main.jpg", icons=["q3a_sq.png","q3b_sq.png","q3c_sq.png","q3d_sq.png"], scene=(118.14,165.22)),
 dict(n=4, title="BACTERIAL MENINGITIS", title_ts=165.64, q_ts=168.76,
  qtext="A patient presents with fever, severe headache, neck stiffness, and altered mental status. Bacterial meningitis is strongly suspected. What should you do regarding antibiotics?",
  opts=[("A","Wait for the MRI",180.68),("B","Give oral antibiotics",182.42),
        ("C","Wait for lumbar puncture results",186.16),("D","Start immediate empiric IV antibiotics",188.98)],
  tf=193.30, tf_end=193.76, cd=193.76, rev=198.32, expl_end=213.00, correct=3,
  expl="Do not delay treatment for imaging or lumbar puncture when these would cause a delay. Obtain blood cultures first if this does not postpone antibiotics.",
  chips=["SUSPECT MENINGITIS","CULTURES IF NO DELAY","PROMPT IV ANTIBIOTICS"],
  img="q4_main.jpg", icons=["q4a_sq.png","q4b_sq.png","q4c_sq.png","q4d_sq.png"], scene=(165.22,213.50)),
 dict(n=5, title="ACUTE PULMONARY EDEMA", title_ts=213.92, q_ts=217.62,
  qtext="A patient with severe hypertension develops extreme shortness of breath. Oxygen saturation is 82 percent. Bilateral crackles are heard on auscultation. Which respiratory intervention is appropriate if the patient is in severe respiratory distress?",
  opts=[("A","Routine incentive spirometry",234.80),("B","Nasal oxygen alone in every case",237.90),
        ("C","Non-invasive ventilation with CPAP",241.92),("D","Immediate discharge",245.96)],
  tf=248.64, tf_end=249.14, cd=249.14, rev=254.58, expl_end=272.28, correct=2,
  expl="CPAP can improve oxygenation and reduce respiratory distress in appropriate patients with acute cardiogenic pulmonary edema. Monitor closely and escalate if the patient deteriorates.",
  chips=["CPAP","POSITIVE AIRWAY PRESSURE","ALVEOLAR RECRUITMENT"],
  img="q5_main.jpg", icons=["q5a_sq.png","q5b_sq.png","q5c_sq.png","q5d_sq.png"], scene=(213.50,272.70)),
 dict(n=6, title="ADRENAL CRISIS", title_ts=272.88, q_ts=275.94,
  qtext="A patient with known adrenal insufficiency arrives with vomiting, severe hypotension, low sodium, and high potassium. An adrenal crisis is suspected. Which medication is essential immediately?",
  opts=[("A","Oral fludrocortisone alone",290.06),("B","IV hydrocortisone",292.92),
        ("C","IV furosemide",295.70),("D","Oral potassium supplements",298.38)],
  tf=301.34, tf_end=301.90, cd=301.90, rev=307.38, expl_end=319.30, correct=1,
  expl="Give emergency hydrocortisone and rapid isotonic IV fluids. Do not delay treatment while waiting for laboratory confirmation.",
  chips=["HYDROCORTISONE","+ ISOTONIC IV FLUIDS","EMERGENCY MANAGEMENT"],
  img="q6_main.jpg", icons=["q6a_sq.png","q6b_sq.png","q6c_sq.png","q6d_sq.png"], scene=(272.70,319.80)),
]

BOUNDS = [21.92, 69.46, 118.14, 165.22, 213.50, 272.70, 319.80]

# ================= SUBTITLE SYSTEM =================
# One caption at a time, synced to word-level timestamps.
# Question scenes: caption band centered at y=912 (over the clinical image,
# clear of the question panel 1012+, answer cards 1246+ and chips).
# Intro: y=420 for the brand line, y=1400 for the closing line (both empty
# areas); the hook lines 4.3-17.2 are already shown as synchronized on-screen
# titles, so no duplicate captions are displayed for them.
_tr = json.load(open("transcript.json"))
_TF_ORIG = [50.58, 93.96, 136.30, 181.76, 233.14, 281.90]
def _shift_t(t):
    return t + 4.0 * sum(1 for e in _TF_ORIG if e < t)

F_CAP = font_inter(42, "SemiBold")
_CAP_LH = 52
_dq0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))

def _cap_wrap(text, maxw=900):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        tt = (cur + " " + w_).strip()
        if _dq0.textlength(tt, font=F_CAP) <= maxw:
            cur = tt
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines

def _cap_sprite(text):
    lines = _cap_wrap(text)
    wmax = max(int(_dq0.textlength(l, font=F_CAP)) for l in lines)
    pad_x, pad_y = 32, 18
    bw = wmax + pad_x * 2
    bh = len(lines) * _CAP_LH + pad_y * 2
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=20, fill=(5, 12, 22, 172))
    ty = pad_y
    for l in lines:
        lw = d.textlength(l, font=F_CAP)
        d.text(((bw - lw) / 2, ty), l, font=F_CAP, fill=(255, 255, 255))
        ty += _CAP_LH
    return im

CUES = []  # (start, end, sprite, y_center)
def _add_cue(ws, y):
    if not ws:
        return
    s = ws[0]["s"]
    e = ws[-1]["e"]
    text = "".join(w["w"] for w in ws).strip()
    CUES.append((_shift_t(s), _shift_t(e) + 0.18, _cap_sprite(text), y))

for _seg in _tr:
    _st = _seg["start"]
    _words = _seg["words"]
    if _st < 22.0:  # intro
        if _st < 4.0:
            _add_cue(_words, 420)
        elif _st > 17.0:
            _add_cue(_words, 1400)
        continue  # hook lines already shown as on-screen titles
    if _st >= 296.0:  # outro: synchronized on-screen text serves as captions
        continue
    if _seg["text"].strip().lower().startswith("think fast"):
        continue  # countdown window: numerals only
    _cur = []
    for _w in _words:
        _trial = _cur + [_w]
        _txt = "".join(t["w"] for t in _trial).strip()
        if _cur and (len(_cap_wrap(_txt)) > 2 or len(_trial) > 9):
            _add_cue(_cur, 912)
            _cur = [_w]
        else:
            _cur = _trial
        if _w["w"].rstrip().endswith((".", "?", "!")):
            _add_cue(_cur, 912)
            _cur = []
    _add_cue(_cur, 912)
CUES.sort(key=lambda c: c[0])
for _a, _b in zip(CUES, CUES[1:]):
    if _a[1] > _b[0] - 0.02:
        _a = (_a[0], max(_a[0] + 0.3, _b[0] - 0.02), _a[2], _a[3])
        CUES[CUES.index(_a)] if False else None
_CUES_FIXED = []
for _i, _c in enumerate(CUES):
    _end = _c[1]
    if _i + 1 < len(CUES) and _end > CUES[_i + 1][0] - 0.02:
        _end = max(_c[0] + 0.3, CUES[_i + 1][0] - 0.02)
    _CUES_FIXED.append((_c[0], _end, _c[2], _c[3]))
CUES = _CUES_FIXED

def draw_subtitle(base, t):
    for (s, e, spr, y) in CUES:
        if s <= t <= e:
            a = min(1.0, (t - s) / 0.15, (e - t) / 0.15)
            if a > 0:
                paste_fade(base, spr, (540 - spr.width // 2, int(y - spr.height / 2)), a)
            break
        if s > t:
            break
# ================= END SUBTITLES =================

def ease_out(t): t = min(max(t,0),1); return 1 - (1-t)**3
def overshoot(t):
    t = min(max(t,0),1)
    return 1 + 0.055*math.sin(min(t,1)*math.pi*0.9)*(1-t) if t < 1 else 1.0

# ---------- pre-rendered scene layers ----------
class QScene:
    def __init__(self, q):
        self.q = q
        s0, s1 = q["scene"]
        self.s0, self.s1 = s0, s1
        self.base = BG.copy()
        d = ImageDraw.Draw(self.base)
        # header pill
        badge_txt = f"QUESTION {q['n']}"
        bw = d.textlength(badge_txt, font=F_BADGE)
        d.rounded_rectangle([60, 292, 60+bw+52, 356], radius=32, fill=TEAL+(0,) if False else (22,125,145), outline=AQUA, width=2)
        d.text((60+26, 300), badge_txt, font=F_BADGE, fill=ICE)
        ttx = 60 + bw + 52 + 28
        d.text((ttx, 294), q["title"], font=F_TITLE, fill=ICE)
        # header underline
        d.rounded_rectangle([60, 366, W-60, 371], radius=2, fill=(22, 125, 145))
        # watermark
        self.base.paste(WM, wm_pos, WM)
        self.header = self.base.copy()

        # main image source
        img = Image.open(A+q["img"]).convert("RGB").resize((960, 720), Image.LANCZOS)
        self.img_src = img
        self.img_box = (120, 368, 960, 998)
        # glow frame (static)
        fr = Image.new("RGBA", (W, H), (0,0,0,0))
        df = ImageDraw.Draw(fr)
        df.rounded_rectangle([116, 364, 964, 1002], radius=28, outline=AQUA+(160,), width=3)
        df.rounded_rectangle([110, 358, 970, 1008], radius=32, outline=(73,217,207,60), width=8)
        self.frame = fr.filter(ImageFilter.GaussianBlur(1.2))
        # question panel sprite (auto-fit so it never reaches the answer cards)
        d0 = ImageDraw.Draw(Image.new("RGB",(8,8)))
        qpanel_y = 1012
        for fsz in (33, 30, 27, 24):
            fq = font_inter(fsz, "Medium")
            lines = wrap_text(q["qtext"], fq, 860, d0)
            qh = len(lines)*(fsz+12) + 40
            if len(lines) <= 4 and qh <= 214:
                break
        self.qpanel_pos = (60, qpanel_y)
        qp = Image.new("RGBA", (W-120, qh), (0,0,0,0))
        dq = ImageDraw.Draw(qp)
        dq.rounded_rectangle([0, 0, W-121, qh-1], radius=22, fill=(16,45,74,215), outline=(73,217,207,90), width=2)
        y = 20
        for l in lines:
            lw = dq.textlength(l, font=fq)
            dq.text(((W-120-lw)/2, y), l, font=fq, fill=ICE)
            y += fsz + 12
        self.qpanel = qp
        self.qpanel_y2 = qpanel_y + qh
        # answer cards
        self.cards = []
        cw, ch = 494, 136
        positions = [(40, 1246), (546, 1246), (40, 1390), (546, 1390)]
        self.card_pos = positions
        self.card_h = ch
        for i, (letter, text, ts) in enumerate(q["opts"]):
            norm = self._card(letter, text, q["icons"][i], cw, ch, state="norm")
            dim = self._card(letter, text, q["icons"][i], cw, ch, state="dim")
            grn = self._card(letter, text, q["icons"][i], cw, ch, state="green")
            self.cards.append(dict(norm=norm, dim=dim, green=grn, ts=ts, pos=positions[i], letter=letter))
        # explanation panel (auto-fit, same slot as question panel)
        epanel_y = 1012
        for fsz in (30, 27, 24):
            fe = font_inter(fsz, "Regular")
            lines = wrap_text(q["expl"], fe, 860, d0)
            eh = len(lines)*(fsz+13) + 42
            if len(lines) <= 4 and eh <= 214:
                break
        ep = Image.new("RGBA", (W-120, eh), (0,0,0,0))
        de = ImageDraw.Draw(ep)
        de.rounded_rectangle([0, 0, W-121, eh-1], radius=22, fill=(12, 38, 60, 235), outline=(73,217,207,140), width=2)
        de.rounded_rectangle([0, 0, 8, eh-1], radius=4, fill=AQUA+(220,))
        y = 21
        for l in lines:
            de.text((44, y), l, font=fe, fill=(222, 234, 246))
            y += fsz + 13
        self.expl = ep
        self.expl_pos = (60, epanel_y)
        # chips (placed dynamically below the explanation panel)
        self.chips = []
        chip_y = max(1246, epanel_y + eh + 16)
        n_ = len(q["chips"])
        total_w = W - 160
        gap = 26
        cw_ = (total_w - gap*(n_-1)) / n_
        for i, c in enumerate(q["chips"]):
            spr = text_sprite([c], F_CHIP, ICE)
            chip = Image.new("RGBA", (int(cw_), 66), (0,0,0,0))
            dc = ImageDraw.Draw(chip)
            dc.rounded_rectangle([0,0,int(cw_)-1,65], radius=16, fill=(22,125,145,180), outline=(73,217,207,160), width=2)
            chip.paste(spr, (int((cw_-spr.width)/2), int((66-spr.height)/2)), spr)
            x = 80 + i*(cw_+gap)
            self.chips.append((chip, int(x), int(chip_y)))
        self.chip_y = int(chip_y)
        # countdown sprites
        self.nums = [text_sprite(str(k), F_COUNT, ICE) for k in (4,3,2,1)]
        # check sprite
        ck = Image.new("RGBA", (120, 120), (0,0,0,0))
        dck = ImageDraw.Draw(ck)
        dck.ellipse([10,10,110,110], fill=GREEN+(255,))
        dck.line([(38,62),(53,78),(84,44)], fill=(255,255,255), width=10, joint="curve")
        self.check = ck
        # particles
        rng = np.random.default_rng(q["n"]*13)
        self.parts = [(rng.uniform(0,W), rng.uniform(300,1500), rng.uniform(6,16), rng.uniform(0,6.28), rng.uniform(2,4.5)) for _ in range(20)]
        self.dot = glow_sprite(9, AQUA, 120)

    def _card(self, letter, text, icon, cw, ch, state="norm"):
        im = Image.new("RGBA", (cw, ch), (0,0,0,0))
        d = ImageDraw.Draw(im)
        if state == "norm":
            fill = (16,45,74,225); out = (73,217,207,110)
        elif state == "dim":
            fill = (14,36,58,140); out = (90,120,140,70)
        else:
            fill = (14,58,44,235); out = (46,204,113,230)
        d.rounded_rectangle([0,0,cw-1,ch-1], radius=20, fill=fill, outline=out, width=2)
        if state == "green":
            d.rounded_rectangle([3,3,cw-4,ch-4], radius=18, outline=(46,204,113,90), width=6)
        # letter badge
        bx, by, br = 16, (ch-52)//2, 26
        col = (22,125,145) if state != "green" else (46,204,113)
        d.ellipse([bx,by,bx+52,by+52], fill=col+(255,))
        spr = text_sprite(letter, F_BADGE, ICE)
        im.paste(spr, (bx+26-spr.width//2, by+26-spr.height//2), spr)
        # icon
        ic = Image.open(A+icon).convert("RGB").resize((96,96), Image.LANCZOS)
        mask = Image.new("L", (96,96), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0,0,95,95], radius=13, fill=255)
        iy = (ch-96)//2
        im.paste(ic, (82, iy), mask)
        d.rounded_rectangle([82, iy, 178, iy+95], radius=13, outline=(73,217,207,80), width=2)
        # text
        d0 = ImageDraw.Draw(Image.new("RGB",(8,8)))
        fo = font_inter(24, "Medium")
        lines = wrap_text(text, fo, cw-208, d0)
        ty = (ch - len(lines)*(fo.size+7))//2 + 2
        tcol = (200,210,220,110) if state=="dim" else ICE
        for l in lines:
            d.text((190, ty), l, font=fo, fill=tcol)
            ty += fo.size + 7
        return im

SCENES = [QScene(q) for q in QS]

def paste_fade(base, spr, pos, alpha):
    if alpha <= 0.004: return
    if alpha >= 0.996:
        base.paste(spr, pos, spr)
    else:
        m = spr.getchannel("A").point(lambda v: int(v*alpha))
        base.paste(spr, pos, m)

def ken_burns(base, src, box, zoom, glowframe):
    x0,y0,x1,y1 = box
    bw, bh = x1-x0, y1-y0
    w_ = int(bw/zoom); h_ = int(bh/zoom)
    cx = src.width/2; cy = src.height/2
    crop = src.crop((int(cx-w_/2), int(cy-h_/2), int(cx+w_/2), int(cy+h_/2))).resize((bw,bh), Image.BILINEAR)
    mask = Image.new("L", (bw,bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,bw-1,bh-1], radius=22, fill=255)
    base.paste(crop, (x0,y0), mask)
    base.paste(glowframe, (0,0), glowframe)

def draw_particles(base, parts, t, alpha=1.0):
    for (px, py, spd, ph, r_) in parts:
        x = (px + math.sin(t*0.35+ph)*30) % W
        y = (py + math.cos(t*0.22+ph)*26) % H
        a = alpha
        if a >= 0.99:
            base.paste(DOT, (int(x), int(y)), DOT)
        else:
            m = DOT.getchannel("A").point(lambda v: int(v*a))
            base.paste(DOT, (int(x), int(y)), m)
DOT = glow_sprite(9, AQUA, 110)

def mini_ecg(base, t, x, y, w_=150, h_=44):
    chip = Image.new("RGBA", (w_, h_), (0,0,0,0))
    d = ImageDraw.Draw(chip)
    d.rounded_rectangle([0,0,w_-1,h_-1], radius=12, fill=(10,30,50,200), outline=(73,217,207,110), width=2)
    pts = []
    for i in range(0, w_-16, 3):
        u = ((i/ (w_-16))*2.0 + t*1.4) % 1.0
        pts.append((8+i, h_/2 + ecg_profile(u)*13))
    d.line(pts, fill=AQUA, width=2)
    base.paste(chip, (x, y), chip)

def countdown_overlay(base, t, sc):
    q = sc.q
    dt_ = t - q["cd"]
    if dt_ < 0 or dt_ > 4.0: return
    q = sc.q
    frac = 1 - dt_/4
    cx, cy, R = 540, 720, 168
    ov = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(ov)
    d.rectangle([0,0,W,H], fill=(4,10,20,110))
    base.alpha_composite(ov)
    # ring
    d2 = ImageDraw.Draw(base)
    d2.ellipse([cx-R-14, cy-R-14, cx+R+14, cy+R+14], outline=(73,217,207,60), width=10)
    a0 = -90; a1 = -90 + 360*frac
    d2.arc([cx-R, cy-R, cx+R, cy+R], start=a0, end=a1, fill=AQUA, width=14)
    d2.arc([cx-R, cy-R, cx+R, cy+R], start=a1, end=a0+360, fill=(60,90,110), width=4)
    # numeral
    k = min(3, int(dt_))
    spr = sc.nums[k]
    pop = 1 + 0.18*math.exp(-((dt_ - k)*9)**2) if dt_ - k < 0.5 else 1.0
    nw = int(spr.width*pop); nh = int(spr.height*pop)
    ns = spr.resize((nw, nh), Image.BILINEAR) if abs(pop-1) > 0.01 else spr
    base.paste(ns, (cx-ns.width//2, cy-ns.height//2), ns)
    # hourglass (rotating)
    hg = hourglass_sprite(t*90)
    base.paste(hg, (cx+R-40, cy-R-30), hg)
    # label
    lb = text_sprite(["THINK FAST"], F_MINI, AQUA)
    base.paste(lb, (cx-lb.width//2, cy-R-78), lb)

HG = None
def hourglass_sprite(angle):
    global HG
    im = Image.new("RGBA", (56, 56), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.polygon([(10,8),(46,8),(28,28)], outline=ICE+(255,), width=3)
    d.polygon([(10,48),(46,48),(28,28)], outline=ICE+(255,), width=3)
    return im.rotate(angle, resample=Image.BILINEAR, expand=False)

def reveal_fx(base, q, t):
    rdt = t - q["rev"]
    if rdt < 0: return 0
    ci = q["correct"]
    return rdt

def render_question(sc, t, hint_end=False):
    q = sc.q
    base = sc.header.copy()
    tt = t
    # particles
    draw_particles(base, sc.parts, t, alpha=0.8)
    # main image ken burns
    zoom = 1.0 + min(max((t - sc.s0)/max(sc.s1-sc.s0,1), 0), 1) * 0.06
    ken_burns(base, sc.img_src, sc.img_box, zoom, sc.frame)
    # header fade in
    # (header baked; fine)
    # question panel
    qa = ease_out((t - q["q_ts"])/0.6)
    slide = int((1-qa)*36)
    paste_fade(base, sc.qpanel, (sc.qpanel_pos[0], sc.qpanel_pos[1]+slide), qa)
    # mini ecg chip
    if t > q["q_ts"]+0.4:
        mini_ecg(base, t, W-240, 300)
    # cards
    for i, c in enumerate(sc.cards):
        ea = ease_out((t - c["ts"])/0.5)
        if ea <= 0: continue
        en = min((t - c["ts"])/0.5, 1)
        sc_ = overshoot(en)
        pos = c["pos"]
        if en < 1:
            spr = c["norm"]
            w_ = int(spr.width*sc_); h_ = int(spr.height*sc_)
            ss = spr.resize((w_,h_), Image.BILINEAR)
            px = pos[0] - (w_-spr.width)//2
            py = pos[1] + int((1-ea)*46)
            paste_fade(base, ss, (px, py), ea)
            # light sweep
            sw = (t - c["ts"] - 0.15)/0.45
            if 0 < sw < 1:
                sweep = card_sweep(spr.width, spr.height, sw)
                base.paste(sweep, (px, py), sweep)
        else:
            base.paste(c["norm"], pos, c["norm"])
    # think fast flash
    if q["tf"] - 0.1 < t < q["tf_end"] + 0.35:
        f_ = (t - (q["tf"]-0.1)) / ((q["tf_end"]+0.35) - (q["tf"]-0.1))
        a_ = min(1, 4*f_) * (1 - max(0, (f_-0.7)/0.3))
        spr = TF_SPR
        sc__ = 1 + 0.12*(1-ease_out(f_*2))
        w_ = int(spr.width*sc__); h_ = int(spr.height*sc__)
        ss = spr.resize((w_, h_), Image.BILINEAR)
        paste_fade(base, ss, (540-w_//2, 660-h_//2), a_)
    # countdown
    if q["cd"] <= t < q["cd"]+4.0:
        countdown_overlay(base, t, sc)
    # reveal
    rdt = t - q["rev"]
    if rdt >= 0:
        ci = q["correct"]
        dim_amt = ease_out(rdt/0.45)
        for i, c in enumerate(sc.cards):
            pos = c["pos"]
            if i == ci:
                paste_fade(base, c["green"], pos, min(1, rdt/0.25))
            else:
                if dim_amt >= 1:
                    base.paste(c["dim"], pos, c["dim"])
                else:
                    paste_fade(base, c["norm"], pos, 1-dim_amt*0.65)
                    paste_fade(base, c["dim"], pos, dim_amt)
        # check mark
        ca = ease_out(rdt/0.4)
        if ca > 0:
            pos = sc.cards[ci]["pos"]
            cx = pos[0] + 494 - 94; cy = pos[1] + 6
            sc__ = 0.8 + 0.2*ca
            w_ = int(120*sc__)
            ck = sc.check.resize((w_, w_), Image.BILINEAR) if w_ != 120 else sc.check
            paste_fade(base, ck, (int(cx), int(cy)), ca)
        # sweep on correct card
        sw = rdt/0.55
        if 0 < sw < 1:
            pos = sc.cards[ci]["pos"]
            sweep = card_sweep(494, sc.card_h, sw, green=True)
            base.paste(sweep, pos, sweep)
        # explanation
        ea = ease_out((t - (q["rev"]+1.0))/0.6)
        if ea > 0:
            slide = int((1-ea)*30)
            paste_fade(base, sc.expl, (sc.expl_pos[0], sc.expl_pos[1]+slide), ea)
            for i, (chip, x, y) in enumerate(sc.chips):
                ca_ = ease_out((t - (q["rev"]+1.3+i*0.45))/0.5)
                if ca_ > 0:
                    cs = int((1-ca_)*24)
                    ch2 = chip
                    paste_fade(base, ch2, (x, y+cs), ca_)
            if i if False else True:
                # arrows between chips
                d2 = ImageDraw.Draw(base)
            for j in range(len(sc.chips)-1):
                ca2 = ease_out((t - (q["rev"]+1.55+j*0.45))/0.4)
                if ca2 > 0:
                    ymid = sc.chip_y + 33
                    x0 = sc.chips[j][1] + sc.chips[j][0].width + 2
                    x1 = sc.chips[j+1][1] - 2
                    d2.line([(x0+2, ymid), (x1-8, ymid)], fill=(73,217,207,int(200*ca2)), width=3)
                    d2.polygon([(x1-10, ymid-7),(x1-10, ymid+7),(x1-1, ymid)], fill=(73,217,207,int(230*ca2)))
    draw_subtitle(base, t)
    return base

_sweeps = {}
def card_sweep(w_, h_, p, green=False):
    key = (w_, h_, green)
    grad = _sweeps.get(("g", key[0], key[1]))
    spr = Image.new("RGBA", (w_, h_), (0,0,0,0))
    d = ImageDraw.Draw(spr)
    d.rounded_rectangle([0,0,w_-1,h_-1], radius=20, fill=(0,0,0,0))
    x = int((w_+160)*p) - 80
    for i in range(90):
        xx = x + i - 45
        if 0 <= xx < w_:
            a = int(120 * (1 - abs(i-45)/45)**1.5)
            d.line([(xx, 6), (xx+26, h_-6)], fill=(255,255,255,a), width=2)
    mask = Image.new("L", (w_, h_), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,w_-1,h_-1], radius=20, fill=255)
    spr.putalpha(Image.composite(spr.getchannel("A"), Image.new("L",(w_,h_),0), mask))
    return spr

TF_SPR = None
def build_tf():
    global TF_SPR
    d0 = ImageDraw.Draw(Image.new("RGB",(8,8)))
    txt = "THINK FAST!"
    tw = d0.textlength(txt, font=F_TF)
    im = Image.new("RGBA", (int(tw)+90, 120), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,im.width-1,119], radius=34, fill=(150, 30, 40, 235), outline=(255,120,120,200), width=3)
    d.text(((im.width-tw)/2, 22), txt, font=F_TF, fill=(255, 240, 240))
    TF_SPR = im
build_tf()

# ---------- INTRO ----------
INTRO_BG = Image.open(A+"intro_bg.jpg").convert("RGB")
iw, ih = INTRO_BG.size
scale = 1296/iw
INTRO_BIG = INTRO_BG.resize((1296, int(ih*scale)), Image.LANCZOS)
MARKERS = [text_sprite(str(i), font_mont(40), ICE) for i in range(1, 7)]
SIX = text_sprite(["6 EMERGENCY", "CASES."], F_BIG, ICE)
CAN = text_sprite(["CAN YOU MAKE", "THE RIGHT CALL?"], F_HOOK2, AQUA)

def build_rule():
    seg1a = text_sprite("4 CHOICES", F_RULE, ICE)
    seg1b = text_sprite("4 SECONDS", F_RULE, ICE)
    seg2 = text_sprite("ONE ANSWER", F_RULE, AQUA)
    arrow_w = 70
    w1 = seg1a.width + arrow_w + seg1b.width
    im = Image.new("RGBA", (max(w1, seg2.width) + 20, seg1a.height + seg2.height + 8), (0,0,0,0))
    x0 = (im.width - w1)//2
    im.paste(seg1a, (x0, 0), seg1a)
    d = ImageDraw.Draw(im)
    ax = x0 + seg1a.width + 8
    ay = seg1a.height//2
    d.line([(ax, ay), (ax+arrow_w-18, ay)], fill=AQUA+(255,), width=6)
    d.polygon([(ax+arrow_w-20, ay-11),(ax+arrow_w-20, ay+11),(ax+arrow_w-2, ay)], fill=AQUA+(255,))
    im.paste(seg1b, (ax+arrow_w-10, 0), seg1b)
    im.paste(seg2, ((im.width-seg2.width)//2, seg1a.height+8), seg2)
    return im
RULE = build_rule()

def render_intro(t):
    # push-in crop
    z = 0.0 + min(t/18.0, 1.0)
    w_ = int(1200 - 120*min(z*1.2,1))
    h_ = int(w_ * H/W)
    src = INTRO_BIG
    maxw = src.width
    w_ = min(w_, maxw)
    h_ = int(w_ * H / W)
    cy = src.height//2
    crop = src.crop((src.width//2 - w_//2, cy - h_//2, src.width//2 + w_//2, cy + h_//2)).resize((W,H), Image.BILINEAR)
    base = crop.convert("RGB")
    # darkening at start
    if t < 1.6:
        a_ = int(255*(1 - t/1.6))
        base = Image.blend(Image.new("RGB",(W,H),(2,4,9)), base, max(0.0, t/1.6)*0.55+0.0)
    # impact flash
    if 4.28 < t < 4.5:
        f_ = (t-4.28)/0.22
        fl = Image.new("RGB",(W,H),(255,255,255))
        base = Image.blend(base, fl, max(0.0, 0.75*(1-f_)))
    # red glitch 4.4-4.7
    if 4.38 < t < 4.72 and int(t*60) % 2 == 0:
        arr = np.array(base)
        arr[:,:,0] = np.roll(arr[:,:,0], 14, axis=1)
        arr[:,:,2] = np.roll(arr[:,:,2], -14, axis=1)
        base = Image.fromarray(arr)
        ov = Image.new("RGB", (W,H), (120, 10, 30))
        base = Image.blend(base, ov, 0.18)
    base = base.convert("RGBA")
    d = ImageDraw.Draw(base)
    # ECG across screen (kept above the bottom UI-safe zone)
    if 4.6 < t < 12.0:
        amp = 54
        y = 1370
        draw_ecg(d, 60, W-60, y, amp, t*0.9, glow=True)
    # soft gradient scrim for text legibility
    ov = Image.new("RGBA", (W,H), (0,0,0,0))
    do = ImageDraw.Draw(ov)
    for yy in range(500, 1420):
        f_ = min(1.0, min(yy-500, 1420-yy)/180.0)
        do.line([(0, yy), (W, yy)], fill=(5, 12, 22, int(130*f_)))
    base.alpha_composite(ov)
    d = ImageDraw.Draw(base)
    # text 1
    a1 = ease_out((t-4.8)/0.5)
    if a1 > 0:
        paste_fade(base, SIX, (540-SIX.width//2, 610-SIX.height//2), a1)
    # text 2
    a2 = ease_out((t-9.66)/0.5)
    if a2 > 0:
        paste_fade(base, CAN, (540-CAN.width//2, 880-CAN.height//2), a2)
    # six markers (evenly centered, clear of edges)
    if t > 5.4:
        spacing = 124
        mx0 = 540 - int(2.5*spacing)
        for i in range(6):
            ma = ease_out((t - (5.6 + i*0.28))/0.3)
            if ma > 0:
                d2 = ImageDraw.Draw(base)
                x = mx0 + i*spacing
                col = (73,217,207,int(230*ma)) if i == 0 else (22,125,145,int(220*ma))
                d2.ellipse([x-42, 1024-42, x+42, 1024+42], outline=col, width=4)
                mk = MARKERS[i]
                paste_fade(base, mk, (x-mk.width//2, 1024-mk.height//2), ma)
    # rule
    a3 = ease_out((t-13.04)/0.5)
    if a3 > 0:
        paste_fade(base, RULE, (540-RULE.width//2, 1200-RULE.height//2), a3)
    draw_subtitle(base, t)
    # watermark
    base.paste(WM, wm_pos, WM)
    return base

# ---------- OUTRO ----------
OUT_BG = Image.open(A+"outro_bg.jpg").convert("RGB")
ow, oh = OUT_BG.size
scale = max(1296/ow, int(2304/oh))
OUT_BIG = OUT_BG.resize((int(ow*1.3), int(oh*1.3*oh/oh)) if False else (int(ow*1.35), int(oh*1.35)), Image.LANCZOS)
SCORE = text_sprite(["YOUR SCORE: __/6"], F_SCORE, ICE)
FOLLOW = text_sprite(["FOLLOW MEDMIND DAILY"], F_FOLLOW, AQUA)
FOOT1 = text_sprite(["For educational purposes only. Not medical advice."], F_FOOT, (170,185,200))
FOOT2 = text_sprite(["In an emergency, call 911."], F_FOOT, (170,185,200))
ARROW = None
def build_arrow():
    global ARROW
    im = Image.new("RGBA", (96, 96), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,95,95], radius=26, fill=(22,125,145,255), outline=AQUA+(255,), width=3)
    d.line([(48,26),(48,66)], fill=ICE, width=8)
    d.polygon([(30,58),(66,58),(48,80)], fill=ICE)
    ARROW = im
build_arrow()

LOGO_PANEL = None
def build_logo_panel():
    global LOGO_PANEL
    size = 470
    im = Image.new("RGBA", (size+24, size+24), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12,12,size+12,size+12], radius=36, fill=(250,251,252,255), outline=AQUA+(220,), width=4)
    lg_ = FULL_LOGO.resize((size-40, size-40), Image.LANCZOS)
    im.paste(lg_, (32, 32))
    LOGO_PANEL = im
build_logo_panel()

def render_outro(t):
    w_ = 1300 - int(math.sin(t*0.25)*40)
    h_ = int(w_ * H / W)
    crop = OUT_BIG.crop((OUT_BIG.width//2 - w_//2 + int(math.sin(t*0.18)*30), OUT_BIG.height//2 - h_//2,
                         OUT_BIG.width//2 - w_//2 + int(math.sin(t*0.18)*30) + w_, OUT_BIG.height//2 + h_//2))
    base = crop.resize((W,H), Image.BILINEAR).convert("RGBA")
    d = ImageDraw.Draw(base)
    ov = Image.new("RGBA", (W,H), (0,0,0,0))
    do = ImageDraw.Draw(ov)
    do.rectangle([0, 300, W, 1560], fill=(5, 12, 22, 130))
    base.alpha_composite(ov)
    d = ImageDraw.Draw(base)
    # ECG into logo
    if t < 324.5:
        fade = max(0.0, 1 - (t-323.4)/1.1)
        if fade > 0:
            pts = []
            for x in range(80, W-80, 6):
                u = ((x/ (W-160))*2.2 + t*0.8) % 1.0
                pts.append((x, 665 + ecg_profile(u)*90))
            d.line(pts, fill=(73,217,207,int(255*fade)), width=5)
    # logo panel
    la_ = ease_out((t-322.2)/0.7)
    if la_ > 0:
        pulse = 1 + 0.018*math.exp(-((t*2.1) % 1.0)*8)*(0 if t < 323 else 1)
        sc__ = (0.88 + 0.12*la_) * pulse
        w2 = int(LOGO_PANEL.width*sc__)
        lp = LOGO_PANEL.resize((w2, int(LOGO_PANEL.height*sc__)), Image.BILINEAR)
        paste_fade(base, lp, (540-lp.width//2, 660-lp.height//2), la_)
        swp = (t-323.2)/0.8
        if 0 < swp < 1 and la_ > 0.9:
            sw_ = Image.new("RGBA", (W, 520), (0,0,0,0))
            ds = ImageDraw.Draw(sw_)
            x = int((W+300)*swp) - 150
            for i in range(120):
                xx = x + i - 60
                if 0 <= xx < W:
                    a = int(90*(1-abs(i-60)/60)**1.5)
                    ds.line([(xx, 400), (xx+40, 920)], fill=(255,255,255,a), width=3)
            base.alpha_composite(sw_)
    # score
    a1 = ease_out((t-320.4)/0.5)
    if a1 > 0:
        paste_fade(base, SCORE, (540-SCORE.width//2, 990), a1)
        aa = ease_out((t-323.1)/0.4)
        if aa > 0:
            ar = ARROW
            bob = int(math.sin(t*2.4)*6)
            paste_fade(base, ar, (540-ar.width//2, 1080+bob), aa)
    a2 = ease_out((t-325.0)/0.5)
    if a2 > 0:
        paste_fade(base, FOLLOW, (540-FOLLOW.width//2, 1230), a2)
    a3 = ease_out((t-328.3)/0.5)
    if a3 > 0:
        paste_fade(base, FOOT1, (540-FOOT1.width//2, 1385), a3)
        paste_fade(base, FOOT2, (540-FOOT2.width//2, 1435), a3)
    base.paste(WM, wm_pos, WM)
    return base

# ---------- transitions ----------
def ecg_wipe(t, b):
    """b = boundary; wipe window 0.8s centered."""
    f_ = (t - (b-0.4)) / 0.8
    front = int((W+220) * ease_out(f_)) - 110
    xs = np.arange(W)
    mask = np.tile((xs < front), (H,1))
    return mask, front, f_

def scene_at(t):
    if t < BOUNDS[0]: return ("intro", t)
    for qi, q in enumerate(QS):
        s0, s1 = q["scene"]
        if s0 <= t < s1: return (qi, t)
    return ("outro", t)

def render_frame(t):
    # find nearest boundary within wipe window
    for b in BOUNDS:
        if abs(t - b) < 0.4 and t > b - 0.4:
            f_ = (t - (b-0.4))/0.8
            if 0 <= f_ < 1:
                ta = b - 0.001
                tb = b + 0.001
                fa = render_side(min(t, ta))
                fb = render_side(max(t, tb))
                mask, front, ff = ecg_wipe(t, b)
                aa = np.array(fa.convert("RGB"))
                bb = np.array(fb.convert("RGB"))
                out = np.where(mask[:,:,None], bb, aa)
                img = Image.fromarray(out.astype(np.uint8))
                d = ImageDraw.Draw(img)
                # ECG line at front
                if front > 0 and front < W+100:
                    pts = []
                    for x in range(max(0, front-560), min(W, front+10), 4):
                        u = ((x - (front-560))/560*2.4) % 1.0
                        pts.append((x, 960 + ecg_profile(u)*120))
                    if len(pts) > 1:
                        d.line(pts, fill=(73,217,207,255), width=6)
                    d.line([(max(0,front-8), 760), (max(0,front-8), 1160)], fill=(200,250,248), width=4)
                return img
    return render_side(t)

def render_side(t):
    kind, _ = scene_at(t)
    if kind == "intro":
        return render_intro(t)
    if kind == "outro":
        return render_outro(t)
    return render_question(SCENES[kind], t)

# ---------- main ----------
def main():
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "final_mix.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
           "-shortest", "MedMind_Daily_Episode_03_FINAL_FIXED.mp4"]
    proc = None
    import subprocess
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    start = None
    for fidx in range(N):
        t = (fidx + 0.5) / FPS
        img = render_frame(t)
        # global fade in/out
        if t < 0.5:
            img = Image.blend(Image.new("RGB", (W,H), (0,0,0)), img.convert("RGB"), t/0.5)
        if t > DUR - 2.0:
            img = Image.blend(img.convert("RGB"), Image.new("RGB", (W,H), (0,0,0)), min(1.0, (t-(DUR-2.0))/1.8))
        proc.stdin.write(img.convert("RGB").tobytes())
        if fidx % 300 == 0:
            el = None
            print(f"frame {fidx}/{N} t={t:.1f}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("done rc:", proc.returncode)

if __name__ == "__main__":
    # sample QC frames if arg "sample"
    if len(sys.argv) > 1 and sys.argv[1] == "sample":
        os.makedirs("qc_frames", exist_ok=True)
        times = [1.0, 6.0, 10.5, 15.0, 26.0, 40.0, 48.0, 51.0, 52.2, 57.0, 62.0, 66.0,
                 74.0, 104.5, 110.0, 133.0, 146.0, 155.0, 175.0, 200.0, 209.0,
                 223.0, 243.5, 251.0, 260.0, 280.0, 296.0, 303.0, 310.0, 316.0,
                 321.0, 324.0, 327.0, 332.0, 336.5, 22.0, 69.0, 118.0, 165.0, 213.5, 272.7, 319.9]
        for tt in times:
            render_frame(tt).convert("RGB").save(f"qc_frames/f_{tt:07.2f}.jpg", quality=85)
        print("samples done")
    else:
        main()
