"""Record a real screen-capture walkthrough of Waraq with Playwright + Chrome.

Output: /downloads/waraq-demo-raw/*.webm (one file per page context).
Run against the local instance so the capture is fast and deterministic; the same
pages are live at https://waraq-wsxu.onrender.com.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8077"
OUT = Path("/downloads/waraq-demo-raw")
OUT.mkdir(parents=True, exist_ok=True)


def slow_scroll(page, steps=6, pause=0.55, step_px=420):
    for _ in range(steps):
        page.mouse.wheel(0, step_px)
        page.wait_for_timeout(int(pause * 1000))


def main():
    paper = json.loads(urllib.request.urlopen(f"{BASE}/api/demo/paper?lang=en", timeout=60).read())
    teacher_url = paper["teacher_url"]
    student_url = paper["student_url"]
    print("dashboard:", teacher_url, "student:", student_url)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True,
                                    args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  record_video_dir=str(OUT),
                                  record_video_size={"width": 1280, "height": 720})
        page = ctx.new_page()

        # 1. landing
        page.goto(f"{BASE}/?lang=en", wait_until="load")
        page.wait_for_timeout(2500)
        slow_scroll(page, steps=5)
        page.wait_for_timeout(600)
        page.mouse.wheel(0, -4000)
        page.wait_for_timeout(1200)

        # 2. sample exam, answering screen
        page.goto(f"{BASE}/?demo=answer&lang=en", wait_until="load")
        page.wait_for_timeout(2500)
        slow_scroll(page, steps=3, step_px=380)
        page.wait_for_timeout(800)

        # 3. grade it and read the result
        page.click("#btn-grade")
        page.wait_for_timeout(4000)
        slow_scroll(page, steps=4, step_px=400)
        page.wait_for_timeout(1000)

        # 4. teacher dashboard
        page.goto(f"{BASE}{teacher_url}&lang=en", wait_until="load")
        page.wait_for_timeout(3000)
        slow_scroll(page, steps=5, step_px=420)
        page.wait_for_timeout(1200)

        # 5. the student paper view
        page.goto(f"{BASE}{student_url}?lang=en", wait_until="load")
        page.wait_for_timeout(2500)
        slow_scroll(page, steps=2, step_px=350)
        page.wait_for_timeout(800)

        ctx.close()
        browser.close()

    videos = sorted(OUT.glob("*.webm"), key=lambda f: f.stat().st_mtime)
    print("videos:", [str(v) for v in videos])


if __name__ == "__main__":
    main()
