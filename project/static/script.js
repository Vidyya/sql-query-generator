/**
 * script.js - Frontend logic for NL2SQL Generator
 */

/* ── State ──────────────────────────────────────────────────────────────── */
const state = {
  currentSql:     "",
  currentQuestion:"",
  currentQueryId: null,
  theme:          localStorage.getItem("theme") || "dark",
};

/* ── DOM refs ────────────────────────────────────────────────────────────── */
const $ = id => document.getElementById(id);

const questionInput   = $("questionInput");
const generateBtn     = $("generateBtn");
const clearBtn        = $("clearBtn");
const executeBtn      = $("executeBtn");
const copySqlBtn      = $("copySqlBtn");
const downloadBtn     = $("downloadBtn");
const sqlCode         = $("sqlCode");
const sqlPlaceholder  = $("sqlPlaceholder");
const resultsContainer= $("resultsContainer");
const rowCount        = $("rowCount");
const statusMsg       = $("statusMsg");
const charCount       = $("charCount");
const loadingSpinner  = $("loadingSpinner");
const themeToggleBtn  = $("themeToggleBtn");

// Drawers
const schemaDrawer    = $("schemaDrawer");
const historyDrawer   = $("historyDrawer");
const drawerOverlay   = $("drawerOverlay");
const schemaToggleBtn = $("schemaToggleBtn");
const historyToggleBtn= $("historyToggleBtn");
const schemaCloseBtn  = $("schemaCloseBtn");
const historyCloseBtn = $("historyCloseBtn");
const historySearch   = $("historySearch");
const clearHistoryBtn = $("clearHistoryBtn");

/* ── Init ────────────────────────────────────────────────────────────────── */
document.documentElement.setAttribute("data-theme", state.theme);
updateThemeButton();

/* ── Theme ───────────────────────────────────────────────────────────────── */
themeToggleBtn.addEventListener("click", () => {
  state.theme = state.theme === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", state.theme);
  localStorage.setItem("theme", state.theme);
  updateThemeButton();
});

function updateThemeButton() {
  themeToggleBtn.textContent = state.theme === "dark" ? "☀️ Light" : "🌙 Dark";
}

/* ── Char counter ────────────────────────────────────────────────────────── */
questionInput.addEventListener("input", () => {
  const len = questionInput.value.length;
  charCount.textContent = `${len} / 500`;
  charCount.style.color = len > 450 ? "var(--danger)" : "";
});

/* ── Example chips ───────────────────────────────────────────────────────── */
document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    questionInput.value = chip.dataset.q;
    questionInput.dispatchEvent(new Event("input"));
    questionInput.focus();
  });
});

/* ── Generate SQL ────────────────────────────────────────────────────────── */
generateBtn.addEventListener("click", generateSQL);
questionInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) generateSQL();
});

async function generateSQL() {
  const question = questionInput.value.trim();
  if (!question) { showStatus("Please enter a question.", "error"); return; }

  setLoading(true);
  hideStatus();
  clearResults();

  try {
    const res  = await fetch("/api/generate", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ question }),
    });
    const data = await res.json();

    if (data.success) {
      state.currentSql      = data.sql;
      state.currentQuestion = question;
      state.currentQueryId  = data.query_id;
      displaySQL(data.sql);
      enableSqlButtons(true);
      showStatus("SQL generated successfully.", "success");
    } else {
      showStatus(data.error || "Failed to generate SQL.", "error");
      enableSqlButtons(false);
    }
  } catch {
    showStatus("Network error. Please check your connection.", "error");
  } finally {
    setLoading(false);
  }
}

/* ── Execute SQL ─────────────────────────────────────────────────────────── */
executeBtn.addEventListener("click", executeSQL);

async function executeSQL() {
  if (!state.currentSql) return;

  showSpinner(true);
  clearResults();

  try {
    const res  = await fetch("/api/execute", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ sql: state.currentSql, query_id: state.currentQueryId }),
    });
    const data = await res.json();

    if (data.success) {
      renderTable(data.columns, data.rows);
      rowCount.textContent = `${data.count} row${data.count !== 1 ? "s" : ""}`;
      rowCount.hidden = false;
      hideStatus();
    } else {
      showStatus(data.error || "Execution failed.", "error");
    }
  } catch {
    showStatus("Network error during execution.", "error");
  } finally {
    showSpinner(false);
  }
}

/* ── Copy SQL ────────────────────────────────────────────────────────────── */
copySqlBtn.addEventListener("click", async () => {
  if (!state.currentSql) return;
  try {
    await navigator.clipboard.writeText(state.currentSql);
    copySqlBtn.textContent = "✅ Copied!";
    setTimeout(() => { copySqlBtn.innerHTML = "📋 Copy"; }, 2000);
  } catch {
    showStatus("Could not copy to clipboard.", "error");
  }
});

/* ── Download SQL ────────────────────────────────────────────────────────── */
downloadBtn.addEventListener("click", async () => {
  if (!state.currentSql) return;
  try {
    const res = await fetch("/api/download", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ sql: state.currentSql, question: state.currentQuestion }),
    });
    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href     = url;
    a.download = "query.txt";
    a.click();
    URL.revokeObjectURL(url);
  } catch {
    showStatus("Download failed.", "error");
  }
});

/* ── Clear ───────────────────────────────────────────────────────────────── */
clearBtn.addEventListener("click", () => {
  questionInput.value = "";
  charCount.textContent = "0 / 500";
  state.currentSql      = "";
  state.currentQuestion = "";
  state.currentQueryId  = null;
  sqlCode.textContent = "-- Your SQL will appear here";
  sqlPlaceholder.style.display = "";
  sqlCode.closest("pre").style.display = "none";
  enableSqlButtons(false);
  clearResults();
  hideStatus();
  rowCount.hidden = true;
});

/* ── Schema Drawer ───────────────────────────────────────────────────────── */
schemaToggleBtn.addEventListener("click", async () => {
  if (!schemaDrawer.hidden) { closeDrawers(); return; }
  closeDrawers();
  schemaDrawer.hidden = false;
  drawerOverlay.hidden = false;
  await loadSchema();
});
schemaCloseBtn.addEventListener("click", closeDrawers);

async function loadSchema() {
  schemaContent.innerHTML = "<p style='color:var(--text-muted);font-size:.85rem'>Loading…</p>";
  try {
    const res  = await fetch("/api/schema");
    const data = await res.json();
    renderSchema(data.schema);
  } catch {
    schemaContent.innerHTML = "<p style='color:var(--danger)'>Failed to load schema.</p>";
  }
}

function renderSchema(schemaText) {
  const blocks = schemaText.split("\n\n");
  schemaContent.innerHTML = blocks.map(block => {
    const lines = block.trim().split("\n");
    const tableName = lines[0].replace("Table: ", "");
    const colLine   = lines.find(l => l.startsWith("Columns:")) || "";
    const cols      = colLine.replace("Columns: ", "").split(", ");
    return `
      <div class="schema-table-block">
        <div class="schema-table-name">🗂️ ${tableName}</div>
        <div class="schema-col-list">
          ${cols.map(c => {
            const [name, type] = c.split(" (");
            return `<div class="schema-col"><strong>${name}</strong> ${type ? "(" + type : ""}</div>`;
          }).join("")}
        </div>
      </div>`;
  }).join("");
}

/* ── History Drawer ──────────────────────────────────────────────────────── */
historyToggleBtn.addEventListener("click", async () => {
  if (!historyDrawer.hidden) { closeDrawers(); return; }
  closeDrawers();
  historyDrawer.hidden = false;
  drawerOverlay.hidden = false;
  await loadHistory();
});
historyCloseBtn.addEventListener("click", closeDrawers);
drawerOverlay.addEventListener("click", closeDrawers);

let historySearchTimer;
historySearch.addEventListener("input", () => {
  clearTimeout(historySearchTimer);
  historySearchTimer = setTimeout(() => loadHistory(historySearch.value), 300);
});

clearHistoryBtn.addEventListener("click", async () => {
  if (!confirm("Clear all query history?")) return;
  await fetch("/api/history/clear", { method: "DELETE" });
  await loadHistory();
});

async function loadHistory(search = "") {
  historyContent.innerHTML = "<p style='color:var(--text-muted);font-size:.85rem'>Loading…</p>";
  try {
    const res  = await fetch(`/api/history?search=${encodeURIComponent(search)}`);
    const data = await res.json();
    renderHistory(data.history);
  } catch {
    historyContent.innerHTML = "<p style='color:var(--danger)'>Failed to load history.</p>";
  }
}

function renderHistory(items) {
  if (!items.length) {
    historyContent.innerHTML = "<p style='color:var(--text-muted);font-size:.85rem;text-align:center;margin-top:30px'>No history yet.</p>";
    return;
  }
  historyContent.innerHTML = items.map(item => `
    <div class="history-item" data-sql="${escHtml(item.sql_query)}" data-q="${escHtml(item.question)}">
      <div class="history-question">${escHtml(item.question)}</div>
      <div class="history-sql">${escHtml(item.sql_query)}</div>
      <div class="history-meta">
        <span class="history-time">${formatDate(item.created_at)}</span>
        <div style="display:flex;gap:6px;align-items:center">
          ${item.executed ? '<span class="history-executed">✓ Executed</span>' : ""}
          <button class="history-del" data-id="${item.id}" title="Delete">🗑</button>
        </div>
      </div>
    </div>`).join("");

  // Click to load a history item
  historyContent.querySelectorAll(".history-item").forEach(el => {
    el.addEventListener("click", e => {
      if (e.target.classList.contains("history-del")) return;
      const sql = el.dataset.sql;
      const q   = el.dataset.q;
      questionInput.value    = q;
      state.currentSql      = sql;
      state.currentQuestion = q;
      displaySQL(sql);
      enableSqlButtons(true);
      clearResults();
      closeDrawers();
      showStatus("Query loaded from history.", "success");
    });
  });

  // Delete buttons
  historyContent.querySelectorAll(".history-del").forEach(btn => {
    btn.addEventListener("click", async e => {
      e.stopPropagation();
      await fetch(`/api/history/${btn.dataset.id}`, { method: "DELETE" });
      await loadHistory(historySearch.value);
    });
  });
}

function closeDrawers() {
  schemaDrawer.hidden  = true;
  historyDrawer.hidden = true;
  drawerOverlay.hidden = true;
}

/* ── Helpers ─────────────────────────────────────────────────────────────── */
function displaySQL(sql) {
  sqlCode.textContent = sql;
  sqlPlaceholder.style.display = "none";
  sqlCode.closest("pre").style.display = "block";
  if (window.Prism) Prism.highlightElement(sqlCode);
}

function renderTable(columns, rows) {
  if (!rows.length) {
    resultsContainer.innerHTML = `<div class="results-empty"><span class="placeholder-icon">📭</span><p>Query returned 0 rows</p></div>`;
    return;
  }
  const thead = `<thead><tr>${columns.map(c => `<th>${escHtml(c)}</th>`).join("")}</tr></thead>`;
  const tbody = `<tbody>${rows.map(row =>
    `<tr>${columns.map(c => `<td title="${escHtml(String(row[c] ?? ""))}">${escHtml(String(row[c] ?? ""))}</td>`).join("")}</tr>`
  ).join("")}</tbody>`;
  resultsContainer.innerHTML = `<table class="results-table">${thead}${tbody}</table>`;
}

function clearResults() {
  resultsContainer.innerHTML = `<div class="results-empty"><span class="placeholder-icon">📊</span><p>Execute a query to see results</p></div>`;
  rowCount.hidden = true;
}

function showStatus(msg, type = "error") {
  statusMsg.textContent = msg;
  statusMsg.className   = `status-msg ${type}`;
  statusMsg.hidden      = false;
}
function hideStatus()  { statusMsg.hidden = true; }

function setLoading(on) {
  generateBtn.disabled = on;
  generateBtn.innerHTML = on
    ? '<span class="btn-icon">⏳</span> Generating…'
    : '<span class="btn-icon">✨</span> Generate SQL';
}

function showSpinner(on) {
  loadingSpinner.hidden = !on;
  executeBtn.disabled   = on;
}

function enableSqlButtons(on) {
  copySqlBtn.disabled  = !on;
  downloadBtn.disabled = !on;
  executeBtn.disabled  = !on;
}

function escHtml(str) {
  return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

function formatDate(dt) {
  if (!dt) return "";
  return new Date(dt).toLocaleString(undefined, { dateStyle: "short", timeStyle: "short" });
}

/* ── Initial state: hide pre ─────────────────────────────────────────────── */
sqlCode.closest("pre").style.display = "none";
