/* Offline fallback grader: same rules, in the browser, when the network is gone.
   Multiple choice and true/false are exact match; written answers are scored on
   how many key points of the model answer they cover. */
(function () {
  var AR_DIACRITICS = /[\u064B-\u065F\u0670\u0640]/g;
  function norm(s) {
    return String(s || "")
      .replace(AR_DIACRITICS, "")
      .replace(/[أإآ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه")
      .toLowerCase()
      .replace(/[^\p{L}\p{N}\s]/gu, " ")
      .replace(/\s+/g, " ")
      .trim();
  }
  var STOP = ("من في على عن الى إلى مع هذا هذه ذلك التي الذي كل بعض غير بين لكن او أو ثم قد كان كانت هو هي هم ان أن " +
    "the a an of to in on for and or is are was were be by with that this these those it its as at from").split(/\s+/);
  function toks(s) {
    return norm(s).split(" ").filter(function (w) { return w && w.length > 2 && STOP.indexOf(w) === -1; });
  }
  function stem(w) { return w.length > 5 ? w.slice(0, 5) : w; }
  function overlap(point, answerTokens) {
    var p = toks(point).map(stem);
    if (!p.length) return 0;
    var a = {}; answerTokens.forEach(function (t) { a[stem(t)] = 1; });
    var hit = p.filter(function (t) { return a[t]; }).length;
    return hit / p.length;
  }
  function sentences(text) {
    return String(text || "").split(/(?<=[.!?؟؛;])\s+|\n+/).map(function (s) { return s.trim(); }).filter(Boolean);
  }
  function firstChoice(text) {
    var t = norm(text);
    if (/^(true|صح|صحيح|t)\b/.test(t)) return "true";
    if (/^(false|خطا|خطأ|غلط|f)\b/.test(t)) return "false";
    var m = t.match(/^([a-d])/);
    return m ? m[1] : t.slice(0, 1);
  }
  function gradeOne(q, answer) {
    var qtype = q.qtype || "essay";
    var ref = q.model_answer || q.reference || "";
    var ans = String(answer || "").trim();
    var ar = /[\u0600-\u06FF]/.test(q.question || "");
    if (qtype === "mcq" || qtype === "tf") {
      var ok = ref && firstChoice(ref) === firstChoice(ans) && ans !== "";
      return {
        score: ok ? 100 : 0, qtype: qtype, answer: ans, expected: ref,
        correct: !!ok, missing: ok ? [] : [ref],
        explain: ok ? (ar ? "إجابة صحيحة." : "Correct.")
          : (ar ? "الإجابة الصح: " + ref + (ans ? "، وإجابتك كانت: " + ans : "") + "."
                : "The right answer is " + ref + (ans ? "; you answered " + ans : "") + ".")
      };
    }
    var points = sentences(ref).length ? sentences(ref) : sentences(q.question || "");
    var at = toks(ans);
    var covered = [], missing = [];
    points.forEach(function (p) {
      (overlap(p, at) >= 0.42 ? covered : missing).push(p);
    });
    var score = points.length ? Math.round((covered.length / points.length) * 100) : 0;
    if (!ans) score = 0;
    return {
      score: score, qtype: "essay", answer: ans, expected: ref,
      covered: covered, missing: missing,
      explain: ans
        ? (missing.length
            ? (ar ? "ناقصك: " + missing.slice(0, 3).join("؛ ") + "." : "Missing: " + missing.slice(0, 3).join("; ") + ".")
            : (ar ? "غطّيت كل النقاط المطلوبة." : "Every required point is covered."))
        : (ar ? "مفيش إجابة." : "No answer given.")
    };
  }
  window.WaraqLocal = {
    gradeSession: function (questions, answers, keyByNumber) {
      var items = (questions || []).map(function (q) {
        var num = String(q.number);
        var qq = Object.assign({}, q);
        if (!qq.model_answer && keyByNumber && keyByNumber[num]) qq.model_answer = keyByNumber[num];
        return gradeOne(qq, (answers || {})[num] || "");
      });
      var total = items.length ? Math.round(items.reduce(function (s, i) { return s + i.score; }, 0) / items.length) : 0;
      var weakest = items.slice().sort(function (a, b) { return a.score - b.score; }).slice(0, 3);
      return { total: total, count: items.length, items: items, weakest: weakest, offline: true };
    }
  };
})();
