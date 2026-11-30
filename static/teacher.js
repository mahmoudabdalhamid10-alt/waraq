/* Teacher dashboard: create a paper, share the student link, read the class results. */
const S = {
  ar: {
    brand: "ورق", createH: "لوحة المدرّس",
    createSub: "ارفع ورقة الامتحان مرة واحدة، وخد لينك يفتحه الطلبة ويجاوبوا ويتصححوا فورًا.",
    titleL: "اسم الورقة", textL: "أو الصق نص الورقة",
    keyL: "الإجابات النموذجية (اختياري، سطر مرقّم لكل سؤال)", createBtn: "أنشئ الورقة", photoBtn: "من صورة",
    shareH: "لينك الطلبة والتصدير", shareL: "لينك الطلبة", copy: "نسخ", copied: "تم النسخ", statCount: "تسليم", statAvg: "المتوسط", statQ: "أسئلة",
    missedH: "أكتر نقاط ناقصة في الفصل", resultsH: "النتائج", thName: "الطالب", thScore: "الدرجة", thWhen: "التسليم",
    footer: "ورق · لوحة المدرّس: ورقة واحدة، نتائج الفصل كله.", working: "بنجهّز الورقة…",
    noQ: "مفيش أسئلة واضحة. جرّب نص أوضح.", student: "طالب", view: "النتيجة",
    empty: "لسه مفيش تسليم. ابعت اللينك للطلبة.", perQH: "متوسط كل سؤال",
    similarH: "إجابات متشابهة (للمراجعة)", simNone: "مفيش تشابه واضح بين إجابات الطلبة.",
    simNote: "ده مؤشر للمراجعة بس، مش حكم.", questions: "أسئلة",
    expCsv: "CSV", expXlsx: "Excel", expPdf: "PDF", refresh: "تحديث", exporting: "بنصدّر…",
    expReady: "الملف جاهز.", expFail: "التصدير فشل، جرّب تاني.",
    unlockH: "دخول المدرّس", unlockSub: "الصفحة دي محتاجة مفتاح الورقة. المفتاح بيظهر مع لينك اللوحة لما تنشئ الورقة، ومحدش غيرك يقدر يشوف نتائج الطلبة.",
    unlockL: "مفتاح المدرّس", unlockBtn: "افتح اللوحة", badKey: "المفتاح غلط أو ناقص.",
    avgL: "متوسط الفصل", loading: "بنحمّل النتائج…", err: "حصلت مشكلة، جرّب تاني.",
    retry: "جرّب تاني", best: "أعلى درجة", lowest: "أقل درجة", rate: "نسبة النجاح"
  },
  en: {
    brand: "Waraq", createH: "Teacher dashboard",
    createSub: "Upload the paper once, then share a link: students answer and get graded instantly.",
    titleL: "Paper title", textL: "Or paste the paper text",
    keyL: "Marking scheme (optional, one numbered line per question)", createBtn: "Create paper", photoBtn: "From a photo",
    shareH: "Student link and export", shareL: "Student link", copy: "Copy", copied: "Copied", statCount: "Submissions", statAvg: "Class average", statQ: "Questions",
    missedH: "Most-missed points in this class", resultsH: "Results", thName: "Student", thScore: "Score", thWhen: "Submitted",
    footer: "Waraq · one paper, the whole class graded.", working: "Preparing the paper…",
    noQ: "No clear questions found. Try clearer text.", student: "Student", view: "Result",
    empty: "No submissions yet. Send the link to your class.", perQH: "Average per question",
    similarH: "Similar answers (for review)", simNone: "No clear similarity between students' answers.",
    simNote: "A hint to look twice, not a verdict.", questions: "questions",
    expCsv: "CSV", expXlsx: "Excel", expPdf: "PDF", refresh: "Refresh", exporting: "Exporting…",
    expReady: "File ready.", expFail: "Export failed, try again.",
    unlockH: "Teacher access", unlockSub: "This page needs the paper's teacher key. It is printed with the dashboard link when you create a paper; nobody else can read the class results.",
    unlockL: "Teacher key", unlockBtn: "Open dashboard", badKey: "That key is missing or wrong.",
    avgL: "Class average", loading: "Loading results…", err: "Something went wrong, try again.",
    retry: "Try again", best: "Best score", lowest: "Lowest score", rate: "Pass rate"
  }
};
let lang = "ar";
const $ = (id) => document.getElementById(id);
const t = (k) => S[lang][k] || k;
const esc = (s) => window.WaraqUI.esc(s);
const toast = (m) => window.WaraqUI.toast(m);
let code = "";
let teacherKey = "";
let lastData = null;

function setLang(l) {
  lang = l;
  const rtl = l === "ar";
  document.body.dir = rtl ? "rtl" : "ltr";
  document.documentElement.dir = document.body.dir;
  document.documentElement.lang = l;
  $("langbtn").textContent = rtl ? "EN" : "ع";
  $("langbtn").setAttribute("lang", rtl ? "en" : "ar");
  document.querySelectorAll("[data-i18n]").forEach((el) => { if (S[l][el.dataset.i18n]) el.textContent = S[l][el.dataset.i18n]; });
  if (lastData) render(lastData);
}
$("langbtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");

function storeKey(c, k) { try { localStorage.setItem("waraq-key-" + c, k); } catch (e) {} }
function loadKey(c) { try { return localStorage.getItem("waraq-key-" + c) || ""; } catch (e) { return ""; } }
function api(path) { return path + (path.includes("?") ? "&" : "?") + "k=" + encodeURIComponent(teacherKey); }

function render(d) {
  const s = d.summary || {};
  const qs = (d.paper && d.paper.count) || 0;
  const rows = d.results || [];
  const pass = rows.length ? Math.round((rows.filter((r) => r.total >= 50).length / rows.length) * 100) : 0;
  $("dash-title").textContent = d.paper.title;
  $("dash-sub").innerHTML = `<span dir="ltr">#${esc(d.paper.code)}</span> · ${qs} ${t("questions")}`;
  $("hero-avg").textContent = s.average || 0;
  $("hero-note").textContent = rows.length
    ? `${t("best")} ${s.best || 0} · ${t("lowest")} ${s.lowest || 0} · ${t("rate")} ${pass}%`
    : t("empty");
  $("stat-count").textContent = s.count || 0;
  $("stat-avg").textContent = s.average || 0;
  $("stat-q").textContent = qs;
  $("per-q").innerHTML = (s.per_question || []).length
    ? s.per_question.map((q) => {
        const v = q.average || 0;
        const cls = v >= 70 ? "" : v >= 45 ? "mid" : "low";
        return `<div class="bar"><div>${t("statQ")} ${esc(q.number)}</div><div>${v}</div>
          <div class="track"><div class="fill ${cls}" style="width:${v}%"></div></div></div>`;
      }).join("")
    : `<div class="empty">${t("empty")}</div>`;
  $("missed").innerHTML = (s.missed || []).length
    ? s.missed.map((m) => `<li dir="auto"><b>${m.students}×</b> ${esc(String(m.point || "").slice(0, 120))}</li>`).join("")
    : `<li class="empty">${t("empty")}</li>`;
  $("rows").innerHTML = rows.length
    ? rows.map((r) => `<tr><td dir="auto">${esc(r.student || t("student"))}</td>
        <td><span class="pill ${r.total >= 70 ? "" : r.total >= 45 ? "mid" : "low"}">${r.total}</span></td>
        <td dir="ltr" style="font-size:12px;color:var(--muted)">${esc(String(r.created_at || "").slice(0, 16).replace("T", " "))}</td>
        <td><a href="${esc(api("/r/" + r.rid))}">${t("view")}</a></td></tr>`).join("")
    : `<tr><td colspan="4" class="empty">${t("empty")}</td></tr>`;
}

async function loadSimilar() {
  $("similar").innerHTML = `<div class="sk"></div><div class="sk sm"></div>`;
  try {
    const r = await fetch(api(`/api/papers/${code}/similar`));
    if (!r.ok) throw new Error("http");
    const d = await r.json();
    const pairs = d.pairs || [];
    $("similar").innerHTML = pairs.length
      ? `<ul class="missed">${pairs.map((p) => `<li dir="auto"><b>${Math.round((p.score || 0) * 100)}%</b>
          ${esc(p.a)} / ${esc(p.b)} · ${t("statQ")} ${esc((p.questions || []).map((q) => q.number).join(", "))}</li>`).join("")}</ul>
         <p class="hint" style="text-align:start">${t("simNote")}</p>`
      : `<div class="empty">${t("simNone")}</div>`;
  } catch (e) {
    $("similar").innerHTML = `<div class="empty">${t("simNone")}</div>`;
  }
}

async function loadDashboard() {
  $("create").classList.add("hidden");
  $("unlock").classList.add("hidden");
  $("dashboard").classList.remove("hidden");
  $("rows").innerHTML = `<tr><td colspan="4"><div class="sk"></div><div class="sk sm"></div></td></tr>`;
  try {
    const r = await fetch(api(`/api/papers/${code}/results`));
    if (r.status === 403) { askUnlock(); return; }
    if (!r.ok) throw new Error("http");
    lastData = await r.json();
    render(lastData);
    loadSimilar();
  } catch (e) {
    $("rows").innerHTML = `<tr><td colspan="4" class="empty">${t("err")}</td></tr>`;
  }
}

function askUnlock() {
  $("dashboard").classList.add("hidden");
  $("create").classList.add("hidden");
  $("unlock").classList.remove("hidden");
  $("access-key").value = teacherKey || "";
  $("access-key").focus();
}

$("btn-unlock").onclick = () => {
  const k = $("access-key").value.trim();
  if (!k) { $("unlock-msg").textContent = t("badKey"); return; }
  teacherKey = k;
  storeKey(code, k);
  loadDashboard();
};

function showDashboard(c) {
  code = c;
  $("share-url").textContent = location.origin + "/s/" + c;
  teacherKey = new URLSearchParams(location.search).get("k") || loadKey(c) || "";
  if (teacherKey) storeKey(c, teacherKey);
  if (location.search) {
    try { history.replaceState(null, "", location.pathname); } catch (e) {}
  }
  if (teacherKey) loadDashboard();
  else askUnlock();
}

function download(kind) {
  $("exp-msg").textContent = t("exporting");
  fetch(api(`/api/papers/${code}/export.${kind}`)).then(async (r) => {
    if (!r.ok) throw new Error("http " + r.status);
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `waraq-${code}.${kind}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    $("exp-msg").textContent = t("expReady");
  }).catch(() => { $("exp-msg").textContent = t("expFail"); toast(t("expFail")); });
}
$("exp-csv").onclick = () => download("csv");
$("exp-xlsx").onclick = () => download("xlsx");
$("exp-pdf").onclick = () => download("pdf");
$("refresh").onclick = loadDashboard;

async function createFromText() {
  const text = $("paper-text").value.trim();
  if (!text) { $("create-msg").textContent = t("noQ"); return; }
  $("create-msg").textContent = t("working");
  $("btn-create").disabled = true;
  try {
    const r = await fetch("/api/papers", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: $("paper-title").value, text, key_text: $("paper-key").value }) });
    const d = await r.json();
    if (!r.ok || d.error) { $("create-msg").textContent = t("noQ"); return; }
    storeKey(d.code, d.token);
    location.href = `/t/${d.code}?k=${encodeURIComponent(d.token)}`;
  } catch (e) {
    $("create-msg").textContent = t("err");
  } finally { $("btn-create").disabled = false; }
}

async function createFromPhoto(file) {
  if (!file) return;
  if (file.size > 8 * 1024 * 1024) { $("create-msg").textContent = t("err"); return; }
  $("create-msg").textContent = t("working");
  const fd = new FormData();
  fd.append("file", file);
  fd.append("title", $("paper-title").value || "");
  fd.append("key_text", $("paper-key").value || "");
  try {
    const r = await fetch("/api/papers/from-image", { method: "POST", body: fd });
    const d = await r.json();
    if (!r.ok || d.error) { $("create-msg").textContent = t("noQ"); return; }
    storeKey(d.code, d.token);
    location.href = `/t/${d.code}?k=${encodeURIComponent(d.token)}`;
  } catch (e) { $("create-msg").textContent = t("err"); }
}

$("btn-create").onclick = createFromText;
$("btn-photo").onclick = () => $("paper-file").click();
$("paper-file").onchange = (e) => { createFromPhoto(e.target.files[0]); e.target.value = ""; };
$("copy").onclick = () => {
  const text = $("share-url").textContent;
  (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(() => {
    $("copy").textContent = t("copied");
    setTimeout(() => { $("copy").textContent = t("copy"); }, 1600);
  }).catch(() => toast(text));
};

setLang(new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ar");
const m = location.pathname.match(/^\/t\/([a-z0-9]+)/);
if (m) showDashboard(m[1]);
