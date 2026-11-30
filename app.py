"""Waraq - photograph an exam paper, answer it, get graded feedback (AR/EN).

Security model (see README):
  * every paper has a teacher token; only the token holder can read the class
    results, change the marking scheme, export, or see similarity flags.
  * every submission has its own token; a result page needs it (or the teacher
    token), so a student cannot open another student's result.
  * the marking scheme is never sent to a student's browser.
  * uploads are size/type checked, inputs are length-capped, API calls are rate
    limited, and the LLM key stays on the server.
"""
import hashlib
import json
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).parent


def _load_env():
    """Load KEY=VALUE pairs from .env (never committed) before the LLM module reads env."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


_load_env()
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, File, Form, Request, UploadFile          # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, Response     # noqa: E402
from fastapi.staticfiles import StaticFiles                            # noqa: E402
from pydantic import BaseModel                                         # noqa: E402
from starlette.concurrency import run_in_threadpool                     # noqa: E402

from waraq import db, export, explain as explainer, llm, ocr, security, similar  # noqa: E402
from waraq import grade as grader                                      # noqa: E402
from waraq.paper import questions_from_texts, split_questions, type_from_key  # noqa: E402

VERSION = "1.0.0"
SAMPLES = ROOT / "data" / "samples"
TMP_DIR = ROOT / "data" / "tmp"
TMP_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Waraq", version=VERSION, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(self), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "X-Permitted-Cross-Domain-Policies": "none",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
        "style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; "
        "worker-src 'self'; manifest-src 'self'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'self'; object-src 'none'"
    ),
}
# No CORS middleware on purpose: the API is same-origin only, so no other site's
# JavaScript can read a response, not even with the user's cookies.
_OCR_SLOTS = threading.Semaphore(2)
_EXPLAIN_CACHE: dict = {}


# ---------------------------------------------------------------- middleware
@app.middleware("http")
async def harden(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/"):
        bucket, limit = security.bucket_for(path, request.method)
        ip = security.client_ip(request)
        if not security.LIMITER.allow(f"{ip}:{bucket}", limit):
            return JSONResponse({"error": "rate_limited", "retry_after": 60},
                                status_code=429, headers={"Retry-After": "60"})
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > security.MAX_UPLOAD_BYTES + 1_000_000:
            return JSONResponse({"error": "too_large"}, status_code=413)
    response = await call_next(request)
    for key, value in SECURITY_HEADERS.items():
        response.headers.setdefault(key, value)
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    if scheme == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=15552000; includeSubDomains")
    if path.startswith(("/r/", "/t", "/api/papers", "/api/results")):
        response.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
    return response


# ---------------------------------------------------------------- helpers
def _base(request: Request) -> str:
    return (os.environ.get("WARAQ_PUBLIC_URL") or str(request.base_url)).rstrip("/")


def _key(request: Request) -> str:
    return (request.query_params.get("k") or request.headers.get("x-waraq-key") or "").strip()


def _deny(status=403, reason="forbidden"):
    return JSONResponse({"error": reason}, status_code=status)


def _teacher_paper(code: str, request: Request):
    """(paper, None) when the caller holds the teacher token, else (None, response)."""
    if not security.valid_code(code):
        return None, _deny(404, "not_found")
    paper = db.get_paper(code)
    if not paper:
        return None, _deny(404, "not_found")
    if not security.same(_key(request), paper.get("token")):
        security.LIMITER.allow(f"auth:{security.client_ip(request)}", 40)
        return None, _deny(403, "teacher_key_required")
    return paper, None


def _result_row(rid: str, request: Request):
    if not security.valid_code(rid):
        return None, None, _deny(404, "not_found")
    row = db.get_result(rid)
    if not row:
        return None, None, _deny(404, "not_found")
    paper = db.get_paper(row["code"]) or {}
    given = _key(request)
    if security.same(given, row.get("token")) or security.same(given, paper.get("token")):
        return row, paper, None
    return None, None, _deny(403, "result_key_required")


def _public_questions(questions):
    """What a student may see: never the marking scheme."""
    return [{"number": q.get("number"), "question": q.get("question"),
             "qtype": q.get("qtype", "essay"), "options": q.get("options") or [],
             "marks": q.get("marks", 5)} for q in questions or []]


async def _read_image(file: UploadFile):
    """Stream an upload with a hard cap, then validate the actual image bytes."""
    chunks, total = [], 0
    while True:
        chunk = await file.read(256 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > security.MAX_UPLOAD_BYTES:
            return None, ("too_large", 413)
        chunks.append(chunk)
    data = b"".join(chunks)
    ok, fmt, reason = security.sniff_image(data)
    if not ok:
        status = 413 if reason in ("too_large", "image_too_large") else 415
        if reason in ("too_small", "empty", "image_too_small"):
            status = 400
        return None, (reason, status)
    return (data, fmt), None


def _temp_path(data: bytes, fmt: str) -> Path:
    ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(fmt, ".jpg")
    path = TMP_DIR / (security.new_token(9).replace("-", "").replace("_", "") + ext)
    path.write_bytes(data)
    return path


def _ocr_file(data: bytes, fmt: str, lang=None):
    """Run tesseract off the event loop, two at a time, and always clean up."""
    path = _temp_path(data, fmt)
    try:
        with _OCR_SLOTS:
            return ocr.image_to_text(str(path), lang=lang)
    finally:
        try:
            path.unlink()
        except OSError:
            pass


def _attach_key(questions, key_text):
    """Attach model answers from a marking scheme, matched by question number."""
    if not key_text:
        return questions
    keys = {}
    for k in questions_from_texts(key_text):
        keys[str(k["number"])] = k["question"] + (" " + k["model_answer"] if k["model_answer"] else "")
    for q in questions:
        if not q.get("model_answer") and str(q["number"]) in keys:
            q["model_answer"] = keys[str(q["number"])]
        hinted = type_from_key(q.get("model_answer") or "")
        if hinted:
            q["qtype"] = hinted
    return questions


def _grade_items(paper, answers):
    """Grade one submission against the paper's stored marking scheme."""
    items = []
    for q in paper["questions"]:
        num = str(q["number"])
        items.append({
            "number": num,
            "question": q["question"],
            "reference": q.get("model_answer", ""),
            "qtype": q.get("qtype", "essay"),
            "answer": str(answers.get(num, answers.get(q["number"], "")) or ""),
        })
    session = grader.grade_session(items)
    for idx, item in enumerate(session["items"]):
        item["number"] = str(paper["questions"][idx]["number"])
    explainer.explain_session(session, paper["questions"])
    return session


# ---------------------------------------------------------------- models
class TextIn(BaseModel):
    text: str


class GradeIn(BaseModel):
    question: str
    reference: str = ""
    answer: str
    qtype: str = "essay"


class PaperIn(BaseModel):
    title: str = ""
    text: str
    key_text: str = ""


class SubmitIn(BaseModel):
    student: str = ""
    answers: dict = {}


class SheetIn(BaseModel):
    paper_text: str
    answer_text: str = ""
    answers: dict = {}
    key_text: str = ""
    lang: str = ""


class ExplainIn(BaseModel):
    question: str = ""
    reference: str = ""
    answer: str = ""
    qtype: str = "essay"
    score: int = 0
    missing: list = []
    options: list = []
    lang: str = ""


class PracticeIn(BaseModel):
    question: str = ""
    reference: str = ""
    answer: str = ""
    lang: str = ""


# ---------------------------------------------------------------- pages
@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/t")
@app.get("/t/{code}")
def teacher_page(code: str = ""):
    return FileResponse(ROOT / "static" / "teacher.html")


@app.get("/s/{code}")
def student_page(code: str):
    if not security.valid_code(code) or not db.get_paper(code):
        return FileResponse(ROOT / "static" / "notfound.html", status_code=404)
    return FileResponse(ROOT / "static" / "exam.html")


@app.get("/r/{rid}")
def result_page(rid: str):
    if not security.valid_code(rid) or not db.get_result(rid):
        return FileResponse(ROOT / "static" / "notfound.html", status_code=404)
    return FileResponse(ROOT / "static" / "result.html")


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(ROOT / "static" / "manifest.webmanifest",
                        media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    return FileResponse(ROOT / "static" / "sw.js", media_type="text/javascript",
                        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})


@app.get("/api/health")
def health():
    return {"ok": True, "llm": llm.enabled(), "ocr": ocr.available(), "version": VERSION}


@app.get("/api/config")
def config(request: Request):
    return {"version": VERSION, "public_url": _base(request), "llm": llm.enabled(),
            "max_upload_mb": security.MAX_UPLOAD_BYTES // (1024 * 1024)}


# ---------------------------------------------------------------- grading (student, no storage)
@app.post("/api/paper")
def paper(body: TextIn):
    text = security.clean_text(body.text, 20000)
    qs = split_questions(text)
    return {"count": len(qs), "questions": _public_questions(qs)}


@app.post("/api/grade")
def grade(body: GradeIn):
    result = grader.grade_answer(security.clean_text(body.question, 2000),
                                 security.clean_text(body.reference, 4000),
                                 security.clean_text(body.answer, 5000),
                                 qtype=body.qtype if body.qtype in ("mcq", "tf", "essay") else "essay")
    result["explain"] = explainer.explain(result, lang=result.get("lang"))
    return JSONResponse(result)


@app.post("/api/grade-sheet")
def grade_sheet(body: SheetIn):
    questions = split_questions(security.clean_text(body.paper_text, 20000))
    answer_map = {str(k): security.clean_text(v, 5000) for k, v in (body.answers or {}).items()}
    if body.answer_text:
        for q in split_questions(security.clean_text(body.answer_text, 20000)):
            answer_map.setdefault(str(q["number"]), q["question"])
    keys = {}
    if body.key_text:
        for k in split_questions(security.clean_text(body.key_text, 20000)):
            keys[str(k["number"])] = k["question"] + (" " + k["model_answer"] if k["model_answer"] else "")
    items = []
    for q in questions:
        num = str(q["number"])
        items.append({"number": num, "question": q["question"],
                      "reference": q.get("model_answer") or keys.get(num, ""),
                      "qtype": q.get("qtype", "essay"), "answer": answer_map.get(num, "")})
    session = grader.grade_session(items)
    for idx, item in enumerate(session["items"]):
        item["number"] = str(questions[idx]["number"])
    lang = body.lang if body.lang in ("ar", "en") else None
    explainer.explain_session(session, questions, lang=lang)
    return session


@app.post("/api/explain")
def explain_one(body: ExplainIn):
    """A friendlier explanation for one item, cached so repeat views cost nothing."""
    item = {"score": body.score, "qtype": body.qtype, "missing": body.missing,
            "answer": security.clean_text(body.answer, 2000),
            "expected": security.clean_text(body.reference, 500), "lang": body.lang or None}
    lang = body.lang or ("ar" if any("\u0600" <= ch <= "\u06ff" for ch in body.question) else "en")
    rule = explainer.explain(item, options=body.options, lang=lang)
    if not llm.enabled():
        return {"text": rule, "source": "rule"}
    key = hashlib.sha256(json.dumps([body.question, body.answer, body.score, lang],
                                    ensure_ascii=False).encode()).hexdigest()
    if key in _EXPLAIN_CACHE:
        return {"text": _EXPLAIN_CACHE[key], "source": "llm"}
    try:
        text = llm.explain_answer(security.clean_text(body.question, 800),
                                  security.clean_text(body.reference, 800),
                                  security.clean_text(body.answer, 1200), lang, body.qtype)
        text = security.clean_text(text, 400, single_line=False)
        if text:
            if len(_EXPLAIN_CACHE) > 500:
                _EXPLAIN_CACHE.clear()
            _EXPLAIN_CACHE[key] = text
            return {"text": text, "source": "llm"}
    except Exception:
        pass
    return {"text": rule, "source": "rule"}


@app.post("/api/practice")
def practice(body: PracticeIn):
    """Practice questions on the student's weak point (needs the LLM key)."""
    if not llm.enabled():
        return JSONResponse({"error": "llm_unavailable"}, status_code=503)
    lang = body.lang or ("ar" if any("\u0600" <= ch <= "\u06ff" for ch in body.question) else "en")
    key = hashlib.sha256(json.dumps([body.question, body.answer, lang],
                                    ensure_ascii=False).encode()).hexdigest()
    if key in _EXPLAIN_CACHE:
        return {"items": _EXPLAIN_CACHE[key], "source": "cache"}
    try:
        items = llm.practice_questions(security.clean_text(body.question, 800),
                                       security.clean_text(body.reference, 800),
                                       security.clean_text(body.answer, 1200), lang, 3)
    except Exception as exc:
        return JSONResponse({"error": str(exc)[:80]}, status_code=503)
    if not items:
        return JSONResponse({"error": "no_practice"}, status_code=502)
    if len(_EXPLAIN_CACHE) > 400:
        _EXPLAIN_CACHE.clear()
    _EXPLAIN_CACHE[key] = items
    return {"items": items, "source": "llm"}


# ---------------------------------------------------------------- OCR
@app.post("/api/ocr")
async def ocr_upload(file: UploadFile = File(...), lang: str | None = None):
    if not ocr.available():
        return JSONResponse({"error": "ocr_unavailable"}, status_code=503)
    payload, err = await _read_image(file)
    if err:
        return JSONResponse({"error": err[0]}, status_code=err[1])
    data, fmt = payload
    lang = lang if lang in ("ar", "en") else None
    try:
        res = await run_in_threadpool(_ocr_file, data, fmt, lang)
    except Exception:
        return JSONResponse({"error": "ocr_failed"}, status_code=500)
    res["questions"] = _public_questions(questions_from_texts(res["text"], res.get("text_alt", "")))
    return res


@app.post("/api/ocr-answers")
async def ocr_answers(file: UploadFile = File(...)):
    payload, err = await _read_image(file)
    if err:
        return JSONResponse({"error": err[0]}, status_code=err[1])
    data, fmt = payload
    try:
        res = await run_in_threadpool(_ocr_file, data, fmt, None)
    except Exception:
        return JSONResponse({"error": "ocr_failed"}, status_code=500)
    blocks = questions_from_texts(res["text"], res.get("text_alt", ""))
    answers = {str(b["number"]): security.clean_text(b["question"], 4000) for b in blocks}
    return {"answers": answers, "text": res["text"], "lang": res["lang"], "confidence": res["score"]}


DEMO_ANSWERS = {
    "ar": {
        "1": "أ",
        "2": "خطأ",
        "3": "التعلم الخاضع للإشراف بنستخدم فيه بيانات متسمّاة، يعني كل مثال معاه الإجابة الصح، زي تصنيف إيميلات سبام. أما غير الخاضع للإشراف فبنشتغل على بيانات من غير تسميات، زي تجميع العملاء في مجموعات متشابهة.",
        "4": "صح",
        "5": "الدالة بتجمع الأرقام.",
    },
    "en": {
        "1": "A",
        "2": "False",
        "3": "Supervised learning uses labelled data, where each example comes with the right answer, like spam filtering. Unsupervised learning works on unlabelled data and finds structure, like grouping customers into segments.",
        "4": "True",
        "5": "The function adds the numbers.",
    },
}


_DEMO_CACHE: dict = {}


def _demo_key_text(payload: dict) -> dict:
    """Build the sample paper's marking scheme as plain text.

    The demo answer screen grades through /api/grade-sheet, which needs the key
    text; without it every item comes back unscored with an empty reference.
    Prefer the bundled answer key (it covers essays too), then fall back to the
    reference stored on each graded item.
    """
    lang = payload.get("lang") or "en"
    key_file = SAMPLES / ("answer_key_ar.json" if lang == "ar" else "answer_key_en.json")
    try:
        keys = json.loads(key_file.read_text(encoding="utf-8")) if key_file.exists() else {}
    except Exception:
        keys = {}
    items = ((payload.get("session") or {}).get("items") or [])
    lines = []
    for q in payload.get("questions") or []:
        num = str(q.get("number"))
        ref = (keys.get(num) or "").strip()
        if not ref:
            for it in items:
                if str(it.get("number")) == num:
                    ref = (it.get("reference") or it.get("expected") or "").strip()
                    break
        if ref:
            lines.append(f"{num}. {ref}")
    payload["key_text"] = "\n".join(lines)
    return payload


for _lang in ("ar", "en"):
    _cached = ROOT / "data" / f"demo_{_lang}.json"
    if _cached.exists():
        try:
            _DEMO_CACHE[_lang] = _demo_key_text(json.loads(_cached.read_text(encoding="utf-8")))
        except Exception:
            pass


@app.get("/api/demo")
async def demo(lang: str = "ar", refresh: int = 0):
    """Run the whole pipeline on a bundled sample paper (used by the UI demo mode).

    The OCR pass is cached per language so the demo opens instantly and the sample
    paper is only read once (tesseract takes a few seconds on a full page).
    """
    lang = lang if lang in ("ar", "en") else "ar"
    if not refresh and lang in _DEMO_CACHE:
        return _demo_key_text(_DEMO_CACHE[lang])
    sample = SAMPLES / ("mixed_ar_photo.jpg" if lang == "ar" else "mixed_en_photo.jpg")
    key_file = SAMPLES / ("answer_key_ar.json" if lang == "ar" else "answer_key_en.json")
    if not sample.exists():
        return JSONResponse({"error": "sample_missing"}, status_code=404)
    data = sample.read_bytes()
    res = await run_in_threadpool(_ocr_file, data, "JPEG", None)
    questions = questions_from_texts(res["text"], res.get("text_alt", ""))
    keys = json.loads(key_file.read_text(encoding="utf-8")) if key_file.exists() else {}
    for q in questions:
        key = keys.get(str(q["number"]))
        if key and not q.get("model_answer"):
            q["model_answer"] = key
    items = []
    # the demo student misses one question that has a marking-scheme answer,
    # so the sample shows both a real score and a real explanation
    wrong_idx = next((i for i, q in enumerate(questions)
                      if (q.get("model_answer") or keys.get(str(q["number"])))), 0)
    for idx, q in enumerate(questions):
        num = str(q["number"])
        right = q.get("model_answer") or keys.get(num) or ""
        answer = _demo_wrong(q, lang) if idx == wrong_idx else right
        items.append({"number": num, "question": q["question"], "reference": right,
                      "qtype": q.get("qtype", "essay"), "answer": answer})
    session = grader.grade_session(items)
    for idx, item in enumerate(session["items"]):
        item["number"] = str(questions[idx]["number"])
    explainer.explain_session(session, questions)
    key_lines = []
    for q in questions:
        ref = (q.get("model_answer") or keys.get(str(q["number"])) or "").strip()
        if ref:
            key_lines.append(f'{q["number"]}. {ref}')
    payload = {"image": "/static/samples/" + sample.name, "lang": res["lang"],
               "confidence": res["score"], "text": res["text"],
               "key_text": "\n".join(key_lines),
               "questions": _public_questions(questions), "session": session}
    _DEMO_CACHE[lang] = payload
    return payload


_DEMO_PAPER: dict = {}

DEMO_CLASS = {
    "ar": ["منى عبد الرحمن", "أحمد سيد", "سارة محمود", "يوسف علي", "هبة إبراهيم", "كريم فتحي"],
    "en": ["Mona Abdelrahman", "Ahmed Sayed", "Sara Mahmoud", "Youssef Ali", "Heba Ibrahim"],
}
DEMO_STRENGTH = [1.0, 0.8, 0.6, 0.4, 1.0, 0.2]


def _demo_wrong(question, lang):
    """A plausible wrong answer for a demo student: another option, or a blank essay."""
    opts = question.get("options") or []
    if opts:
        return opts[-1]["letter"]
    return "مش متأكد" if lang == "ar" else "Not sure"


def _demo_answers(paper, ratio, lang):
    answers = {}
    qs = paper["questions"]
    keep = max(0, int(round(len(qs) * ratio)))
    for idx, q in enumerate(qs):
        num = str(q["number"])
        right = (q.get("model_answer") or "").strip()
        answers[num] = right if (idx < keep and right) else _demo_wrong(q, lang)
    return answers


@app.get("/api/demo/paper")
def demo_paper(lang: str = "ar"):
    """A ready-made paper plus a class of submissions, so the dashboard has real data."""
    lang = lang if lang in ("ar", "en") else "ar"
    if lang in _DEMO_PAPER:
        return _DEMO_PAPER[lang]
    payload = _DEMO_CACHE.get(lang)
    key_file = SAMPLES / ("answer_key_ar.json" if lang == "ar" else "answer_key_en.json")
    if not payload:
        return JSONResponse({"error": "demo_missing"}, status_code=503)
    keys = json.loads(key_file.read_text(encoding="utf-8")) if key_file.exists() else {}
    questions = questions_from_texts(payload.get("text") or "", "")
    for q in questions:
        key = keys.get(str(q["number"]))
        if key and not q.get("model_answer"):
            q["model_answer"] = key
    title = ("امتحان تجريبي · مقدمة في الذكاء الاصطناعي" if lang == "ar"
             else "Demo paper · Introduction to Artificial Intelligence")
    paper = db.create_paper(title, payload.get("text") or "", questions, lang)
    names = DEMO_CLASS[lang]
    for idx, name in enumerate(names):
        answers = _demo_answers(paper, DEMO_STRENGTH[idx % len(DEMO_STRENGTH)], lang)
        session = _grade_items(paper, answers)
        db.add_result(paper["code"], name, answers, session["items"], session["total"])
    out = {"code": paper["code"], "token": paper["token"], "count": len(names),
           "teacher_url": f"/t/{paper['code']}?k={paper['token']}",
           "student_url": f"/s/{paper['code']}"}
    _DEMO_PAPER[lang] = out
    return out


# ---------------------------------------------------------------- teacher API
def _leads_key() -> str:
    """Unguessable key for the leads page, derived from the server's secret."""
    base = os.environ.get("WARAQ_ADMIN_KEY") or os.environ.get("WARAQ_LLM_KEY") or ""
    return hashlib.sha256((base + "|waraq-leads").encode()).hexdigest()[:20]


@app.post("/api/leads")
async def create_lead(request: Request):
    """Pricing page request: name + phone, no account. Nothing is charged here."""
    try:
        data = await request.json()
    except Exception:
        return JSONResponse({"error": "bad_request"}, status_code=400)
    name = security.clean_text(data.get("name"), 80, single_line=True)
    phone = security.clean_text(data.get("phone"), 24, single_line=True)
    plan = security.clean_text(data.get("plan"), 16, single_line=True)
    students = security.clean_text(data.get("students"), 16, single_line=True)
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(name) < 2 or len(digits) < 10:
        return JSONResponse({"error": "invalid"}, status_code=400)
    if plan not in ("teacher", "center"):
        plan = "teacher"
    lead_id = db.create_lead(name, phone, plan, students)
    return {"ok": True, "id": lead_id}


@app.get("/admin/leads")
def admin_leads(k: str = ""):
    """Private list of plan requests, for the owner only (key derived from the server secret)."""
    if not security.same(k, _leads_key()):
        return JSONResponse({"error": "not_found"}, status_code=404)
    rows = db.list_leads()
    body = "".join(
        f"<tr><td>{r['created_at'][:16].replace('T', ' ')}</td><td>{r['name']}</td>"
        f"<td dir=ltr>{r['phone']}</td><td>{r['plan']}</td><td>{r['students']}</td></tr>"
        for r in rows) or "<tr><td colspan=5>لا يوجد طلبات بعد</td></tr>"
    html = ("<!doctype html><meta charset=utf-8><title>طلبات الخطط</title>"
            "<style>body{font-family:system-ui;margin:24px;direction:rtl}"
            "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;"
            "padding:8px;text-align:right;font-size:15px}th{background:#f3f4f6}</style>"
            f"<h1>طلبات الخطط ({len(rows)})</h1><table><tr><th>التاريخ</th><th>الاسم</th>"
            f"<th>الموبايل</th><th>الخطة</th><th>طلبة</th></tr>{body}</table>")
    return Response(html, media_type="text/html; charset=utf-8")


@app.post("/api/papers")
def create_paper(body: PaperIn, request: Request):
    text = security.clean_text(body.text, 20000)
    qs = _attach_key(split_questions(text), security.clean_text(body.key_text, 20000))
    if not qs:
        return JSONResponse({"error": "no_questions"}, status_code=400)
    paper = db.create_paper(security.clean_text(body.title, 120, single_line=True) or "Untitled paper",
                            text, qs, qs[0].get("lang", "ar"))
    base = _base(request)
    return {"code": paper["code"], "count": len(qs), "token": paper["token"],
            "teacher_url": f"/t/{paper['code']}?k={paper['token']}",
            "student_url": f"{base}/s/{paper['code']}"}


@app.post("/api/papers/from-image")
async def create_paper_image(request: Request, file: UploadFile = File(...),
                             title: str = Form(""), key_text: str = Form("")):
    payload, err = await _read_image(file)
    if err:
        return JSONResponse({"error": err[0]}, status_code=err[1])
    data, fmt = payload
    try:
        res = await run_in_threadpool(_ocr_file, data, fmt, None)
    except Exception:
        return JSONResponse({"error": "ocr_failed"}, status_code=500)
    qs = _attach_key(questions_from_texts(res["text"], res.get("text_alt", "")),
                     security.clean_text(key_text, 20000))
    if not qs:
        return JSONResponse({"error": "no_questions"}, status_code=400)
    paper = db.create_paper(security.clean_text(title, 120, single_line=True) or "Untitled paper",
                            res["text"], qs, res["lang"])
    base = _base(request)
    return {"code": paper["code"], "count": len(qs), "lang": res["lang"], "token": paper["token"],
            "teacher_url": f"/t/{paper['code']}?k={paper['token']}",
            "student_url": f"{base}/s/{paper['code']}"}


@app.get("/api/papers/{code}")
def read_paper(code: str):
    if not security.valid_code(code):
        return JSONResponse({"error": "not_found"}, status_code=404)
    paper = db.get_paper(code)
    if not paper:
        return JSONResponse({"error": "not_found"}, status_code=404)
    return {"code": paper["code"], "title": paper["title"], "lang": paper["lang"],
            "questions": _public_questions(paper["questions"])}


@app.post("/api/papers/{code}/key")
def attach_key_text(code: str, body: PaperIn, request: Request):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    qs = _attach_key(paper["questions"], security.clean_text(body.key_text, 20000))
    db.update_questions(code, qs)
    return {"code": code, "attached": sum(1 for q in qs if q.get("model_answer")),
            "questions": _public_questions(qs)}


@app.post("/api/papers/{code}/key-image")
async def attach_key_image(code: str, request: Request, file: UploadFile = File(...)):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    payload, err = await _read_image(file)
    if err:
        return JSONResponse({"error": err[0]}, status_code=err[1])
    data, fmt = payload
    try:
        res = await run_in_threadpool(_ocr_file, data, fmt, None)
    except Exception:
        return JSONResponse({"error": "ocr_failed"}, status_code=500)
    blocks = questions_from_texts(res["text"], res.get("text_alt", ""))
    key_text = "\n".join(f"{b['number']}. {b['question']}" for b in blocks)
    qs = _attach_key(paper["questions"], key_text)
    db.update_questions(code, qs)
    return {"code": code, "attached": sum(1 for q in qs if q.get("model_answer")),
            "questions": _public_questions(qs)}


@app.post("/api/papers/{code}/results")
def submit_results(code: str, body: SubmitIn, request: Request):
    if not security.valid_code(code):
        return JSONResponse({"error": "not_found"}, status_code=404)
    paper = db.get_paper(code)
    if not paper:
        return JSONResponse({"error": "not_found"}, status_code=404)
    answers = {str(k): security.clean_text(v, 5000) for k, v in (body.answers or {}).items()}
    session = _grade_items(paper, answers)
    rid, token = db.add_result(code, security.clean_name(body.student), answers,
                               session["items"], session["total"])
    return {"rid": rid, "result_url": f"/r/{rid}?k={token}", **session}


@app.get("/api/papers/{code}/results")
def paper_results(code: str, request: Request):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    rows = db.paper_results(code)
    return {
        "paper": {"code": paper["code"], "title": paper["title"],
                  "lang": paper["lang"], "count": len(paper["questions"])},
        "summary": db.class_summary(code),
        "results": [{"rid": r["rid"], "student": r["student"], "total": r["total"],
                     "created_at": r["created_at"]} for r in rows],
    }


@app.get("/api/papers/{code}/similar")
def paper_similar(code: str, request: Request):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    rows = db.paper_results(code)
    return similar.flags(rows, paper["questions"])


@app.get("/api/results/{rid}")
def read_result(rid: str, request: Request):
    row, paper, denied = _result_row(rid, request)
    if denied:
        return denied
    return {"rid": row["rid"], "student": row["student"], "total": row["total"],
            "items": row["items"], "created_at": row["created_at"],
            "paper_title": paper.get("title") or "Waraq", "code": row["code"]}


# ---------------------------------------------------------------- exports (teacher only)
def _export_rows(code):
    return db.paper_results(code)


@app.get("/api/papers/{code}/export.csv")
def export_csv(code: str, request: Request):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    rows = _export_rows(code)
    data = export.class_csv(paper, rows, db.class_summary(code))
    return Response(data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="waraq-{code}.csv"'})


@app.get("/api/papers/{code}/export.xlsx")
def export_xlsx(code: str, request: Request):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    rows = _export_rows(code)
    data = export.class_xlsx(paper, rows, db.class_summary(code))
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="waraq-{code}.xlsx"'})


@app.get("/api/papers/{code}/export.pdf")
def export_pdf(code: str, request: Request):
    paper, denied = _teacher_paper(code, request)
    if denied:
        return denied
    rows = _export_rows(code)
    try:
        data = export.class_pdf(paper, rows, db.class_summary(code),
                                similar.flags(rows, paper["questions"]), paper.get("lang") or "ar")
    except Exception as exc:
        return JSONResponse({"error": "pdf_unavailable", "detail": str(exc)[:120]}, status_code=503)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="waraq-{code}.pdf"'})


@app.get("/api/results/{rid}/pdf")
def result_pdf(rid: str, request: Request):
    row, paper, denied = _result_row(rid, request)
    if denied:
        return denied
    summary = {"count": 1, "average": row["total"], "best": row["total"], "lowest": row["total"],
               "missed": [{"point": m, "students": 1} for m in
                          [x for it in row["items"] for x in (it.get("missing") or [])][:6]]}
    try:
        data = export.class_pdf({**paper, "questions": paper.get("questions") or []},
                                [row], summary, None, paper.get("lang") or "ar")
    except Exception as exc:
        return JSONResponse({"error": "pdf_unavailable", "detail": str(exc)[:120]}, status_code=503)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="waraq-{rid}.pdf"'})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8077")))
