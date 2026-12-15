#!/usr/bin/env python3
"""Build Emergency Quiz 4 speed-round reel (3 questions): timeline + voiceover.mp3 + index.html."""
import json, re
import numpy as np, soundfile as sf, lameenc

SR = 44100
meta = json.load(open("tts/segments_meta.json"))
D = {int(k): v["dur"] for k, v in meta.items()}
W = {int(k): v["words"] for k, v in meta.items()}
NQ = 3

def seg(n, t0):
    raw, sr = sf.read(f"tts/seg{n:02d}.wav")
    if raw.ndim > 1: raw = raw.mean(axis=1)
    return raw.astype(np.float64), t0

# ---------------- timeline ----------------
t1 = 0.35
hook_end = t1 + D[1] + 1.15

QUESTIONS = [
    dict(topic="ELECTRIC SHOCK", img="q1_shock.jpg",
         alt="Electrician working on live power lines",
         correct="a", ans_text="A. Cut the power before touching them",
         why="Electricity travels through you too. Kill the source, then help."),
    dict(topic="SEVERE BLEEDING", img="q2_bleeding.jpg",
         alt="Paramedic applying a pressure bandage to a bleeding arm",
         correct="c", ans_text="C. Press hard and keep pressing",
         why="Pressure stops bleeding. Lifting the cloth rips the clot off."),
    dict(topic="HEAD INJURY", img="q3_headinjury.jpg",
         alt="Man holding his head in pain after a fall",
         correct="b", ans_text="B. Call 911 \u2014 vomiting is a red flag",
         why="Repeated vomiting after a head injury signals brain bleeding."),
]

qs = []
prev_end = hook_end
for i, q in enumerate(QUESTIONS, 1):
    n_q, n_o, n_c, n_r = 4*(i-1)+2, 4*(i-1)+3, 4*(i-1)+4, 4*(i-1)+5
    tq = prev_end + 1.15
    to = tq + D[n_q] + 0.45
    tc = to + D[n_o] + 0.55
    reveal = tc + D[n_c] + 0.30
    end = reveal + D[n_r] + 1.35
    letters = {}
    li = 0
    for w in W[n_o]:
        if li < 4 and w["w"].upper() == "ABCD"[li]:
            letters["abcd"[li]] = round(to + w["t"] + 0.05, 2)
            li += 1
    assert len(letters) == 4, (i, letters)
    counts = []
    for w in W[n_c]:
        if w["w"].lower() in ("three", "two", "one"):
            counts.append(round(tc + w["t"], 2))
    assert len(counts) == 3, (i, counts)
    qs.append(dict(n=i, q=q, qStart=prev_end, tQ=tq, tO=to, tC=tc,
                   reveal=reveal, end=end, letters=letters, counts=counts,
                   segs=(n_q, n_o, n_c, n_r), d=(D[n_q], D[n_o], D[n_c], D[n_r])))
    prev_end = end

score_start = prev_end
t14 = score_start + 0.25
score_end = t14 + D[14] + 1.7
outro_start = score_end
t15 = outro_start + 0.3
TOTAL = round(t15 + D[15] + 1.5, 2)

# ---------------- voiceover.mp3 ----------------
total_samples = int((TOTAL + 1.0) * SR)
mix = np.zeros(total_samples)
def place(raw, t0):
    i = int(t0 * SR)
    j = min(i + len(raw), total_samples)
    mix[i:j] += raw[:j - i]

place(*seg(1, t1))
for q in qs:
    for n, t0 in zip(q["segs"], (q["tQ"], q["tO"], q["tC"], q["reveal"])):
        place(*seg(n, t0))
place(*seg(14, t14))
place(*seg(15, t15))

peak = np.abs(mix).max()
if peak > 0.89: mix *= 0.89 / peak
sf.write("tts/voiceover_full.wav", mix.astype(np.float32), SR)
enc = lameenc.Encoder()
enc.set_bit_rate(192); enc.set_in_sample_rate(SR); enc.set_channels(1); enc.set_quality(2)
pcm16 = (np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()
mp3 = enc.encode(pcm16) + enc.flush()
open("assets/voiceover.mp3", "wb").write(mp3)
print(f"voiceover.mp3: {len(mp3)/1024:.0f} KB, timeline TOTAL={TOTAL:.2f}s")

json.dump(dict(t1=t1, hook_end=hook_end, TOTAL=TOTAL, qs=qs,
               score_start=score_start, t14=t14, score_end=score_end,
               outro_start=outro_start, t15=t15),
          open("tts/timeline.json", "w"), indent=1, default=float)

# ---------------- index.html ----------------
ref = open("reference_quiz2.html").read()

TITLES = [
 ('title small', 'A coworker is being shocked by a <span class="red">live wire</span> and can\u2019t let go. What first?'),
 ('title', 'A deep cut is <span class="red">spurting blood.</span> What do you do first?'),
 ('title small', 'After a fall: headache and <span class="red">repeated vomiting.</span> What now?'),
]
OPT_TEXTS = [
 ["Cut the power before touching them", "Pull them away by the arm", "Splash water on the wire", "Wait for the shock to stop"],
 ["Lift the cloth to check", "Apply a tourniquet immediately", "Press hard with a clean cloth and keep pressing", "Rinse it under cold water"],
 ["Painkiller and coffee", "Call 911 \u2014 vomiting is a red flag", "Ice the bump and wait", "Help them walk it off"],
]

def option_html(qi, letter, idx):
    corr = QUESTIONS[qi]["correct"] == letter
    mark = '<div class="mark ok">\u2713</div>' if corr else '<div class="mark no">\u2715</div>'
    return (f'    <div class="option" id="q{qi+1}-{letter}"><div class="option-letter">{letter.upper()}</div>'
            f'<div class="option-text">{OPT_TEXTS[qi][idx]}</div>{mark}</div>')

scenes = []
scenes.append(f'''<div id="scene-hook" class="clip" data-start="0" data-duration="{hook_end:.2f}" data-track-index="1">
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="hook-shell">
    <div class="hook-badge">EMERGENCY QUIZ 4</div>
    <h1>Speed <span class="aqua">round.</span></h1>
    <p>Three emergency questions. Most people miss the last one.</p>
    <div class="hook-strip">KEEP SCORE</div>
  </div>
</div>''')
for qi, q in enumerate(qs):
    tcls, thtml = TITLES[qi]
    pct = (33.3, 66.6, 100)[qi]
    opts = "\n".join(option_html(qi, l, k) for k, l in enumerate("abcd"))
    scenes.append(f'''<div id="scene-q{qi+1}" class="clip" data-start="{q['qStart']:.2f}" data-duration="{q['end']-q['qStart']:.2f}" data-track-index="1">
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="progress-shell">
    <div class="progress-label"><span>QUESTION {qi+1} OF 3</span><span>{q['q']['topic']}</span></div>
    <div class="progress-track"><div class="progress-fill" style="width:{pct}%"></div></div>
  </div>
  <div class="topband">
    <div class="eyebrow">Question 0{qi+1}</div>
    <div class="{tcls}">{thtml}</div>
  </div>
  <div class="photo-frame">
    <img src="assets/{q['q']['img']}" alt="{q['q']['alt']}">
    <div class="scan-line" id="scan-q{qi+1}"></div>
  </div>
  <div class="options" id="opts-q{qi+1}">
{opts}
  </div>
  <div class="timer" id="timer-q{qi+1}"><div class="timer-ring" id="ring-q{qi+1}"></div><div class="timer-number" id="num-q{qi+1}">3</div></div>
  <div class="answer-banner" id="ans-q{qi+1}">
    <div class="answer-label">CORRECT ANSWER</div>
    <div class="answer-text">{q['q']['ans_text']}</div>
    <div class="answer-why">{q['q']['why']}</div>
  </div>
</div>''')
scenes.append('''<div id="scene-score" class="clip" data-start="{:.2f}" data-duration="{:.2f}" data-track-index="1">
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="topband">
    <div class="eyebrow">Final score</div>
    <div class="title">How many did you get <span class="aqua">right?</span></div>
  </div>
  <div class="score-grid">
    <div class="score-card"><strong>0 \u2013 1</strong><span>Worth a refresher. Save this reel.</span></div>
    <div class="score-card"><strong>2</strong><span>Solid. One slipped away.</span></div>
    <div class="score-card"><strong>3</strong><span>Perfect. Share it with someone.</span></div>
  </div>
  <div class="score-cta">
    <h3>Comment your score out of 3</h3>
    <p>Then follow for the next speed round.</p>
  </div>
</div>'''.format(score_start, score_end - score_start))
scenes.append('''<div id="scene-outro" class="clip" data-start="{:.2f}" data-duration="{:.2f}" data-track-index="1">
  <div class="outro-logo-card"><img src="assets/logo.jpg" alt="MedMind Daily"></div>
  <div class="outro-copy">
    <h2>Healthcare explained <span class="aqua">simply.</span></h2>
    <p>Know the warning signs. Protect your health.</p>
  </div>
  <div class="follow-button">FOLLOW MEDMIND DAILY</div>
</div>'''.format(outro_start, TOTAL - outro_start))

SUBS = [
 'Emergency Quiz four. <span class="aqua">Speed round.</span> Three questions. Most people miss the last one. <span class="aqua">Keep score.</span>',
 'Question one. A coworker is being shocked by a live wire and can\u2019t let go. What do you do first?',
 'A. Cut the power. B. Pull them away. C. Splash water. D. Wait.',
 'Three. Two. One.',
 'The answer is <span class="green">A.</span> Never touch them. Cut the power, or use something dry and non-conductive. Then call 911.',
 'Question two. A deep cut is spurting blood. What do you do first?',
 'A. Peek under the cloth. B. Tourniquet. C. Press hard and keep pressing. D. Rinse it.',
 'Three. Two. One.',
 'The answer is <span class="green">C.</span> Firm, continuous pressure. Don\u2019t peek, don\u2019t stop. Call 911 if it soaks through.',
 'Question three. After a fall, someone has a headache and keeps vomiting. What now?',
 'A. Painkiller and coffee. B. Call 911. C. Ice and wait. D. Walk it off.',
 'Three. Two. One.',
 'The answer is <span class="green">B.</span> Vomiting after a head injury is a red flag for brain bleeding. Emergency care now.',
 'How many did you get right? <span class="aqua">Comment your score out of three.</span>',
 'Healthcare explained <span class="aqua">simply.</span> Know the warning signs.',
]
assert len(SUBS) == 15

sub_times = [(t1, D[1] + 0.35)]
for q in qs:
    sub_times += [(q["tQ"], q["d"][0] + 0.35), (q["tO"], q["d"][1] + 0.35),
                  (q["tC"] + 0.05, q["d"][2] + 0.25), (q["reveal"] + 0.1, q["d"][3] + 0.4)]
sub_times += [(t14, D[14] + 0.4), (t15, D[15] + 0.4)]
assert len(sub_times) == 15

# replace scene block AND subtitle divs (only 15 of them)
start = ref.index('<div id="scene-hook"')
sub_layer_start = ref.index('<div class="subtitle-layer">')
layer_close = ref.index("\n</div>", sub_layer_start)
sub_html = "\n".join(f'  <div class="subtitle" id="s{k+1}">{text}</div>'
                     for k, text in enumerate(SUBS))
sub_layer = f'<div class="subtitle-layer">\n{sub_html}\n</div>'
out = ref[:start] + "\n".join(scenes) + "\n\n" + sub_layer + ref[layer_close + len("\n</div>"):]

# head-level replacements
out = out.replace("<title>MedMind Daily | Emergency Quiz 2</title>",
                  "<title>MedMind Daily | Emergency Quiz 4</title>")
out = out.replace('data-start="0" data-duration="204"',
                  f'data-start="0" data-duration="{TOTAL}"', 1)
out = re.sub(r'<audio id="voiceover" src="voiceover\.mp3"([^>]*?)data-duration="204"',
             f'<audio id="voiceover" src="assets/voiceover.mp3"\\1data-duration="{TOTAL}"', out)

# showScene lines: retime 5, delete q4-q6
scene_times = dict(hook=(0, hook_end), score=(score_start, score_end - score_start),
                   outro=(outro_start, TOTAL - outro_start))
for qi, q in enumerate(qs, 1):
    scene_times[f"q{qi}"] = (q["qStart"], q["end"] - q["qStart"])
all_scenes = list(re.finditer(r'showScene\("#scene-(\w+)",[\d.]+,[\d.]+\);\n?', out))
res, last = [], 0
for m in all_scenes:
    res.append(out[last:m.start()])
    if m.group(1) not in ("q4", "q5", "q6"):
        s, d = scene_times[m.group(1)]
        res.append(f'showScene("#scene-{m.group(1)}",{s:.2f},{d:.2f});\n')
    last = m.end()
res.append(out[last:])
out = "".join(res)

# buildQuestion blocks: replace first 3, delete last 3
bq_blocks = list(re.finditer(r'buildQuestion\(\{.*?\}\);\n?', out, re.S))
assert len(bq_blocks) == 6, len(bq_blocks)
def _bq(i):
    q = qs[i]
    corr = f"q{i+1}-{QUESTIONS[i]['correct']}"
    wrong = ",".join(f'"q{i+1}-{l}"' for l in "abcd" if l != QUESTIONS[i]["correct"])
    opts = ",".join(f'{l}:{{start:{q["letters"][l]:.2f}}}' for l in "abcd")
    return ('buildQuestion({\n  id:"q%d",qStart:%.2f,sceneEnd:%.2f,\n'
            '  countTimes:[%.2f,%.2f,%.2f],revealAt:%.2f,\n'
            '  correct:"%s",wrong:[%s],\n  options:{%s}\n});\n' % (
            i + 1, q["qStart"], q["end"], q["counts"][0], q["counts"][1], q["counts"][2],
            q["reveal"], corr, wrong, opts))
res, last = [], 0
for m, i in zip(bq_blocks, range(6)):
    res.append(out[last:m.start()])
    res.append(_bq(i) if i < NQ else "")
    last = m.end()
res.append(out[last:])
out = "".join(res)

# showSubtitle lines: 27 -> 15
subs_js = list(re.finditer(r'showSubtitle\("#s(\d+)",[\d.]+,[\d.]+\);\n?', out))
assert len(subs_js) == 27, len(subs_js)
res, last = [], 0
for k, m in enumerate(subs_js):
    res.append(out[last:m.start()])
    if k < 15:
        s, d = sub_times[k]
        res.append(f'showSubtitle("#s{m.group(1)}",{s:.2f},{d:.2f});\n')
    last = m.end()
res.append(out[last:])
out = "".join(res)

# score/outro animation + sound times
pairs = [("194.8", f"{score_start+0.1:.2f}"), ("195.2", f"{score_start+0.5:.2f}"),
         ("196.1", f"{score_start+1.4:.2f}"), ("196.8", f"{score_start+2.1:.2f}"),
         ("200.25", f"{outro_start+0.05:.2f}"), ("200.7", f"{outro_start+0.5:.2f}"),
         ("201.1", f"{outro_start+0.9:.2f}"), ("194.7", f"{score_start:.2f}"),
         ("195.3", f"{score_start+0.6:.2f}"), ("195.6", f"{score_start+0.9:.2f}"),
         ("195.9", f"{score_start+1.2:.2f}"), ("200.2", f"{outro_start:.2f}"),
         ("203.999", f"{TOTAL-0.001:.3f}"), ("ambience(0,204)", f"ambience(0,{TOTAL})")]
for a, b in pairs:
    out = out.replace(a, b)

# scheduleQuestionSounds x6: replace first 3, delete last 3
sq_blocks = list(re.finditer(r'  scheduleQuestionSounds\([\d.,\[\]]+\);\n?', out))
assert len(sq_blocks) == 6, len(sq_blocks)
res, last = [], 0
for m, i in zip(sq_blocks, range(6)):
    res.append(out[last:m.start()])
    if i < NQ:
        q = qs[i]
        opts = ",".join(f"{q['letters'][l]:.2f}" for l in "abcd")
        res.append(f'  scheduleQuestionSounds({q["qStart"]:.2f},[{opts}],'
                   f'[{q["counts"][0]:.2f},{q["counts"][1]:.2f},{q["counts"][2]:.2f}],{q["reveal"]:.2f});\n')
    last = m.end()
res.append(out[last:])
out = "".join(res)

open("index.html", "w").write(out)
print(f"index.html written: {len(out)} bytes, TOTAL={TOTAL}s, subs=15, questions=3")
