"""Short plain-language explanation for a graded answer, Arabic or English.

Deterministic first: the app always has an explanation even with no network.
The LLM (waraq.llm) can replace it with a friendlier sentence when configured.
"""
from .text import lang_of

_AR = {
    "correct": "إجابة صحيحة.",
    "no_key": "مفيش مفتاح إجابة للسؤال ده، فمتحسبش.",
    "wrong_choice": "الإجابة الصح {right}، وإجابتك كانت {got}.",
    "blank": "مفيش إجابة. الإجابة الصح {right}.",
    "missing_head": "إجابتك ناقصها:",
    "strong": "إجابة كاملة، غطّيت كل النقاط المطلوبة.",
    "partial": "إجابتك ماشية في الاتجاه الصح، بس محتاجة تغطي النقاط الناقصة فوق.",
    "offtopic": "إجابتك بعيدة عن اللي السؤال بيطلبه. اقرأ السؤال تاني وابدأ بتعريف المصطلح.",
    "tip_essay": "نصيحة: ابدأ بتعريف، بعدين مثال، وبعدين سبب واحد يوضّح إجابتك.",
}
_EN = {
    "correct": "Correct.",
    "no_key": "No answer key is attached to this question, so it was not scored.",
    "wrong_choice": "The right answer is {right}; you answered {got}.",
    "blank": "No answer given. The right answer is {right}.",
    "missing_head": "Your answer is missing:",
    "strong": "Full marks, every required point is covered.",
    "partial": "You are on the right track but the points above are still missing.",
    "offtopic": "This answer is off the question. Re-read it and start with the definition.",
    "tip_essay": "Tip: definition first, then one example, then one reason.",
}


def _pick(lang):
    return _AR if lang == "ar" else _EN


def _option_text(options, letter):
    for o in options or []:
        if str(o.get("letter", "")).lower() == str(letter).lower():
            return str(o.get("text", "")).strip()
    return ""


def _label(options, letter, lang):
    text = _option_text(options, letter)
    if text:
        return f"({letter}) {text}"
    return f"({letter})" if letter else ""


def explain(item: dict, options=None, lang: str | None = None) -> str:
    """One or two plain sentences telling the student what was wrong and why."""
    lang = lang or item.get("lang") or "en"
    words = _pick(lang)
    qtype = item.get("qtype", "essay")
    score = int(item.get("score") or 0)
    expected = (item.get("expected") or item.get("reference") or "").strip()
    given = (item.get("answer") or "").strip()

    if qtype in ("mcq", "tf"):
        if score >= 100:
            return words["correct"]
        right = _label(options, expected, lang) or expected
        if not expected:
            return words["no_key"]
        if not given:
            return words["blank"].format(right=right)
        got = _label(options, given, lang) or given[:40]
        return words["wrong_choice"].format(right=right, got=got)

    if item.get("off_topic"):
        return words["offtopic"]
    missing = [m for m in (item.get("missing") or []) if m][:3]
    if score >= 85 and not missing:
        return words["strong"]
    if missing:
        head = words["missing_head"]
        points = "؛ ".join(_short(m) for m in missing)
        return f"{head} {points}. {words['tip_essay']}"
    return words["partial"]


def _short(text: str, limit: int = 90) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def explain_session(session: dict, questions, lang: str | None = None) -> dict:
    """Attach an `explain` line to every item of a graded session."""
    by_number = {}
    for q in questions or []:
        by_number[str(q.get("number"))] = q
    for idx, item in enumerate(session.get("items", [])):
        q = by_number.get(str(idx + 1)) or (questions[idx] if idx < len(questions or []) else {})
        item["explain"] = explain(item, options=(q or {}).get("options"), lang=lang)
    return session
