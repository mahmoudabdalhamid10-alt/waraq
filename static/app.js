/* Student capture flow: photo or typed paper -> questions -> answers -> grade. */
const T = {
  ar: {
    brand: "ورق", h1: "صوّر ورقة الامتحان. ورق يصحّحلك.",
    sub: "صورة واحدة من الموبايل: نقرا الأسئلة، تجاوب، وتاخد درجة وتصحيح مفصّل بالعربي أو الإنجليزي.",
    ctaCamera: "صوّر بالكاميرا", ctaUpload: "ارفع صورة من الجهاز", ctaType: "أو اكتب النص بدل الصورة",
    install: "ثبّت التطبيق على جهازك",
    f1t: "يقرا العربي والإنجليزي", f1s: "صورة لورقة مطبوعة أو مكتوبة بخط اليد.",
    f2t: "تصحيح على نقاط الإجابة", f2s: "يقولك غطّيت إيه وناقصك إيه، مش درجة وخلاص.",
    f3t: "يشتغل بدون إنترنت", f3s: "التطبيق محفوظ على الجهاز، والتصحيح بيتم محليًا.",
    scanH: "بنقرا الورقة…", scanSub: "ثواني، بنطلّع الأسئلة من الصورة.",
    revH: "لقينا الأسئلة", revQ: "سؤال", revConf: "دقة القراءة", revRaw: "النص اللي قريناه",
    ctaAnswer: "يلا نجاوب", ctaBack: "جرّب صورة تانية",
    ansH: "اكتب إجاباتك", ansSub: "اكتب اللي تعرفه، والتصحيح هيقولك الناقص.",
    ctaGrade: "صحّح إجاباتي", ctaNew: "ورقة جديدة", q: "سؤال", yourAnswer: "إجابتك…",
    verdicts: [[80, "ممتاز"], [60, "جيد"], [35, "ناقص"], [0, "ضعيف"]],
    outOf: "من 100", weakT: "أضعف النقاط", grading: "بنصحّح…",
    footer: "ورق · تصحيح فوري، وتقدر تشتغل بدون إنترنت.",
    keyToggle: "عندك الإجابة النموذجية؟ ضيفها لتصحيح أدق",
    keyPh: "1. الإجابة النموذجية للسؤال الأول…",
    typeH: "اكتب ورقة الامتحان", typeSub: "الصق الأسئلة، كل سؤال في سطر مرقّم. وتقدر تلصق الإجابة النموذجية كمان.",
    typeL: "الأسئلة", keyL: "الإجابة النموذجية (اختياري)", typeGo: "يلا نجاوب",
    qs: "أسئلة", why: "ليه؟", whyMore: "اشرح لي أكتر", correct: "صح", wrong: "غلط",
    noQ: "مفيش أسئلة واضحة في الصورة. جرّب صورة أوضح، أو اكتب النص.",
    err: "حصلت مشكلة، جرّب تاني.", offlineGrade: "تصحيح بدون إنترنت (نسخة محلية)",
    retry: "جرّب تاني", empty: "لسه مفيش حاجة هنا.",
    explainH: "التصحيح", offline: "مفيش نت · بنصحّح على الجهاز"
  },
  en: {
    brand: "Waraq", h1: "Photograph the paper. Waraq grades it.",
    sub: "One photo from your phone: we read the questions, you answer, and you get a score with detailed feedback in Arabic or English.",
    ctaCamera: "Take a photo", ctaUpload: "Upload an image", ctaType: "Or type the text instead",
    install: "Install the app",
    f1t: "Reads Arabic and English", f1s: "Printed or handwritten sheets.",
    f2t: "Grades against key points", f2s: "Shows what you covered and what is missing, not just a number.",
    f3t: "Works offline", f3s: "The app is cached on your device and grading runs locally.",
    scanH: "Reading the paper…", scanSub: "A few seconds to pull the questions out of the photo.",
    revH: "Questions found", revQ: "questions", revConf: "OCR confidence", revRaw: "Text we read",
    ctaAnswer: "Start answering", ctaBack: "Try another photo",
    ansH: "Write your answers", ansSub: "Write what you know; the grading tells you what is missing.",
    ctaGrade: "Grade my answers", ctaNew: "New paper", q: "Question", yourAnswer: "Your answer…",
    verdicts: [[80, "Strong"], [60, "Good"], [35, "Incomplete"], [0, "Weak"]],
    outOf: "out of 100", weakT: "Weakest points", grading: "Grading…",
    footer: "Waraq · instant grading, works offline too.",
    keyToggle: "Have the marking scheme? Add it for a stricter grade",
    keyPh: "1. Model answer for the first question…",
    typeH: "Type the exam paper", typeSub: "Paste the questions, one numbered line each. You can paste the marking scheme too.",
    typeL: "Questions", keyL: "Marking scheme (optional)", typeGo: "Start answering",
    qs: "questions", why: "Why?", whyMore: "Explain this", correct: "Correct", wrong: "Wrong",
    noQ: "No clear questions in that image. Try a sharper photo, or type the text.",
    err: "Something went wrong, try again.", offlineGrade: "Graded offline (local copy)",
    retry: "Try again", empty: "Nothing here yet.",
    explainH: "Feedback", offline: "Offline · grading on this device"
  }
};
let lang = "ar";
const state = { questions: [], answers: {}, session: null, keyText: "" };
const $ = (id) => document.getElementById(id);
const t = (k) => T[lang][k] || k;
const esc = (s) => window.WaraqUI.esc(s);
const toast = (m) => window.WaraqUI.toast(m);

function setLang(next) {
  lang = next;
  const rtl = lang === "ar";
  document.body.dir = rtl ? "rtl" : "ltr";
  document.documentElement.lang = lang;
  document.documentElement.dir = document.body.dir;
  $("langbtn").textContent = rtl ? "EN" : "ع";
  $("langbtn").setAttribute("lang", rtl ? "en" : "ar");
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.dataset.i18n;
    if (T[lang][k]) el.textContent = T[lang][k];
  });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    const k = el.dataset.i18nPh;
    if (T[lang][k]) el.placeholder = T[lang][k];
  });
  document.querySelectorAll("textarea").forEach((el) => {
    el.dir = rtl ? "rtl" : "ltr";
    if (!el.dataset.i18nPh) el.placeholder = t("yourAnswer");
  });
  if (state.session) renderResult(state.session);
}

function show(id, step) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.toggle("on", s.id === id));
  document.querySelectorAll("#steps i").forEach((el, i) => el.classList.toggle("on", i < step));
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function verdictOf(score) {
  for (const [min, label] of t("verdicts")) if (score >= min) return label;
  return "";
}

async function postJSON(url, body) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error("HTTP " + r.status);
  return r.json();
}

function questionCards() {
  return state.questions.map((q, i) => {
    const qtype = q.qtype || "essay";
    const head = `<div class="qhead"><span class="qnum">${t("q")} ${esc(q.number)}</span>
      <span class="marks">${esc(q.marks || 5)}</span></div>
      <div class="qtext" dir="auto">${esc(q.question)}</div>`;
    const value = state.answers[q.number] || "";
    if (qtype === "mcq" && (q.options || []).length) {
      return `<div class="qcard">${head}<div class="opts">${q.options.map((o) => `
        <label class="opt${String(value) === String(o.letter) ? " sel" : ""}">
          <input type="radio" name="q${esc(q.number)}" value="${esc(o.letter)}" data-a="${i}" data-choice="1" ${String(value) === String(o.letter) ? "checked" : ""}>
          <span><b>${esc(o.letter)}</b> ${esc(o.text)}</span></label>`).join("")}</div></div>`;
    }
    if (qtype === "tf") {
      const yes = lang === "ar" ? "صح" : "True", no = lang === "ar" ? "خطأ" : "False";
      return `<div class="qcard">${head}<div class="tf">
        <label class="opt${value === yes ? " sel" : ""}"><input type="radio" name="q${esc(q.number)}" value="${yes}" data-a="${i}" data-choice="1" ${value === yes ? "checked" : ""}><span>${yes}</span></label>
        <label class="opt${value === no ? " sel" : ""}"><input type="radio" name="q${esc(q.number)}" value="${no}" data-a="${i}" data-choice="1" ${value === no ? "checked" : ""}><span>${no}</span></label>
        </div></div>`;
    }
    return `<div class="qcard">${head}<textarea rows="4" dir="auto" data-a="${i}" placeholder="${t("yourAnswer")}">${esc(value)}</textarea></div>`;
  }).join("");
}

function bindAnswers() {
  document.querySelectorAll("[data-a]").forEach((el) => {
    const handler = () => {
      const q = state.questions[Number(el.dataset.a)];
      if (!q) return;
      state.answers[q.number] = el.value;
      if (el.dataset.choice) {
        document.querySelectorAll(`input[name="${el.name}"]`).forEach((r) => r.closest(".opt").classList.toggle("sel", r.checked));
      }
    };
    el.oninput = handler;
    el.onchange = handler;
  });
}

function renderReview(res) {
  state.questions = res.questions || [];
  if (!state.questions.length) { toast(t("noQ")); show("s-start", 0); return; }
  const conf = Math.round((res.confidence || res.score || 0) * 100);
  $("revSub").textContent = `${state.questions.length} ${t("qs")}`;
  $("rev-meta").innerHTML = `
    <span class="badge">${res.lang === "ar" ? "عربي" : "English"}</span>
    <span class="badge ${conf < 70 ? "warn" : ""}" style="margin-inline-start:6px">${t("revConf")} ${conf}%</span>
    ${res.image ? `<img class="scan" style="margin-top:12px" src="${esc(res.image)}" alt="scan">` : ""}
    ${res.text ? `<details><summary>${t("revRaw")}</summary><pre class="ocr" dir="auto">${esc(res.text)}</pre></details>` : ""}`;
  $("rev-questions").innerHTML = questionCards();
  bindAnswers();
  show("s-review", 2);
}

async function onFile(file) {
  if (!file) return;
  if (file.size > 8 * 1024 * 1024) { toast(lang === "ar" ? "الصورة كبيرة (الحد 8 ميجا)." : "That image is over 8 MB."); return; }
  $("scan-preview").innerHTML = `<img class="scan" src="${URL.createObjectURL(file)}" alt="scan">`;
  show("s-scan", 1);
  const fd = new FormData();
  fd.append("file", file);
  try {
    const r = await fetch("/api/ocr", { method: "POST", body: fd });
    const res = await r.json();
    if (!r.ok || res.error) throw new Error(res.error || "no_questions");
    if (!res.questions || !res.questions.length) throw new Error("no_questions");
    renderReview(res);
  } catch (e) {
    toast(e.message === "no_questions" || e.message === "ocr_failed" ? t("noQ") : t("err"));
    show("s-start", 0);
  }
}

function keyMap() {
  const out = {};
  (state.keyText || "").split("\n").forEach((line) => {
    const m = line.match(/^\s*(\d{1,2})[\.\)\-:]\s*(.+)$/);
    if (m) out[m[1]] = m[2].trim();
  });
  return out;
}

async function gradeNow() {
  const btn = $("btn-grade");
  btn.disabled = true;
  btn.innerHTML = `<span class="spin"></span><span>${t("grading")}</span>`;
  const payload = {
    paper_text: state.questions.map((q) => {
      const opts = (q.options || []).map((o) => `\n${o.letter}) ${o.text}`).join("");
      return `${q.number}. ${q.question}${opts}`;
    }).join("\n"),
    answers: state.answers,
    key_text: $("key-text") ? $("key-text").value : "",
    lang
  };
  try {
    const res = await postJSON("/api/grade-sheet", payload);
    state.session = res;
  } catch (e) {
    // offline or server down: grade locally so the student still gets an answer
    const local = window.WaraqLocal.gradeSession(state.questions, state.answers, keyMap());
    state.session = local;
    toast(t("offlineGrade"));
  } finally {
    btn.disabled = false;
    btn.textContent = t("ctaGrade");
  }
  renderResult(state.session);
}

function itemCard(it, i) {
  const q = state.questions[i] || {};
  const score = Number(it.score || 0);
  const cls = score >= 70 ? "" : score >= 45 ? "mid" : "low";
  const bad = score < 100;
  return `<div class="qcard">
    <div class="qhead"><span class="qnum">${t("q")} ${esc(q.number || i + 1)}</span>
      <span class="pill ${cls}">${score}</span></div>
    <div class="qtext" dir="auto">${esc((it.question || q.question || "").slice(0, 180))}</div>
    ${it.explain ? `<div class="explain ${bad ? "bad" : ""}"><b>${t("explainH")}</b><span dir="auto">${esc(it.explain)}</span></div>` : ""}
    ${bad ? `<button class="ghostlink" style="margin-top:8px" data-why="${i}">${t("whyMore")}</button>` : ""}
  </div>`;
}

function renderResult(res) {
  $("ring").style.setProperty("--p", res.total);
  $("ring-num").textContent = res.total;
  $("verdict").innerHTML = `${verdictOf(res.total)}<small>${res.count} ${t("qs")} · ${t("outOf")}${res.offline ? " · " + t("offline") : ""}</small>`;
  $("result-items").innerHTML = res.items.map(itemCard).join("");
  const weak = (res.weakest || []).filter((w) => w.score < 80);
  $("weak").hidden = !weak.length;
  $("weak").innerHTML = weak.length
    ? `<b>${t("weakT")}</b><ul>${weak.map((w) => `<li dir="auto">${esc((w.question || "").slice(0, 80))} · <strong>${w.score}</strong></li>`).join("")}</ul>`
    : "";
  document.querySelectorAll("[data-why]").forEach((btn) => {
    btn.onclick = () => explainMore(Number(btn.dataset.why), btn);
  });
  show("s-result", 4);
}

async function explainMore(idx, btn) {
  const it = state.session.items[idx];
  const q = state.questions[idx] || {};
  btn.disabled = true;
  try {
    const res = await postJSON("/api/explain", {
      question: it.question || q.question || "", reference: it.expected || q.model_answer || "",
      answer: it.answer || state.answers[q.number] || "", qtype: it.qtype || q.qtype || "essay",
      score: it.score || 0, missing: it.missing || [], options: q.options || [], lang
    });
    const box = btn.previousElementSibling;
    if (box && box.classList.contains("explain")) box.querySelector("span").textContent = res.text;
    btn.remove();
  } catch (e) {
    toast(t("err"));
    btn.disabled = false;
  }
}

async function runDemo(stage) {
  show("s-scan", 1);
  const res = await fetch(`/api/demo?lang=${lang}`).then((r) => r.json());
  state.questions = res.questions || [];
  state.answers = {};
  (res.questions || []).forEach((q) => {
    const hit = (res.session.items || []).find((it) => String(it.number) === String(q.number));
    if (hit) state.answers[q.number] = hit.answer || "";
  });
  if (stage === "result") { state.session = res.session; renderResult(res.session); return; }
  renderReview(res);
  if (stage === "answer") {
    $("ans-questions").innerHTML = questionCards();
    $("ansSub").textContent = t("ansSub");
    bindAnswers();
    show("s-answer", 3);
  }
}

$("langbtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");
$("btn-camera").onclick = () => $("file").click();
$("btn-upload").onclick = () => $("file").click();
$("file").onchange = (e) => { onFile(e.target.files[0]); e.target.value = ""; };
$("btn-answer").onclick = () => {
  $("ans-questions").innerHTML = questionCards();
  $("ansSub").textContent = t("ansSub");
  bindAnswers();
  show("s-answer", 3);
};
$("btn-back").onclick = () => show("s-start", 0);
$("btn-grade").onclick = gradeNow;
$("btn-new").onclick = () => { state.questions = []; state.answers = {}; state.session = null; show("s-start", 0); };
$("btn-type").onclick = () => show("s-type", 0);
$("btn-type-back").onclick = () => show("s-start", 0);
$("btn-type-go").onclick = async () => {
  const text = $("type-text").value.trim();
  if (!text) { toast(t("noQ")); return; }
  state.keyText = $("type-key").value.trim();
  $("btn-type-go").disabled = true;
  try {
    const res = await postJSON("/api/paper", { text });
    if (!res.count) { toast(t("noQ")); return; }
    renderReview({ questions: res.questions, text, lang, score: 1 });
  } catch (e) {
    toast(t("err"));
  } finally { $("btn-type-go").disabled = false; }
};
$("key-text").addEventListener("input", () => { state.keyText = $("key-text").value; });

const params = new URLSearchParams(location.search);
setLang(params.get("lang") === "en" ? "en" : "ar");
if (params.get("demo")) runDemo(params.get("demo")).catch(() => toast(t("err")));
