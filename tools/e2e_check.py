"""End-to-end check of the hardened API against a running Waraq server."""
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8077"
FAILS = []


def req(path, data=None, method=None, raw=None, headers=None, expect=200):
    url = BASE + path
    body = None
    hdrs = dict(headers or {})
    if raw is not None:
        body = raw
    elif data is not None:
        body = json.dumps(data).encode()
        hdrs["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=body, headers=hdrs, method=method or ("POST" if body else "GET"))
    try:
        with urllib.request.urlopen(r, timeout=90) as resp:
            payload = resp.read()
            return resp.status, payload, {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), {k.lower(): v for k, v in exc.headers.items()}


def check(name, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(extra)) if extra and not ok else ""))
    if not ok:
        FAILS.append(name)


AR_TEXT = """1. أي مما يلي يُستخدم في التعلم الخاضع للإشراف؟
أ  -  بيانات بدون تسميات
ب  -  بيانات مصنفة
ج  -  ضوضاء عشوائية
د  -  لا شيء

2. صح أم خطأ: الإفراط في التخصيص يجعل دقة النموذج أعلى على البيانات الجديدة.

3. اشرح الفرق بين التعلم الخاضع للإشراف والتعلم غير الخاضع للإشراف مع مثال لكل منهما.

4. صح أم خطأ: التحيز في بيانات التدريب قد يؤدي إلى قرارات غير منصفة.

5. اكتب دالة بلغة بايثون تحسب متوسط قائمة من الأرقام واشرح خطوات عملها."""

AR_KEY = """1. ب
2. خطأ
3. التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.
4. صح
5. تأخذ الدالة قائمة أرقام، تتأكد أنها غير فارغة، تجمع الأرقام، تقسم على عدد العناصر، وترجع المتوسط، لأن القسمة على صفر خطأ."""

STUDENTS = [
    ("منى عبد الرحمن", {"1": "ب", "2": "خطأ", "3": "التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.", "4": "صح", "5": "تأخذ الدالة قائمة أرقام، تتأكد أنها غير فارغة، تجمع الأرقام، تقسم على عدد العناصر، وترجع المتوسط."}),
    ("أحمد سيد", {"1": "أ", "2": "صح", "3": "التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.", "4": "صح", "5": "الدالة بتجمع الأرقام وتقسم على عددها."}),
    ("سارة محمود", {"1": "ج", "2": "خطأ", "3": "التعلم الخاضع بيحتاج بيانات متسمّاة، وغير الخاضع بيشتغل على بيانات من غير تسميات.", "4": "خطأ", "5": "مش عارفة."}),
    ("يوسف علي", {"1": "ب", "2": "خطأ", "3": "التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.", "4": "صح", "5": "تأخذ الدالة قائمة أرقام، تتأكد أنها غير فارغة، تجمع الأرقام، تقسم على عدد العناصر، وترجع المتوسط."}),
]


def main():
    st, body, hdrs = req("/api/health")
    check("health", st == 200 and json.loads(body)["ok"] is True)
    check("security headers", hdrs.get("x-content-type-options") == "nosniff"
          and "frame-ancestors 'none'" in hdrs.get("content-security-policy", "")
          and hdrs.get("referrer-policy") == "no-referrer")
    check("no CORS wildcard", "access-control-allow-origin" not in hdrs)

    st, body, _ = req("/api/papers", {"title": "مقدمة في الذكاء الاصطناعي - اختبار قصير", "text": AR_TEXT, "key_text": AR_KEY})
    check("create paper", st == 200, body[:200])
    paper = json.loads(body)
    code, token = paper["code"], paper["token"]
    check("paper has teacher token", bool(token) and "?k=" in paper["teacher_url"])

    st, body, _ = req(f"/api/papers/{code}")
    pub = json.loads(body)
    leaked = any(q.get("model_answer") for q in pub["questions"])
    check("student view hides marking scheme", st == 200 and not leaked)
    check("student view keeps mcq options", len(pub["questions"][0]["options"]) == 4,
          pub["questions"][0])

    st, _, _ = req(f"/api/papers/{code}/results")
    check("results need teacher key", st == 403, st)
    st, body, _ = req(f"/api/papers/{code}/results?k={token}")
    check("results with teacher key", st == 200, body[:120])

    rids = []
    for name, answers in STUDENTS:
        st, body, _ = req(f"/api/papers/{code}/results", {"student": name, "answers": answers})
        d = json.loads(body)
        rids.append((d["rid"], d["result_url"], d["total"], name))
    check("submissions graded", all(0 <= r[2] <= 100 for r in rids), rids)
    print("    scores:", [(r[3], r[2]) for r in rids])

    rid, result_url, _, _ = rids[0]
    st, _, _ = req(f"/api/results/{rid}")
    check("result needs its own key", st == 403, st)
    st, body, _ = req(f"/api/results/{rid}?k=" + result_url.split("k=")[1])
    check("result with its key", st == 200 and json.loads(body)["total"] >= 0)
    check("explanation present", bool(json.loads(body)["items"][0].get("explain")))

    st, body, _ = req(f"/api/papers/{code}/results?k={token}")
    dash = json.loads(body)
    check("dashboard summary", dash["summary"]["count"] == 4 and dash["summary"]["average"] > 0,
          dash["summary"])
    check("per-question averages", len(dash["summary"]["per_question"]) == 5)

    st, body, _ = req(f"/api/papers/{code}/similar?k={token}")
    sim = json.loads(body)
    check("similarity flags run", st == 200 and sim["checked"] == 4, sim)
    print("    similar pairs:", [(p["a"], p["b"], p["score"]) for p in sim["pairs"]])

    st, csv_bytes, hdrs = req(f"/api/papers/{code}/export.csv?k={token}")
    check("csv export", st == 200 and csv_bytes[:3] == b"\xef\xbb\xbf" and b"Student" in csv_bytes)
    st, xls, _ = req(f"/api/papers/{code}/export.xlsx?k={token}")
    check("xlsx export", st == 200 and xls[:2] == b"PK" and len(xls) > 4000, len(xls))
    st, pdf, _ = req(f"/api/papers/{code}/export.pdf?k={token}")
    check("pdf export", st == 200 and pdf[:4] == b"%PDF" and len(pdf) > 4000, (st, len(pdf)))
    if st == 200:
        open("/tmp/waraq-class.pdf", "wb").write(pdf)
    st, spdf, _ = req(f"/api/results/{rid}/pdf?k=" + result_url.split("k=")[1])
    check("student pdf export", st == 200 and spdf[:4] == b"%PDF", (st, len(spdf)))

    st, _, _ = req(f"/api/papers/{code}/export.csv")
    check("export needs teacher key", st == 403, st)

    # uploads
    boundary = "----waraqtest"
    fake = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"x.txt\"\r\n"
            "Content-Type: text/plain\r\n\r\nhello\r\n" + f"--{boundary}--\r\n").encode()
    st, body, _ = req("/api/ocr", raw=fake, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    check("non-image upload rejected", st == 415, (st, body[:120]))

    st, body, _ = req("/api/papers", {"title": "x", "text": "no questions here", "key_text": ""}, expect=400)
    check("empty paper rejected", st == 400, st)

    st, body, _ = req("/api/papers/" + "z" * 3 + "/results", {"student": "a", "answers": {}})
    check("bad code rejected", st == 404, st)

    # rate limit: 25 rapid ocr calls should trip the 20/min bucket
    codes = []
    for _ in range(23):
        st, _, _ = req("/api/ocr", raw=fake, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        codes.append(st)
    check("rate limiting trips", 429 in codes, sorted(set(codes)))

    print("\npaper code:", code, "teacher token:", token[:6] + "...")
    print("FAILS:", FAILS if FAILS else "none")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
