# MedMind Daily — Episode 04: Bone & Injury Quiz (5 questions)

Facebook Reel for "Medmind Daily" (9:16, 1080×1920, 30 fps, H.264 + AAC, 2:19.4).

## Deliverable

- **`MedMind_Daily_Episode_04.mp4`** — final render (voiceover-synced quiz, 3-2-1 countdown pauses, reveal + explanation per question).
- `qc_sheet.jpg` — 42-frame QC contact sheet of the rendered output.

## Editable project

- `render.py` — full frame renderer (timeline, animation, layouts). Re-render with `FFMPEG=<ffmpeg path> python3 render.py`.
- `build_audio.py` — narration assembly: splits the uploaded voiceover and inserts exactly 3.0 s of silence after option D of each question (the 3-2-1 countdown), procedural upbeat music bed (ducked under narration), SFX (whoosh / pop / tick / ding). Writes `final_mix.wav` (regenerate locally; not committed due to size).
- `transcript_raw.json` — word-level timestamps of the uploaded voiceover (faster-whisper `small`, master clock for all sync).
- `timeline.json` — output-timeline event map derived from the transcript.
- `assets/` — uploaded voiceover + logo (white background removed, no recolor/redraw), 5 question illustrations + 3 reveal diagrams (consistent 3D medical style, generated), 20 programmatic option icons, brain watermark extracted from the logo.
- `fonts/` — Poppins (SIL Open Font License).

## Timing map (output timeline)

| Element | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| Title | 4.9 | 26.4 | 50.2 | 75.7 | 100.8 |
| Options A–D | 9.0–15.7 | 31.2–38.0 | 56.4–62.6 | 83.8–89.4 | 109.9–115.3 |
| Countdown (3 s) | 16.1 | 40.3 | 65.1 | 91.5 | 117.1 |
| Reveal | 19.5 | 43.6 | 68.3 | 94.8 | 120.5 |
| Explanation | 20.1 | 44.2 | 69.0 | 95.4 | 121.1 |

Correct answers: B, C, A, D, B. Intro 0–4.9, outro 127.4–139.4.

## Brand / layout

- Background off-white `#F7FBFB` with subtle slow-moving medical shapes; navy `#004466` text/cards; teal `#0AABA0` accents and correct answer; rounded white cards with soft shadows; Poppins.
- Safe zone respected: nothing above y=14%, below y=70%, or within 90 px side margins (background fills the whole frame).
- Brain-icon watermark (from the logo, 60% opacity) top-left through all quiz scenes.
- Reveal swaps: Q1 femur highlighted teal on the skeleton, Q3 greenstick fracture diagram, Q5 wrist diagram with scaphoid in teal.
- On-screen text is limited to the script text supplied in the brief; no fabricated X-rays, no added medical facts.

## Dependencies

`pillow`, `numpy`, `soundfile`, `imageio-ffmpeg` (or a system `ffmpeg`), `faster-whisper` (only to regenerate `transcript_raw.json`).
