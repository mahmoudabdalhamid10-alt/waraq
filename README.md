# Waraq · ورق

Photograph an exam paper, answer it, get graded feedback in Arabic or English.

Waraq is built for schools where grading is the bottleneck: a teacher photographs a
paper once, shares a link, and every student gets a score with a plain-language
explanation of what was wrong. The grading itself is deterministic and runs on the
server (or in the browser, offline), so it never depends on a paid API being up.

## What it does

- **Photo → questions.** OCR (tesseract, Arabic + English) reads a printed or
  handwritten sheet, splits it into numbered questions and detects the type:
  multiple choice, true/false, or written.
- **Answer-key grading.** The teacher can attach a marking scheme as text or as a
  photo of the model answer sheet. Multiple choice and true/false are exact match;
  written answers are scored on key-point coverage, not on exact wording.
- **Feedback, not just a number.** Every question gets a short explanation in the
  student's language: the right option and the one they picked, or the key points
  their answer missed. An optional LLM (any OpenAI-compatible endpoint) can make the
  wording friendlier; the rule-based text is always there as a fallback.
- **Teacher dashboard.** Class average, per-question averages, the points the class
  missed most, possible answer similarity between students, and exports to
  CSV, Excel and PDF.
- **Practice on the weak point.** Three generated practice questions per result
  (needs the optional LLM key).
- **Installable PWA.** Cached app shell; if the network drops, grading continues in
  the browser with the same rules.

## Run it

```bash
python3 -m pip install -r requirements.txt   # fastapi, uvicorn, pillow, numpy, openpyxl
python3 tools/make_papers.py                 # sample papers (AR + EN) into data/samples
python3 -m uvicorn app:app --host 0.0.0.0 --port 8077
```

Open `http://localhost:8077/` for the student app and `/t` for the teacher dashboard.
Arabic OCR needs `tessdata/ara.traineddata`; the repo ships a fast model in `tessdata/`.

Optional LLM (server-side only):

```
WARAQ_LLM_BASE=https://api.prod.adaptionlabs.ai/api/v1
WARAQ_LLM_KEY=...        # never commit this
WARAQ_LLM_MODEL=glm-5.3-flash
```

Put those in `.env` (git-ignored) or the environment. `WARAQ_PUBLIC_URL` pins the
absolute links the dashboard shows; `WARAQ_CHROME` overrides the PDF renderer.

## Security model

| Concern | How it is handled |
| --- | --- |
| Teacher access | Every paper gets a random teacher token. Class results, marking-scheme edits, exports and similarity flags require it (`?k=` or `X-Waraq-Key`). |
| Student privacy | Every submission gets its own token; a result page needs that token or the teacher token, so students cannot open each other's results. Only a name is stored, never email or phone. |
| Marking scheme | Never sent to a student's browser: the public paper endpoint strips `model_answer`. |
| Uploads | Streamed with an 8 MB cap, validated as a real JPEG/PNG/WebP with Pillow, dimension limits, random temp filenames, deleted after OCR. |
| Inputs | Length-capped and control-character stripped on the server; every dynamic string is HTML-escaped in the UI. |
| Abuse | Per-IP sliding-window rate limits (OCR 20/min, writes 60/min, exports 20/min) and a two-at-a-time OCR semaphore. |
| Headers | CSP (no inline script), `X-Frame-Options: DENY`, `nosniff`, `no-referrer`, Permissions-Policy, COOP/CORP, HSTS behind HTTPS. No CORS: the API is same-origin only. |
| Secrets | The LLM key lives in `.env` on the server; `.gitignore` excludes `.env` and the database. |

## Layout

```
app.py              FastAPI app: pages, JSON API, security middleware
waraq/paper.py      OCR text -> questions, options, question types
waraq/grade.py      key-point rubric, exact-match grading, session aggregation
waraq/ocr.py        tesseract wrapper (Arabic + English, preprocessing, scoring)
waraq/explain.py    plain-language explanation per graded answer
waraq/similar.py    answer-similarity flags for the teacher
waraq/export.py     CSV / Excel / PDF exports
waraq/security.py   input limits, image validation, rate limiter
waraq/db.py         SQLite store (papers, results, tokens)
waraq/llm.py        optional OpenAI-compatible client
static/             PWA front end (student, exam, result, teacher)
tools/              sample-paper generator, demo data, end-to-end checks
```

## Limits worth knowing

- OCR quality depends on the photo: printed sheets read well, handwriting is hit or
  miss. The app shows the OCR text so the student can correct it before answering.
- Written answers are graded on key-point coverage. Borderline answers should be
  reviewed by the teacher; the export says so.
- Similarity flags are a hint to look twice, not proof of copying.

MIT licensed. Built by Mo (Mahmoud Abdalhamid) for SLAY HACKS 2026.
