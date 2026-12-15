# MedMind Daily — Episode 07: "SOS Chat"

A 9:16 (1080×1920, 30 fps) emergency-quiz reel in a brand-new **iMessage chat-story format**:
a friend texts you an emergency, three reply chips pop in, a 7-second send-ring timer drains,
your bubble whooshes into the thread, the friend reacts, and a green verdict strip stamps the
correct answer. OLED-black UI, no stock photos — everything is typed chat.

**Final video:** `MedMind_Daily_Episode_07_SOS_Chat.mp4` — 3:04.63, 1080×1920, H.264 + AAC.

## Rounds (correct reply in bold)

| # | Emergency | Reply chips | Correct | Spoken key |
|---|-----------|-------------|---------|------------|
| 1 | Drowning — "he's not breathing!!" | Wait for water / **911 on speaker + rescue breaths** / Hold upside down | 2 | "two" |
| 2 | Low blood sugar — dizzy, sweating | **Juice or regular soda, NOW** / Insulin shot / Walk it off | 1 | "one" |
| 3 | Hypothermia — cold and shivering | **Dry clothes + blanket, core first** / Hot bath / Rub limbs hard | 1 | "one" |
| 4 | Anaphylaxis — "throat is closing" | Antihistamine pill / Wait & watch / **EpiPen outer thigh + 911** | 3 | "three" |

## What plays, step by step (per round)

1. **qStart** — chat header + input bar slide in, whoosh.
2. **tQ** — friend "typing…" dots bounce, keyboard ticks, then message bubbles pop in (`back.out`), message-pop sound.
3. **tO** — three reply chips slam in one by one, timed to the spoken "Option one / two / three" word offsets.
4. **tC** — send button ring drains (SVG arc, 7→0 countdown), 10 ticks; at zero: alarm + screen shake.
5. **reveal** — riser sweep, your bubble whooshes in from the right, chosen chip highlights red→gradient, wrong chips dim to 25%.
6. **t3** — friend types again, reacts ("he's coughing!! omg omg"), then the green **verdict strip** springs in with a sparkle ding.
7. The header pill ticks up: `SAVED 1/4 → 4/4`.

Then a **score scene** ("How many lives did you save? Comment your score out of 4") and an
**outro** with the MedMind logo.

## Voice

`en-US-AriaNeural` (American female, expressive/surprised), rate +8%, pitch +4Hz.
19 segments; chip-pop times are derived from the word-boundary offsets of "one/two/three"
in each options segment (correct keys deliberately varied: 2, 1, 1, 3 so the position never
telegraphs the answer).

## Audio mix

- Voiceover (Aria) as the bed.
- Chat SFX port (numpy): message pop, keyboard ticks, send whoosh, chip pops, countdown
  ticks, alarm, riser, sparkle ding (C5-E5-G5-C6), final fanfare (G4-B4-D5-G5).
- Synthesized 124 BPM synth-pop music bed (Am–F–C–G) scaled to ~10% of the mix.

## Build pipeline

```
tts_build.py      → tts/seg01..19.mp3/.wav + segments_meta.json + timeline.json
build_reel.py     → index.html (GSAP paused timeline, SCHED JSON) + assets/voiceover.mp3
render_local.html → index.html with local gsap + hidden start overlay (for headless capture)
render_frames.py  → 5539 PNG/JPEG frames via headless Chromium (playwright), seek per frame
build_video.py    → numpy SFX + music bed + voiceover → final_mix.wav → libx264 MP4
```

## Files

- `index.html` / `render_local.html` — playable reel (open in a browser, tap to start).
- `MedMind_Daily_Episode_07_SOS_Chat.mp4` — final render.
- `caption_facebook.md` — ready-to-post Facebook caption + hashtags.
- `qc/` — smoke frames + contact sheet.
- `tts/` — per-segment TTS, metadata, timeline (regenerable WAVs gitignored).

## Rebuild

```bash
python3 tts_build.py
python3 build_reel.py
LD_LIBRARY_PATH=/home/appuser/chromelibs/usr/lib/x86_64-linux-gnu:/home/appuser/chromelibs/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=/tmp/fonts.conf python3 render_frames.py /workspace/render_frames_ep07
python3 build_video.py
```
