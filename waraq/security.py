"""Hardening helpers: input limits, image validation, tokens and rate limiting.

Everything here is dependency-free so the app still runs with no network.
"""
import io
import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MIN_UPLOAD_BYTES = 1024
MAX_PIXELS = 40_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
CODE_RE = re.compile(r"^[a-z0-9]{4,12}$")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SPACES = re.compile(r"[ \t\u00a0]+")


def same(given, expected) -> bool:
    """Constant-time token compare that never raises on odd input."""
    if not given or not expected:
        return False
    try:
        return secrets.compare_digest(str(given), str(expected))
    except TypeError:
        return False


def new_token(nbytes: int = 18) -> str:
    return secrets.token_urlsafe(nbytes)


def clean_text(value, limit: int = 4000, single_line: bool = False) -> str:
    """Strip control characters, collapse runs of spaces, cap the length."""
    if value is None:
        return ""
    s = _CONTROL.sub(" ", str(value))
    if single_line:
        s = re.sub(r"\s+", " ", s)
    else:
        s = s.replace("\r\n", "\n").replace("\r", "\n")
        s = _SPACES.sub(" ", s)
    return s.strip()[:limit]


def clean_name(value) -> str:
    return clean_text(value, 60, single_line=True)


def valid_code(code) -> bool:
    return bool(CODE_RE.match(code or ""))


def sniff_image(data: bytes):
    """Validate real image bytes. Returns (ok, format, reason)."""
    if not data:
        return False, "", "empty"
    if len(data) < MIN_UPLOAD_BYTES:
        return False, "", "too_small"
    if len(data) > MAX_UPLOAD_BYTES:
        return False, "", "too_large"
    try:
        from PIL import Image
        probe = Image.open(io.BytesIO(data))
        fmt = (probe.format or "").upper()
        probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
    except Exception:
        return False, "", "not_an_image"
    if fmt not in ALLOWED_FORMATS:
        return False, fmt, "unsupported_type"
    if width < 120 or height < 120:
        return False, fmt, "image_too_small"
    if width * height > MAX_PIXELS:
        return False, fmt, "image_too_large"
    return True, fmt, ""


class RateLimiter:
    """Small in-process sliding-window limiter (per IP + bucket)."""

    def __init__(self):
        self._hits = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window: int = 60) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            if len(self._hits) > 4000:
                for stale in list(self._hits)[:2000]:
                    self._hits.pop(stale, None)
            return True

    def reset(self):
        with self._lock:
            self._hits.clear()


LIMITER = RateLimiter()
TRUST_PROXY = os.environ.get("WARAQ_TRUST_PROXY", "") == "1"


def client_ip(request) -> str:
    if TRUST_PROXY:
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()[:64]
    client = getattr(request, "client", None)
    return (getattr(client, "host", "") or "unknown")[:64]


def bucket_for(path: str, method: str):
    """Pick (bucket, requests per minute) for a request path."""
    if path.startswith("/api/demo"):
        # cached demo payloads: cheap, and the landing page reads them on every load
        return "demo", 120
    if path.startswith("/api/ocr") or path.endswith("/from-image"):
        return "ocr", 20
    if "export" in path or path.endswith("/pdf") or path.endswith("/similar"):
        return "export", 20
    if path.startswith("/api/explain") or path.startswith("/api/practice"):
        return "llm", 30
    if method in ("POST", "PUT", "PATCH", "DELETE"):
        return "write", 60
    return "read", 240
