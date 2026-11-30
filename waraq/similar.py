"""Answer-similarity flags between students on the same paper.

A flag is a hint for the teacher to look at two answers side by side, never a
verdict. Text answers are compared with stemmed token cosine plus character
n-gram cosine; choice answers are compared as a pick pattern.
"""
from .text import char_ngrams, cosine, counts, normalize, tokens

ESSAY_FLAG = 0.82
CHOICE_FLAG = 0.9
MIN_WORDS = 6


def _essay_similarity(a: str, b: str) -> float:
    ta, tb = tokens(a or ""), tokens(b or "")
    if len(ta) < MIN_WORDS or len(tb) < MIN_WORDS:
        return 0.0
    word = cosine(counts(ta), counts(tb))
    gram = cosine(counts(char_ngrams(normalize(a), 4)), counts(char_ngrams(normalize(b), 4)))
    return round(0.62 * word + 0.38 * gram, 3)


def _choice_pattern(answers: dict, questions) -> dict:
    out = {}
    for q in questions or []:
        if q.get("qtype") in ("mcq", "tf"):
            val = str((answers or {}).get(str(q.get("number")), "")).strip().lower()
            if val:
                out[str(q.get("number"))] = val[:1] if q.get("qtype") == "mcq" else val
    return out


def flags(rows, questions, threshold: float = ESSAY_FLAG) -> dict:
    """rows: [{rid, student, answers}] -> possible-similarity pairs."""
    prepared = []
    for r in rows or []:
        prepared.append({
            "rid": r.get("rid", ""),
            "student": (r.get("student") or "").strip(),
            "answers": r.get("answers") or {},
            "choices": _choice_pattern(r.get("answers") or {}, questions),
        })

    essay_qs = [q for q in (questions or []) if q.get("qtype", "essay") == "essay"]
    pairs = []
    for i in range(len(prepared)):
        for j in range(i + 1, len(prepared)):
            a, b = prepared[i], prepared[j]
            hits = []
            best = 0.0
            for q in essay_qs:
                num = str(q.get("number"))
                sim = _essay_similarity(a["answers"].get(num, ""), b["answers"].get(num, ""))
                if sim >= threshold:
                    hits.append({"number": num, "similarity": sim})
                    best = max(best, sim)
            kind = "text"
            if not hits and a["choices"] and b["choices"]:
                shared = set(a["choices"]) & set(b["choices"])
                if len(shared) >= 3:
                    same = sum(1 for n in shared if a["choices"][n] == b["choices"][n])
                    ratio = same / len(shared)
                    if ratio >= CHOICE_FLAG:
                        hits.append({"number": ",".join(sorted(shared)), "similarity": round(ratio, 3)})
                        best = max(best, ratio)
                        kind = "choices"
            if hits:
                pairs.append({
                    "a": a["student"] or a["rid"],
                    "b": b["student"] or b["rid"],
                    "a_rid": a["rid"],
                    "b_rid": b["rid"],
                    "score": best,
                    "kind": kind,
                    "questions": hits,
                })
    pairs.sort(key=lambda p: -p["score"])
    return {
        "checked": len(prepared),
        "compared": len(prepared) * (len(prepared) - 1) // 2,
        "threshold": threshold,
        "pairs": pairs[:12],
    }
