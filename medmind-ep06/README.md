# MedMind Daily — Episode 06: Beat the Clock (Emergency Quiz 5)

New-style quiz reel: **light "Beat the Clock"** format — cream paper background, black
poster typography, red-cross accents, neo-brutalist hard shadows, spring-slam animations.

## Format differences vs episodes 04–05
- Stopwatch with draining red arc (10 → 0) replaces the 3-2-1 ring
- Option cards slam in with spring bounce; green "SAVED ✔" stamp + confetti burst on reveal
- Alarm sting + screen rumble when the clock hits zero
- Live "SCORE x/4" chip updated after each answer
- New SFX set: slam, tick, alarm, stamp thud, confetti pop, chimes
- Built from scratch (no reference patching) — single template in `build_reel.py`

## Questions (key B, C, A, D)
| # | Topic | Correct | Image |
|---|-------|---------|-------|
| 1 | Asthma attack, no inhaler | B — Sit upright, keep calm | `assets/q1_asthma.jpg` |
| 2 | Snake bite | C — Leg still, below the heart | `assets/q2_snake.jpg` |
| 3 | Child swallowed cleaning product | A — Call Poison Control | `assets/q3_poison.jpg` |
| 4 | About to faint | D — Legs up, head down | `assets/q4_faint.jpg` |

## Pipeline
1. `tts_build.py` — 19 TTS segments (hook + 4×(question/options/clock/reveal) + score + outro), Ava en-US, rate +10%, pitch +2Hz, word boundaries → `tts/`
2. `build_reel.py` — timeline from real TTS durations + letter word-offsets, voiceover.mp3 assembly, generates `index.html` from scratch
3. `render_frames.py` — headless Chromium capture, 30 fps (needs `render_local.html`: local GSAP + hidden start overlay)
4. `build_video.py` — numpy SFX port mixed with voiceover → `final_mix.wav` (gitignored) → H.264 + AAC MP4

## Timing map (seconds)
- Hook 0.4–8.92 · Q1 8.92–38.47 · Q2 38.47–65.87 · Q3 65.87–92.64 · Q4 92.64–118.96 · Score 118.96–126.93 · Outro 126.93–133.31
(see `tts/timeline.json` for exact per-beat times)

## Assets
- Photos: [Pexels 30425668](https://www.pexels.com/photo/30425668/) (inhaler),
  [Pexels 9560352](https://www.pexels.com/photo/9560352/) (cobra),
  [Pexels 5217900](https://www.pexels.com/photo/5217900/) (cleaning products),
  [Pexels 7298391](https://www.pexels.com/photo/7298391/) (unwell woman)
- Logos: user-uploaded. Voice: Microsoft Edge neural "Ava" (en-US).
- Font: Inter Variable (render-only, ~/.fonts)

## Outputs
- `index.html` — playable reel (tap to start, self-timed, Web Audio SFX)
- `MedMind_Daily_Episode_06_Beat_The_Clock.mp4` — final render
- `caption_facebook.md` — ready-to-paste Facebook caption
