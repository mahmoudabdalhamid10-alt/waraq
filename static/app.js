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
Object.assign(T.ar, {
  navHow: "إزاي بيشتغل", navDemo: "جرّبه", navFeatures: "المميزات",
  eyebrow: "تصحيح أوراق الامتحانات · عربي وإنجليزي",
  ctaDemo: "جرّب امتحان جاهز", ctaDash: "لوحة المدرّس",
  t1: "يشتغل بدون إنترنت", t2: "قراءة عربي وإنجليزي", t3: "تصحيح على نقاط الإجابة",
  pvTitle: "نتيجة تجريبية", pvBadge: "من الورقة نفسها", pvLoading: "بنحمّل النتيجة…",
  pvSub: "على ورقة تجريبية", pvWeak: "أضعف نقطة:",
  howH: "أربع خطوات، من الصورة للدرجة",
  s1: "صوّر الورقة", s1d: "كاميرا أو صورة من الجهاز",
  s2: "نقرا الأسئلة", s2d: "OCR عربي وإنجليزي على السيرفر",
  s3: "تجاوب", s3d: "اختيار من متعدد، صح/غلط، أو مقالي",
  s4: "درجة وتصحيح", s4d: "نقاط مغطّاة، ناقصة، وشرح لكل سؤال",
  demoH: "جرّبه على طول، من غير ما تصوّر حاجة",
  tagStudent: "للطالب", tagTeacher: "للمدرّس", tagSample: "نماذج",
  d1t: "امتحان تجريبي كامل", d1s: "ورقة عربية جاهزة، جاوب عليها وشوف الدرجة والشرح سؤال بسؤال.", d1c: "ابدأ الامتحان التجريبي",
  d2t: "لوحة نتائج الفصل", d2s: "متوسط الفصل، أضعف النقاط، تنبيه تشابه الإجابات، وتصدير Excel وCSV وPDF.", d2c: "افتح لوحة المدرّس",
  d3t: "ورق جاهز للتصوير", d3s: "نموذجين مطبوعين (عربي وإنجليزي) تقدر تصوّرهم وتجرّب القراءة بنفسك.", d3c: "شوف نموذج ورقة",
  featH: "كل حاجة محتاجها للتصحيح",
  f4t: "تصدير نتائج الفصل", f4s: "Excel وCSV وPDF من لوحة المدرّس.",
  f5t: "شرح لكل سؤال غلط", f5s: "سبب الغلط والإجابة الصح، بالعربي أو الإنجليزي.",
  f6t: "تنبيه تشابه الإجابات", f6s: "يرشّح إجابات متشابهة للمراجعة، مش حكم نهائي.",
  clH: "ابدأ بورقة واحدة", clS: "مفيش تسجيل ومفيش حساب: صوّر، جاوب، واعرف مستواك.",
  priceH: "أسعار للمدرّسين والسناتر",
  priceS: "أول امتحان مجاني بالكامل. بعد كده خطة شهرية بسيطة تدفعها بفودافون كاش. مفيش كارت بنك ومفيش رسوم مخفية.",
  plan1N: "خطة المدرّس", plan2N: "خطة السنتر", perMonth: "ج.م / شهر", perMonth2: "ج.م / شهر",
  plan1a: "امتحانات غير محدودة", plan1b: "تصحيح وشرح لكل سؤال",
  plan1c: "لوحة نتائج الفصل والتصدير Excel وPDF", plan1d: "مدرّس واحد",
  plan2a: "كل حاجة في خطة المدرّس", plan2b: "حتى 5 مدرّسين على حساب واحد",
  plan2c: "فصل لكل مدرّس وتقارير للسنتر", plan2d: "دعم على واتساب",
  popBadge: "الأكثر طلبًا", planCta: "اطلب الخطة", planCta2: "اطلب خطة السنتر",
  leadH: "اطلب الخطة", leadS: "اكتب اسمك ورقمك وهنكلمك. مفيش تسجيل ومفيش حساب.",
  leadName: "الاسم", leadPhone: "رقم الموبايل (فودافون كاش)",
  leadStudents: "عدد الطلبة أو المدرّسين", leadPlan: "الخطة", leadCta: "ابعت الطلب",
  leadOk: "وصلنا طلبك. هنكلمك على واتساب خلال يوم، ونبعتلك رقم فودافون كاش والتفعيل.",
  leadErr: "اكتب اسمك ورقم موبايل صحيح."
});
Object.assign(T.en, {
  navHow: "How it works", navDemo: "Try it", navFeatures: "Features",
  eyebrow: "Exam-paper grading · Arabic and English",
  ctaDemo: "Try a ready exam", ctaDash: "Teacher dashboard",
  t1: "Works offline", t2: "Reads Arabic and English", t3: "Grades against key points",
  pvTitle: "Sample result", pvBadge: "From the sample paper", pvLoading: "Loading a result…",
  pvSub: "on a sample paper", pvWeak: "Weakest point:",
  howH: "Four steps from photo to score",
  s1: "Photograph the paper", s1d: "Camera or an image from the device",
  s2: "We read the questions", s2d: "Arabic and English OCR on the server",
  s3: "You answer", s3d: "Multiple choice, true/false, or essay",
  s4: "Score and feedback", s4d: "Points covered, points missing, and an explanation per question",
  demoH: "Try it now, without photographing anything",
  tagStudent: "For students", tagTeacher: "For teachers", tagSample: "Samples",
  d1t: "A full sample exam", d1s: "A ready Arabic paper: answer it and see the score and a per-question explanation.", d1c: "Start the sample exam",
  d2t: "Class results dashboard", d2s: "Class average, weakest points, similar-answer flags, and Excel, CSV and PDF export.", d2c: "Open the dashboard",
  d3t: "Papers ready to photograph", d3s: "Two printed samples (Arabic and English) you can photograph and read yourself.", d3c: "See a sample paper",
  featH: "Everything the grading needs",
  f4t: "Class results export", f4s: "Excel, CSV and PDF from the teacher dashboard.",
  f5t: "An explanation for every miss", f5s: "Why it was wrong and the right answer, in Arabic or English.",
  f6t: "Similar-answer flags", f6s: "Surfaces look-alike answers for review, not as a verdict.",
  clH: "Start with one paper", clS: "No sign-up and no account: photograph, answer, and see where you stand.",
  priceH: "Pricing for tutors and centers",
  priceS: "The first exam is free. After that a simple monthly plan paid by Vodafone Cash. No card, no hidden fees.",
  plan1N: "Tutor plan", plan2N: "Center plan", perMonth: "EGP / month", perMonth2: "EGP / month",
  plan1a: "Unlimited exams", plan1b: "Grading and an explanation per question",
  plan1c: "Class dashboard with Excel and PDF export", plan1d: "One teacher",
  plan2a: "Everything in the tutor plan", plan2b: "Up to 5 teachers on one account",
  plan2c: "A class per teacher plus center reports", plan2d: "WhatsApp support",
  popBadge: "Most chosen", planCta: "Request this plan", planCta2: "Request the center plan",
  leadH: "Request a plan", leadS: "Leave your name and number and we will call you. No sign-up, no account.",
  leadName: "Name", leadPhone: "Mobile number (Vodafone Cash)",
  leadStudents: "Number of students or teachers", leadPlan: "Plan", leadCta: "Send the request",
  leadOk: "We got your request. We will contact you on WhatsApp within a day and send the Vodafone Cash number and activation.",
  leadErr: "Enter your name and a valid mobile number."
});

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
  if (typeof renderLanding === "function") renderLanding();
}

function show(id, step) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.toggle("on", s.id === id));
  document.querySelector(".app").classList.toggle("wide", id === "s-start");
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
  if (res.key_text && $("key-text")) {
    $("key-text").value = res.key_text;
    state.keyText = res.key_text;
  }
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

async function renderLanding() {
  const rows = $("pv-rows");
  if (!rows) return;
  try {
    const d = await fetch(`/api/demo?lang=${lang}`).then((r) => r.json());
    const session = d && d.session;
    if (!session) throw new Error("no demo");
    const marks = {};
    (d.questions || []).forEach((q) => { marks[String(q.number)] = Number(q.marks) || 5; });
    const total = Math.round(Number(session.total) || 0);
    $("pv-ring").style.setProperty("--p", total);
    $("pv-score").textContent = total;
    $("pv-verdict").textContent = verdictOf(total) + " · " + t("pvSub");
    const items = (session.items || []).slice(0, 5);
    rows.innerHTML = items.map((it) => {
      const m = marks[String(it.number)] || 5;
      const sc = Math.round(Number(it.score) || 0);
      const pct = Math.max(0, Math.min(100, Math.round((sc / m) * 100)));
      const cls = pct >= 70 ? "" : pct >= 40 ? "mid" : "low";
      return `<div class="pc-item"><div class="pc-row"><span class="n">${esc(it.number)}</span>
        <span class="t" dir="auto">${esc(String(it.question || "").slice(0, 64))}</span>
        <span class="s">${sc}</span></div>
        <div class="pc-bar"><i class="${cls}" style="width:${pct}%"></i></div></div>`;
    }).join("");
    const weak = session.weakest;
    const weakText = typeof weak === "string" ? weak : (weak && (weak.point || weak.text)) || "";
    $("pv-weak").textContent = weakText ? t("pvWeak") + " " + weakText.slice(0, 90) : "";
  } catch (e) {
    rows.innerHTML = "";
  }
  try {
    const p = await fetch(`/api/demo/paper?lang=${lang}`).then((r) => r.json());
    if (p && p.teacher_url) {
      $("dash-link").href = p.teacher_url;
      $("dash-link2").href = p.teacher_url;
    }
  } catch (e) { /* the dashboard link stays on the demo section */ }
}

$("langbtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");
$("btn-camera").onclick = () => $("file").click();
$("btn-camera2").onclick = () => $("file").click();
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

const leadForm = $("lead-form");
if (leadForm) {
  document.querySelectorAll(".plan-btn").forEach((btn) => {
    btn.onclick = () => {
      $("lead-plan").value = btn.dataset.plan || "teacher";
      $("lead-name").focus();
      $("lead-form").scrollIntoView({ behavior: "smooth", block: "center" });
    };
  });
  leadForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = $("lead-name").value.trim();
    const phone = $("lead-phone").value.trim();
    const digits = phone.replace(/\D/g, "");
    if (name.length < 2 || digits.length < 10) { toast(t("leadErr")); return; }
    const btn = leadForm.querySelector("button[type=submit]");
    btn.disabled = true;
    try {
      const res = await fetch("/api/leads", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name, phone, plan: $("lead-plan").value,
          students: $("lead-students").value.trim()
        })
      });
      if (!res.ok) throw new Error("bad");
      $("lead-ok").hidden = false;
      leadForm.reset();
    } catch (err) {
      toast(t("err"));
    } finally {
      btn.disabled = false;
    }
  });
}

const params = new URLSearchParams(location.search);
setLang(params.get("lang") === "en" ? "en" : "ar");
if (params.get("demo")) runDemo(params.get("demo")).catch(() => toast(t("err")));
else renderLanding();
