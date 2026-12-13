# MedMind Daily — Emergency Quiz 3 (Episode 04)

Facebook Reel source in the same hyperframes HTML format as Emergency Quiz 2
(9:16, 1080×1920, total 211.48 s). Everything (questions, options, images,
voiceover, timings) was produced in this project — no external voiceover or
timing inputs required.

## Deliverables

- **`MedMind_Daily_Episode_04_Emergency_Quiz_3.mp4`** — final rendered video: 3:31.5, 1080×1920, 30 fps, H.264 High + AAC 160k, voiceover + synthesized SFX/music bed, QC contact sheet in `qc_sheet_ep04.jpg`.
- **`index.html`** — the complete editable reel (hyperframes renderer or any browser; auto-plays `assets/voiceover.mp3`, Web Audio SFX, GSAP timeline).
- `build_video.py` + `render_frames.py` — full local re-render pipeline (headless Chromium frame capture → SFX synthesis → ffmpeg encode).
- `assets/voiceover.mp3` — generated voiceover: **en-US-Ava (female, US, expressive, +10% rate)**, 44.1 kHz, 192 kbps, 212.8 s.
- `assets/` — 6 question photos (Pexels free license), logos.
- `reference_quiz2.html` — Emergency Quiz 2 reel kept as the format reference.
- `tts/segments_meta.json` — per-segment durations + word-level timestamps (master clock).
- `tts/timeline.json` — computed output timeline.
- `tts_build.py` / `build_reel.py` — reproducible build: `python3 tts_build.py && python3 build_reel.py`.

## Quiz (correct answers: B, C, A, D, B, C)

1. **Choking** — back blows between the shoulder blades (then abdominal thrusts; 911 if it doesn't clear)
2. **Stroke (FAST)** — call 911 and note the exact time (time-dependent care, nothing by mouth)
3. **Seizure** — time it, clear the area, recovery position after (never restrain; nothing in the mouth; 911 if > 5 min)
4. **Scald burn** — cool running water 20 min (never ice/butter/toothpaste, never pop blisters)
5. **Nosebleed** — pinch the soft part, lean forward 10 min (never tilt back)
6. **Opioid overdose** — naloxone, call 911, rescue breaths

## Timing map (voiceover-driven, from real TTS audio)

| Q | Scene start | Question VO | Options VO from | Countdown | Reveal | Scene end |
|---|---|---|---|---|---|---|
| 1 | 7.57 | 8.72 | 15.73 | 26.02 | 28.60 | 39.04 |
| 2 | 39.04 | 40.19 | 47.04 | 56.89 | 59.49 | 69.82 |
| 3 | 69.82 | 70.97 | 76.98 | 87.19 | 89.77 | 103.38 |
| 4 | 103.38 | 104.53 | 111.09 | 120.84 | 123.37 | 134.52 |
| 5 | 134.52 | 135.67 | 140.43 | 152.20 | 154.70 | 165.48 |
| 6 | 165.48 | 166.63 | 175.38 | 185.06 | 187.69 | 197.29 |

Hook 0.35–7.57 · Score 197.29–204.98 · Outro 204.98–211.48, fade end 211.48.
Each question scene follows the Quiz 2 rhythm: question band → photo frame →
option cards lighting up as each letter is spoken → 3-2-1 timer → ✓/✕ marks →
green answer banner → one synchronized subtitle at a time.

## Image credits (Pexels free license)

| File | Pexels photo |
|---|---|
| q1_choking.jpg | 5712690 (cottonbro studio) |
| q2_stroke.jpg | 7551686 (Kampus Production) |
| q3_seizure.jpg | 6520061 (RDNE Stock project) |
| q4_burn.jpg | 11614346 (ZUMRAD NORMATOVA) |
| q5_nosebleed.jpg | 7691779 |
| q6_overdose.jpg | 21792122 (Image Hunter) |
