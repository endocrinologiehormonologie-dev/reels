#!/usr/bin/env python3
"""Generate per-segment TTS with word-boundary timings for the 3-question speed round."""
import asyncio, json, os
import numpy as np, soundfile as sf
import edge_tts

VOICE = "en-US-AvaMultilingualNeural"   # female, US, expressive/high energy
RATE = "+10%"
PITCH = "+2Hz"
SR = 44100

SEGMENTS = {
 1:"Emergency Quiz four. Speed round. Three questions. Most people miss the last one. Keep score.",
 2:"Question one. A coworker is being shocked by a live wire and can't let go. What do you do first?",
 3:"A. Cut the power. B. Pull them away. C. Splash water. D. Wait.",
 4:"Three. Two. One.",
 5:"The answer is A. Never touch them. Cut the power or use something dry and non-conductive, then call 911.",
 6:"Question two. A deep cut is spurting blood. What do you do first?",
 7:"A. Peek under the cloth. B. Tourniquet right away. C. Press hard and keep pressing. D. Rinse it.",
 8:"Three. Two. One.",
 9:"The answer is C. Firm, continuous pressure. Don't peek, don't stop. Call 911 if it soaks through.",
 10:"Question three. After a fall, someone complains of a headache and keeps vomiting. What now?",
 11:"A. Painkiller and coffee. B. Call 911. C. Ice and wait. D. Walk it off.",
 12:"Three. Two. One.",
 13:"The answer is B. Vomiting after a head injury is a red flag for brain bleeding. Emergency care now.",
 14:"How many did you get right? Comment your score out of three, and follow for the next round.",
 15:"Healthcare explained simply. Know the warning signs. Protect your health.",
}

async def synth(n, text):
    mp3_path = f"tts/seg{n:02d}.mp3"
    wav_path = f"tts/seg{n:02d}.wav"
    com = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "t": chunk["offset"] / 1e7,
                    "d": chunk["duration"] / 1e7,
                    "w": chunk["text"],
                })
    raw, sr = sf.read(mp3_path)
    if raw.ndim > 1:
        raw = raw.mean(axis=1)
    if sr != SR:
        idx = np.arange(0, len(raw) * SR / sr) / (SR / sr)
        raw = np.interp(idx, np.arange(len(raw)), raw)
    sf.write(wav_path, raw.astype(np.float32), SR)
    return n, words, len(raw) / SR

async def main():
    os.makedirs("tts", exist_ok=True)
    results = await asyncio.gather(*(synth(n, t) for n, t in SEGMENTS.items()))
    meta = {}
    for n, words, dur in results:
        meta[str(n)] = {"text": SEGMENTS[n], "dur": round(dur, 3), "words": words}
        print(f"seg{n:02d}: {dur:5.2f}s  {len(words):2d} words")
    json.dump(meta, open("tts/segments_meta.json", "w"), indent=1)

asyncio.run(main())
