"""Render the Waraq screens to PNG with headless Chrome (for reports and the demo)."""
import json
import subprocess
import sys
from pathlib import Path

OUT = Path("/downloads")
BASE = "http://127.0.0.1:8077"
demo = json.loads(Path("/tmp/demo.json").read_text(encoding="utf-8"))

SHOTS = [
    # name, url, width, height, virtual time budget ms
    ("s1-start-ar", f"{BASE}/?lang=ar", 390, 900, 4000),
    ("s2-start-en", f"{BASE}/?lang=en", 390, 900, 4000),
    ("s3-exam-ar", f"{BASE}/s/{demo['ar']['code']}?lang=ar", 390, 1500, 4000),
    ("s4-result-ar", f"{BASE}{demo['ar']['results'][1]['result_url']}", 390, 1300, 5000),
    ("s5-dash-ar", f"{BASE}/t/{demo['ar']['code']}?k={demo['ar']['token']}", 430, 2100, 6000),
    ("s6-dash-en", f"{BASE}/t/{demo['en']['code']}?k={demo['en']['token']}&lang=en", 430, 2100, 6000),
    ("s7-demo-result-ar", f"{BASE}/?demo=result&lang=ar&static=1", 390, 1500, 25000),
    ("s8-demo-answer-en", f"{BASE}/?demo=answer&lang=en&static=1", 390, 1400, 25000),
]


def shot(name, url, width, height, budget):
    path = OUT / f"{name}.png"
    if path.exists():
        path.unlink()
    profile = f"/tmp/chrome-{name}"
    cmd = ["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           f"--user-data-dir={profile}",
           "--force-device-scale-factor=2", f"--window-size={width},{height}",
           f"--timeout={budget}", f"--screenshot={path}", url]
    proc = subprocess.run(cmd, capture_output=True, timeout=120)
    if not path.exists():
        print("   chrome stderr:", proc.stderr[-300:].decode("utf-8", "replace"))
    ok = path.exists() and path.stat().st_size > 8000
    print(("ok   " if ok else "FAIL ") + name, path.stat().st_size if path.exists() else 0)
    return ok


if __name__ == "__main__":
    only = sys.argv[1:] or None
    bad = [n for n, u, w, h, b in SHOTS if (not only or n in only) and not shot(n, u, w, h, b)]
    print("failed:", bad)
