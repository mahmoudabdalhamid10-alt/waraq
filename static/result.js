/* One student's result card, with a plain-language explanation per question. */
const S = {
  ar: { lbl:"النتيجة", share:"شارك النتيجة", copied:"تم نسخ اللينك", tryit:"جرّب ورق",
    q:"سؤال", weakT:"أضعف النقاط", footer:"ورق · صوّر الورقة، جاوب، واعرف مستواك فورًا.",
    explainH:"التصحيح", pdf:"نزّل النتيجة PDF",
    practiceH:"تدرب على أضعف نقطة", practiceSub:"٣ أسئلة قصيرة على نفس الفكرة، بمساعدة الذكاء الاصطناعي.",
    practiceBtn:"اعمل لي أسئلة تدريب", practiceLoading:"بنجهّز الأسئلة…", practiceFail:"مش قادرين نجهّز أسئلة دلوقتي.",
    showAnswer:"اعرض الإجابة", hint:"تلميح", outOf:"من 100",
    err:"النتيجة مش متاحة باللينك ده.", retry:"جرّب تاني" },
  en: { lbl:"Result", share:"Share result", copied:"Link copied", tryit:"Try Waraq",
    q:"Question", weakT:"Weakest points", footer:"Waraq · photograph the paper, answer, see your level.",
    explainH:"Feedback", pdf:"Download the result PDF",
    practiceH:"Practise your weakest point", practiceSub:"Three short questions on the same idea, generated with AI.",
    practiceBtn:"Generate practice questions", practiceLoading:"Preparing questions…", practiceFail:"Could not prepare questions right now.",
    showAnswer:"Show answer", hint:"Hint", outOf:"out of 100",
    err:"This result is not available with that link.", retry:"Try again" }
};
let lang = "ar";
const $ = (id) => document.getElementById(id);
const t = (k) => S[lang][k] || k;
const esc = (s) => window.WaraqUI.esc(s);
const toast = (m) => window.WaraqUI.toast(m);
const rid = location.pathname.split("/")[2];
const key = new URLSearchParams(location.search).get("k") || "";
let data = null;

function setLang(l) {
  lang = l;
  const rtl = l === "ar";
  document.body.dir = rtl ? "rtl" : "ltr";
  document.documentElement.dir = document.body.dir;
  document.documentElement.lang = l;
  $("langbtn").textContent = rtl ? "EN" : "ع";
  $("langbtn").setAttribute("lang", rtl ? "en" : "ar");
  document.querySelectorAll("[data-i18n]").forEach((el) => { if (S[l][el.dataset.i18n]) el.textContent = S[l][el.dataset.i18n]; });
  if (data) render();
}
$("langbtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");

function render() {
  $("lbl").textContent = t("lbl");
  $("score").textContent = data.total;
  $("title").textContent = data.paper_title;
  $("name").textContent = data.student || "";
  $("items").innerHTML = (data.items || []).map((it, i) => {
    const score = Number(it.score || 0);
    const cls = score >= 70 ? "" : score >= 45 ? "mid" : "low";
    return `<div class="qcard">
      <div class="qhead"><span class="qnum">${t("q")} ${esc(it.number || i + 1)}</span><span class="pill ${cls}">${score}</span></div>
      <div class="qtext" dir="auto">${esc((it.question || "").slice(0, 180))}</div>
      ${it.explain ? `<div class="explain ${score < 100 ? "bad" : ""}"><b>${t("explainH")}</b><span dir="auto">${esc(it.explain)}</span></div>` : ""}
    </div>`;
  }).join("");
  $("pdf-link").href = `/api/results/${rid}/pdf?k=${encodeURIComponent(key)}`;
  const weakest = (data.items || []).slice().sort((a, b) => (a.score || 0) - (b.score || 0))[0];
  $("practice-card").hidden = !weakest;
}

async function load() {
  $("load-card").hidden = false;
  $("load-error").innerHTML = "";
  try {
    const r = await fetch(`/api/results/${rid}?k=${encodeURIComponent(key)}`);
    if (!r.ok) throw new Error("http " + r.status);
    data = await r.json();
    $("load-card").hidden = true;
    render();
  } catch (e) {
    $("load-card").hidden = true;
    $("load-error").appendChild(window.WaraqUI.errorBox(t("err"), t("retry"), load));
  }
}

$("share").onclick = () => {
  const url = location.href;
  if (navigator.share) navigator.share({ title: "Waraq", text: data ? data.paper_title : "", url }).catch(() => {});
  else if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => toast(t("copied")));
  else toast(url);
};

$("btn-practice").onclick = async () => {
  const weakest = (data.items || []).slice().sort((a, b) => (a.score || 0) - (b.score || 0))[0];
  if (!weakest) return;
  $("btn-practice").disabled = true;
  $("btn-practice").textContent = t("practiceLoading");
  try {
    const r = await fetch("/api/practice", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: weakest.question || "", reference: "", answer: weakest.answer || "", lang }),
    });
    const d = await r.json();
    if (!r.ok || d.error) throw new Error(d.error || "http");
    $("practice-list").innerHTML = (d.items || []).map((it, i) => `
      <div class="qcard"><div class="qnum">${i + 1}</div>
        <div class="qtext" dir="auto">${esc(it.q)}</div>
        ${it.hint ? `<p class="hint" style="text-align:start">${t("hint")}: ${esc(it.hint)}</p>` : ""}
        <details><summary>${t("showAnswer")}</summary><p dir="auto">${esc(it.a)}</p></details>
      </div>`).join("");
    $("btn-practice").hidden = true;
  } catch (e) {
    $("btn-practice").disabled = false;
    $("btn-practice").textContent = t("practiceBtn");
    toast(t("practiceFail"));
  }
};

setLang(new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ar");
load();
