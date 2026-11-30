"""Split an exam paper (Arabic or English) into questions with optional model answers."""
import re
from .text import lang_of, normalize

_NUM_MARK = re.compile(
    r"(?m)^\s*(?:\(?(\d{1,2})[\.\)\-:]|(?:Q|q)\s?(\d{1,2})[\.\)\-:]?|(?:السؤال|س)\s*(\d{1,2})[\.\)\-:]?)\s+"
)
_OPT = re.compile(r"(?:^|\s)([A-Da-dأ-د])\s*[\)\.\-]\s*([^\n]+?)(?=\s+[A-Da-dأ-د]\s*[\)\.\-]|$)")
_TF = re.compile(r"(صح\s*(?:أم|أو|/)\s*خطأ|صح\s*أو\s*خطأ|True\s*(?:or|/)\s*False|T\s*/\s*F|علامة\s*صح)", re.I)

_ANSWER_MARK = re.compile(r"(?im)^\s*(?:answer|model answer|الإجابة(?:\s*النموذجية)?|الاجابة(?:\s*النموذجية)?)\s*[:\-]\s*")


_MARK_ONLY = re.compile(r"(?m)^\s*(?:\(?\d{1,2}\)?\s*(?:درجات?|درجة|marks?))\s*$", re.I)


_FOOTER = re.compile(r"(?:ورق\s*[-–]\s*ورقة تدريب|Waraq\s*[-–]\s*practice paper)", re.I)
_TRAIL_MARK = re.compile(r"\s*\(?\d{1,2}\)?\s*(?:درجات?|درجة|marks?)\b\.?\s*$", re.I)


_HEADER_LINE = re.compile(
    r"(?i)(?:\bname\s*[:.]|\bseat\s*(?:no|number|[:.])|\bstudent\s*(?:name|id)|\btotal\s*marks?"
    r"|\btime\s*[:.]|\bdate\s*[:.]|\buniversity|\bfaculty|الاسم|رقم\s*الجلوس|الزمن|الجامعة|الكلية|\.{4,})"
)


def _junk_line(line: str) -> bool:
    """Header lines (name / seat / time) and lines the OCR mostly mangled."""
    if _HEADER_LINE.search(line):
        return True
    letters = sum(1 for ch in line if ch.isalpha())
    return len(line) >= 14 and letters / len(line) < 0.45


def _clean(text: str) -> str:
    """Drop OCR noise: mark-only lines, page footers, trailing mark tokens."""
    text = _FOOTER.split(text)[0]
    lines = [_MARK_ONLY.sub("", ln) for ln in text.splitlines()]
    out = []
    for ln in lines:
        ln = _TRAIL_MARK.sub("", ln.strip())
        if ln and not _junk_line(ln):
            out.append(ln)
    return "\n".join(out).strip()


def split_questions(text: str):
    """Return a list of {number, question, model_answer} dicts."""
    text = _clean((text or "").strip())
    if not text:
        return []
    marks = list(_NUM_MARK.finditer(text))
    chunks = []
    preamble = text[: marks[0].start()].strip() if marks else ""
    if marks:
        for i, m in enumerate(marks):
            start = m.start()
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            body = text[start:end].strip()
            body = _NUM_MARK.sub("", body, count=1).strip()
            num = m.group(1) or m.group(2) or m.group(3) or str(i + 1)
            chunks.append((num, body))
    else:
        # fall back: split on question marks, keep the mark with the question
        parts = re.split(r"(?<=[?؟])\s+", text)
        chunks = [(str(i + 1), p.strip()) for i, p in enumerate(parts) if p.strip()]

    if preamble:
        cand = [ln.strip() for ln in preamble.splitlines()
                if ("?" in ln or "؟" in ln) and len(ln.strip()) > 25]
        if cand:
            chunks.insert(0, ("1", max(cand, key=len)))

    out = []
    queue = list(chunks)
    i = 0
    while i < len(queue):
        num, body = queue[i]
        i += 1
        am = _ANSWER_MARK.search(body)
        if am:
            question = body[: am.start()].strip()
            answer = body[am.end():].strip()
        else:
            question, answer = body, ""
        try:
            nxt = int(num) + 1
        except (TypeError, ValueError):
            nxt = None
        if nxt:
            cut = re.search(rf"\s{nxt}[\.\)]?\s+\S", question[12:])
            if cut:
                rest = question[12 + cut.start():].strip()
                question = question[: 12 + cut.start()].strip()
                if len(rest.split()) >= 3:
                    queue.insert(i, (str(nxt), rest))
        if not question:
            continue
        # OCR often glues the mark allocation and the next question onto this one
        mk = re.search(r"\s\d{1,2}\s*(?:درجات?|درجة|marks?)\b", question[10:])
        if mk:
            tail = question[10 + mk.end():].strip()
            question = question[: 10 + mk.start()].strip()
            if tail:
                n2 = None
                try:
                    n2 = int(num) + 1
                except (TypeError, ValueError):
                    pass
                if n2 and len(tail.split()) >= 3:
                    queue.insert(i, (str(n2), tail))
        if len(question.split()) < 4 and not type_from_key(question):
            continue
        question = re.sub(r"^[\s\d\.\)\-]+", "", question).strip()
        question = re.sub(r"\s+\d{1,3}\s*$", "", question).strip()
        # drop OCR crumbs: extra lines with almost no letters (marks, page noise)
        if "\n" in question:
            keep = [question.splitlines()[0]]
            for ln in question.splitlines()[1:]:
                if len(re.findall(r"[A-Za-z\u0600-\u06FF]", ln)) >= 2:
                    keep.append(ln)
            question = "\n".join(keep).strip()
        stem, options = extract_options(question)
        qtype, inline = detect_type(stem if options else question)
        if options:
            qtype = "mcq"
        elif inline:
            options = inline
        question = stem if options else question
        out.append({
            "number": num,
            "question": question,
            "model_answer": answer,
            "lang": lang_of(question),
            "marks": _guess_marks(question),
            "qtype": qtype,
            "options": options,
        })
    return out


_OPT_MARK = re.compile(r"(?m)^\s*\(?([A-Da-d\u0623\u0627\u0628\u062c\u062f\u0647\u0648])[\s]*[\)\.\-\u2013:\u060c]\s*")
_OPT_INLINE = re.compile(r"(?:^|\s|\))([A-Da-d\u0623\u0627\u0628\u062c\u062f])[\s]*[\)\.\-\u2013:]\s+")
_OPT_ORDER = "\u0623\u0628\u062c\u062f"


def extract_options(text: str):
    """Pull answer options out of a question block, inline or one per line.

    Returns (stem, options). Handles the layouts teachers actually use:
    "1) ... أ) ... ب) ..." on one line and the OCR-friendlier
    "1) ...\nأ) ...\nب) ..." one option per line.
    """
    lines = (text or "").splitlines()
    if len(lines) > 2:
        opt_lines = []
        stem_lines = []
        seen = []
        for ln in lines:
            m = _OPT_MARK.match(ln)
            if m and len(ln[m.end():].strip()) >= 1:
                opt_lines.append((m.group(1), ln[m.end():].strip()))
                seen.append(m.group(1))
            else:
                stem_lines.append(ln)
        if len({c.lower() for c in seen}) >= 2 and len(opt_lines) == len(seen):
            return "\n".join(stem_lines).strip(), [{"letter": a, "text": b} for a, b in opt_lines]

    found = list(_OPT_INLINE.finditer(text or ""))
    letters = [m.group(1) for m in found]
    if len({c.lower() for c in letters}) >= 2 and len(found) >= 2:
        stem = text[: found[0].start()].strip()
        opts = []
        for i, m in enumerate(found):
            end = found[i + 1].start() if i + 1 < len(found) else len(text)
            body = text[m.end():end].strip(" \n\t)-")
            if body:
                opts.append({"letter": m.group(1), "text": body})
        if len({o["letter"].lower() for o in opts}) >= 2:
            return stem, opts
    return (text or "").strip(), []


def detect_type(text: str):
    """Classify a question: multiple choice, true/false, or written."""
    opts = [(m.group(1), m.group(2).strip()) for m in _OPT.finditer(text)]
    opts = [o for o in opts if o[1] and len(o[1]) < 120]
    if len(opts) >= 2 and len({o[0].lower() for o in opts}) >= 2:
        return "mcq", [{"letter": a, "text": b} for a, b in opts]
    if _TF.search(text):
        return "tf", []
    return "essay", []


_LETTER_KEY = re.compile(r"^\s*\(?([A-Da-dأ-د])\)?\s*[\).]?\s*$")
_TF_KEY = re.compile(r"^\s*(صح|خطأ|صحيح|غلط|true|false|t|f)\s*[\).]?\s*$", re.I)


def type_from_key(key: str):
    """A one-letter or true/false key tells us the question type directly."""
    if not key:
        return None
    k = key.strip()
    if _LETTER_KEY.match(k):
        return "mcq"
    if _TF_KEY.match(k):
        return "tf"
    return None


def _guess_marks(question: str) -> int:
    m = re.search(r"\((\d{1,2})\s*(?:marks?|درجات?|درجة)\)", question)
    return int(m.group(1)) if m else 5


def study_plan(questions):
    """Group questions into practice steps, easiest first."""
    order = sorted(range(len(questions)), key=lambda i: len(questions[i]["question"]))
    return [questions[i] for i in order]


def merge_questions(*lists):
    """Union question lists from several OCR passes, keeping the fuller text per number."""
    merged = {}
    for qs in lists:
        for q in qs:
            num = str(q["number"])
            cur = merged.get(num)
            if cur is None or len(q["question"]) > len(cur["question"]):
                merged[num] = q
            if q.get("model_answer") and not merged[num].get("model_answer"):
                merged[num]["model_answer"] = q["model_answer"]
            # a pass that read the answer options is worth more than a longer stem
            cur_opts = merged[num].get("options") or []
            new_opts = q.get("options") or []
            if len(new_opts) > len(cur_opts):
                merged[num]["options"] = new_opts
                merged[num]["qtype"] = "mcq"
            elif len(cur_opts) >= 2:
                merged[num]["qtype"] = "mcq"

    def key(item):
        try:
            return (0, int(item[0]))
        except ValueError:
            return (1, 0)

    return [q for _, q in sorted(merged.items(), key=key)]


def questions_from_texts(*texts):
    return merge_questions(*[split_questions(t) for t in texts if t])
