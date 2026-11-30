"""Optional LLM layer (OpenAI-compatible: Adaption, OpenAI, local).

Configured entirely through environment variables so the app runs offline by default:
  WARAQ_LLM_BASE   e.g. https://api.prod.adaptionlabs.ai/api/v1
  WARAQ_LLM_KEY    bearer token (server-side only, never shipped to the browser)
  WARAQ_LLM_MODEL  e.g. glm-5.3-flash
"""
import json
import os
import re
import urllib.error
import urllib.request

BASE = os.environ.get("WARAQ_LLM_BASE", "").rstrip("/")
KEY = os.environ.get("WARAQ_LLM_KEY", "")
MODEL = os.environ.get("WARAQ_LLM_MODEL", "")


def enabled() -> bool:
    return bool(BASE and KEY and MODEL)


def chat(system: str, user: str, timeout: int = 25, temperature: float = 0.2) -> str:
    if not enabled():
        raise RuntimeError("LLM not configured")
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": temperature,
    }
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as exc:  # keep the reason short and non-secret
        raise RuntimeError(f"llm_http_{exc.code}") from None
    except urllib.error.URLError:
        raise RuntimeError("llm_unreachable") from None
    return (data["choices"][0]["message"]["content"] or "").strip()


def _lang_name(lang: str) -> str:
    return "Egyptian-friendly Modern Standard Arabic" if lang == "ar" else "clear English"


def polish_feedback(question: str, answer: str, rubric_result: dict) -> str:
    """Rewrite deterministic feedback as a short tutor note in the answer's language."""
    lang = rubric_result.get("lang", "en")
    system = ("You are a strict but encouraging exam tutor. Reply in " + _lang_name(lang)
              + ". Use at most 4 short lines. Never invent facts about the student.")
    user = (f"Question: {question}\nStudent answer: {answer}\n"
            f"Auto score: {rubric_result['score']}/100\n"
            f"Missing points: {rubric_result.get('missing')}\n"
            "Write the feedback.")
    return chat(system, user)


def explain_answer(question: str, reference: str, answer: str, lang: str, qtype: str = "essay") -> str:
    """Two plain sentences: why the answer lost marks and what to do differently."""
    system = ("You explain a graded exam answer to the student. Reply in " + _lang_name(lang)
              + ". Maximum 2 short sentences, no lists, no markdown, no praise padding. "
              "Say what was wrong or missing and the one thing to remember.")
    user = (f"Question: {question}\nMarking scheme: {reference or '(none)'}\n"
            f"Student answer: {answer or '(blank)'}\nQuestion type: {qtype}\n"
            "Explain the correction.")
    return chat(system, user, timeout=20)


def practice_questions(question: str, reference: str, answer: str, lang: str, count: int = 3):
    """Generate practice questions on the student's weak point, with short answers."""
    system = ("You write short practice questions for a student who just lost marks. Reply in "
              + _lang_name(lang) + ". Return ONLY a JSON array of "
              f"{count} objects with keys q, a, hint. No markdown fences.")
    user = (f"Original question: {question}\nMarking scheme: {reference or '(none)'}\n"
            f"Student answer: {answer or '(blank)'}\n"
            f"Write {count} practice questions that drill the same idea, easiest first.")
    raw = chat(system, user, timeout=30, temperature=0.4)
    items = _parse_json_array(raw)
    out = []
    for item in items[:count]:
        if not isinstance(item, dict):
            continue
        q = str(item.get("q") or item.get("question") or "").strip()
        if not q:
            continue
        out.append({"q": q[:400], "a": str(item.get("a") or item.get("answer") or "")[:600],
                    "hint": str(item.get("hint") or "")[:240]})
    return out


def _parse_json_array(raw: str):
    text = (raw or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, list) else []
    except Exception:
        pass
    start, end = text.find("["), text.rfind("]")
    if start != -1 and end > start:
        try:
            data = json.loads(text[start:end + 1])
            return data if isinstance(data, list) else []
        except Exception:
            return []
    return []
