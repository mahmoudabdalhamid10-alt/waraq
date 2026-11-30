"""Generate original sample exam papers (Arabic and English) for OCR tests and the demo.

The questions are original, written for Waraq. Renders a clean scan plus a
phone-photo variant (slight rotation, shadow, noise, JPEG) for each language.
Arabic is laid out with libraqm through Pillow (direction="rtl"), so no external
shaping library is needed.
"""
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "data" / "samples"
W, H = 1240, 1754
AR_REG = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
AR_BOLD = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
EN_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
EN_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

AR_PAPER = {
    "uni": "جامعة الأقصر",
    "fac": "كلية الحاسبات والمعلومات",
    "course": "مقدمة في الذكاء الاصطناعي",
    "exam": "امتحان الفصل الدراسي الأول 2026 - 2027",
    "meta": "الزمن: ساعتان        الدرجة الكلية: 20",
    "student": "الاسم: ....................................        رقم الجلوس: ................",
    "instructions": "أجب عن جميع الأسئلة. الإجابة الناقصة تُخصم منها درجات. لا تستخدم الآلة الحاسبة.",
    "questions": [
        ("1", "اشرح الفرق بين التعلم الخاضع للإشراف والتعلم غير الخاضع للإشراف، مع مثال واحد لكل منهما.", "5 درجات"),
        ("2", "ما المقصود بالإفراط في التخصيص؟ اذكر سببين لحدوثه وكيف يمكن تقليله.", "5 درجات"),
        ("3", "اكتب دالة بلغة بايثون تحسب متوسط قائمة من الأرقام، واشرح خطوات عملها.", "5 درجات"),
        ("4", "ناقش أثر التحيز في بيانات التدريب على عدالة النموذج، واقترح حلًا واحدًا.", "5 درجات"),
    ],
}

EN_PAPER = {
    "uni": "Luxor University",
    "fac": "Faculty of Computers and Information",
    "course": "Introduction to Artificial Intelligence",
    "exam": "Midterm Exam - Fall 2026 / 2027",
    "meta": "Time: 2 hours        Total marks: 20",
    "student": "Name: ................................        Seat no: ................",
    "instructions": "Answer all questions. Incomplete answers lose marks. Calculators are not allowed.",
    "questions": [
        ("1", "Explain the difference between supervised and unsupervised learning, with one example of each.", "5 marks"),
        ("2", "What is overfitting? Give two causes and explain how it can be reduced.", "5 marks"),
        ("3", "Write a Python function that returns the mean of a list of numbers, and explain each step.", "5 marks"),
        ("4", "Discuss how bias in training data affects model fairness, and suggest one mitigation.", "5 marks"),
    ],
}


class Sheet:
    """Thin wrapper that lays out a page in one script, with raqm handling Arabic."""

    def __init__(self, arabic: bool):
        self.arabic = arabic
        self.img = Image.new("RGB", (W, H), (252, 251, 247))
        self.d = ImageDraw.Draw(self.img)
        self.margin = 90
        self.max_w = W - 2 * self.margin
        self.y = 80
        self.reg = ImageFont.truetype(AR_REG if arabic else EN_REG, 34)
        self.bold = ImageFont.truetype(AR_BOLD if arabic else EN_BOLD, 42)
        self.small = ImageFont.truetype(AR_REG if arabic else EN_REG, 27)
        self.qf = ImageFont.truetype(AR_REG if arabic else EN_REG, 33)

    def width(self, text, font):
        return self.d.textlength(text, font=font, direction="rtl" if self.arabic else None)

    def draw(self, text, font, y, align="center"):
        if self.arabic:
            anchor = {"center": "ma", "right": "ra", "left": "la"}[align]
            x = {"center": W / 2, "right": W - self.margin, "left": self.margin}[align]
            self.d.text((x, y), text, font=font, fill=(28, 30, 32), direction="rtl", anchor=anchor)
        else:
            w = self.d.textlength(text, font=font)
            x = {"center": (W - w) / 2, "right": W - self.margin - w, "left": self.margin}[align]
            self.d.text((x, y), text, font=font, fill=(28, 30, 32))
        return y + font.size + 14

    def wrap(self, text, font, max_w):
        words, lines, cur = text.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if self.width(trial, font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines


def paper_texture(img):
    arr = np.asarray(img).astype(np.int16)
    noise = np.random.default_rng(7).normal(0, 3.2, arr.shape[:2])[:, :, None]
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))


def build(p, arabic: bool):
    s = Sheet(arabic)
    align_body = "right" if arabic else "left"
    s.y = s.draw(p["uni"], s.bold, s.y)
    s.y = s.draw(p["fac"], s.reg, s.y)
    s.y += 8
    s.y = s.draw(p["course"], s.bold, s.y)
    s.y = s.draw(p["exam"], s.reg, s.y)
    s.y += 6
    s.y = s.draw(p["meta"], s.small, s.y)
    s.y = s.draw(p["student"], s.small, s.y)
    s.d.line([(s.margin, s.y + 8), (W - s.margin, s.y + 8)], fill=(70, 74, 78), width=2)
    s.y += 30
    for ln in s.wrap(p["instructions"], s.small, s.max_w):
        s.y = s.draw(ln, s.small, s.y, align=align_body)
    s.y += 18

    for entry in p["questions"]:
        num, q, marks = entry[0], entry[1], entry[2]
        options = entry[3] if len(entry) > 3 else []
        q_lines = s.wrap(q, s.qf, s.max_w - 60)
        s.y = s.draw(f"{num}. {q_lines[0]}", s.qf, s.y, align=align_body)
        for ln in q_lines[1:]:
            s.y = s.draw(ln, s.qf, s.y, align=align_body)
        mt = marks if arabic else f"({marks})"
        if arabic:
            s.d.text((W - s.margin, s.y - 6), mt, font=s.small, fill=(90, 94, 98), direction="rtl", anchor="ra")
        else:
            s.d.text((W - s.margin - s.d.textlength(mt, font=s.small), s.y - 6), mt, font=s.small, fill=(90, 94, 98))
        s.y += 26
        if options:
            # indented block, one option per line: what OCR actually reads cleanly
            for letter, text in options:
                line = f"{letter}  -  {text}" if arabic else f"{letter}) {text}"
                if arabic:
                    s.d.text((W - s.margin - 70, s.y), line, font=s.qf, fill=(28, 30, 32),
                             direction="rtl", anchor="ra")
                else:
                    s.d.text((s.margin + 70, s.y), line, font=s.qf, fill=(28, 30, 32))
                s.y += 52
            s.y += 20
            continue
        s.y += 8
        for _ in range(3):
            s.d.line([(s.margin + 20, s.y + 26), (W - s.margin - 20, s.y + 26)], fill=(196, 200, 204), width=1)
            s.y += 52
        s.y += 26
    footer = "ورق - ورقة تدريب" if arabic else "Waraq - practice paper"
    if arabic:
        s.d.text((W - s.margin, H - 70), footer, font=s.small, fill=(150, 154, 158), direction="rtl", anchor="ra")
    else:
        s.d.text((s.margin, H - 70), footer, font=s.small, fill=(150, 154, 158))
    return paper_texture(s.img)


def as_photo(img, seed=3):
    rnd = random.Random(seed)
    out = img.rotate(rnd.uniform(-1.1, 1.1), expand=True, fillcolor=(246, 245, 240), resample=Image.BICUBIC)
    w, h = out.size
    canvas = Image.new("RGB", (w + 40, h + 40), (238, 237, 232))
    canvas.paste(out, (20, 20))
    shade = Image.new("L", canvas.size, 255)
    sd = ImageDraw.Draw(shade)
    for i in range(120):
        sd.rectangle([0, i, canvas.size[0], i + 1], fill=int(255 - (120 - i) * 0.55))
    canvas = Image.composite(canvas, Image.new("RGB", canvas.size, (215, 214, 210)), shade)
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.6))
    arr = np.asarray(canvas).astype(np.int16)
    noise = np.random.default_rng(seed).normal(0, 5, arr.shape[:2])[:, :, None]
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))


MIXED_AR = {
    "uni": "جامعة الأقصر", "fac": "كلية الحاسبات والمعلومات",
    "course": "مقدمة في الذكاء الاصطناعي - ورقة تدريب",
    "exam": "اختبار قصير 2026 - 2027",
    "meta": "الزمن: 45 دقيقة        الدرجة الكلية: 25",
    "student": "الاسم: ....................................        رقم الجلوس: ................",
    "instructions": "أجب عن جميع الأسئلة. الأسئلة من نوع اختيار من متعدد وصح أو خطأ ومقالي.",
    "questions": [
        ("1", "أي مما يلي يُستخدم في التعلم الخاضع للإشراف؟", "5 درجات",
         [("أ", "بيانات بدون تسميات"), ("ب", "بيانات مصنفة"),
          ("ج", "ضوضاء عشوائية"), ("د", "لا شيء")]),
        ("2", "صح أم خطأ: الإفراط في التخصيص يجعل دقة النموذج أعلى على البيانات الجديدة.", "3 درجات"),
        ("3", "اشرح الفرق بين التعلم الخاضع للإشراف والتعلم غير الخاضع للإشراف مع مثال لكل منهما.", "7 درجات"),
        ("4", "صح أم خطأ: التحيز في بيانات التدريب قد يؤدي إلى قرارات غير منصفة.", "3 درجات"),
        ("5", "اكتب دالة بلغة بايثون تحسب متوسط قائمة من الأرقام واشرح خطوات عملها.", "7 درجات"),
    ],
}

MIXED_EN = {
    "uni": "Luxor University", "fac": "Faculty of Computers and Information",
    "course": "Introduction to Artificial Intelligence - practice sheet",
    "exam": "Short quiz 2026 / 2027",
    "meta": "Time: 45 minutes        Total marks: 25",
    "student": "Name: ................................        Seat no: ................",
    "instructions": "Answer all questions. The sheet has multiple choice, true or false, and written questions.",
    "questions": [
        ("1", "Which of these is used in supervised learning?", "5 marks",
         [("A", "unlabelled data"), ("B", "labelled data"),
          ("C", "random noise"), ("D", "none of these")]),
        ("2", "True or False: overfitting makes a model more accurate on new data.", "3 marks"),
        ("3", "Explain the difference between supervised and unsupervised learning, with one example of each.", "7 marks"),
        ("4", "True or False: bias in training data can lead to unfair decisions.", "3 marks"),
        ("5", "Write a Python function that returns the mean of a list of numbers, and explain each step.", "7 marks"),
    ],
}

MIXED_KEY_AR = {
    "1": "ب",
    "2": "خطأ",
    "3": "التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.",
    "4": "صح",
    "5": "تأخذ الدالة قائمة أرقام، تتأكد أنها غير فارغة، تجمع الأرقام، تقسم على عدد العناصر، وترجع المتوسط، لأن القسمة على صفر خطأ.",
}

MIXED_KEY_EN = {
    "1": "B",
    "2": "False",
    "3": "Supervised learning learns from labelled data where each example has the right answer, like spam filtering. Unsupervised learning works on unlabelled data and finds structure, like grouping customers into segments.",
    "4": "True",
    "5": "The function takes a list of numbers, checks it is not empty, adds them, divides by the count and returns the average, because dividing by zero is an error.",
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, paper, arabic in (("paper_ar", AR_PAPER, True), ("paper_en", EN_PAPER, False),
                                ("mixed_ar", MIXED_AR, True), ("mixed_en", MIXED_EN, False)):
        clean = build(paper, arabic)
        clean.save(OUT / f"{name}_clean.png")
        as_photo(clean, seed=11 if arabic else 5).save(OUT / f"{name}_photo.jpg", quality=72)
        print("wrote", name)
    (OUT / "answer_key_ar.json").write_text(json.dumps(MIXED_KEY_AR, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "answer_key_en.json").write_text(json.dumps(MIXED_KEY_EN, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote answer keys")


if __name__ == "__main__":
    main()
