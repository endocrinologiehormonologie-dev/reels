# MedMind Daily — Episode 03: Six Emergency Room Cases

Facebook Reel (9:16, 1080×1920, 30 fps, H.264 + AAC, 5:37.5).

## Deliverable

- **`MedMind_Daily_Episode_03_FINAL_FIXED.mp4`** — final corrected video (one-synchronized-subtitle-at-a-time system, all caption overlaps removed).
- `medmind_ep03.mp4` — previous revision (kept for reference).

## Editable project

- `render.py` — full frame renderer (timeline, animation, layouts). Re-render with `python3 render.py`.
- `build_audio.py` — narration assembly (inserts exactly 4.0 s of silence after each "Think fast"), procedural music/SFX, narration-aware ducking. Writes `final_mix.wav` (regenerate locally; not committed due to size).
- `transcript.json` — word-level timestamps of the voiceover (master clock).
- `assets/` — 6 clinical main images, 24 answer icons (1:1 crops), intro/outro backgrounds, QC contact sheet (`qc_sheet.jpg`).
- `qc_sheet.jpg` — 42-frame QC contact sheet of the rendered output.

## Timing map (output timeline, after 6 × 4 s countdown silences)

| Element | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 |
|---|---|---|---|---|---|---|
| Title | 22.4 | 69.8 | 118.5 | 165.6 | 213.9 | 272.9 |
| Countdown start | 50.6 | 98.0 | 144.3 | 193.8 | 249.1 | 301.9 |
| Reveal | 56.1 | 103.6 | 149.8 | 198.3 | 254.6 | 307.4 |

Correct answers: C, B, A, D, C, B. Ending: 320.1–334.2, fade out by 337.5.
