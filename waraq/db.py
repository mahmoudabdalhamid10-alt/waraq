"""Tiny SQLite store for papers, class results and student history."""
import json
import os
import secrets
import sqlite3
import string
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = os.environ.get("WARAQ_DB", str(Path(__file__).resolve().parent.parent / "data" / "waraq.db"))
_ALPHABET = string.ascii_lowercase + string.digits


def _conn():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS papers(
            code TEXT PRIMARY KEY, title TEXT, lang TEXT, text TEXT,
            questions TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS results(
            rid TEXT PRIMARY KEY, code TEXT, student TEXT, answers TEXT,
            items TEXT, total INTEGER, created_at TEXT);
        CREATE INDEX IF NOT EXISTS idx_results_code ON results(code);
        CREATE TABLE IF NOT EXISTS leads(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT,
            plan TEXT, students TEXT, note TEXT, created_at TEXT);
        """)
        _migrate(c)


def _migrate(conn):
    """Add the teacher/student access tokens to databases created before them."""
    for table, column in (("papers", "token"), ("results", "token")):
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")
    # backfill so every existing paper and result keeps working
    for row in conn.execute("SELECT code FROM papers WHERE token IS NULL").fetchall():
        conn.execute("UPDATE papers SET token=? WHERE code=?", (secrets.token_urlsafe(18), row[0]))
    for row in conn.execute("SELECT rid FROM results WHERE token IS NULL").fetchall():
        conn.execute("UPDATE results SET token=? WHERE rid=?", (secrets.token_urlsafe(12), row[0]))


def _code(n=6):
    return "".join(secrets.choice(_ALPHABET) for _ in range(n))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_paper(title, text, questions, lang="ar"):
    init()
    code = _code()
    token = secrets.token_urlsafe(18)
    with _conn() as c:
        while c.execute("SELECT 1 FROM papers WHERE code=?", (code,)).fetchone():
            code = _code()
        c.execute("INSERT INTO papers(code,title,lang,text,questions,created_at,token) VALUES(?,?,?,?,?,?,?)",
                  (code, title or "Untitled paper", lang, text, json.dumps(questions, ensure_ascii=False),
                   now(), token))
    return get_paper(code)


def update_questions(code, questions):
    init()
    with _conn() as c:
        c.execute("UPDATE papers SET questions=? WHERE code=?",
                  (json.dumps(questions, ensure_ascii=False), code))
    return get_paper(code)


def get_paper(code):
    init()
    with _conn() as c:
        row = c.execute("SELECT * FROM papers WHERE code=?", (code,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["questions"] = json.loads(d["questions"] or "[]")
    return d


def add_result(code, student, answers, items, total):
    """Store one submission. Returns (rid, token) - the token is the student's own key."""
    init()
    rid = _code(8)
    token = secrets.token_urlsafe(12)
    with _conn() as c:
        while c.execute("SELECT 1 FROM results WHERE rid=?", (rid,)).fetchone():
            rid = _code(8)
        c.execute("INSERT INTO results(rid,code,student,answers,items,total,created_at,token)"
                  " VALUES(?,?,?,?,?,?,?,?)",
                  (rid, code, student or "", json.dumps(answers, ensure_ascii=False),
                   json.dumps(items, ensure_ascii=False), int(total), now(), token))
    return rid, token


def get_result(rid):
    init()
    with _conn() as c:
        row = c.execute("SELECT * FROM results WHERE rid=?", (rid,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["answers"] = json.loads(d["answers"] or "{}")
    d["items"] = json.loads(d["items"] or "[]")
    return d


def paper_results(code):
    init()
    with _conn() as c:
        rows = c.execute("SELECT * FROM results WHERE code=? ORDER BY created_at DESC", (code,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["items"] = json.loads(d["items"] or "[]")
        d["answers"] = json.loads(d["answers"] or "{}")
        out.append(d)
    return out


def class_summary(code):
    """Average score plus the key points most often missed by the class."""
    rows = paper_results(code)
    if not rows:
        return {"count": 0, "average": 0, "missed": []}
    avg = round(sum(r["total"] for r in rows) / len(rows))
    per_question = {}
    for r in rows:
        for idx, it in enumerate(r["items"], start=1):
            num = str(it.get("number") or idx)
            per_question.setdefault(num, []).append(int(it.get("score") or 0))
    counts = {}
    for r in rows:
        seen = set()
        for it in r["items"]:
            if it.get("qtype") in ("mcq", "tf"):
                continue
            for m in (it.get("missing") or []):
                key = m.strip()
                if key and key not in seen:
                    counts[key] = counts.get(key, 0) + 1
                    seen.add(key)
    missed = sorted(counts.items(), key=lambda kv: -kv[1])[:6]
    return {
        "count": len(rows),
        "average": avg,
        "best": max(r["total"] for r in rows),
        "lowest": min(r["total"] for r in rows),
        "missed": [{"point": p, "students": n} for p, n in missed],
        "per_question": [{"number": k, "average": round(sum(v) / len(v))}
                         for k, v in sorted(per_question.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)],
    }


def create_lead(name, phone, plan, students, note=""):
    """A subscription request from the pricing page (no account needed)."""
    init()
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO leads(name, phone, plan, students, note, created_at) VALUES(?,?,?,?,?,?)",
            (name, phone, plan, students, note, now()))
        return cur.lastrowid


def list_leads(limit=300):
    init()
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT id, name, phone, plan, students, note, created_at FROM leads "
            "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
