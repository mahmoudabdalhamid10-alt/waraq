/* The paper a teacher shared: answer, submit, get graded. */
const S = {
  ar: { nameL:"اسمك (اختياري)", photoBtn:"صوّر ورقة إجابتك بدل الكتابة", submit:"سلّم وصحّح",
    q:"سؤال", answer:"إجابتك…", reading:"بنقرا ورقة إجابتك…", gotAnswers:"قرينا إجاباتك، راجعها قبل التسليم.",
    failOcr:"مش عرفنا نقرا الورقة. اكتب إجابتك في الخانة.", grading:"بنصحّح…",
    verdicts:[[80,"ممتاز"],[60,"جيد"],[35,"ناقص"],[0,"ضعيف"]], outOf:"من 100", weakT:"أضعف النقاط",
    shareResult:"افتح كارت النتيجة", footer:"ورق · تصحيح فوري على الجهاز.", qs:"أسئلة",
    tfT:"صح", tfF:"خطأ", mcq:"اختيار من متعدد", tft:"صح/خطأ", essay:"مقالي",
    privacy:"اسمك بس هو اللي بيتبعت للمدرّس، من غير إيميل أو رقم.",
    explainH:"التصحيح", pdf:"نزّل النتيجة PDF", offline:"مفيش نت · التصحيح على الجهاز",
    errLoad:"مش عرفنا نفتح الورقة. تأكد من اللينك أو جرّب تاني.", retry:"جرّب تاني",
    errSubmit:"التسليم فشل، جرّب تاني.", openEssay:"اكتب إجابتك هنا", marks:"درجة" },
  en: { nameL:"Your name (optional)", photoBtn:"Photograph your answer sheet instead", submit:"Submit and grade",
    q:"Question", answer:"Your answer…", reading:"Reading your answer sheet…", gotAnswers:"Answers read - check them before submitting.",
    failOcr:"We could not read that sheet. Type your answer in the box.", grading:"Grading…",
    verdicts:[[80,"Strong"],[60,"Good"],[35,"Incomplete"],[0,"Weak"]], outOf:"out of 100", weakT:"Weakest points",
    shareResult:"Open the result card", footer:"Waraq · instant grading.", qs:"questions",
    tfT:"True", tfF:"False", mcq:"Multiple choice", tft:"True / false", essay:"Written",
    privacy:"Only your name goes to the teacher, no email or phone number.",
    explainH:"Feedback", pdf:"Download the result PDF", offline:"Offline · graded on this device",
    errLoad:"We could not open that paper. Check the link or try again.", retry:"Try again",
    errSubmit:"Submit failed, try again.", openEssay:"Write your answer here", marks:"marks" }
};
let lang = "ar";
const $ = (id) => document.getElementById(id);
const t = (k) => S[lang][k] || k;
const esc = (s) => window.WaraqUI.esc(s);
const toast = (m) => window.WaraqUI.toast(m);
const code = location.pathname.split("/")[2];
let questions = [];
let paperLang = "ar";
let lastResult = null;

function setLang(l) {
  lang = l;
  const rtl = l === "ar";
  document.body.dir = rtl ? "rtl" : "ltr";
  document.documentElement.dir = document.body.dir;
  document.documentElement.lang = l;
  $("langbtn").textContent = rtl ? "EN" : "ع";
  $("langbtn").setAttribute("lang", rtl ? "en" : "ar");
  document.querySelectorAll("[data-i18n]").forEach((el) => { if (S[l][el.dataset.i18n]) el.textContent = S[l][el.dataset.i18n]; });
  if (questions.length) renderQuestions();
  if (lastResult) renderDone(lastResult);
}
$("langbtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");

function typeTag(q) {
  return q.qtype === "mcq" ? t("mcq") : q.qtype === "tf" ? t("tft") : t("essay");
}

function renderQuestions() {
  const keep = collectAnswers();
  $("questions").innerHTML = questions.map((q) => {
    const head = `<div class="qhead"><span class="qnum">${t("q")} ${esc(q.number)}</span>
        <span class="marks">${esc(q.marks || 5)} ${t("marks")}</span></div>
      <div class="qtext" dir="auto">${esc(q.question)}</div>
      <div class="types"><span class="tag">${typeTag(q)}</span></div>`;
    const value = keep[String(q.number)] || "";
    if (q.qtype === "mcq" && (q.options || []).length) {
      return `<div class="qcard">${head}<div class="opts">${q.options.map((o) => `
        <label class="opt${value === String(o.letter) ? " sel" : ""}"><input type="radio" name="q${esc(q.number)}" value="${esc(o.letter)}" data-q="${esc(q.number)}" data-choice="1" ${value === String(o.letter) ? "checked" : ""}>
        <span><b>${esc(o.letter)}</b> ${esc(o.text)}</span></label>`).join("")}</div></div>`;
    }
    if (q.qtype === "tf") {
      const yes = t("tfT"), no = t("tfF");
      return `<div class="qcard">${head}<div class="tf">
        <label class="opt${value === yes ? " sel" : ""}"><input type="radio" name="q${esc(q.number)}" value="${esc(yes)}" data-q="${esc(q.number)}" data-choice="1" ${value === yes ? "checked" : ""}><span>${esc(yes)}</span></label>
        <label class="opt${value === no ? " sel" : ""}"><input type="radio" name="q${esc(q.number)}" value="${esc(no)}" data-q="${esc(q.number)}" data-choice="1" ${value === no ? "checked" : ""}><span>${esc(no)}</span></label>
        </div></div>`;
    }
    return `<div class="qcard">${head}<textarea rows="4" data-q="${esc(q.number)}" dir="auto" placeholder="${t("answer")}">${esc(value)}</textarea></div>`;
  }).join("");
  restore(keep);
  document.querySelectorAll("input[data-choice]").forEach((el) => {
    el.onchange = () => {
      document.querySelectorAll(`input[name="${el.name}"]`).forEach((r) => r.closest(".opt").classList.toggle("sel", r.checked));
    };
  });
}

function collectAnswers() {
  const out = {};
  document.querySelectorAll("[data-q]").forEach((el) => {
    if (el.type === "radio") { if (el.checked) out[el.dataset.q] = el.value; }
    else if (el.value) out[el.dataset.q] = el.value;
  });
  return out;
}

function restore(values) {
  Object.entries(values || {}).forEach(([num, val]) => {
    const radio = Array.from(document.querySelectorAll(`input[name="q${num}"]`)).find((r) => r.value === val);
    if (radio) { radio.checked = true; radio.closest(".opt").classList.add("sel"); return; }
    const ta = document.querySelector(`textarea[data-q="${num}"]`);
    if (ta) ta.value = val;
  });
}

async function loadPaper() {
  $("load-card").hidden = false;
  $("load-error").innerHTML = "";
  try {
    const r = await fetch(`/api/papers/${code}`);
    if (!r.ok) throw new Error("http " + r.status);
    const p = await r.json();
    questions = p.questions || [];
    paperLang = p.lang || "ar";
    $("paper-title").textContent = p.title;
    $("paper-sub").textContent = `${questions.length} ${t("qs")}`;
    $("load-card").hidden = true;
    if (paperLang === "en" && !new URLSearchParams(location.search).get("lang")) setLang("en");
    renderQuestions();
  } catch (e) {
    $("load-card").hidden = true;
    const box = window.WaraqUI.errorBox(t("errLoad"), t("retry"), loadPaper);
    $("load-error").appendChild(box);
  }
}

$("btn-photo").onclick = () => $("answer-file").click();
$("answer-file").onchange = async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  if (f.size > 8 * 1024 * 1024) { toast(t("failOcr")); return; }
  $("ocr-msg").textContent = t("reading");
  const fd = new FormData();
  fd.append("file", f);
  try {
    const r = await fetch("/api/ocr-answers", { method: "POST", body: fd });
    const res = await r.json();
    if (!r.ok || res.error) throw new Error("ocr");
    let filled = 0;
    Object.entries(res.answers || {}).forEach(([num, text]) => {
      const q = questions.find((x) => String(x.number) === String(num));
      if (!q || !text) return;
      if (q.qtype === "mcq") {
        const m = String(text).trim().match(/^([A-Da-dأ-د])/);
        if (m) { restore({ [num]: m[1] }); filled++; }
      } else if (q.qtype === "tf") {
        if (/صح|true|^t\b/i.test(text)) { restore({ [num]: t("tfT") }); filled++; }
        else if (/خطأ|false|^f\b/i.test(text)) { restore({ [num]: t("tfF") }); filled++; }
      } else {
        const ta = document.querySelector(`textarea[data-q="${num}"]`);
        if (ta) { ta.value = text; filled++; }
      }
    });
    $("ocr-msg").textContent = filled ? t("gotAnswers") : t("failOcr");
  } catch (err) {
    $("ocr-msg").textContent = t("failOcr");
  }
};

function renderDone(res) {
  lastResult = res;
  $("ring").style.setProperty("--p", res.total);
  $("ring-num").textContent = res.total;
  let label = "";
  for (const [min, l2] of t("verdicts")) if (res.total >= min) { label = l2; break; }
  $("verdict").innerHTML = `${label}<small>${res.count} ${t("qs")} · ${t("outOf")}${res.offline ? " · " + t("offline") : ""}</small>`;
  $("result-items").innerHTML = (res.items || []).map((it, i) => {
    const q = questions[i] || {};
    const score = Number(it.score || 0);
    const cls = score >= 70 ? "" : score >= 45 ? "mid" : "low";
    return `<div class="qcard">
      <div class="qhead"><span class="qnum">${t("q")} ${esc(q.number || i + 1)}</span><span class="pill ${cls}">${score}</span></div>
      <div class="qtext" dir="auto">${esc((it.question || q.question || "").slice(0, 180))}</div>
      ${it.explain ? `<div class="explain ${score < 100 ? "bad" : ""}"><b>${t("explainH")}</b><span dir="auto">${esc(it.explain)}</span></div>` : ""}
    </div>`;
  }).join("");
  const weak = (res.weakest || []).filter((w) => w.score < 80);
  $("weak").hidden = !weak.length;
  $("weak").innerHTML = weak.length
    ? `<b>${t("weakT")}</b><ul>${weak.map((w) => `<li dir="auto">${esc((w.question || "").slice(0, 80))} · <strong>${w.score}</strong></li>`).join("")}</ul>`
    : "";
  if (res.result_url) {
    $("result-link").href = res.result_url;
    $("result-link").hidden = false;
    const m = res.result_url.match(/^\/r\/([a-z0-9]+)\?k=([^&]+)/);
    if (m) { $("pdf-link").href = `/api/results/${m[1]}/pdf?k=${encodeURIComponent(m[2])}`; $("pdf-link").hidden = false; }
    else $("pdf-link").hidden = true;
  } else {
    $("result-link").hidden = true;
    $("pdf-link").hidden = true;
  }
  document.querySelectorAll(".screen").forEach((s) => s.classList.toggle("on", s.id === "s-done"));
  document.querySelectorAll("#steps i").forEach((el, i) => el.classList.toggle("on", i < 3));
  window.scrollTo({ top: 0, behavior: "smooth" });
}

$("btn-submit").onclick = async () => {
  const answers = collectAnswers();
  const btn = $("btn-submit");
  btn.disabled = true;
  btn.innerHTML = `<span class="spin"></span><span>${t("grading")}</span>`;
  try {
    const r = await fetch(`/api/papers/${code}/results`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ student: $("student").value.trim().slice(0, 60), answers }),
    });
    const res = await r.json();
    if (!r.ok || res.error) throw new Error(res.error || "http");
    renderDone(res);
  } catch (e) {
    // offline: grade locally so the student still sees feedback
    const local = window.WaraqLocal.gradeSession(questions, answers, {});
    renderDone(local);
    toast(t("offline"));
  } finally {
    btn.disabled = false;
    btn.textContent = t("submit");
  }
};

setLang(new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ar");
loadPaper();
