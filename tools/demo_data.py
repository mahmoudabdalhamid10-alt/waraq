"""Create the two demo papers (Arabic + English) with a full class of submissions.

Used for screenshots, the demo video and manual testing. Writes /tmp/demo.json.
"""
import json
import sys
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8077"
ROOT = Path(__file__).resolve().parent.parent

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

EN_TEXT = """1. Which of these is used in supervised learning?
A) unlabelled data
B) labelled data
C) random noise
D) none of these

2. True or False: overfitting makes a model more accurate on new data.

3. Explain the difference between supervised and unsupervised learning, with one example of each.

4. True or False: bias in training data can lead to unfair decisions.

5. Write a Python function that returns the mean of a list of numbers, and explain each step."""

EN_KEY = """1. B
2. False
3. Supervised learning learns from labelled data where each example has the right answer, like spam filtering. Unsupervised learning works on unlabelled data and finds structure, like grouping customers into segments.
4. True
5. The function takes a list of numbers, checks it is not empty, adds them, divides by the count and returns the average, because dividing by zero is an error."""

AR_STUDENTS = [
    ("منى عبد الرحمن", {
        "1": "ب", "2": "خطأ",
        "3": "التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.",
        "4": "صح",
        "5": "تأخذ الدالة قائمة أرقام، تتأكد أنها غير فارغة، تجمع الأرقام، تقسم على عدد العناصر، وترجع المتوسط، لأن القسمة على صفر خطأ."}),
    ("أحمد سيد", {
        "1": "أ", "2": "صح",
        "3": "التعلم الخاضع بيحتاج بيانات متسمّاة فيها الإجابة الصح زي تصنيف الإيميلات، وغير الخاضع بيشتغل على بيانات من غير تسميات زي تجميع العملاء.",
        "4": "صح",
        "5": "الدالة بتجمع الأرقام وتقسم على عددها."}),
    ("سارة محمود", {
        "1": "ج", "2": "خطأ",
        "3": "التعلم الخاضع بيحتاج بيانات متسمّاة، وغير الخاضع بيشتغل على بيانات من غير تسميات.",
        "4": "خطأ",
        "5": "مش متأكدة."}),
    ("يوسف علي", {
        "1": "ب", "2": "خطأ",
        "3": "التعلم الخاضع للإشراف يستخدم بيانات مصنفة فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، وغير الخاضع يعمل على بيانات بلا تسميات ويكتشف مجموعات مثل تجميع العملاء.",
        "4": "صح",
        "5": "تأخذ الدالة قائمة أرقام، تتأكد أنها غير فارغة، تجمع الأرقام، تقسم على عدد العناصر، وترجع المتوسط."}),
    ("هبة إبراهيم", {
        "1": "ب", "2": "خطأ",
        "3": "التعلم الخاضع للإشراف يعتمد على بيانات فيها الإجابة الصحيحة مثل تصنيف البريد المزعج، والتعلم غير الخاضع يعمل على بيانات بدون تسميات ويجمّع المتشابه مثل تجميع العملاء في مجموعات.",
        "4": "صح",
        "5": "الدالة تاخد القائمة، تتأكد إنها مش فاضية، تجمع الأرقام، تقسم على العدد، وترجع الناتج."}),
    ("كريم فتحي", {
        "1": "د", "2": "صح",
        "3": "الفرق إن واحد فيهم بيتعلم من بيانات متسمّاة والتاني لأ.",
        "4": "صح",
        "5": "بنستخدم sum و len ونقسمهم."}),
]

EN_STUDENTS = [
    ("Mona Abdelrahman", {
        "1": "B", "2": "False",
        "3": "Supervised learning learns from labelled data where each example has the right answer, like spam filtering. Unsupervised learning works on unlabelled data and finds structure, like grouping customers into segments.",
        "4": "True",
        "5": "The function takes a list of numbers, checks it is not empty, adds them, divides by the count and returns the average, because dividing by zero is an error."}),
    ("Ahmed Sayed", {
        "1": "A", "2": "True",
        "3": "Supervised learning needs labelled data with the correct answer, like classifying emails. Unsupervised learning works on unlabelled data and groups similar items, like customer segments.",
        "4": "True",
        "5": "The function adds the numbers and divides by how many there are."}),
    ("Sara Mahmoud", {
        "1": "C", "2": "False",
        "3": "Supervised learning uses labelled data, unsupervised does not.",
        "4": "False",
        "5": "I am not sure."}),
    ("Youssef Ali", {
        "1": "B", "2": "False",
        "3": "Supervised learning learns from labelled data where each example has the right answer, like spam filtering. Unsupervised learning works on unlabelled data and finds structure, like grouping customers into segments.",
        "4": "True",
        "5": "The function takes a list of numbers, checks it is not empty, adds them, divides by the count and returns the average."}),
    ("Heba Ibrahim", {
        "1": "B", "2": "False",
        "3": "Supervised learning relies on data that already has the right answer, such as spam filtering. Unsupervised learning works on data without labels and groups similar items, such as customer segments.",
        "4": "True",
        "5": "It takes the list, checks it is not empty, sums the numbers, divides by the count and returns the result."}),
]


def post(path, payload):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def build(title, text, key, students, lang):
    paper = post("/api/papers", {"title": title, "text": text, "key_text": key})
    out = {"code": paper["code"], "token": paper["token"], "title": title, "lang": lang, "results": []}
    for name, answers in students:
        res = post(f"/api/papers/{paper['code']}/results", {"student": name, "answers": answers})
        out["results"].append({"student": name, "rid": res["rid"], "total": res["total"],
                               "result_url": res["result_url"]})
    return out


if __name__ == "__main__":
    demo = {
        "ar": build("مقدمة في الذكاء الاصطناعي - اختبار قصير", AR_TEXT, AR_KEY, AR_STUDENTS, "ar"),
        "en": build("Introduction to Artificial Intelligence - short quiz", EN_TEXT, EN_KEY, EN_STUDENTS, "en"),
    }
    Path("/tmp/demo.json").write_text(json.dumps(demo, ensure_ascii=False, indent=1), encoding="utf-8")
    for lang, d in demo.items():
        print(lang, d["code"], "avg", round(sum(r["total"] for r in d["results"]) / len(d["results"])),
              [r["total"] for r in d["results"]])
