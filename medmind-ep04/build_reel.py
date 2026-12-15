#!/usr/bin/env python3
"""Build Emergency Quiz 3 reel: timeline from real TTS timings + voiceover.mp3 + index.html."""
import json, re
import numpy as np, soundfile as sf, lameenc

SR = 44100
meta = json.load(open("tts/segments_meta.json"))
D = {int(k): v["dur"] for k, v in meta.items()}
W = {int(k): v["words"] for k, v in meta.items()}

def seg(n, t0):
    raw, sr = sf.read(f"tts/seg{n:02d}.wav")
    if raw.ndim > 1: raw = raw.mean(axis=1)
    return raw.astype(np.float64), t0

# ---------------- timeline ----------------
t1 = 0.35
hook_end = t1 + D[1] + 1.15

QUESTIONS = [
    dict(topic="CHOKING", img="q1_choking.jpg",
         alt="Bystander about to give back blows to a choking adult at a dinner table",
         correct="b", ans_text="B. Back blows, then abdominal thrusts",
         why="Five firm back blows between the shoulder blades. Call 911 if it doesn't clear."),
    dict(topic="STROKE", img="q2_stroke.jpg",
         alt="Family supporting an elderly man who suddenly cannot stand unaided",
         correct="c", ans_text="C. Call 911 and note the time",
         why="Stroke care is time-dependent. Nothing to eat or drink."),
    dict(topic="SEIZURE", img="q3_seizure.jpg",
         alt="Bystander helping a person lying on the ground after a seizure",
         correct="a", ans_text="A. Time it, protect, then side position",
         why="Never restrain or put anything in the mouth. Call 911 if over 5 minutes."),
    dict(topic="SCALD BURN", img="q4_burn.jpg",
         alt="Hand cooled under running water after a scald burn",
         correct="d", ans_text="D. Cool running water, 20 minutes",
         why="Never ice, butter, or toothpaste. Never pop blisters."),
    dict(topic="NOSEBLEED", img="q5_nosebleed.jpg",
         alt="Tissues and towel used during a heavy nosebleed",
         correct="b", ans_text="B. Lean forward and pinch 10 minutes",
         why="Tilting back sends blood down the throat."),
    dict(topic="OVERDOSE", img="q6_overdose.jpg",
         alt="Smartphone dialing 911 during an opioid overdose emergency",
         correct="c", ans_text="C. Naloxone, call 911, rescue breaths",
         why="Slow breathing is what kills. Check naloxone availability."),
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
    counts = []
    for w in W[n_c]:
        if w["w"].lower() in ("three", "two", "one"):
            counts.append(round(tc + w["t"], 2))
    qs.append(dict(n=i, q=q, qStart=prev_end, tQ=tq, tO=to, tC=tc,
                   reveal=reveal, end=end, letters=letters, counts=counts,
                   segs=(n_q, n_o, n_c, n_r), d=(D[n_q], D[n_o], D[n_c], D[n_r])))
    prev_end = end

score_start = prev_end
t26 = score_start + 0.25
score_end = t26 + D[26] + 1.7
outro_start = score_end
t27 = outro_start + 0.3
TOTAL = round(t27 + D[27] + 1.5, 2)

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
place(*seg(26, t26))
place(*seg(27, t27))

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
               score_start=score_start, t26=t26, score_end=score_end,
               outro_start=outro_start, t27=t27),
          open("tts/timeline.json", "w"), indent=1, default=float)

# ---------------- index.html ----------------
ref = open("reference_quiz2.html").read()

TITLES = [
 ('title small', 'A dinner companion is choking. They can\u2019t speak, cough, or <span class="red">breathe.</span> What first?'),
 ('title', 'Sudden face droop, arm weakness, and <span class="red">slurred speech.</span> What first?'),
 ('title small', 'Someone collapses and <span class="aqua">starts convulsing.</span> What is the right move?'),
 ('title small', 'A hand is scalded by boiling water. The skin is <span class="red">blistered.</span> What first?'),
 ('title', 'A heavy nosebleed starts. Which is <span class="aqua">correct?</span>'),
 ('title small', 'Unresponsive after a suspected overdose. Breathing is <span class="red">slow and shallow.</span> What first?'),
]
OPT_TEXTS = [
 ["Give them water to drink", "Back blows between the shoulder blades", "Pat their back gently", "Wait for the coughing to stop"],
 ["Give an aspirin", "Offer water in small sips", "Call 911 and note the time", "Let them sleep it off"],
 ["Time it, clear the area, turn them on their side when it ends", "Hold them still", "Put a spoon in their mouth", "Splash water on their face"],
 ["Ice directly on the skin", "Pop the blisters", "Butter or toothpaste", "Cool running water for 20 minutes"],
 ["Tilt the head back", "Pinch the soft part and lean forward 10 minutes", "Pack tissue deep inside", "Blow the nose gently once"],
 ["A cold shower", "Wait for them to wake up", "Naloxone, call 911, and rescue breaths", "Walk them around"],
]

def option_html(qi, letter, idx):
    corr = QUESTIONS[qi]["correct"] == letter
    mark = '<div class="mark ok">\u2713</div>' if corr else '<div class="mark no">\u2715</div>'
    return (f'    <div class="option" id="q{qi+1}-{letter}"><div class="option-letter">{letter.upper()}</div>'
            f'<div class="option-text">{OPT_TEXTS[qi][idx]}</div>{mark}</div>')

scenes = []
# hook
scenes.append(f'''<div id="scene-hook" class="clip" data-start="0" data-duration="{hook_end:.2f}" data-track-index="1">
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="hook-shell">
    <div class="hook-badge">EMERGENCY QUIZ 3</div>
    <h1>Could you <span class="aqua">still pass?</span></h1>
    <p>Six new emergency questions. Most people miss at least two.</p>
    <div class="hook-strip">KEEP SCORE</div>
  </div>
</div>''')
# questions
for qi, q in enumerate(qs):
    tcls, thtml = TITLES[qi]
    pct = (16.6, 33.3, 50, 66.6, 83.3, 100)[qi]
    opts = "\n".join(option_html(qi, l, k) for k, l in enumerate("abcd"))
    scenes.append(f'''<div id="scene-q{qi+1}" class="clip" data-start="{q['qStart']:.2f}" data-duration="{q['end']-q['qStart']:.2f}" data-track-index="1">
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="progress-shell">
    <div class="progress-label"><span>QUESTION {qi+1} OF 6</span><span>{q['q']['topic']}</span></div>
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
# score + outro (same design as reference)
scenes.append('''<div id="scene-score" class="clip" data-start="{:.2f}" data-duration="{:.2f}" data-track-index="1">
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="topband">
    <div class="eyebrow">Final score</div>
    <div class="title">How many did you get <span class="aqua">right this time?</span></div>
  </div>
  <div class="score-grid">
    <div class="score-card"><strong>0 \u2013 2</strong><span>Worth a refresher. Save this reel.</span></div>
    <div class="score-card"><strong>3 \u2013 4</strong><span>Solid basics. Keep building.</span></div>
    <div class="score-card"><strong>5 \u2013 6</strong><span>Strong. Share it with someone.</span></div>
  </div>
  <div class="score-cta">
    <h3>Comment your score out of 6</h3>
    <p>Then send this to the person who would need it most.</p>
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
 'Emergency Quiz three. Six new questions. Most people miss at least two. <span class="aqua">Keep score.</span>',
 'Question one. A dinner companion is choking. They can\u2019t speak, cough, or breathe. What do you do first?',
 'A. Water. B. Back blows between the shoulder blades. C. Pat gently. D. Wait.',
 'Three. Two. One.',
 'The answer is <span class="green">B.</span> Five firm back blows, then abdominal thrusts. Call 911 if it doesn\u2019t clear.',
 'Question two. Sudden face droop, arm weakness, and slurred speech. What do you do first?',
 'A. Aspirin. B. Water in sips. C. Call 911 and note the time. D. Sleep it off.',
 'Three. Two. One.',
 'The answer is <span class="green">C.</span> Call 911 and note the exact time. Stroke care is time-dependent.',
 'Question three. Someone collapses and starts convulsing. What is the right move?',
 'A. Time it, clear the area, side position after. B. Hold them. C. Spoon. D. Splash water.',
 'Three. Two. One.',
 'The answer is <span class="green">A.</span> Never restrain, never put anything in the mouth. Call 911 if over five minutes.',
 'Question four. A hand is scalded by boiling water and the skin is blistered. What first?',
 'A. Ice. B. Pop blisters. C. Butter or toothpaste. D. Cool running water twenty minutes.',
 'Three. Two. One.',
 'The answer is <span class="green">D.</span> Cool running water for at least twenty minutes. Never ice or butter.',
 'Question five. A heavy nosebleed starts. Which is correct?',
 'A. Tilt head back. B. Pinch the soft part, lean forward ten minutes. C. Pack tissue. D. Blow once.',
 'Three. Two. One.',
 'The answer is <span class="green">B.</span> Lean forward, pinch the soft part ten minutes. Never tilt back.',
 'Question six. Unresponsive, slow shallow breathing after a suspected opioid overdose. What first?',
 'A. Cold shower. B. Wait. C. Naloxone, call 911, rescue breaths. D. Walk them around.',
 'Three. Two. One.',
 'The answer is <span class="green">C.</span> Naloxone, call 911, rescue breaths. Slow breathing is what kills.',
 'How many did you get right this time? <span class="aqua">Comment your score out of six.</span>',
 'Healthcare explained <span class="aqua">simply.</span> Know the warning signs.',
]

# subtitle (start, duration) pairs in s1..s27 order
sub_times = [(t1, D[1] + 0.35)]
for q in qs:
    sub_times += [(q["tQ"], q["d"][0] + 0.35), (q["tO"], q["d"][1] + 0.35),
                  (q["tC"] + 0.05, q["d"][2] + 0.25), (q["reveal"] + 0.1, q["d"][3] + 0.4)]
sub_times += [(t26, D[26] + 0.4), (t27, D[27] + 0.4)]

sub_html = "\n".join(
    f'  <div class="subtitle" id="s{k+1}">{text}</div>'
    for k, text in enumerate(SUBS))
sub_layer = f'<div class="subtitle-layer">\n{sub_html}\n</div>'

start = ref.index('<div id="scene-hook"')
endm = ref.index('<div class="subtitle-layer">')
out = ref[:start] + "\n".join(scenes) + "\n\n" + sub_layer + "\n\n" + ref[endm:]

# head-level replacements
out = out.replace("<title>MedMind Daily | Emergency Quiz 2</title>",
                  "<title>MedMind Daily | Emergency Quiz 3</title>")
out = out.replace('data-start="0" data-duration="204"',
                  f'data-start="0" data-duration="{TOTAL}"', 1)
out = re.sub(r'<audio id="voiceover" src="voiceover\.mp3"([^>]*?)data-duration="204"',
             f'<audio id="voiceover" src="assets/voiceover.mp3"\\1data-duration="{TOTAL}"', out)

# JS replacements
lines = []
for m in re.finditer(r'showScene\("#scene-(\w+)",[\d.]+,[\d.]+\);', out):
    lines.append(m)
scene_times = dict(hook=(0, hook_end), score=(score_start, score_end - score_start),
                   outro=(outro_start, TOTAL - outro_start))
for qi, q in enumerate(qs, 1):
    scene_times[f"q{qi}"] = (q["qStart"], q["end"] - q["qStart"])
def _sub_scene(mm):
    s, d = scene_times[mm.group(1)]
    return f'showScene("#scene-{mm.group(1)}",{s:.2f},{d:.2f});'
out = re.sub(r'showScene\("#scene-(\w+)",[\d.]+,[\d.]+\);', _sub_scene, out)

bq_blocks = list(re.finditer(r'buildQuestion\(\{.*?\}\);', out, re.S))
assert len(bq_blocks) == 6, len(bq_blocks)
def _bq(i):
    q = qs[i]
    corr = f"q{i+1}-{QUESTIONS[i]['correct']}"
    wrong = ",".join(f'"{ "q%d-%s" % (i+1, l) }"' for l in "abcd" if l != QUESTIONS[i]["correct"])
    opts = ",".join(f'{l}:{{start:{q["letters"][l]:.2f}}}' for l in "abcd")
    return ('buildQuestion({\n  id:"q%d",qStart:%.2f,sceneEnd:%.2f,\n'
            '  countTimes:[%.2f,%.2f,%.2f],revealAt:%.2f,\n'
            '  correct:"%s",wrong:[%s],\n  options:{%s}\n});' % (
            i + 1, q["qStart"], q["end"], q["counts"][0], q["counts"][1], q["counts"][2],
            q["reveal"], corr, wrong, opts))
new_bq = [_bq(i) for i in range(6)]
res, last = [], 0
for m, nb in zip(bq_blocks, new_bq):
    res.append(out[last:m.start()]); res.append(nb); last = m.end()
res.append(out[last:])
out = "".join(res)

subs_js = list(re.finditer(r'showSubtitle\("#s(\d+)",[\d.]+,[\d.]+\);', out))
assert len(subs_js) == 27, len(subs_js)
it = iter(sub_times)
def _sub(mm):
    s, d = next(it)
    return f'showSubtitle("#s{mm.group(1)}",{s:.2f},{d:.2f});'
out = re.sub(r'showSubtitle\("#s(\d+)",[\d.]+,[\d.]+\);', _sub, out)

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

# scheduleQuestionSounds(qStart,[optionStarts],[countTimes],revealAt) x6
sq_blocks = list(re.finditer(r'scheduleQuestionSounds\([\d.,\[\]]+\);', out))
assert len(sq_blocks) == 6, len(sq_blocks)
res, last = [], 0
for m, i in zip(sq_blocks, range(6)):
    q = qs[i]
    opts = ",".join(f"{q['letters'][l]:.2f}" for l in "abcd")
    new_line = (f'scheduleQuestionSounds({q["qStart"]:.2f},[{opts}],'
                f'[{q["counts"][0]:.2f},{q["counts"][1]:.2f},{q["counts"][2]:.2f}],{q["reveal"]:.2f});')
    res.append(out[last:m.start()]); res.append(new_line); last = m.end()
res.append(out[last:])
out = "".join(res)

open("index.html", "w").write(out)
print("index.html written:", len(out), "bytes; TOTAL =", TOTAL)
