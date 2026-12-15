#!/usr/bin/env python3
"""Generate per-segment TTS with word-boundary timings for Beat the Clock (ep06)."""
import asyncio, json, os
import numpy as np, soundfile as sf
import edge_tts

VOICE = "en-US-AriaNeural"   # female, US, expressive/lively, "surprised" inflection
RATE = "+8%"
PITCH = "+4Hz"
SR = 44100

SEGMENTS = {
 1:"Beat the Clock! Four emergencies. Ten seconds each. Most people freeze on the last one. Keep score.",
 2:"Emergency one. An asthma attack, and the inhaler is gone. Struggling for every breath. What first?",
 3:"A. Coffee. B. Sit them upright and keep them calm. C. Lie them down flat. D. Cold water on the face.",
 4:"Ten seconds. What's your call?",
 5:"The answer is B. Upright opens the chest. Lying flat makes it worse. If there's no improvement, call 911.",
 6:"Emergency two. A snake bite on the leg. What's the right move?",
 7:"A. Cut and suck out the venom. B. Ice it. C. Keep the leg still and low, and get help. D. Run for help.",
 8:"Ten seconds. What's your call?",
 9:"The answer is C. Movement pumps venom through the body. Keep it still, below the heart, and call 911.",
 10:"Emergency three. A child swallowed a cleaning product and is conscious. First move?",
 11:"A. Call Poison Control right away. B. Make them vomit. C. Milk. D. Water to dilute it.",
 12:"Ten seconds. What's your call?",
 13:"The answer is A. Never induce vomiting, it burns twice. Call first, follow their instructions.",
 14:"Emergency four. Pale, sweaty, and about to pass out. What do you do?",
 15:"A. Water while standing. B. Slap the cheeks. C. Walk them around. D. Head between the knees, or legs up.",
 16:"Ten seconds. What's your call?",
 17:"The answer is D. Legs up sends blood back to the brain. Falling is the real danger here.",
 18:"Time's up! How many did you save? Comment your score out of four, and follow for the next round.",
 19:"Healthcare explained simply. Know the warning signs. Protect your health.",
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
