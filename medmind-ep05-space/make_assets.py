"""Build visual assets for MedMind Daily Episode 05 (space quiz).

- logo_rgba.png   : uploaded logo, white background removed (flood fill from borders),
                    colors/proportions untouched.
- ill_q1..q5.png  : holographic medical illustrations (glowing teal line art on
                    transparent background) for the five questions.
- icon_*.png      : 20 minimal option icons.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

os.makedirs("assets", exist_ok=True)

# ---------------------------------------------------------------- logo
im = Image.open("logo.jpg").convert("RGB")
a = np.asarray(im).astype(np.int16)
h, w, _ = a.shape
near_white = (a[..., 0] >= 232) & (a[..., 1] >= 232) & (a[..., 2] >= 232)

# flood fill background from the border so whites inside the artwork survive
from collections import deque
bg = np.zeros((h, w), dtype=bool)
dq = deque()
for x in range(w):
    for y in (0, h - 1):
        if near_white[y, x] and not bg[y, x]:
            bg[y, x] = True; dq.append((y, x))
for y in range(h):
    for x in (0, w - 1):
        if near_white[y, x] and not bg[y, x]:
            bg[y, x] = True; dq.append((y, x))
while dq:
    y, x = dq.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and near_white[ny, nx] and not bg[ny, nx]:
            bg[ny, nx] = True; dq.append((ny, nx))

alpha = np.where(bg, 0, 255).astype(np.uint8)
am = Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(0.8))
out = im.convert("RGBA")
out.putalpha(am)
# crop to content bbox with small padding
bbox = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8), "L").getbbox()
pad = 6
bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(w, bbox[2] + pad), min(h, bbox[3] + pad))
out.crop(bbox).save("assets/logo_rgba.png")
print("logo:", out.crop(bbox).size)

# ---------------------------------------------------------------- shared drawing
TEAL = (22, 125, 145)
AQUA = (73, 217, 207)
ICE = (243, 247, 252)
DIM = (90, 168, 184)
WARN = (255, 138, 122)

def canvas(w_, h_):
    return Image.new("RGBA", (w_, h_), (0, 0, 0, 0))

def glow_layer(size, draw_fn, blur=6, alpha=1.0):
    """draw_fn(draw) on transparent layer -> blurred glow copy under sharp copy"""
    layer = canvas(*size)
    draw_fn(ImageDraw.Draw(layer))
    glow = layer.filter(ImageFilter.GaussianBlur(blur))
    base = canvas(*size)
    base.alpha_composite(glow)
    base.alpha_composite(glow)
    if alpha != 1.0:
        layer.putalpha(layer.split()[3].point(lambda p: int(p * alpha)))
    base.alpha_composite(layer)
    return base

def stroke(d, pts, color=ICE, width=7, close=False):
    p = list(pts) + ([pts[0]] if close else [])
    d.line(p, fill=color, width=width, joint="curve")
    for (x, y) in p:
        d.ellipse([x - width/2, y - width/2, x + width/2, y + width/2], fill=color)

def bez(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0]
        y = mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1]
        pts.append((x, y))
    return pts

def rings(d, cx, cy, r, color, width=4, arcs=((0, 70), (110, 180), (215, 300))):
    for a0, a1 in arcs:
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=color, width=width)

def snowflake(d, cx, cy, r, color, width=5):
    for k in range(6):
        a = math.radians(k * 60)
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line([cx, cy, x2, y2], fill=color, width=width)
        for t_ in (0.55,):
            bx, by = cx + r * t_ * math.cos(a), cy + r * t_ * math.sin(a)
            for da in (-30, 30):
                b = math.radians(k * 60 + da)
                d.line([bx, by, bx + r * 0.22 * math.cos(b), by + r * 0.22 * math.sin(b)],
                       fill=color, width=max(3, width - 2))
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=color)

def W_(x):  # scale helper: illustrations drawn on 1200x760
    return x

IW, IH = 1200, 760

# ---------------------------------------------------------------- Q1 ankle + ice
def ill_q1():
    def draw(d):
        ox, oy = 470, 210
        # lower leg (tibia/fibula) going up-right, foot pointing left
        leg = [(ox + 150, oy - 40), (ox + 175, oy + 120), (ox + 168, oy + 235)]
        stroke(d, leg, ICE, 10)
        # foot outline
        foot = [(ox + 168, oy + 235)] + bez((ox+168, oy+235), (ox+150, oy+300), (ox+60, oy+315), (ox-60, oy+300)) \
               + [(ox - 130, oy + 285), (ox - 148, oy + 255), (ox - 120, oy + 245), (ox - 60, oy + 240)] \
               + bez((ox-60, oy+240), (ox+40, oy+228), (ox+130, oy+205), (ox+168, oy+235))
        stroke(d, foot, ICE, 9)
        # ankle joint malleolus
        d.ellipse([ox + 96, oy + 118, ox + 148, oy + 170], outline=AQUA, width=6)
        d.ellipse([ox + 150, oy + 128, ox + 190, oy + 168], outline=DIM, width=5)
        # pain arcs at lateral ankle
        for r_, a_ in ((56, 0.55), (78, 0.35)):
            d.arc([ox + 122 - r_, oy + 144 - r_, ox + 122 + r_, oy + 144 + r_], -60, 60,
                  fill=WARN, width=6)
        # ice pack cupping the ankle
        pack = [(ox - 8, oy + 88), (ox + 210, oy + 60), (ox + 224, oy + 178), (ox + 6, oy + 206)]
        d.rounded_rectangle([ox - 8, oy + 82, ox + 222, oy + 204], radius=38,
                            outline=AQUA, width=7)
        # cool shimmer inside pack
        for i in range(3):
            d.arc([ox + 20 + i * 62, oy + 112, ox + 70 + i * 62, oy + 178], 200, 340,
                  fill=DIM, width=4)
        snowflake(d, ox + 106, oy + 142, 40, ICE, 5)
        # small upward arrows: elevate
        for i, xx in enumerate((ox + 268, ox + 306, ox + 344)):
            yy = oy + 150 - i * 26
            d.line([xx, yy + 26, xx, yy - 6], fill=DIM, width=5)
            d.line([xx - 12, yy + 6, xx, yy - 6, xx + 12, yy + 6], fill=DIM, width=5, joint="curve")
    return glow_layer((IW, IH), draw, blur=7)

# ---------------------------------------------------------------- Q2 open fracture
def ill_q2():
    def draw():
        base = glow_layer((IW, IH), lambda dd: None, blur=7)
        d2 = ImageDraw.Draw(base)
        d = d2
        # forearm horizontal, skin broken in the middle
        top = [(180, 330)] + bez((180, 330), (420, 290), (640, 300), (810, 330)) \
              + [(1020, 310)]
        bot = [(180, 470)] + bez((180, 470), (420, 500), (640, 505), (810, 470)) \
              + [(1020, 440)]
        # wrist/hand hint at right
        stroke(d, top, ICE, 9)
        stroke(d, bot, ICE, 9)
        # hand
        hand = [(1020, 310), (1096, 330), (1120, 375), (1096, 420), (1020, 440)]
        stroke(d, hand, ICE, 9, close=True)
        # protruding bone ends (displaced)
        b1 = [(520, 392), (588, 372), (646, 336)]
        b2 = [(690, 400), (628, 420), (600, 470)]
        stroke(d, b1, AQUA, 12)
        stroke(d, b2, AQUA, 12)
        for (bx, by) in (b1[-1], b2[-1]):
            d.ellipse([bx - 16, by - 16, bx + 16, by + 16], outline=ICE, width=6)
        # jagged skin edge marks
        for xx in (552, 590, 628, 664):
            d.line([xx, 330, xx + 8, 300], fill=DIM, width=5)
            d.line([xx, 470, xx + 8, 500], fill=DIM, width=5)
        # warning ring + 911 cross chip
        rings(d, 600, 395, 190, WARN, 5)
        d.rounded_rectangle([452, 96, 748, 176], radius=40, outline=AQUA, width=6)
        cx, cy = 566, 136
        d.rounded_rectangle([cx - 46, cy - 22, cx + 46, cy + 22], radius=12, fill=(22, 125, 145, 255))
        d.rectangle([cx - 8, cy - 18, cx + 8, cy + 18], fill=ICE)
        d.rectangle([cx - 18, cy - 8, cx + 18, cy + 8], fill=ICE)
        f = ImageFont.truetype("fonts/Poppins-Bold.ttf", 44)
        d.text((676, 136), "911", font=f, fill=ICE, anchor="rm")
        # clean cloth pad arc over wound (dashed)
        for k in range(12):
            a0 = 200 + k * 12
            d.arc([468, 235, 732, 555], a0, a0 + 7, fill=ICE, width=6)
        return base
    return draw()

# ---------------------------------------------------------------- Q3 shoulder
def ill_q3():
    def draw():
        base = glow_layer((IW, IH), lambda dd: None, blur=7)
        d2 = ImageDraw.Draw(base)
        # torso hint: shoulder line + ribcage arcs
        stroke(d2, [(300, 250), (520, 200), (700, 200), (905, 255)], ICE, 9)
        for k in range(3):
            yy = 320 + k * 62
            d2.arc([420, yy - 60, 810, yy + 60], 15, 165, fill=DIM, width=5)
        # clavicle
        stroke(d2, [(500, 250), (700, 240)], AQUA, 7)
        # glenoid (socket) on scapula side
        d2.ellipse([560, 300, 660, 400], outline=AQUA, width=7)
        # humerus head displaced downward-left out of socket
        hx, hy = 500, 470
        d2.ellipse([hx - 62, hy - 62, hx + 62, hy + 62], outline=ICE, width=8)
        # humerus shaft going down-left
        stroke(d2, [(hx + 20, hy + 52), (hx - 30, hy + 170), (hx - 18, hy + 300)], ICE, 9)
        # elbow + forearm hint
        stroke(d2, [(hx - 18, hy + 300), (hx + 70, hy + 380), (hx + 200, hy + 400)], ICE, 9)
        # gap arrows showing dislocation (bone out of socket)
        d2.line([hx + 34, hy - 40, 590, 350], fill=WARN, width=5)
        d2.line([590, 350, 570, 330], fill=WARN, width=5)
        d2.line([590, 350, 566, 362], fill=WARN, width=5)
        # support sling arc under forearm
        d2.arc([hx - 90, hy + 240, hx + 260, hy + 520], 200, 320, fill=AQUA, width=7)
        # pain arcs at joint
        for r_ in (110, 136):
            d2.arc([560 - r_, 350 - r_, 560 + r_, 350 + r_], -30, 80, fill=WARN, width=5)
        return base
    return draw()

# ---------------------------------------------------------------- Q4 ladder fall / neck
def ill_q4():
    def draw():
        base = glow_layer((IW, IH), lambda dd: None, blur=7)
        d2 = ImageDraw.Draw(base)
        gy = 560
        # ground line
        stroke(d2, [(120, gy), (1080, gy)], DIM, 6)
        # ladder (tilted)
        stroke(d2, [(840, gy), (960, 150)], ICE, 8)
        stroke(d2, [(960, gy), (1080, 150)], ICE, 8)
        for t_ in (0.12, 0.3, 0.48, 0.66, 0.84):
            x1 = 840 + t_ * 120; y1 = gy - t_ * (gy - 150)
            x2 = 960 + t_ * 120; y2 = y1
            d2.line([x1, y1, x2, y2], fill=ICE, width=7)
        # person lying supine, head left, arms at side (still)
        px, py = 420, gy - 46
        d2.ellipse([px - 260, py - 34, px - 176, py + 50], outline=ICE, width=8)   # head
        spine = [(px - 170, py + 8), (px + 40, py + 8)]
        stroke(d2, spine, AQUA, 8)                                                  # torso
        stroke(d2, [(px - 176, py - 6), (px - 150, py - 30), (px - 120, py - 34)], ICE, 7)  # neck->head link
        stroke(d2, [(px + 40, py + 8), (px + 120, py + 16), (px + 200, py + 10)], ICE, 8)   # legs
        stroke(d2, [(px - 60, py + 2), (px - 120, py - 18), (px - 190, py - 30)], DIM, 7)   # arm
        stroke(d2, [(px - 40, py + 14), (px - 110, py + 36), (px - 185, py + 40)], DIM, 7)  # arm
        # cervical spine highlight + stillness brackets
        d2.line([px - 168, py - 2, px - 150, py + 14], fill=WARN, width=9)
        for s_ in (-1, 1):
            x0 = px - 210 + (s_ + 1) * 5
        d2.line([px - 214, py - 58, px - 214, py + 64], fill=AQUA, width=5)
        d2.line([px - 214, py - 58, px - 186, py - 58], fill=AQUA, width=5)
        d2.line([px - 214, py + 64, px - 186, py + 64], fill=AQUA, width=5)
        # phone chip
        d2.rounded_rectangle([880, 210, 1052, 300], radius=34, outline=AQUA, width=6)
        d2.rounded_rectangle([934, 234, 998, 276], radius=10, fill=(22, 125, 145, 255))
        f = ImageFont.truetype("fonts/Poppins-Bold.ttf", 38)
        d2.text((966, 255), "911", font=f, fill=ICE, anchor="mm")
        return base
    return draw()

# ---------------------------------------------------------------- Q5 cast, blue fingers
def ill_q5():
    def draw():
        base = glow_layer((IW, IH), lambda dd: None, blur=7)
        d2 = ImageDraw.Draw(base)
        # arm with cast: upper arm right, cast center, hand left
        stroke(d2, [(1120, 260), (920, 330)], ICE, 9)
        # cast slab
        cast = [(920, 300), (560, 320), (545, 470), (925, 470)]
        d2.line(cast[:2] + cast[1:3] + cast[2:], fill=ICE, width=10)
        d2.line([cast[0], cast[3]], fill=ICE, width=10)
        for i in range(1, 7):
            t_ = i / 7
            x0 = 920 + t_ * (560 - 920); y0 = 300 + t_ * 20
            x1 = 925 + t_ * (545 - 925); y1 = 470
            d2.line([x0, y0, x1, y1], fill=DIM, width=4)
        # hand emerging
        hand = [(560, 330), (470, 320), (400, 350), (370, 410), (400, 470), (470, 480), (545, 470)]
        stroke(d2, hand, ICE, 9, close=True)
        # fingers tinted ice-blue (numb)
        for k, (fx, fy) in enumerate([(380, 360), (360, 400), (368, 442), (398, 470)]):
            d2.ellipse([fx - 22, fy - 22, fx + 22, fy + 22], fill=(120, 190, 235, 235))
        # warning ring around fingertips
        d2.arc([300, 300, 500, 500], 120, 330, fill=WARN, width=6)
        # pulse line fading (poor blood flow)
        pl = [(640, 590), (700, 590), (724, 545), (756, 630), (780, 590), (900, 590)]
        d2.line(pl, fill=WARN, width=6)
        d2.line(pl[:2], fill=DIM, width=6)
        return base
    return draw()

ILL = {1: ill_q1, 2: ill_q2, 3: ill_q3, 4: ill_q4, 5: ill_q5}
for n, fn in ILL.items():
    img = fn()
    img.save(f"assets/ill_q{n}.png")
    print("ill_q%d" % n, img.size)

# ---------------------------------------------------------------- icons (128x128)
def icon_canvas():
    return canvas(128, 128)

def save_icon(name, fn):
    img = glow_layer((128, 128), fn, blur=3)
    img.save(f"assets/{name}.png")

def ico_run(d):
    # running figure
    d.ellipse([58, 14, 78, 34], outline=ICE, width=5)
    stroke(d, [(66, 36), (60, 62), (44, 84)], ICE, 5)
    stroke(d, [(60, 62), (84, 74), (96, 98)], ICE, 5)
    stroke(d, [(64, 44), (90, 46), (104, 34)], ICE, 5)
def ico_heat(d):
    # flame
    pts = [(64, 16)] + bez((64, 16), (96, 52), (92, 78), (64, 110)) \
          + bez((64, 110), (36, 78), (32, 52), (64, 16))
    d.line(pts, fill=WARN, width=6, joint="curve")
    d.line([(64, 52)] + bez((64, 52), (78, 70), (76, 84), (64, 96)) +
           bez((64, 96), (52, 84), (50, 70), (64, 52)), fill=WARN, width=4, joint="curve")
def ico_ice(d):
    snowflake(d, 64, 64, 40, ICE, 5)
def ico_massage(d):
    # hand pressing down + motion arcs
    stroke(d, [(30, 60), (50, 48), (74, 48), (96, 58), (96, 78), (30, 78)], ICE, 5, close=True)
    for r_ in (18, 32):
        d.arc([64 - r_, 78, 64 + r_, 78 + 2 * r_], 20, 160, fill=DIM, width=4)
def ico_push(d):
    # arrow pushing bone back
    stroke(d, [(24, 64), (78, 64)], ICE, 6)
    d.line([(60, 46), (80, 64), (60, 82)], fill=ICE, width=6, joint="curve")
    stroke(d, [(88, 48), (104, 56), (88, 64), (104, 72), (88, 80)], AQUA, 5)
def ico_cover911(d):
    d.rounded_rectangle([20, 40, 108, 92], radius=18, outline=ICE, width=5)
    cx, cy = 64, 66
    d.rectangle([cx - 5, cy - 16, cx + 5, cy + 16], fill=AQUA)
    d.rectangle([cx - 16, cy - 5, cx + 16, cy + 5], fill=AQUA)
def ico_scrub(d):
    stroke(d, [(28, 84), (100, 84)], ICE, 6)
    stroke(d, [(40, 84), (40, 52), (88, 52), (88, 84)], ICE, 5, close=True)
    for x_ in (48, 64, 80):
        d.ellipse([x_ - 7, 30, x_ + 7, 44], outline=DIM, width=4)
def ico_car(d):
    d.rounded_rectangle([18, 56, 110, 92], radius=14, outline=ICE, width=5)
    stroke(d, [(36, 58), (50, 34), (82, 34), (94, 58)], ICE, 5)
    d.ellipse([30, 84, 52, 106], outline=ICE, width=5)
    d.ellipse([78, 84, 100, 106], outline=ICE, width=5)
def ico_pop(d):
    # joint with rotate arrow (discouraged)
    d.ellipse([34, 54, 66, 86], outline=ICE, width=5)
    d.ellipse([62, 42, 94, 74], outline=ICE, width=5)
    d.arc([24, 24, 104, 104], 200, 330, fill=DIM, width=5)
    d.line([(96, 34), (100, 52), (82, 50)], fill=DIM, width=5, joint="curve")
def ico_swing(d):
    d.arc([16, 20, 112, 116], 180, 330, fill=ICE, width=6)
    d.line([(104, 40), (108, 60), (88, 56)], fill=ICE, width=5, joint="curve")
    d.ellipse([50, 60, 78, 88], outline=DIM, width=5)
def ico_stretch(d):
    stroke(d, [(24, 64), (48, 64)], ICE, 6)
    stroke(d, [(80, 64), (104, 64)], ICE, 6)
    for xx in (48, 80):
        d.line([(xx, 50), (xx + (6 if xx == 48 else -6), 64), (xx, 78)], fill=ICE, width=5, joint="curve")
def ico_sling(d):
    # supported arm
    stroke(d, [(30, 40), (66, 84), (102, 44)], ICE, 5, close=True)
    d.ellipse([56, 32, 76, 52], outline=DIM, width=4)
    d.rectangle([60, 62, 68, 78], fill=AQUA)
    d.rectangle([55, 67, 73, 73], fill=AQUA)
def ico_still911(d):
    # figure still + phone
    d.ellipse([26, 26, 46, 46], outline=ICE, width=4)
    stroke(d, [(36, 48), (36, 78), (24, 100)], ICE, 4)
    stroke(d, [(36, 78), (50, 100)], ICE, 4)
    d.rounded_rectangle([70, 44, 104, 96], radius=10, outline=AQUA, width=4)
    d.rectangle([82, 52, 92, 60], fill=AQUA)
def ico_situp(d):
    d.ellipse([40, 20, 62, 42], outline=ICE, width=4)
    stroke(d, [(48, 44), (44, 76)], ICE, 4)
    stroke(d, [(44, 76), (78, 84), (104, 84)], ICE, 4)
    stroke(d, [(44, 52), (70, 60)], ICE, 4)
def ico_turnhead(d):
    d.ellipse([40, 34, 88, 82], outline=ICE, width=5)
    d.arc([28, 22, 100, 94], 210, 320, fill=DIM, width=5)
    d.line([(92, 32), (98, 48), (82, 46)], fill=DIM, width=5, joint="curve")
def ico_water(d):
    stroke(d, [(38, 46), (90, 46), (82, 108), (46, 108)], ICE, 5, close=True)
    d.line([(40, 62), (88, 62)], fill=ICE, width=4)
    for x_ in (56, 72):
        d.line([(x_, 20), (x_, 34)], fill=DIM, width=4)
def ico_itch(d):
    # hand + sparkles
    d.rounded_rectangle([44, 52, 88, 104], radius=14, outline=ICE, width=5)
    for (sx, sy) in ((30, 34), (96, 30), (102, 62)):
        d.line([(sx - 8, sy), (sx + 8, sy)], fill=WARN, width=4)
        d.line([(sx, sy - 8), (sx, sy + 8)], fill=WARN, width=4)
def ico_ache(d):
    d.line([(16, 64), (44, 64), (56, 40), (70, 88), (82, 64), (112, 64)], fill=ICE, width=6, joint="curve")
def ico_numb(d):
    # hand + warning
    stroke(d, [(30, 96), (30, 56), (44, 44), (58, 56), (58, 96)], ICE, 5, close=True)
    d.line([(44, 44), (44, 28)], fill=ICE, width=5)
    d.ellipse([76, 30, 116, 70], outline=WARN, width=5)
    d.line([(96, 42), (96, 54)], fill=WARN, width=5)
    d.ellipse([93, 58, 99, 64], fill=WARN)
def ico_drycast(d):
    stroke(d, [(28, 44), (96, 44), (104, 88), (20, 88)], ICE, 5, close=True)
    for x_ in (44, 60, 76):
        d.line([(x_, 50), (x_, 82)], fill=DIM, width=4)

ICONS = {
    1: [("icon_q1_a", ico_run), ("icon_q1_b", ico_heat), ("icon_q1_c", ico_ice), ("icon_q1_d", ico_massage)],
    2: [("icon_q2_a", ico_push), ("icon_q2_b", ico_cover911), ("icon_q2_c", ico_scrub), ("icon_q2_d", ico_car)],
    3: [("icon_q3_a", ico_pop), ("icon_q3_b", ico_swing), ("icon_q3_c", ico_stretch), ("icon_q3_d", ico_sling)],
    4: [("icon_q4_a", ico_still911), ("icon_q4_b", ico_situp), ("icon_q4_c", ico_turnhead), ("icon_q4_d", ico_water)],
    5: [("icon_q5_a", ico_itch), ("icon_q5_b", ico_ache), ("icon_q5_c", ico_numb), ("icon_q5_d", ico_drycast)],
}
for q, lst in ICONS.items():
    for name, fn in lst:
        save_icon(name, fn)
print("icons done:", sum(len(v) for v in ICONS.values()))
