/* ADE Practice App front end (no build step, no external network). */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const r = await fetch(path, opt);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

/* ------------------------------------------------------------ tiny markdown */
function inline(s) {
  return esc(s)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
}
function md(src) {
  const lines = String(src || "").replace(/\r/g, "").split("\n");
  let html = "", i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (l.startsWith("```")) {
      const buf = []; i++;
      while (i < lines.length && !lines[i].startsWith("```")) buf.push(lines[i++]);
      i++; html += `<pre><code>${esc(buf.join("\n"))}</code></pre>`; continue;
    }
    if (/^#{1,6}\s/.test(l)) { html += `<h4>${inline(l.replace(/^#+\s/, ""))}</h4>`; i++; continue; }
    if (/^\s*\|/.test(l)) {
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(lines[i++]);
      const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const body = rows.filter((r) => !/^\s*\|[\s:|-]+\|\s*$/.test(r));
      html += "<table>" + body.map((r, k) => "<tr>" + cells(r).map((c) => k === 0 ? `<th>${inline(c)}</th>` : `<td>${inline(c)}</td>`).join("") + "</tr>").join("") + "</table>";
      continue;
    }
    if (/^\s*[-*]\s/.test(l)) {
      html += "<ul>";
      while (i < lines.length && /^\s*[-*]\s/.test(lines[i])) html += `<li>${inline(lines[i++].replace(/^\s*[-*]\s/, ""))}</li>`;
      html += "</ul>"; continue;
    }
    if (/^\s*\d+[.)]\s/.test(l)) {
      html += "<ol>";
      while (i < lines.length && /^\s*\d+[.)]\s/.test(lines[i])) html += `<li>${inline(lines[i++].replace(/^\s*\d+[.)]\s/, ""))}</li>`;
      html += "</ol>"; continue;
    }
    if (!l.trim()) { i++; continue; }
    const buf = [];
    while (i < lines.length && lines[i].trim() && !/^(```|#{1,6}\s|\s*[-*]\s|\s*\d+[.)]\s|\s*\|)/.test(lines[i])) buf.push(lines[i++]);
    html += `<p>${inline(buf.join(" "))}</p>`;
  }
  return `<div class="md">${html}</div>`;
}

/* ------------------------------------------------------------ navigation */
$$(".nav-btn").forEach((b) => b.addEventListener("click", () => showView(b.dataset.view)));
function showView(v) {
  $$(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === v));
  $$(".view").forEach((s) => s.classList.toggle("active", s.id === `view-${v}`));
  if (v === "interview") loadInterview();
  if (v === "progress") renderProgress();
  if (v !== "practice") location.hash = v;
}

async function pollStatus() {
  try {
    const s = await api("/api/status");
    const el = $("#sparkStatus");
    if (s.spark === "ready") { el.textContent = "Spark: ready"; el.classList.add("ready"); return; }
    el.textContent = s.spark.startsWith("error") ? "Spark: failed to start (SQL still works)" : "Spark: starting…";
    if (!s.spark.startsWith("error")) setTimeout(pollStatus, 2000);
  } catch { setTimeout(pollStatus, 3000); }
}

/* ------------------------------------------------------------ practice list */
let QUESTIONS = [], levelFilter = "all", current = null;

async function loadList() {
  QUESTIONS = await api("/api/practice");
  renderList();
}
function renderList() {
  const term = $("#qSearch").value.toLowerCase();
  const hide = $("#hideDone").checked;
  const items = QUESTIONS.filter((q) =>
    (levelFilter === "all" || q.level === levelFilter) &&
    (!term || (q.title + " " + q.topic + " " + q.id).toLowerCase().includes(term)) &&
    (!hide || !(q.sql && q.pyspark)));
  $("#qList").innerHTML = items.map((q) => `
    <li data-id="${q.id}" class="${current && current.id === q.id ? "active" : ""}">
      <span class="dot ${q.level}"></span>
      <div class="qt"><div>${esc(q.title)}</div><small>${esc(q.topic)}</small></div>
      <div class="ticks"><span class="tick ${q.sql ? "done" : ""}">SQL</span><span class="tick ${q.pyspark ? "done" : ""}">PY</span></div>
    </li>`).join("") || `<li class="muted">No questions match.</li>`;
}
$("#qList").addEventListener("click", (e) => { const li = e.target.closest("li[data-id]"); if (li) openQuestion(li.dataset.id); });
$("#levelFilter").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  levelFilter = b.dataset.level;
  $$("#levelFilter button").forEach((x) => x.classList.toggle("on", x === b));
  renderList();
});
$("#qSearch").addEventListener("input", renderList);
$("#hideDone").addEventListener("change", renderList);

/* ------------------------------------------------------------ question view */
function gridHtml(cols, rows, types) {
  const head = cols.map((c, k) => `<th>${esc(c)}${types ? `<small>${esc(types[k])}</small>` : ""}</th>`).join("");
  const body = rows.map((r) => "<tr>" + r.map((v) => v === null ? `<td class="null">NULL</td>` : `<td>${esc(v)}</td>`).join("") + "</tr>").join("");
  return `<div class="tbl-scroll"><table class="grid"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

let editor = null, lang = "sql", sqlEngine = localStorage.getItem("sqlEngine") || "sql", codeByLang = {}, saveTimer = null;

function starter(q, l) {
  if (l === "sql") return "-- Write your SQL query here\nSELECT\n";
  const names = q.tables.map((t) => t.name).join(", ");
  return `# DataFrames ready to use: ${names}\n# Also available: spark, F (functions), Window, T (types)\n# Assign your final DataFrame to \`result\`\n\nresult = ${q.tables[0].name}\n`;
}

async function openQuestion(id) {
  const q = await api(`/api/practice/${id}`);
  current = q;
  location.hash = `q/${id}`;
  codeByLang = { sql: q.state.code.sql || starter(q, "sql"), pyspark: q.state.code.pyspark || starter(q, "pyspark") };
  lang = q.state.sql && !q.state.pyspark ? "pyspark" : "sql";
  renderList();
  const act = $("#qList li.active"); if (act) act.scrollIntoView({ block: "nearest" });
  const tables = q.tables.map((t) => `
    <div class="tbl-card"><div class="tname">${esc(t.name)}</div>
    ${gridHtml(t.columns.map((c) => c.name), t.rows, t.columns.map((c) => c.type))}</div>`).join("");
  $("#workspace").innerHTML = `
    <div class="qhead">
      <h1>${esc(q.title)}</h1>
      <span class="badge ${q.level}">${q.level}</span>
      <span class="badge topic">${esc(q.topic)}</span>
      <span class="pos">${q.position} / ${q.total}</span>
    </div>
    <div class="prompt">${md(q.prompt)}${q.ordered ? `<p class="muted">Row order matters for this question.</p>` : ""}</div>
    <h3 class="sec">Input tables</h3>
    <div class="tables">${tables}</div>
    <h3 class="sec">Expected output</h3>
    <div class="tables"><div class="tbl-card">${gridHtml(q.expected.columns, q.expected.rows)}</div></div>

    <div class="editor-wrap">
      <div class="tabs">
        <button class="tab" data-lang="sql">1. SQL <span class="ok" id="okSql">${q.state.sql ? "✓" : ""}</span></button>
        <button class="tab" data-lang="pyspark">2. PySpark <span class="ok" id="okPy">${q.state.pyspark ? "✓" : ""}</span></button>
        <span class="spacer"></span>
        <select id="sqlEngine" title="Which engine runs your SQL">
          <option value="sql">SQL engine: DuckDB (fast)</option>
          <option value="sql_spark">SQL engine: Spark SQL (Databricks-like)</option>
        </select>
      </div>
      <div id="editor"></div>
      <div class="editor-help">⌘/Ctrl + Enter to run · ⌘/Ctrl + Shift + Enter to submit · Column order matters, column names don't.</div>
      <div class="actions">
        <button class="btn sec" id="runBtn">Run</button>
        <button class="btn primary" id="submitBtn">Submit</button>
        <button class="btn sec" id="hintBtn"></button>
        <button class="btn sec" id="solBtn">Show solution</button>
      </div>
    </div>
    <div class="result" id="result"></div>
    <div class="hints" id="hints"></div>
    <div id="solution"></div>
    <div class="nav-row">
      ${q.prev ? `<button class="ghost" id="prevBtn">← Previous</button>` : ""}
      ${q.next ? `<button class="ghost" id="skipBtn">Skip to next →</button>` : ""}
    </div>`;

  editor = CodeMirror($("#editor"), {
    value: codeByLang[lang], mode: lang === "sql" ? "text/x-sparksql" : "python", theme: "dracula",
    lineNumbers: true, matchBrackets: true, autoCloseBrackets: true, indentUnit: 4, tabSize: 4,
    extraKeys: {
      "Cmd-Enter": () => runCode(false), "Ctrl-Enter": () => runCode(false),
      "Shift-Cmd-Enter": () => runCode(true), "Shift-Ctrl-Enter": () => runCode(true),
      Tab: (cm) => cm.somethingSelected() ? cm.indentSelection("add") : cm.replaceSelection("    "),
    },
  });
  editor.on("change", () => {
    codeByLang[lang] = editor.getValue();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => api(`/api/practice/${q.id}/save`, { lang, code: codeByLang[lang] }).catch(() => {}), 800);
  });
  $("#sqlEngine").value = sqlEngine;
  $("#sqlEngine").addEventListener("change", (e) => { sqlEngine = e.target.value; localStorage.setItem("sqlEngine", sqlEngine); });
  $$(".tab").forEach((t) => t.addEventListener("click", () => switchLang(t.dataset.lang)));
  switchLang(lang);
  $("#runBtn").onclick = () => runCode(false);
  $("#submitBtn").onclick = () => runCode(true);
  $("#hintBtn").onclick = getHint;
  $("#solBtn").onclick = showSolution;
  if ($("#prevBtn")) $("#prevBtn").onclick = () => openQuestion(q.prev);
  if ($("#skipBtn")) $("#skipBtn").onclick = () => openQuestion(q.next);
  renderHints(q.hints, q.hint_count);
  if (q.state.sql && q.state.pyspark) showComplete();
  $("#workspace").scrollTop = 0;
}

function switchLang(l) {
  lang = l;
  $$(".tab").forEach((t) => t.classList.toggle("on", t.dataset.lang === l));
  $("#sqlEngine").style.display = l === "sql" ? "" : "none";
  editor.setOption("mode", l === "sql" ? "text/x-sparksql" : "python");
  editor.setValue(codeByLang[l]);
  editor.focus();
  editor.setCursor(editor.lineCount(), 0);
}

function renderHints(hints, total) {
  $("#hints").innerHTML = hints.map((h, k) => `<div class="hint"><strong>Hint ${k + 1}:</strong> ${inline(h)}</div>`).join("");
  const btn = $("#hintBtn");
  if (!total) { btn.style.display = "none"; return; }
  btn.textContent = hints.length >= total ? `All hints shown (${total})` : `Hint (${hints.length}/${total})`;
  btn.disabled = hints.length >= total;
}
async function getHint() {
  const r = await api(`/api/practice/${current.id}/hint`, {});
  renderHints(r.hints, r.hint_count);
}
async function showSolution() {
  if (!confirmSolution()) return;
  const s = await api(`/api/practice/${current.id}/solution`, {});
  $("#solution").innerHTML = `<div class="solution">
      <h3 class="sec" style="margin-top:0">Reference SQL</h3><pre>${esc(s.sql)}</pre>
      <h3 class="sec">Reference PySpark</h3><pre>${esc(s.pyspark)}</pre>
      ${s.explanation ? `<h3 class="sec">Why it works</h3>${md(s.explanation)}` : ""}</div>`;
  $("#solBtn").disabled = true;
}
function confirmSolution() {
  const b = $("#solBtn");
  if (b.dataset.armed) return true;
  b.dataset.armed = "1"; b.textContent = "Click again to reveal";
  setTimeout(() => { if (!b.disabled) { delete b.dataset.armed; b.textContent = "Show solution"; } }, 3000);
  return false;
}

let running = false;
async function runCode(submit) {
  if (running || !current) return;
  running = true;
  const runLang = lang === "sql" ? sqlEngine : "pyspark";
  const res = $("#result");
  const slow = runLang !== "sql";
  res.innerHTML = `<div class="verdict info"><span class="spinner"></span> ${submit ? "Submitting" : "Running"}${slow ? " on Spark (first run can take a few seconds)" : ""}…</div>`;
  $("#runBtn").disabled = $("#submitBtn").disabled = true;
  try {
    const r = await api(`/api/practice/${current.id}/run`, { lang: runLang, code: editor.getValue(), submit });
    let html = "";
    if (r.error) {
      html += `<div class="verdict fail">Error</div><pre class="err">${esc(r.error)}</pre>`;
    } else {
      const cls = r.passed ? (submit ? "pass" : "info") : "fail";
      const label = r.passed ? (submit ? "✓ Passed" : "✓ Output matches") : "✗ Not yet";
      html += `<div class="verdict ${cls}">${label} <span class="msg">${esc(r.message)}</span></div>`;
    }
    if (r.stdout) html += `<pre class="out">${esc(r.stdout)}</pre>`;
    if (r.ok) {
      html += `<h3 class="sec">Your output (${r.row_count} row${r.row_count === 1 ? "" : "s"})</h3>
        <div class="tables"><div class="tbl-card">${gridHtml(r.columns, r.rows)}</div></div>`;
    }
    res.innerHTML = html;
    if (submit && r.passed) afterPass(r.state);
  } catch (e) {
    res.innerHTML = `<div class="verdict fail">Request failed</div><pre class="err">${esc(e.message)}</pre>`;
  } finally {
    running = false;
    $("#runBtn").disabled = $("#submitBtn").disabled = false;
  }
}

function afterPass(state) {
  const q = QUESTIONS.find((x) => x.id === current.id);
  if (q) { q.sql = state.sql; q.pyspark = state.pyspark; }
  current.state.sql = state.sql; current.state.pyspark = state.pyspark;
  $("#okSql").textContent = state.sql ? "✓" : "";
  $("#okPy").textContent = state.pyspark ? "✓" : "";
  renderList();
  if (state.sql && state.pyspark) { showComplete(); return; }
  const v = $(".verdict.pass");
  if (lang === "sql" && !state.pyspark) {
    v.insertAdjacentHTML("beforeend", `<button class="btn primary" id="toPy">Now write it in PySpark →</button>`);
    $("#toPy").onclick = () => { switchLang("pyspark"); $("#result").innerHTML = ""; };
  } else if (lang === "pyspark" && !state.sql) {
    v.insertAdjacentHTML("beforeend", `<button class="btn primary" id="toSql">Now write it in SQL →</button>`);
    $("#toSql").onclick = () => { switchLang("sql"); $("#result").innerHTML = ""; };
  }
}

function showComplete() {
  const res = $("#result");
  const nextBtn = current.next ? `<button class="btn success" id="nextBtn">Next question →</button>` : `<span class="msg">That was the last question. Great work!</span>`;
  res.insertAdjacentHTML("afterbegin", `<div class="verdict pass" style="margin-bottom:10px">🎉 Question complete: SQL and PySpark both passed. ${nextBtn}</div>`);
  if ($("#nextBtn")) $("#nextBtn").onclick = () => openQuestion(current.next);
}

/* ------------------------------------------------------------ interview bank */
let IV = null, ivExpanded = false;
async function loadInterview() {
  if (!IV) {
    IV = await api("/api/interview");
    const topics = [...new Set(IV.map((x) => x.topic))];
    $("#ivTopic").innerHTML = `<option value="">All topics (${IV.length})</option>` +
      topics.map((t) => `<option>${esc(t)}</option>`).join("");
  }
  renderInterview();
}
function renderInterview() {
  const term = $("#ivSearch").value.toLowerCase().trim();
  const topic = $("#ivTopic").value, mark = $("#ivMark").value;
  const items = IV.filter((x) =>
    (!topic || x.topic === topic) &&
    (!mark || (mark === "none" ? !x.mark : x.mark === mark)) &&
    (!term || (x.q + " " + x.a + " " + (x.tags || []).join(" ")).toLowerCase().includes(term)));
  $("#ivCount").textContent = `${items.length} shown`;
  $("#ivList").innerHTML = items.slice(0, 400).map((x) => `
    <div class="iv-card ${ivExpanded ? "open" : ""}" data-id="${x.id}">
      <div class="iv-q">
        <div class="qtext">${inline(x.q)}</div>
        <div class="meta">
          ${x.level ? `<span class="badge ${x.level}">${x.level}</span>` : ""}
          <span class="badge topic">${esc(x.topic)}</span>
          <button class="markbtn revisit ${x.mark === "revisit" ? "on" : ""}" data-mark="revisit" title="Mark to revisit">★ Revisit</button>
          <button class="markbtn known ${x.mark === "known" ? "on" : ""}" data-mark="known" title="Mark as known">✓ Known</button>
        </div>
      </div>
      <div class="iv-a">${md(x.a)}</div>
    </div>`).join("") || `<p class="muted">Nothing matches.</p>`;
}
$("#ivList").addEventListener("click", async (e) => {
  const card = e.target.closest(".iv-card"); if (!card) return;
  const mb = e.target.closest(".markbtn");
  if (mb) {
    e.stopPropagation();
    const it = IV.find((x) => x.id === card.dataset.id);
    it.mark = it.mark === mb.dataset.mark ? null : mb.dataset.mark;
    await api(`/api/interview/${it.id}/mark`, { mark: it.mark });
    card.querySelectorAll(".markbtn").forEach((b) => b.classList.toggle("on", b.dataset.mark === it.mark));
    return;
  }
  if (e.target.closest(".iv-q")) card.classList.toggle("open");
});
["#ivSearch", "#ivTopic", "#ivMark"].forEach((s) => $(s).addEventListener("input", renderInterview));
$("#ivExpand").addEventListener("click", () => {
  ivExpanded = !ivExpanded;
  $("#ivExpand").textContent = ivExpanded ? "Collapse all" : "Expand all";
  $$(".iv-card").forEach((c) => c.classList.toggle("open", ivExpanded));
});

/* ------------------------------------------------------------ progress */
async function renderProgress() {
  QUESTIONS = await api("/api/practice");
  const iv = IV || await api("/api/interview"); IV = iv;
  const done = (q) => q.sql && q.pyspark;
  const stat = (label, list, cls = "") => {
    const d = list.filter(done).length, pct = list.length ? Math.round((100 * d) / list.length) : 0;
    return `<div class="stat"><div class="label">${label}</div><div class="num">${d} / ${list.length}</div><div class="bar ${cls}"><div style="width:${pct}%"></div></div></div>`;
  };
  const byTopic = {};
  QUESTIONS.forEach((q) => { (byTopic[q.topic] ||= []).push(q); });
  const rows = Object.entries(byTopic).sort().map(([t, l]) =>
    `<tr><td>${esc(t)}</td><td>${l.filter(done).length} / ${l.length}</td><td>${l.filter((q) => q.sql).length}</td><td>${l.filter((q) => q.pyspark).length}</td></tr>`).join("");
  const revisit = iv.filter((x) => x.mark === "revisit").length, known = iv.filter((x) => x.mark === "known").length;
  $("#progWrap").innerHTML = `
    <h2 style="margin-top:0">Practice</h2>
    <div class="stat-row">
      ${stat("All questions", QUESTIONS)}
      ${stat("Easy", QUESTIONS.filter((q) => q.level === "easy"), "easy")}
      ${stat("Medium", QUESTIONS.filter((q) => q.level === "medium"), "medium")}
      ${stat("Hard", QUESTIONS.filter((q) => q.level === "hard"), "hard")}
    </div>
    <table class="topic-table"><tr><th>Topic</th><th>Completed</th><th>SQL passed</th><th>PySpark passed</th></tr>${rows}</table>
    <h2>Interview Q&amp;A</h2>
    <div class="stat-row">
      <div class="stat"><div class="label">Marked as known</div><div class="num">${known} / ${iv.length}</div><div class="bar"><div style="width:${iv.length ? (100 * known) / iv.length : 0}%"></div></div></div>
      <div class="stat"><div class="label">Marked to revisit</div><div class="num">${revisit}</div></div>
    </div>
    <p style="margin-top:28px"><button class="ghost" id="resetBtn">Reset practice progress</button></p>`;
  $("#resetBtn").onclick = async (e) => {
    if (!e.target.dataset.armed) { e.target.dataset.armed = 1; e.target.textContent = "Click again to confirm reset"; return; }
    await api("/api/practice/reset", {}); renderProgress(); loadList();
  };
}

/* ------------------------------------------------------------ boot */
(async function boot() {
  pollStatus();
  await loadList();
  const h = location.hash.slice(1);
  if (h.startsWith("q/")) openQuestion(h.slice(2));
  else if (h === "interview" || h === "progress") showView(h);
  else {
    const firstOpen = QUESTIONS.find((q) => !(q.sql && q.pyspark)) || QUESTIONS[0];
    if (firstOpen) openQuestion(firstOpen.id);
  }
})();
