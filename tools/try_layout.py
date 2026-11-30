"""Scratch: render the mixed AR paper with an airy, indented option block and OCR it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tools.make_papers as mp  # noqa: E402
from waraq import ocr  # noqa: E402
from waraq.paper import questions_from_texts  # noqa: E402

INDENT = 70
GAP = 52


def build(p, arabic):
    s = mp.Sheet(arabic)
    align_body = "right" if arabic else "left"
    s.y = s.draw(p["uni"], s.bold, s.y)
    s.y = s.draw(p["fac"], s.reg, s.y)
    s.y += 8
    s.y = s.draw(p["course"], s.bold, s.y)
    s.y = s.draw(p["exam"], s.reg, s.y)
    s.y += 6
    s.y = s.draw(p["meta"], s.small, s.y)
    s.y = s.draw(p["student"], s.small, s.y)
    s.d.line([(s.margin, s.y + 8), (mp.W - s.margin, s.y + 8)], fill=(70, 74, 78), width=2)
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
            s.d.text((mp.W - s.margin, s.y - 6), mt, font=s.small, fill=(90, 94, 98),
                     direction="rtl", anchor="ra")
        else:
            s.d.text((mp.W - s.margin - s.d.textlength(mt, font=s.small), s.y - 6),
                     mt, font=s.small, fill=(90, 94, 98))
        s.y += 26
        if options:
            for letter, text in options:
                sep = "  -  " if arabic else ") "
                line = f"{letter}{sep}{text}"
                if arabic:
                    s.d.text((mp.W - s.margin - INDENT, s.y), line, font=s.qf,
                             fill=(28, 30, 32), direction="rtl", anchor="ra")
                else:
                    s.d.text((s.margin + INDENT, s.y), line, font=s.qf, fill=(28, 30, 32))
                s.y += GAP
            s.y += 20
            continue
        s.y += 8
        for _ in range(3):
            s.d.line([(s.margin + 20, s.y + 26), (mp.W - s.margin - 20, s.y + 26)],
                     fill=(196, 200, 204), width=1)
            s.y += 52
        s.y += 26
    footer = "ورق - ورقة تدريب" if arabic else "Waraq - practice paper"
    s.d.text((mp.W - s.margin, mp.H - 70), footer, font=s.small, fill=(150, 154, 158),
             direction="rtl", anchor="ra")
    return mp.paper_texture(s.img)


if __name__ == "__main__":
    img = build(mp.MIXED_AR, True)
    img.save("/tmp/try_ar_clean.png")
    mp.as_photo(img, seed=11).save("/tmp/try_ar_photo.jpg", quality=72)
    for f in ("/tmp/try_ar_clean.png", "/tmp/try_ar_photo.jpg"):
        r = ocr.image_to_text(f)
        qs = questions_from_texts(r["text"], r.get("text_alt", ""))
        print("==", f, len(qs))
        for q in qs:
            print("  ", q["number"], q["qtype"],
                  [o["letter"] + ":" + o["text"][:14] for o in q["options"]],
                  "|", q["question"][:45].replace("\n", " / "))
