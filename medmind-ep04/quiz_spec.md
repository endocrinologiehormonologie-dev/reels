# MedMind Daily — Emergency Quiz 3 (Episode 04) — Quiz Spec

Format: identical to `reference_quiz2.html` (9:16, 1080×1920, hyperframes clips,
progress bar → photo frame → 4 options → 3-2-1 timer → answer banner → one
subtitle at a time → score cards → outro). Target runtime ≈ 205–215 s.

No topic overlap with Quiz 2 (anaphylaxis, hypoglycemia, heart attack, eye
chemical burn, heat stroke, fracture) or Episode 03 (aortic dissection, asthma,
GI bleed, meningitis, pulmonary edema, adrenal crisis).

| # | Scene tag | Topic | Question (title band) | Options (correct in bold) | Answer | Why (banner + voiceover) |
|---|---|---|---|---|---|---|
| 1 | CHOKING | Adult choking | A dinner companion clutches their throat. They **can't speak, cough, or breathe.** What first? | A. Give them water to drink · **B. Back blows between the shoulder blades** · C. Pat their back gently · D. Wait for the coughing to stop | **B** | Five firm back blows between the shoulder blades; if that fails, abdominal thrusts; call 911 if it doesn't clear. |
| 2 | STROKE | Stroke (FAST) | Sudden face droop, arm weakness, and **slurred speech.** What first? | A. Give an aspirin · B. Offer water in small sips · **C. Call 911 and note the time** · D. Let them sleep it off | **C** | Call 911 immediately and note the exact time symptoms started — stroke treatments are time-dependent. Nothing by mouth. |
| 3 | SEIZURE | Seizure first aid | Someone collapses and is **convulsing.** What is the right move? | **A. Time it, clear the area, turn them on their side when it ends** · B. Hold them still · C. Put a spoon in their mouth · D. Splash water on their face | **A** | Never restrain and never put anything in the mouth. Clear objects, cushion the head, roll onto the side when it stops. Call 911 if > 5 minutes. |
| 4 | BURN | Scald burn | A hand is scalded by boiling water and the skin is **blistered.** What first? | A. Ice directly on the skin · B. Pop the blisters · C. Butter or toothpaste · **D. Cool running water for 20 minutes** | **D** | Cool running water ≥ 20 min. Never ice, butter, or toothpaste; never pop blisters. Cover loosely and seek care. |
| 5 | NOSEBLEED | Heavy nosebleed | A heavy **nosebleed** starts. Which is correct? | A. Tilt the head back · **B. Pinch the soft part and lean forward 10 minutes** · C. Pack tissue deep inside · D. Blow the nose gently once | **B** | Sit, lean forward, pinch the soft part of the nose 10 minutes without releasing. Tilting back sends blood down the throat. |
| 6 | OVERDOSE | Opioid overdose | Unresponsive with **slow, shallow breathing** after a suspected opioid overdose. What first? | A. A cold shower · B. Wait for them to wake up · **C. Naloxone, call 911, rescue breaths** · D. Walk them around | **C** | Give naloxone if available, call 911, start rescue breaths. Slow breathing is what kills. |

Correct answer sequence: **B, C, A, D, B, C**.

## Image plan (my choices — to be sourced/downloaded at build step)

| # | File | Image choice (subject) | Alt text |
|---|---|---|---|
| 1 | `q1_choking.jpg` | Adult at a dinner table clutching their throat, another guest standing to help | Bystander about to give back blows to a choking adult at a dinner table |
| 2 | `q2_stroke.jpg` | Face-droop scene (asymmetric face), a second person on the phone to 911 | Caller phoning 911 beside a person with facial droop and arm weakness |
| 3 | `q3_seizure.jpg` | Person in recovery position on a cleared floor, cushion under head, bystander checking watch | Bystander timing a seizure with the person rolled onto their side |
| 4 | `q4_burn.jpg` | Hand held under a running cool-water tap, blistered skin | Hand cooled under running water after a scald burn |
| 5 | `q5_nosebleed.jpg` | Person sitting, head tilted forward, pinching the soft part of the nose | Person leaning forward pinching the soft part of the nose during a nosebleed |
| 6 | `q6_overdose.jpg` | Naloxone nasal spray held in one hand, other hand dialing 911 | Naloxone nasal spray and a phone calling 911 beside an unresponsive person |

Sourcing: free-license stock (Unsplash / Pexels / Wikimedia) matching each
subject, cropped to the 952×520 photo frame; fallback is the Episode 03 style
procedural clinical illustration if a subject cannot be licensed cleanly.
Each answer option also gets a 1:1 icon crop (`q{n}{letter}_sq.png`), same
pipeline as Episode 03.
