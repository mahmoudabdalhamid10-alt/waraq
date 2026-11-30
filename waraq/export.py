"""Class-result exports for the teacher: CSV, Excel (.xlsx) and PDF.

CSV and Excel come from the stored results; the PDF is rendered from HTML by the
headless browser already present on the box, which shapes Arabic correctly.
"""
import csv
import html
import io
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Africa/Cairo")
except Exception:  # pragma: no cover
    TZ = timezone.utc


def _when(value):
    try:
        dt = datetime.fromisoformat(str(value))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(TZ).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(value or "")


def _safe_cell(value):
    """Stop a student name from being read as a spreadsheet formula."""
    text = " ".join(str(value or "").split())
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text
    return text


def _table(paper, rows):
    """Header row plus one row per submission."""
    questions = paper.get("questions") or []
    header = ["Student", "Score"] + [f"Q{q.get('number')}" for q in questions] + ["Submitted"]
    body = []
    for r in rows:
        items = r.get("items") or []
        cells = [int(it.get("score") or 0) for it in items]
        body.append([_safe_cell(r.get("student") or "Student"), int(r.get("total") or 0)]
                    + cells + [_when(r.get("created_at"))])
    return header, body


def class_csv(paper, rows, summary) -> bytes:
    header, body = _table(paper, rows)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow([_safe_cell(paper.get("title") or "Waraq paper")])
    writer.writerow([f"Code: {paper.get('code')}",
                     f"Submissions: {summary.get('count', len(rows))}",
                     f"Average: {summary.get('average', 0)}"])
    writer.writerow([])
    writer.writerow(header)
    writer.writerows(body)
    return buf.getvalue().encode("utf-8-sig")


def class_xlsx(paper, rows, summary) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    header, body = _table(paper, rows)
    wb = Workbook()
    ws = wb.active
    ws.title = "Results"
    green = "0C7A58"
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(3, len(header)))
    title = ws.cell(row=1, column=1, value=paper.get("title") or "Waraq paper")
    title.font = Font(bold=True, size=15, color=green)
    ws.cell(row=2, column=1,
            value=f"Code {paper.get('code')} · {summary.get('count', len(rows))} submissions · "
                  f"class average {summary.get('average', 0)} · exported {_when(datetime.now(timezone.utc).isoformat())}"
            ).font = Font(size=10, color="5F736C")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max(3, len(header)))

    head_row = 4
    thin = Side(style="thin", color="E3EAE6")
    for col, name in enumerate(header, start=1):
        cell = ws.cell(row=head_row, column=col, value=name)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=green)
        cell.alignment = Alignment(horizontal="center")
        cell.border = Border(bottom=thin)
    for r_i, row in enumerate(body, start=head_row + 1):
        for c_i, value in enumerate(row, start=1):
            cell = ws.cell(row=r_i, column=c_i, value=value)
            cell.border = Border(bottom=thin)
            if c_i == 2:
                cell.font = Font(bold=True, color="0C7A58" if (value or 0) >= 70 else
                                 "B26A10" if (value or 0) >= 45 else "B3261E")
                cell.alignment = Alignment(horizontal="center")
            elif c_i > 2:
                cell.alignment = Alignment(horizontal="center")
    widths = [26, 8] + [7] * (len(header) - 3) + [17]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = ws.cell(row=head_row + 1, column=1)

    missed = (summary.get("missed") or [])[:6]
    if missed:
        start = head_row + len(body) + 3
        ws.cell(row=start, column=1, value="Most-missed points").font = Font(bold=True, color=green)
        for i, m in enumerate(missed, start=1):
            ws.cell(row=start + i, column=1, value=m.get("point", ""))
            ws.cell(row=start + i, column=2, value=f"{m.get('students', 0)}x")
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


_PDF_CSS = """
@page { size: A4; margin: 16mm 14mm; }
* { box-sizing: border-box; }
body { font-family: "Noto Naskh Arabic", "Noto Sans Arabic", "DejaVu Sans", sans-serif;
       color: #0f1f1a; margin: 0; font-size: 11.5pt; }
.brand { display: flex; align-items: center; gap: 8px; color: #0c7a58; font-weight: 700; font-size: 12pt; }
.mark { width: 22px; height: 22px; border-radius: 7px; background: #0c7a58; color: #fff;
        display: inline-flex; align-items: center; justify-content: center; font-size: 12pt; }
h1 { font-size: 19pt; margin: 10px 0 2px; }
.meta { color: #5f736c; font-size: 10pt; margin-bottom: 14px; }
.stats { display: flex; gap: 8px; margin: 0 0 16px; }
.stat { flex: 1; border: 1px solid #e3eae6; border-radius: 10px; padding: 8px 10px; }
.stat b { display: block; font-size: 15pt; color: #0c7a58; }
.stat span { font-size: 9pt; color: #5f736c; }
table { width: 100%; border-collapse: collapse; margin-top: 6px; }
th { background: #0c7a58; color: #fff; font-size: 9.5pt; padding: 7px 6px; text-align: start; }
td { border-bottom: 1px solid #e3eae6; padding: 6px; font-size: 10.5pt; }
td.c, th.c { text-align: center; }
.pill { display: inline-block; min-width: 30px; padding: 1px 7px; border-radius: 9px;
        background: #e7f4ee; color: #0c7a58; font-weight: 700; font-size: 9.5pt; }
.pill.mid { background: #fdf1e3; color: #b26a10; }
.pill.low { background: #fdecea; color: #b3261e; }
h2 { font-size: 12.5pt; color: #0c7a58; margin: 18px 0 6px; }
li { margin-bottom: 4px; }
.note { color: #5f736c; font-size: 9pt; margin-top: 18px; border-top: 1px solid #e3eae6; padding-top: 8px; }
"""


def report_html(paper, rows, summary, similar=None, lang="ar") -> str:
    questions = paper.get("questions") or []
    esc = html.escape
    head = "".join(f'<th class="c">Q{esc(str(q.get("number")))}</th>' for q in questions)
    body = []
    for r in rows:
        cells = "".join(f'<td class="c">{int(it.get("score") or 0)}</td>' for it in (r.get("items") or []))
        total = int(r.get("total") or 0)
        cls = "" if total >= 70 else "mid" if total >= 45 else "low"
        body.append(
            f'<tr><td>{esc(r.get("student") or "Student")}</td>'
            f'<td class="c"><span class="pill {cls}">{total}</span></td>{cells}'
            f'<td class="c">{esc(_when(r.get("created_at")))}</td></tr>')
    if not body:
        body.append(f'<tr><td colspan="{len(questions) + 3}">No submissions yet.</td></tr>')

    missed = "".join(
        f'<li><b>{int(m.get("students") or 0)}x</b> {esc(str(m.get("point") or "")[:160])}</li>'
        for m in (summary.get("missed") or [])) or "<li>No weak points yet.</li>"

    sim_html = ""
    pairs = (similar or {}).get("pairs") or []
    if pairs:
        items = "".join(
            f'<li>{esc(str(p.get("a")))} / {esc(str(p.get("b")))} · '
            f'{int(round(float(p.get("score") or 0) * 100))}% · questions {esc(", ".join(str(q.get("number")) for q in p.get("questions", [])))}</li>'
            for p in pairs)
        sim_html = f'<h2>Possible similar answers (review, not a verdict)</h2><ul>{items}</ul>'

    return f"""<!doctype html><html lang="{lang}" dir="{'rtl' if lang == 'ar' else 'ltr'}"><head>
<meta charset="utf-8"><style>{_PDF_CSS}</style></head><body>
<div class="brand"><span class="mark">&#1608;</span> Waraq</div>
<h1>{esc(paper.get("title") or "Waraq paper")}</h1>
<div class="meta">Paper code {esc(str(paper.get("code") or ""))} &middot; exported {esc(_when(datetime.now(timezone.utc).isoformat()))}</div>
<div class="stats">
  <div class="stat"><b>{int(summary.get("count") or 0)}</b><span>submissions</span></div>
  <div class="stat"><b>{int(summary.get("average") or 0)}</b><span>class average</span></div>
  <div class="stat"><b>{int(summary.get("best") or 0)}</b><span>best score</span></div>
  <div class="stat"><b>{int(summary.get("lowest") or 0)}</b><span>lowest score</span></div>
</div>
<table><thead><tr><th>Student</th><th class="c">Score</th>{head}<th class="c">Submitted</th></tr></thead>
<tbody>{''.join(body)}</tbody></table>
<h2>Most-missed points</h2><ul>{missed}</ul>
{sim_html}
<div class="note">Generated by Waraq. Scores come from automatic grading against the marking scheme;
review any borderline answer before using these marks formally.</div>
</body></html>"""


def html_to_pdf(html_text: str, timeout: int = 40) -> bytes:
    """Render HTML to PDF with the headless browser (correct Arabic shaping)."""
    chrome = os.environ.get("WARAQ_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise RuntimeError("pdf_renderer_unavailable")
    tmp = tempfile.mkdtemp(prefix="waraq-pdf-")
    try:
        src = Path(tmp) / "report.html"
        out = Path(tmp) / "report.pdf"
        src.write_text(html_text, encoding="utf-8")
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
               "--no-pdf-header-footer", f"--print-to-pdf={out}", src.as_uri()]
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout,
                              env={**os.environ, "HOME": tmp})
        if not out.exists() or out.stat().st_size < 800:
            raise RuntimeError("pdf_failed: " + (proc.stderr or b"")[-300:].decode("utf-8", "replace"))
        return out.read_bytes()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def class_pdf(paper, rows, summary, similar=None, lang="ar") -> bytes:
    """Browser render first; ReportLab fallback on hosts without Chrome."""
    try:
        return html_to_pdf(report_html(paper, rows, summary, similar, lang))
    except Exception:
        from waraq.pdf_simple import simple_pdf
        return simple_pdf(paper, rows, summary, similar, lang)
