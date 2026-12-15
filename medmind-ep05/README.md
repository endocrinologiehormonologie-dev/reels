# MedMind Daily — Episode 05: Emergency Quiz 4 (Speed Round)

3-question emergency-quiz Facebook Reel (9:16, 1080×1920, 30 fps, ~99 s).

## Questions
| # | Topic | Correct | Image |
|---|-------|---------|-------|
| 1 | Electric shock (live wire) | A — Cut the power first | `assets/q1_shock.jpg` |
| 2 | Severe bleeding | C — Press hard and keep pressing | `assets/q2_bleeding.jpg` |
| 3 | Head injury with vomiting | B — Call 911, red flag | `assets/q3_headinjury.jpg` |

## Pipeline
1. `tts_build.py` — 15 TTS segments, `en-US-AvaMultilingualNeural` (rate +10%, pitch +2Hz), word-boundary timestamps → `tts/seg01..15.mp3`, `tts/segments_meta.json`
2. `build_reel.py` — timeline from real TTS durations + word offsets, assembles `assets/voiceover.mp3`, generates `index.html` from `reference_quiz2.html` (3 questions; q4–q6 machinery deleted)
3. `render_frames.py` — headless Chromium frame capture at 30 fps → `render_local.html` (local GSAP)
4. `build_video.py` — numpy Web-Audio SFX port (tick/clock/chime/pop/whoosh/ambience, GAIN 2.2) mixed over voiceover → `final_mix.wav` (gitignored) → H.264 + AAC MP4

## Timing map (seconds)
- Hook 0.35–8.29 · Q1 8.29–34.27 · Q2 34.27–60.41 · Q3 60.41–85.98 · Score 85.98–92.71 · Outro 92.71–99.21

## Assets
- Photos: [Pexels 2898199](https://www.pexels.com/photo/2898199/) (electrician), [Pexels 6520110](https://www.pexels.com/photo/6520110/) (pressure bandage), [Pexels 11091976](https://www.pexels.com/photo/11091976/) (head pain)
- Logos: user-uploaded `logo.jpg`, `logo-transparent.png`
- Voiceover: Microsoft Edge neural voice "Ava" (en-US)

## Outputs
- `index.html` — hyperframes reel (playable, self-timed)
- `MedMind_Daily_Episode_05_Speed_Round_Quiz.mp4` — final render
- `caption_facebook.md` — ready-to-paste Facebook caption
