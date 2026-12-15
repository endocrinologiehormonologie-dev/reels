# MedMind Daily — Episode 06: Beat the Clock (Emergency Quiz 5)

New style: **light "Beat the Clock"** — cream paper background, black poster type, red-cross
accents, stopwatch with draining red bar (10s), option cards slam in with spring bounce,
green "SAVED" stamp + confetti on the answer, alarm rumble at zero, live score chip.

## Questions (correct key B, C, A, D)
| # | Topic | Correct | Image |
|---|-------|---------|-------|
| 1 | Asthma attack, no inhaler | B. Sit upright, keep calm | `assets/q1_asthma.jpg` |
| 2 | Snake bite | C. Leg still, below heart, get help | `assets/q2_snake.jpg` |
| 3 | Child swallowed cleaning product | A. Call Poison Control / 911 | `assets/q3_poison.jpg` |
| 4 | About to faint | D. Head between knees / legs up | `assets/q4_faint.jpg` |

## Voiceover — 19 segments (Ava, en-US, rate +10%, pitch +2Hz)
1. Hook — "Beat the Clock! Four emergencies. Ten seconds each. Most people freeze on the last one. Keep score."
2. Q1 question · 3. Q1 options · 4. Q1 clock line · 5. Q1 reveal
6. Q2 question · 7. Q2 options · 8. Q2 clock line · 9. Q2 reveal
10. Q3 question · 11. Q3 options · 12. Q3 clock line · 13. Q3 reveal
14. Q4 question · 15. Q4 options · 16. Q4 clock line · 17. Q4 reveal
18. Score CTA · 19. Outro

## Timing model
- tQ = qStart + 0.9 · tO = tQ + Dq + 0.5 · tC = tO + Do + 0.4
- watch drains tC → tC + Dc + 1.6 (ticks every 0.5s, alarm at zero)
- reveal = tC + Dc + 1.5 (SAVED stamp + confetti) · end = reveal + Dr + 1.2

## Assets
- Photos: [Pexels 30425668](https://www.pexels.com/photo/30425668/) (inhaler),
  [Pexels 9560352](https://www.pexels.com/photo/9560352/) (cobra),
  [Pexels 5217900](https://www.pexels.com/photo/5217900/) (cleaning products),
  [Pexels 7298391](https://www.pexels.com/photo/7298391/) (unwell woman)
- Logos: user-uploaded. Voice: Microsoft Edge neural "Ava".
