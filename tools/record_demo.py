"""Record a real screen-capture walkthrough of Waraq with Playwright + Chrome.

Adds a visible cursor dot (with click ripples) and a scene-title overlay so the
recording reads like a product demo, not a silent screencast.

By default it records against the live deployment, so the URLs visible in the
app (student link, etc.) are the real public ones. Set WARAQ_BASE to record
against a local instance instead.

Output: /downloads/waraq-demo-raw/*.webm
"""
import json
import os
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("WARAQ_BASE", "https://waraq-wsxu.onrender.com").rstrip("/")
HOST_LABEL = BASE.split("://")[-1].strip("/")
OUT = Path("/downloads/waraq-demo-raw")
OUT.mkdir(parents=True, exist_ok=True)

OVERLAY_JS = r"""
(() => {
  if (window.__wInstalled) return;
  window.__wInstalled = true;

  const CSS = `
    #__wcur{position:fixed;left:0;top:0;width:16px;height:16px;border-radius:50%;
      background:#101014;border:2.5px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.45);
      z-index:2147483646;pointer-events:none;transform:translate(-200px,-200px) translate(-50%,-50%);
      transition:transform .5s cubic-bezier(.4,0,.2,1);}
    #__wripple{position:fixed;left:0;top:0;width:16px;height:16px;border-radius:50%;
      border:2.5px solid #7c5cff;background:rgba(124,92,255,.25);
      z-index:2147483645;pointer-events:none;opacity:0;
      transform:translate(-50%,-50%);}
    #__wripple.go{animation:__wrip .55s ease-out;}
    @keyframes __wrip{0%{opacity:.9;transform:translate(-50%,-50%) scale(1);}
      100%{opacity:0;transform:translate(-50%,-50%) scale(4.4);}}
    #__wtitle{position:fixed;left:44px;bottom:40px;max-width:760px;padding:16px 22px 17px;
      border-radius:16px;background:rgba(12,12,18,.86);color:#fff;z-index:2147483647;
      font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
      opacity:0;transform:translateY(10px);transition:opacity .45s ease,transform .45s ease;
      pointer-events:none;box-shadow:0 10px 30px rgba(0,0,0,.28);}
    #__wtitle.on{opacity:1;transform:translateY(0);}
    #__wtitle .t{font-size:26px;font-weight:650;letter-spacing:-.2px;line-height:1.2;}
    #__wtitle .s{margin-top:5px;font-size:15px;font-weight:450;opacity:.78;line-height:1.35;}
    #__wend{position:fixed;inset:0;background:#0b0b10;color:#fff;z-index:2147483647;
      display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;
      font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
      opacity:0;transition:opacity .6s ease;pointer-events:none;}
    #__wend.on{opacity:1;}
    #__wend .h{font-size:56px;font-weight:700;letter-spacing:-1px;}
    #__wend .s{font-size:20px;opacity:.72;margin-top:-6px;}
    #__wend .u{font-size:22px;font-weight:500;opacity:.95;}
    #__wend .k{font-size:15px;opacity:.55;margin-top:10px;}
  `;

  function ready() {
    var host = document.body || document.documentElement;
    if (!host) return null;
    if (!document.getElementById('__wstyle')) {
      var st = document.createElement('style');
      st.id = '__wstyle';
      st.textContent = CSS;
      (document.head || host).appendChild(st);
    }
    if (!document.getElementById('__wcur')) {
      var cur = document.createElement('div'); cur.id = '__wcur';
      var rip = document.createElement('div'); rip.id = '__wripple';
      var ttl = document.createElement('div'); ttl.id = '__wtitle';
      ttl.innerHTML = '<div class="t"></div><div class="s"></div>';
      host.appendChild(cur); host.appendChild(rip); host.appendChild(ttl);
    }
    return document.getElementById('__wcur');
  }

  window.__wmove = (x, y) => {
    ready();
    var c = document.getElementById('__wcur');
    if (c) c.style.transform = 'translate(' + x + 'px,' + y + 'px) translate(-50%,-50%)';
    window.__wx = x; window.__wy = y;
  };
  window.__wclick = () => {
    ready();
    var r = document.getElementById('__wripple');
    if (!r) return;
    r.style.left = (window.__wx || 0) + 'px';
    r.style.top = (window.__wy || 0) + 'px';
    r.classList.remove('go');
    void r.offsetWidth;
    r.classList.add('go');
  };
  window.__wend = (headline, sub, live, repo) => {
    ready();
    var host = document.body || document.documentElement;
    var card = document.getElementById('__wend');
    if (!card) {
      card = document.createElement('div');
      card.id = '__wend';
      host.appendChild(card);
    }
    card.innerHTML = '';
    var h = document.createElement('div'); h.className = 'h'; h.textContent = headline;
    var s2 = document.createElement('div'); s2.className = 's'; s2.textContent = sub;
    var l = document.createElement('div'); l.className = 'u'; l.textContent = live;
    var r = document.createElement('div'); r.className = 'u'; r.textContent = repo;
    var k = document.createElement('div'); k.className = 'k'; k.textContent = 'Free for teachers. Works in Arabic and English.';
    card.appendChild(h); card.appendChild(s2); card.appendChild(l); card.appendChild(r); card.appendChild(k);
    card.classList.add('on');
  };
  window.__wtitle = (main, sub) => {
    ready();
    var t = document.getElementById('__wtitle');
    if (!t) return;
    if (!main) { t.classList.remove('on'); return; }
    t.querySelector('.t').textContent = main;
    t.querySelector('.s').textContent = sub || '';
    t.classList.add('on');
  };
  ready();
})();
"""


def title(page, main, sub="", hold=1.9):
    page.evaluate("([m, s]) => window.__wtitle(m, s)", [main, sub])
    page.wait_for_timeout(int(hold * 1000))


def hide_title(page):
    page.evaluate("() => window.__wtitle('')")
    page.wait_for_timeout(500)


def move(page, x, y, hold=0.55):
    page.evaluate("([x, y]) => window.__wmove(x, y)", [x, y])
    page.mouse.move(x, y)
    page.wait_for_timeout(int(hold * 1000))


def click(page, x, y, settle=0.9):
    move(page, x, y, hold=0.35)
    page.evaluate("() => window.__wclick()")
    page.mouse.click(x, y)
    page.wait_for_timeout(int(settle * 1000))


def scroll(page, steps=6, step_px=420, pause=0.6, cursor_y=None):
    for _ in range(steps):
        if cursor_y is not None:
            page.evaluate("([x, y]) => window.__wmove(x, y)", [640, cursor_y])
        page.mouse.wheel(0, step_px)
        page.wait_for_timeout(int(pause * 1000))


def load(page, url, settle=1.2):
    page.goto(url, wait_until="load", timeout=90000)
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(int(settle * 1000))


def main():
    paper = json.loads(urllib.request.urlopen(f"{BASE}/api/demo/paper?lang=en", timeout=120).read())
    teacher_url = paper["teacher_url"]
    student_url = paper["student_url"]
    print("base:", BASE, "| dashboard:", teacher_url, "| student:", student_url)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True,
                                    args=["--no-sandbox", "--disable-dev-shm-usage",
                                          "--hide-scrollbars"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  record_video_dir=str(OUT),
                                  record_video_size={"width": 1280, "height": 720})
        ctx.add_init_script(OVERLAY_JS)
        page = ctx.new_page()

        # 1. landing ------------------------------------------------------
        load(page, f"{BASE}/?lang=en", settle=1.0)
        move(page, 900, 300, hold=0.6)
        title(page, "Waraq", "Grade a whole class paper in minutes, not weekends.", hold=2.6)
        move(page, 1010, 470, hold=1.2)
        scroll(page, steps=4, step_px=430, pause=0.75, cursor_y=420)
        page.wait_for_timeout(700)
        scroll(page, steps=3, step_px=430, pause=0.75, cursor_y=430)
        page.wait_for_timeout(600)
        hide_title(page)
        page.mouse.wheel(0, -5000)
        page.wait_for_timeout(1000)

        # 2. sample exam, answering screen --------------------------------
        load(page, f"{BASE}/?demo=answer&lang=en", settle=1.6)
        title(page, "A scanned exam, transcribed", "Questions, options and marks read straight off the page.", hold=2.2)
        scroll(page, steps=2, step_px=380, pause=0.7, cursor_y=430)
        click(page, 470, 380, settle=1.0)
        page.wait_for_timeout(500)
        hide_title(page)

        # 3. grade it -----------------------------------------------------
        page.wait_for_timeout(400)
        title(page, "Auto-graded against the marking scheme", "Every question scored, with the reason written out.", hold=1.4)
        box = page.locator("#btn-grade").bounding_box()
        if box:
            click(page, int(box["x"] + box["width"] / 2), int(box["y"] + box["height"] / 2), settle=0.4)
        else:
            page.click("#btn-grade")
        try:
            page.wait_for_selector("#s-result", state="visible", timeout=120000)
        except Exception as exc:
            print("grade wait failed:", exc)
        page.wait_for_timeout(1800)
        scroll(page, steps=4, step_px=400, pause=0.8, cursor_y=430)
        page.wait_for_timeout(900)
        hide_title(page)

        # 4. teacher dashboard -------------------------------------------
        load(page, f"{BASE}{teacher_url}&lang=en", settle=1.0)
        title(page, "Teacher dashboard", "Every student, every question, one screen.", hold=2.4)
        move(page, 1000, 520, hold=1.0)
        scroll(page, steps=4, step_px=420, pause=0.8, cursor_y=430)
        page.wait_for_timeout(900)
        hide_title(page)

        # 5. student paper view -------------------------------------------
        load(page, f"{BASE}{student_url}?lang=en", settle=1.2)
        title(page, "Student view", "Per-question feedback the student can act on.", hold=2.2)
        scroll(page, steps=2, step_px=360, pause=0.75, cursor_y=430)
        page.wait_for_timeout(800)
        hide_title(page)

        # 6. closing title card --------------------------------------------
        load(page, f"{BASE}/?lang=en", settle=1.0)
        move(page, 640, 560, hold=0.6)
        title(page, "Waraq", "Try it on your own paper.", hold=1.6)
        hide_title(page)
        page.evaluate("() => window.__wend('Waraq', 'Photograph the paper. Waraq grades it.', "
                      "'Live app: https://waraq-wsxu.onrender.com', "
                      "'Code: github.com/mahmudabdalhamid10-alt/waraq')")
        page.wait_for_timeout(4200)

        ctx.close()
        browser.close()

    videos = sorted(OUT.glob("*.webm"), key=lambda f: f.stat().st_mtime)
    print("videos:", [str(v) for v in videos])


if __name__ == "__main__":
    main()
