# MedMind Daily — Episode 05: Emergency Space Quiz

Facebook Reel (9:16, 1080×1920, 30 fps, H.264 High + AAC 192k, 2:20.0) built from the
uploaded voiceover and logo with the dark futuristic "medical knowledge from the future"
theme: deep-space environment, holographic glass interfaces, particle transitions.

## Deliverable

- **`MedMind_Daily_Episode_05.mp4`** — final render.
- `qc_sheet.jpg` — 37-frame QC contact sheet of the final MP4.

## Editable project

- `render.py` — full frame renderer (starfield with continuous camera travel, intro logo
  approach + HUD assembly, question scenes with depth entrances, 3-2-1 holographic
  countdown, teal reveal + light sweep + check, particle scene transitions, brand outro).
  Re-render with `FFMPEG=<ffmpeg path> python3 render.py` (QC sheet: `python3 render.py --qc`).
- `build_audio.py` — narration assembly (inserts exactly 3.0 s of silence after option D of
  each question for the countdown), space-ambient music bed with narration-aware ducking,
  SFX (sweeps, shimmer, option pops, countdown sub-tick + tick, reveal chime). Writes
  `final_mix.wav` and `timeline.json`.
- `transcript_raw.json` — word-level timestamps of the uploaded voiceover (faster-whisper
  `small`), master clock for all sync.
- `make_assets.py` — logo white-background removal (border flood fill, interior whites and
  colors untouched) + five holographic medical illustrations + 20 option icons.
- `assets/` — processed logo, illustrations, icons, voiceover, logo.
- `fonts/` — Poppins (SIL Open Font License).

## Timing map (output timeline, after 5 × 3 s countdown silences)

| Element | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| Title | 5.4 | 31.4 | 57.7 | 80.1 | 101.4 |
| Options A–D | 10.0–16.3 | 36.8–43.6 | 62.3–68.0 | 82.3–89.4 | 106.7–113.8 |
| Countdown start | 18.4 | 45.5 | 70.3 | 91.1 | 115.6 |
| Reveal | 21.8 | 48.8 | 73.7 | 94.5 | 118.9 |
| Explanation | 25.0 | 50.7 | 74.6 | 95.6 | 118.9 |

Correct answers: C, B, D, A, C. Intro 0–4.7 (space travel → logo approach →
"WOULD YOU KNOW WHAT TO DO?"), outro 121.1–140.0 (logo reveal, score CTA, disclaimer,
fade out).

## Verification

- Safe-zone pixel QC on the final MP4: 0 violations (content inside y 14%–70%, 90 px margins).
- Countdown windows: narration RMS = 0 (music/ticks only) for all five; voiceover resumes
  exactly at countdown end on every question.
- Countdown present after option D in all 5 questions; teal correct card + check at every
  reveal; all content in original order with exact supplied text.

## Dependencies

`pillow`, `numpy`, `soundfile`, `imageio-ffmpeg` (or a system `ffmpeg`),
`faster-whisper` (only to regenerate `transcript_raw.json`).
