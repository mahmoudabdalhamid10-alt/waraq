# Waraq — Devpost submission draft (for approval)

## Project name
Waraq (ورق) — photograph the exam paper, get it graded

## Elevator pitch (one line, ~200 chars)
Snap a photo of any exam paper in Arabic or English, answer it, and get a graded result with per-question feedback — plus a class dashboard for the teacher. No sign-up, works offline.

## The problem
In Egypt and much of the region, paper exams are still the default. A teacher with 60 students spends hours grading by hand, and students wait days to learn what they got wrong — usually just a number, not feedback. Phone-based grading apps assume the exam already lives online, which is exactly what paper exams are not.

## What it does
- **Photograph the paper.** Camera or upload, Arabic or English, printed or handwriting. Tesseract OCR with an Arabic and an English pass; the pass with the better confidence wins, so an English sheet is not read as Arabic.
- **Questions are pulled out automatically.** Numbered questions, multiple choice with four options, true/false, and essay, detected from the raw OCR text.
- **Answer and get graded.** Multiple choice and true/false are exact; essays are graded against the marking scheme by key-point coverage (which points you covered, which are missing), not by a model's opinion.
- **Feedback per question.** What was wrong, the right answer, and a short plain-language explanation in Arabic or English.
- **Teacher dashboard.** Class average, best and lowest, pass rate, per-question averages, the most-missed points, and a similar-answer flag for review. Export to CSV, Excel and PDF.
- **Works offline.** It is an installable PWA: the shell is cached and grading falls back to a local engine when there is no connection.

## How we built it
- **Backend:** Python, FastAPI, SQLite. Tesseract 4 with `ara` and `eng` models; a preprocessing chain (grayscale, upscale, autocontrast, unsharp mask) tuned for phone photos.
- **Grading:** deterministic key-point grading for essays (token and character n-gram overlap against the marking scheme, with a coverage/structure split) so marks do not change run to run. An LLM is used only for explanations and optional practice questions, never to invent a score.
- **Front end:** vanilla JavaScript PWA, no framework, RTL-first Arabic and English, installable, offline grading fallback.
- **Exports:** CSV with a formula-injection guard, styled Excel via openpyxl, PDF via the headless browser or a ReportLab fallback on small hosts.
- **Security:** per-paper teacher token for the dashboard (students never see other students' results), per-result token links, upload type and size checks, input sanitisation, rate limiting per endpoint, CSP and other headers, no API key in the client or the repo.
- **Deploy:** Docker image (python + tesseract + Arabic fonts) on Render's free tier.

## Challenges
- **Arabic OCR of multiple-choice options.** Tesseract misreads `أ)` as `ألا`, which merged options into the question text. Fixed by rendering sample papers with one option per line and a separator the OCR reads reliably, then parsing both inline and one-per-line layouts.
- **RTL in generated PDFs.** The browser-rendered PDF shapes Arabic correctly, but small hosts have no Chrome. The ReportLab fallback reshapes and reorders Arabic itself and switches fonts per script run.
- **Grading essays without trusting a model.** Key-point coverage against the marking scheme keeps the score explainable and repeatable.
- **Running on a 512 MB free instance.** A full OCR pass is heavy at 0.1 CPU, so the demo papers are precomputed and served instantly, while a fresh photo scan shows a clear "reading the paper" state.

## Accomplishments
- A complete loop that starts from a paper photo and ends with a class dashboard, in both Arabic and English.
- Grading that explains itself: every mark traces to covered or missing key points.
- No accounts, no student PII beyond a name, and a teacher-only dashboard.

## What's next
- Handwriting-focused OCR tuning and a mobile capture guide (deskew, corner detection).
- Question-level analytics over a term, not one paper.
- LMS export (Moodle/Google Classroom) and Arabic dialect feedback.

## Built with
Python, FastAPI, SQLite, Tesseract OCR (ara + eng), Pillow, NumPy, openpyxl, ReportLab, JavaScript, PWA/service worker, Docker, Render, Adaption API (LLM for explanations and practice questions).

## Links
- Live demo: https://waraq-wsxu.onrender.com
- Code: https://github.com/mahmoudabdalhamid10-alt/waraq

## Limitations and external dependencies (required by the rules)
The rules ask for accurate technologies and any significant limitations or external dependencies (section 5 and section 7). Keep this short block:
- OCR runs on Tesseract with the Arabic and English models; printed papers read well, handwriting is the weakest case.
- The essay grader is deterministic key-point matching against the marking scheme, not a language model, so scores are repeatable.
- Explanations and optional practice questions call the Adaption API (external dependency); the app works without it, with rule-based explanations only.
- On the free hosting tier a fresh photo scan takes up to a minute; the demo papers are precomputed and load instantly.

## Notes for Mo before submitting
- The Devpost entry must be under your own account and your own words where it is first person. Say the word and I will adjust the voice.
- The demo video is recorded (55 s, 1280x720, silent with on-screen titles): landing, exam, grading, teacher dashboard, student view, recorded on the live site. Upload it to YouTube or Vimeo and paste the link in the submission form.
- Everything above is checked against the live app: the demo dashboard, the exports and the OCR flow all work at the URL above.
- No AI-assistant mention is required by the rules, so none is included (Mo's standing rule).
