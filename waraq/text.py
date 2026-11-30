"""Bilingual (Arabic/English) text utilities for Waraq."""
import re
import unicodedata

AR_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_AR_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي",
    "ؤ": "و", "ة": "ه", "ک": "ك", "ی": "ي", "ۀ": "ه",
})
_PUNCT = re.compile(r"[^\w\s\u0600-\u06FF]+", re.UNICODE)
_WS = re.compile(r"\s+")

AR_STOP = set("""
في من على الى إلى عن مع هذا هذه ذلك تلك التي الذي الذين ما لا لم لن قد كان كانت يكون تكون
هو هي هم هن انا أنا انت أنت نحن كل بعض غير بين عند حتى ثم او أو و لكن بل كما حيث منذ خلال
اذا إذا قد لقد هناك هنا ايضا أيضا فقط جدا به بها له لها منه منها عليه عليها اليه إليه فيه فيها
the a an and or but of to in on at for with by from as is are was were be been being it its
this that these those which who whom whose what when where why how not no nor if then than so
such into over under about above below between during before after again further once here there
all any both each few more most other some only own same too very can will just should now
""".split())

AR_PREFIXES = ("ال", "وال", "بال", "كال", "فال", "لل", "و", "ف", "ب", "ك", "ل")
AR_SUFFIXES = ("ات", "ون", "ين", "ان", "ها", "هم", "هن", "كم", "نا", "ية", "ه", "ي", "ا")
EN_SUFFIXES = ("ing", "edly", "ies", "ied", "es", "ed", "ly", "s")


def strip_diacritics(text: str) -> str:
    return AR_DIACRITICS.sub("", text)


def normalize(text: str) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = strip_diacritics(text)
    text = text.translate(_AR_MAP)
    text = _PUNCT.sub(" ", text)
    return _WS.sub(" ", text).strip().lower()


def is_arabic(text: str) -> bool:
    """True when the text is majority Arabic script."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    ar = sum(1 for c in letters if "\u0600" <= c <= "\u06FF")
    return ar / len(letters) >= 0.4


def lang_of(text: str) -> str:
    return "ar" if is_arabic(text) else "en"


def stem(word: str, lang: str) -> str:
    w = word
    if lang == "ar":
        if len(w) > 4:
            for p in AR_PREFIXES:
                if w.startswith(p) and len(w) - len(p) >= 3:
                    w = w[len(p):]
                    break
        if len(w) > 4:
            for s in AR_SUFFIXES:
                if w.endswith(s) and len(w) - len(s) >= 3:
                    w = w[: -len(s)]
                    break
    else:
        if len(w) > 4:
            for s in EN_SUFFIXES:
                if w.endswith(s) and len(w) - len(s) >= 3:
                    w = w[: -len(s)]
                    break
    return w


def tokens(text: str, keep_stop: bool = False):
    lang = lang_of(text)
    out = []
    for raw in normalize(text).split():
        if not keep_stop and (raw in AR_STOP or len(raw) < 2):
            continue
        out.append(stem(raw, lang))
    return out


def char_ngrams(text: str, n: int = 4):
    s = normalize(text).replace(" ", "")
    if len(s) < n:
        return {s} if s else set()
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def cosine(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    num = sum(a[k] * b[k] for k in common)
    da = sum(v * v for v in a.values()) ** 0.5
    db = sum(v * v for v in b.values()) ** 0.5
    if not da or not db:
        return 0.0
    return num / (da * db)


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def counts(items):
    d = {}
    for it in items:
        d[it] = d.get(it, 0) + 1
    return d
