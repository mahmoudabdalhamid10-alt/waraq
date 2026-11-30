"""Rubric grading for short free-text answers in Arabic and English.

The grader works fully offline: it builds key points from a model answer (or from
the question when no model answer exists), matches the student's answer against
each key point with stemmed token overlap plus character n-gram similarity, and
reports per-point coverage. An optional LLM layer (waraq.llm) rewrites the
feedback into fluent prose when credentials are configured.
"""
import re
from .text import (char_ngrams, cosine, counts, jaccard, lang_of, normalize,
                   tokens)

_SENT_SPLIT = re.compile(r"(?<=[\.\!\?؟؛;])\s+|\n+")
_EXAMPLE_MARKS = ("مثال", "مثلا", "على سبيل المثال", "for example", "e.g", "such as", "instance")
_CONNECTIVES = ("لان", "لأن", "ذلك", "حيث", "بالتالي", "نتيجة", "because", "therefore",
                "thus", "since", "so that", "as a result")

COVERED = 0.42
PARTIAL = 0.22


def split_sentences(text: str):
    parts = [p.strip() for p in _SENT_SPLIT.split(text or "") if p and p.strip()]
    return parts or ([text.strip()] if text and text.strip() else [])


def key_points(reference: str, max_points: int = 4):
    """Pick the most informative sentences of a model answer as rubric points."""
    sents = split_sentences(reference)
    if not sents:
        return []
    if len(sents) <= max_points:
        picked = sents
    else:
        df = counts(t for s in sents for t in set(tokens(s)))
        scored = []
        for i, s in enumerate(sents):
            toks = tokens(s)
            if not toks:
                continue
            score = sum(1.0 / (1 + df.get(t, 1)) for t in set(toks)) / (len(toks) ** 0.35)
            scored.append((score, i, s))
        scored.sort(reverse=True)
        keep = sorted(scored[:max_points], key=lambda x: x[1])
        picked = [s for _, _, s in keep]
    # drop near-duplicate points
    out = []
    for p in picked:
        if all(jaccard(set(tokens(p)), set(tokens(q))) < 0.6 for q in out):
            out.append(p)
    return out


def _point_similarity(point: str, answer: str) -> float:
    ta, tp = counts(tokens(answer)), counts(tokens(point))
    tok_sim = cosine(tp, ta)
    ng_sim = jaccard(char_ngrams(point), char_ngrams(answer))
    # token overlap carries most of the signal; n-grams rescue morphology and typos
    return round(min(1.0, 0.72 * tok_sim + 0.42 * ng_sim), 3)


def _structure(answer: str, reference: str, lang: str):
    toks = tokens(answer)
    ref_toks = tokens(reference)
    notes = []
    ratio = (len(toks) / len(ref_toks)) if ref_toks else 1.0
    score = 1.0
    if len(toks) < 6:
        score -= 0.35
        notes.append("too_short")
    elif ref_toks and ratio < 0.35:
        score -= 0.2
        notes.append("thin")
    low = normalize(answer)
    has_example = any(m in low for m in _EXAMPLE_MARKS)
    has_reason = any(c in low for c in _CONNECTIVES)
    if has_example:
        score += 0.08
    if has_reason:
        score += 0.07
    return max(0.0, min(1.15, score)), notes, has_example, has_reason


def _feedback(score: float, covered, missing, lang: str, notes, has_example, has_reason):
    if lang == "ar":
        head = ("إجابة ممتازة" if score >= 80 else "إجابة جيدة" if score >= 60
                else "إجابة ناقصة" if score >= 35 else "إجابة ضعيفة")
        lines = [f"{head} ({score}/100)."]
        if covered:
            lines.append("غطّيت: " + " / ".join(covered[:3]) + ".")
        if missing:
            lines.append("ينقصك: " + " / ".join(missing[:3]) + ".")
        if "too_short" in notes:
            lines.append("الإجابة قصيرة جدًا، اشرح الفكرة في جملتين على الأقل.")
        elif "thin" in notes:
            lines.append("أضف تفصيلًا أكثر، الإجابة أقل من ثلث الإجابة النموذجية.")
        if not has_reason:
            lines.append("اذكر السبب أو العلاقة بين النقاط (لأن، لذلك، حيث).")
        if not has_example:
            lines.append("ضيف مثالًا واحدًا يدعم إجابتك.")
    else:
        head = ("Strong answer" if score >= 80 else "Good answer" if score >= 60
                else "Incomplete answer" if score >= 35 else "Weak answer")
        lines = [f"{head} ({score}/100)."]
        if covered:
            lines.append("You covered: " + "; ".join(covered[:3]) + ".")
        if missing:
            lines.append("Missing: " + "; ".join(missing[:3]) + ".")
        if "too_short" in notes:
            lines.append("Too short - explain the idea in at least two sentences.")
        elif "thin" in notes:
            lines.append("Add detail: you wrote under a third of the model answer.")
        if not has_reason:
            lines.append("Show the reasoning between points (because, therefore, since).")
        if not has_example:
            lines.append("Add one concrete example.")
    return lines


_TRUE = ("صح", "صحيح", "true", "t", "ص", "yes", "نعم", "correct")
_FALSE = ("خطأ", "خطا", "false", "f", "خ", "no", "لا", "incorrect", "غلط")


def _first_choice(text: str) -> str:
    """Pull the chosen letter (or true/false word) out of a student answer."""
    t = normalize(text or "").strip()
    if not t:
        return ""
    for word in _TRUE:
        if t.startswith(word) or t == word:
            return "true"
    for word in _FALSE:
        if t.startswith(word) or t == word:
            return "false"
    m = re.search(r"(?:^|\b)([a-d])[\b\)\.\-:]?", t)
    return m.group(1) if m else t[:1]


def grade_choice(question: str, reference: str, answer: str, qtype: str):
    """Exact-match grading for multiple choice and true/false."""
    lang = lang_of(answer or question)
    key = _first_choice(reference)
    got = _first_choice(answer)
    correct = bool(key) and key == got
    if lang == "ar":
        fb = ["إجابة صحيحة." if correct else f"الإجابة الصح: {reference.strip()[:60] or key}."]
    else:
        fb = ["Correct." if correct else f"Correct answer: {reference.strip()[:60] or key}."]
    if not answer.strip():
        fb = ["لا توجد إجابة." if lang == "ar" else "No answer given."]
    return {
        "score": 100 if correct else 0,
        "lang": lang,
        "qtype": qtype,
        "correct": correct,
        "expected": reference.strip()[:80],
        "content": 1.0 if correct else 0.0,
        "structure": 1.0,
        "points": [],
        "covered": [],
        "missing": [] if correct else [reference.strip()[:80]],
        "feedback": fb,
        "off_topic": False,
    }


def grade_answer(question: str, reference: str, answer: str, max_points: int = 4, qtype: str = "essay"):
    answer = (answer or "").strip()
    if qtype in ("mcq", "tf"):
        return grade_choice(question, reference, answer, qtype)
    lang = lang_of(answer) if answer else lang_of(reference or question)
    if not answer:
        return {"score": 0, "lang": lang, "points": [], "missing": [],
                "feedback": ["لا توجد إجابة." if lang == "ar" else "No answer provided."],
                "off_topic": False}

    ref = (reference or "").strip()
    points = key_points(ref, max_points) if ref else []
    if not points:
        # no model answer: grade against the question's own key terms
        q_tokens = [t for t in tokens(question) if len(t) > 2]
        points = [" ".join(q_tokens[:6])] if q_tokens else []

    results = []
    covered, missing = [], []
    for p in points:
        sim = _point_similarity(p, answer)
        state = "covered" if sim >= COVERED else "partial" if sim >= PARTIAL else "missing"
        results.append({"point": p, "similarity": sim, "state": state})
        (covered if state != "missing" else missing).append(p)

    content = sum(min(1.0, r["similarity"] / COVERED) for r in results) / len(results) if results else 0.0
    structure, notes, has_example, has_reason = _structure(answer, ref or question, lang)
    score = int(round(max(0.0, min(1.0, 0.82 * content * structure + 0.18 * min(1.0, structure)) ) * 100))

    q_terms = set(tokens(question))
    a_terms = set(tokens(answer))
    off_topic = bool(q_terms) and not (q_terms & a_terms) and content < 0.15
    if off_topic:
        score = min(score, 20)

    fb = _feedback(score, covered, missing, lang, notes, has_example, has_reason)
    return {
        "score": score,
        "lang": lang,
        "content": round(content, 3),
        "structure": round(structure, 3),
        "points": results,
        "covered": covered,
        "missing": missing,
        "feedback": fb,
        "off_topic": off_topic,
    }


def grade_session(items):
    """items: [{question, reference, answer, qtype}] -> aggregate result with weak topics."""
    graded = []
    for it in items:
        g = grade_answer(it.get("question", ""), it.get("reference", ""), it.get("answer", ""),
                         qtype=it.get("qtype", "essay"))
        g["question"] = it.get("question", "")
        g["qtype"] = it.get("qtype", "essay")
        g["answer"] = it.get("answer", "")
        graded.append(g)
    total = int(round(sum(g["score"] for g in graded) / len(graded))) if graded else 0
    weakest = sorted(graded, key=lambda g: g["score"])[:3]
    return {
        "total": total,
        "count": len(graded),
        "items": graded,
        "weakest": [{"question": w["question"], "score": w["score"]} for w in weakest],
    }
