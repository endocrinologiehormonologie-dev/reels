#!/usr/bin/env python3
"""SOS Chat (ep07): TTS segments with word-boundary timings. Voice: Aria (en-US, expressive)."""
import asyncio, json, os
import numpy as np, soundfile as sf
import edge_tts

VOICE = "en-US-AriaNeural"
RATE = "+8%"
PITCH = "+4Hz"
SR = 44100

SEGMENTS = {
 1:"SOS Chat. Your friend is in trouble, and she's texting you. Four chats. One right reply each. Most people freeze on the last one. Keep score.",
 2:"Chat one. Your friend texts, panicking: her little brother was just pulled out of the pool. He's not breathing.",
 3:"Option one: wait for the water to drain from his lungs. Option two: call 911 on speaker and start rescue breaths. Option three: hold him upside down and shake.",
 4:"Seven seconds. What do you send?",
 5:"You send: 911 on speaker, rescue breaths now. She writes: he's coughing! Rescue breaths plus 911 is exactly the right call.",
 6:"Chat two. Your diabetic friend is shaky, sweaty, and suddenly confused. But she can still swallow.",
 7:"Option one: juice or regular soda, right now. Option two: tell her to take insulin. Option three: tell her to sleep it off.",
 8:"Seven seconds. What do you send?",
 9:"You send: juice, right now. Fast sugar lifts her glucose in minutes. Insulin would crash her further. Textbook reply.",
 10:"Chat three. Your friend fell through ice on a hike. He made it out, soaked, and he's shivering violently.",
 11:"Option one: dry clothes and a blanket, warm the core first. Option two: rub his arms and legs hard to warm him up. Option three: hand him a hot coffee.",
 12:"Seven seconds. What do you send?",
 13:"You send: dry layer, blanket, warm the core. Never rub the limbs, that sends cold blood back to the heart. And no coffee. Perfect.",
 14:"Last chat. Your friend ate something with nuts. Her throat is tightening, and hives are spreading fast.",
 15:"Option one: antihistamine pill and wait. Option two: small sips of cold water. Option three: EpiPen in the outer thigh, then 911.",
 16:"Seven seconds. What do you send?",
 17:"You send: EpiPen, outer thigh, then 911. Epinephrine is the only thing that stops anaphylaxis. Antihistamines are too slow. She's lucky it's you.",
 18:"Time's up! How many lives did you save? Comment your score out of four, and follow for the next SOS chat.",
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
