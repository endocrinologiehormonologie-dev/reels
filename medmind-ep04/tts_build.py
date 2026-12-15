#!/usr/bin/env python3
"""Generate per-segment TTS with word-boundary timings + assemble voiceover track."""
import asyncio, json, os
import numpy as np, soundfile as sf, lameenc
import edge_tts

VOICE = "en-US-AvaMultilingualNeural"   # female, US, expressive/high energy
RATE = "+10%"
PITCH = "+2Hz"
SR = 44100

SEGMENTS = {
 1:"Emergency Quiz three. Six new questions. Most people miss at least two. Keep score.",
 2:"Question one. A dinner companion is choking. They can't speak, cough, or breathe. What do you do first?",
 3:"A. Give them water. B. Back blows between the shoulder blades. C. Pat their back gently. D. Wait for the coughing to stop.",
 4:"Three. Two. One.",
 5:"The answer is B. Five firm back blows between the shoulder blades. If that fails, abdominal thrusts. And if it doesn't clear, call 911.",
 6:"Question two. Sudden face droop, arm weakness, and slurred speech. What do you do first?",
 7:"A. Give an aspirin. B. Offer water in small sips. C. Call 911 and note the time. D. Let them sleep it off.",
 8:"Three. Two. One.",
 9:"The answer is C. Call 911 immediately and note the exact time the symptoms started. Stroke treatments are time-dependent. Nothing to eat or drink.",
 10:"Question three. Someone collapses and starts convulsing. What is the right move?",
 11:"A. Time it, clear the area, and turn them on their side when it ends. B. Hold them still. C. Put a spoon in their mouth. D. Splash water on their face.",
 12:"Three. Two. One.",
 13:"The answer is A. Never restrain them, and never put anything in their mouth. Time the seizure, cushion the head, and roll them onto their side when it stops. Call 911 if it lasts more than five minutes.",
 14:"Question four. A hand is scalded by boiling water and the skin is blistered. What do you do first?",
 15:"A. Ice directly on the skin. B. Pop the blisters. C. Butter or toothpaste. D. Cool running water for twenty minutes.",
 16:"Three. Two. One.",
 17:"The answer is D. Cool running water for at least twenty minutes. Never ice, butter, or toothpaste, and never pop the blisters. Cover loosely and get medical help.",
 18:"Question five. A heavy nosebleed starts. Which is correct?",
 19:"A. Tilt the head back. B. Pinch the soft part and lean forward for ten minutes. C. Pack tissue deep inside. D. Blow the nose gently once.",
 20:"Three. Two. One.",
 21:"The answer is B. Sit, lean forward, and pinch the soft part of the nose for ten minutes without letting go. Tilting the head back sends blood down the throat.",
 22:"Question six. A person is unresponsive with slow, shallow breathing after a suspected opioid overdose. What do you do first?",
 23:"A. A cold shower. B. Wait for them to wake up. C. Naloxone, call 911, and rescue breaths. D. Walk them around.",
 24:"Three. Two. One.",
 25:"The answer is C. Give naloxone if it's available, call 911, and start rescue breaths. Slow breathing is what kills here.",
 26:"How many did you get right this time? Comment your score out of six, and send this to someone who lives alone.",
 27:"Healthcare explained simply. Know the warning signs. Protect your health.",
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
