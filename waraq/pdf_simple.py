"""ReportLab fallback for the class-results PDF.

The primary renderer is the headless browser (see export.html_to_pdf), which shapes
Arabic properly. Small hosts such as a 512 MB container cannot carry Chrome, so this
builds the same report with ReportLab instead. ReportLab does no bidirectional text
layout of its own, so Arabic strings are reshaped and reordered here first, and the
font is picked per string (Noto Sans Arabic has no Latin letters, DejaVu has no
Arabic shaping glyphs).
"""
import io
import os
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

GREEN = colors.HexColor("#0C7A58")
GREY = colors.HexColor("#5b6b66")
INK = colors.HexColor("#1d2a26")
LINE = colors.HexColor("#d8e3de")
HEAD_BG = colors.HexColor("#eef5f2")

LATIN = ("WaraqLatin", "WaraqLatin-Bold")
ARABIC = ("WaraqArabic", "WaraqArabic-Bold")

_ARABIC_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))


def _register_pair(name, regular, bold):
    if name in pdfmetrics.getRegisteredFontNames():
        return True
    for path in (regular, bold):
        if not os.path.exists(path):
            return False
    try:
        pdfmetrics.registerFont(TTFont(name, regular))
        pdfmetrics.registerFont(TTFont(name + "-Bold", bold))
        return True
    except Exception:
        return False


def _register_fonts():
    """Register a Latin pair and an Arabic pair; degrade to Helvetica if absent."""
    _register_pair(LATIN[0],
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    _register_pair(LATIN[0],
                   "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                   "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    for folder in ("/usr/share/fonts/truetype/noto", "/usr/share/fonts/opentype/noto"):
        _register_pair(ARABIC[0],
                       f"{folder}/NotoSansArabic-Regular.ttf",
                       f"{folder}/NotoSansArabic-Bold.ttf")
        _register_pair(ARABIC[0],
                       f"{folder}/NotoNaskhArabic-Regular.ttf",
                       f"{folder}/NotoNaskhArabic-Bold.ttf")


def _is_arabic(ch):
    return any(lo <= ord(ch) <= hi for lo, hi in _ARABIC_RANGES)


def _has_arabic(text):
    return any(_is_arabic(ch) for ch in text)


def _markup(text, latin_name):
    """Wrap non-Arabic runs in the Latin font: Noto Sans Arabic has no Latin letters."""
    runs, buf, current = [], "", None
    for ch in text:
        arabic = _is_arabic(ch)
        if current is None or arabic == current:
            buf += ch
            current = arabic
        else:
            runs.append((current, buf))
            buf, current = ch, arabic
    if buf:
        runs.append((current, buf))
    out = []
    for arabic, chunk in runs:
        safe = _esc(chunk)
        out.append(safe if arabic else f'<font name="{latin_name}">{safe}</font>')
    return "".join(out)


def _shape(text):
    """Reshape and reorder Arabic so ReportLab draws connected, right-to-left text."""
    text = str(text or "")
    if not _has_arabic(text):
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
    except Exception:
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _esc(value):
    text = str(value if value is not None else "")
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _when(value):
    try:
        dt = datetime.fromisoformat(str(value))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone().strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(value or "")


def simple_pdf(paper, rows, summary, similar=None, lang="ar") -> bytes:
    _register_fonts()
    rtl = lang == "ar"

    def para(text, size=9, bold=False, color=INK, align=None, before=0, after=0):
        shaped = _shape(text) if rtl else str(text or "")
        if _has_arabic(shaped):
            family = ARABIC[0] if ARABIC[0] in pdfmetrics.getRegisteredFontNames() else LATIN[0]
        else:
            family = LATIN[0]
        name = family + "-Bold" if bold else family
        if name not in pdfmetrics.getRegisteredFontNames():
            name = "Helvetica-Bold" if bold else "Helvetica"
        if align is None:
            align = TA_RIGHT if rtl and _has_arabic(shaped) else TA_LEFT
        style = ParagraphStyle(f"s{size}{bold}", fontName=name, fontSize=size, leading=size * 1.35,
                               textColor=color, alignment=align, spaceBefore=before, spaceAfter=after)
        latin = LATIN[0] + ("-Bold" if bold else "")
        if latin not in pdfmetrics.getRegisteredFontNames():
            latin = "Helvetica-Bold" if bold else "Helvetica"
        body = _markup(shaped, latin) if _has_arabic(shaped) else _esc(shaped)
        return Paragraph(body, style)

    questions = paper.get("questions") or []
    flow = [para("Waraq", 10, bold=True, color=GREEN),
            para(paper.get("title") or "Waraq paper", 17, bold=True, color=GREEN, align=TA_LEFT),
            para(f"Paper code {paper.get('code') or ''} - exported "
                 f"{_when(datetime.now(timezone.utc).isoformat())}", 9, color=GREY, align=TA_LEFT),
            Spacer(1, 7)]

    stats = [[para(f"{int(summary.get('count') or 0)}", 12, bold=True, align=TA_CENTER),
              para(f"{int(summary.get('average') or 0)}", 12, bold=True, align=TA_CENTER),
              para(f"{int(summary.get('best') or 0)}", 12, bold=True, align=TA_CENTER),
              para(f"{int(summary.get('lowest') or 0)}", 12, bold=True, align=TA_CENTER)],
             [para("submissions", 8.5, color=GREY, align=TA_CENTER),
              para("class average", 8.5, color=GREY, align=TA_CENTER),
              para("best score", 8.5, color=GREY, align=TA_CENTER),
              para("lowest score", 8.5, color=GREY, align=TA_CENTER)]]
    stat_table = Table(stats, colWidths=[42 * mm] * 4)
    stat_table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    flow.append(stat_table)

    flow.append(para("Class results", 11, bold=True, color=GREEN, before=10, after=4))
    header = [para("Student", 8.5, bold=True, align=TA_LEFT), para("Score", 8.5, bold=True, align=TA_CENTER)]
    header += [para(f"Q{q.get('number')}", 8.5, bold=True, align=TA_CENTER) for q in questions]
    header += [para("Submitted", 8.5, bold=True, align=TA_CENTER)]
    data = [header]
    for r in rows:
        line = [para(r.get("student") or "Student", 8.5, align=TA_LEFT),
                para(str(int(r.get("total") or 0)), 8.5, bold=True, align=TA_CENTER)]
        line += [para(str(int(it.get("score") or 0)), 8.5, align=TA_CENTER) for it in (r.get("items") or [])]
        line += [para(_when(r.get("created_at")), 8, align=TA_CENTER)]
        data.append(line)
    if len(data) == 1:
        data.append([para("No submissions yet.", 9)] + [""] * (len(header) - 1))

    width = A4[0] - 30 * mm
    q_count = max(1, len(questions))
    q_width = max(10 * mm, (width - 52 * mm - 16 * mm - 34 * mm) / q_count)
    table = Table(data, colWidths=[52 * mm, 16 * mm] + [q_width] * len(questions) + [34 * mm],
                  repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    flow.append(table)

    flow.append(para("Most-missed points", 11, bold=True, color=GREEN, before=10, after=4))
    missed = summary.get("missed") or []
    if missed:
        miss_rows = [[para(str(m.get("point") or "")[:170], 8.5), para(f"{int(m.get('students') or 0)}x", 8.5, bold=True, align=TA_CENTER)]
                     for m in missed[:12]]
        miss = Table(miss_rows, colWidths=[width - 18 * mm, 18 * mm])
        miss.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LINEBELOW", (0, 0), (-1, -2), 0.3, LINE),
        ]))
        flow.append(miss)
    else:
        flow.append(para("No weak points yet.", 8.5, color=GREY))

    pairs = (similar or {}).get("pairs") or []
    if pairs:
        flow.append(para("Possible similar answers (review, not a verdict)", 11, bold=True,
                         color=GREEN, before=10, after=4))
        for p in pairs[:12]:
            nums = ", ".join(str(q.get("number")) for q in (p.get("questions") or []))
            pct = int(round(float(p.get("score") or 0) * 100))
            flow.append(para(f"{p.get('a')} / {p.get('b')} - {pct}% - questions {nums}", 8.5))

    flow.append(Spacer(1, 9))
    flow.append(para("Generated by Waraq. Scores come from automatic grading against the marking scheme; "
                     "review any borderline answer before using these marks formally.", 8, color=GREY, align=TA_LEFT))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm,
                            title=str(paper.get("title") or "Waraq results"), author="Waraq")
    doc.build(flow)
    return buf.getvalue()
