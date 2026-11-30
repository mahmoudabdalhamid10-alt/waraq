"""Photo-to-text for exam papers and answer sheets (tesseract, Arabic + English).

Phones send photos at odd angles and in mixed lighting, so every image goes
through a small preprocessing chain first. Both language models are run and the
result with the higher mean word confidence wins, which keeps an English sheet
from being read as Arabic (and the other way round).
"""
import csv
import re
import io
import os
import shutil
import subprocess
import tempfile
import urllib.request

import numpy as np
from PIL import Image, ImageFilter, ImageOps

TESSDATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tessdata")
ARA_URL = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/ara.traineddata"
MIN_CONF = 55.0


def _ensure_ara() -> bool:
    os.makedirs(TESSDATA, exist_ok=True)
    path = os.path.join(TESSDATA, "ara.traineddata")
    if not os.path.exists(path):
        try:
            urllib.request.urlretrieve(ARA_URL, path)
        except Exception:
            return False
    return True


def available() -> bool:
    return shutil.which("tesseract") is not None


def preprocess(path: str, target_width: int = 2000) -> str:
    """Grayscale, upscale small photos, boost contrast, mild sharpen."""
    img = Image.open(path)
    img = ImageOps.exif_transpose(img).convert("L")
    if img.width < target_width:
        scale = target_width / img.width
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=3))
    out = tempfile.mktemp(suffix=".png")
    img.save(out)
    return out


def _run(path: str, lang: str, psm: int = 3) -> str:
    env = dict(os.environ)
    env["TESSDATA_PREFIX"] = TESSDATA
    base = tempfile.mktemp()
    tess_lang = {"ar": "ara", "en": "eng"}.get(lang, lang)
    try:
        subprocess.run(["tesseract", path, base, "-l", tess_lang, "--psm", str(psm), "--dpi", "300"],
                       check=True, capture_output=True, env=env, timeout=180)
        with open(base + ".txt", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""
    finally:
        try:
            os.remove(base + ".txt")
        except OSError:
            pass


_NUM_LINE = re.compile(r"(?m)^\s*(?:\d{1,2}[\.\)]|(?:Q|q)\s?\d{1,2})")


def _numbered(text: str):
    return _NUM_LINE.findall(text or "")


def _score(text: str, lang: str) -> float:
    """How plausible is this text as the given language? 0..1."""
    if not text:
        return 0.0
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 20:
        return 0.0
    ar = sum(1 for c in letters if "\u0600" <= c <= "\u06FF") / len(letters)
    want = ar if lang == "ar" else 1 - ar
    readable = sum(1 for c in text if c.isalnum() or c.isspace() or c in ".,:;!?-()/") / len(text)
    length = min(len(text) / 300.0, 1.0)
    return round(want * readable * length, 4)


def image_to_text(path: str, lang: str | None = None):
    """Return {text, lang, score, ok, candidates}. lang='ar'|'en' forces a model."""
    if not available():
        raise RuntimeError("tesseract is not installed")
    clean = preprocess(path)
    try:
        langs = [lang] if lang in ("ar", "en") else ["ar", "en"]
        if "ar" in langs and not _ensure_ara():
            langs = ["en"]
        fast = os.environ.get("WARAQ_OCR_FAST") == "1"
        results = {}
        for lg in langs:
            text = _run(clean, lg)
            if not fast and len(_numbered(text)) < 2:
                alt = _run(clean, lg, psm=4)
                if len(_numbered(alt)) > len(_numbered(text)):
                    text = alt
            results[lg] = {"text": text, "score": _score(text, lg), "chars": len(text)}
        best = max(results, key=lambda k: results[k]["score"])
        if results[best]["chars"] < 20:
            best = max(results, key=lambda k: results[k]["chars"])
        chosen = results[best]
        alt = chosen["text"] if fast else _run(clean, best, psm=6)
        return {
            "text": chosen["text"],
            "text_alt": alt,
            "lang": best,
            "score": chosen["score"],
            "chars": chosen["chars"],
            "candidates": {k: v["score"] for k, v in results.items()},
            "ok": chosen["score"] >= 0.35 and chosen["chars"] >= 40,
        }
    finally:
        try:
            os.remove(clean)
        except OSError:
            pass
