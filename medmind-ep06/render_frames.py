#!/usr/bin/env python3
"""Capture reel frames via headless Chromium (resumable)."""
import os, sys, time
from playwright.sync_api import sync_playwright

FPS = 30
TOTAL = 157.12
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/render_frames"
os.makedirs(OUT, exist_ok=True)
N = int(TOTAL * FPS) + 1

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    pg.add_init_script("window.__registerTimeline = tl => { window.__tl = tl; };")
    pg.goto("file:///workspace/github__endocrinologiehormonologie-dev__reels/medmind-ep06/render_local.html",
            wait_until="load", timeout=60000)
    pg.wait_for_timeout(3500)
    pg.evaluate("() => { window.__tl.pause(); window.__tl.seek(0,false); }")
    t0 = time.time()
    done = 0
    for f in range(N):
        path = f"{OUT}/frame_{f:05d}.jpg"
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        t = min(f / FPS, TOTAL)
        pg.evaluate(f"() => {{ window.__tl.seek({t:.5f},false); }}")
        pg.screenshot(path=path, type="jpeg", quality=87)
        done += 1
        if done % 150 == 0:
            el = time.time() - t0
            print(f"frame {f}/{N}  {done/el:.1f} fps  elapsed {el/60:.1f} min", flush=True)
    b.close()
print("CAPTURE_DONE", flush=True)
