// RAG Mission Control — frontend logic. No build step, no framework —
// plain fetch()/DOM. The backend is a separate origin (its own container/
// port), so every call below is a full URL, not a relative path.

const API_BASE = `${location.protocol}//${location.hostname}:8000`;

// --- Auth0 login ------------------------------------------------------------
// After login the backend gives us a signed session token. We send it with
// every request. The roles kept here only decide what the page shows. The
// backend reads the real roles from the token.
const AUTH_STORAGE_KEY = "skylarkUser"; // {auth0_sub, email, roles: [], token}

// Auth0 must redirect back to exactly this URL, AND it must be listed in
// the Auth0 app's Allowed Callback URLs / Allowed Web Origins / Allowed
// Logout URLs -- that's a one-time manual step in the Auth0 dashboard,
// not something this script can do for you.
function redirectUri() {
  return `${location.origin}${location.pathname}`;
}

function getStoredUser() {
  try {
    return JSON.parse(sessionStorage.getItem(AUTH_STORAGE_KEY) || "null");
  } catch {
    return null;
  }
}

function storeUser(user) {
  sessionStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
}

function clearStoredUser() {
  sessionStorage.removeItem(AUTH_STORAGE_KEY);
}

function currentProfile() {
  const user = getStoredUser();
  if (!user) return null;
  return {
    roles: user.roles || [],
    user_email: user.email || "",
    auth0_sub: user.auth0_sub,
  };
}

function authHeader() {
  return { Authorization: `Bearer ${getStoredUser()?.token || ""}` };
}

async function startLogin() {
  const btn = document.getElementById("loginBtn");
  const errEl = document.getElementById("authError");
  btn.disabled = true;
  errEl.textContent = "";
  try {
    const resp = await fetch(`${API_BASE}/auth/login-url?redirect_uri=${encodeURIComponent(redirectUri())}`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const { url } = await resp.json();
    window.location.href = url; // full redirect to Auth0's own login page
  } catch (e) {
    errEl.textContent = `Could not reach ${API_BASE} to start login — is docker compose up?`;
    btn.disabled = false;
  }
}

async function completeLoginIfRedirected() {
  const params = new URLSearchParams(location.search);
  const code = params.get("code");
  if (!code) return false;

  const errEl = document.getElementById("authError");
  try {
    const resp = await fetch(`${API_BASE}/auth/exchange`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code, redirect_uri: redirectUri() }),
    });
    if (!resp.ok) {
      const body = await resp.json().catch(() => ({}));
      throw new Error(body.detail || `HTTP ${resp.status}`);
    }
    const user = await resp.json();
    storeUser(user);
  } catch (e) {
    errEl.textContent = `Login failed: ${e.message}`;
  } finally {
    // Strip ?code=&state= from the URL either way -- Auth0 codes are
    // single-use, so leaving it there would break a page refresh.
    history.replaceState({}, "", redirectUri());
  }
  return true;
}

async function logout() {
  clearStoredUser();
  try {
    const resp = await fetch(`${API_BASE}/auth/logout-url?return_to=${encodeURIComponent(redirectUri())}`);
    const { url } = await resp.json();
    window.location.href = url; // also ends the Auth0 SSO session, not just this tab's
  } catch {
    location.reload(); // Auth0 unreachable -- at least clear the local session
  }
}

function showApp(user) {
  document.getElementById("authGate").style.display = "none";
  document.getElementById("appRoot").style.display = "";
  // Always show a role badge, even when empty -- an employee account
  // with no roles claim showed NO badge at all before, which read as
  // "did my login even work?" rather than "you're a plain employee".
  const roleLabel = user.roles && user.roles.length ? user.roles.join(", ") : "passenger";
  document.getElementById("authStatus").innerHTML =
    `Logged in as <strong>${escapeHtml(user.email || user.auth0_sub)}</strong>` +
    ` <span class="badge">${escapeHtml(roleLabel)}</span>`;

  const isManager = (user.roles || []).includes("manager");
  const isStaffOrManager = isManager || (user.roles || []).includes("staff");

  // This only hides the form. The backend checks the role again.
  const uploadForm = document.getElementById("uploadForm");
  const uploadHint = document.getElementById("uploadingAsHint");
  const uploadBlockedHint = document.getElementById("uploadBlockedHint");
  if (uploadForm) uploadForm.style.display = isStaffOrManager ? "" : "none";
  if (uploadHint) uploadHint.style.display = isStaffOrManager ? "" : "none";
  if (uploadBlockedHint) uploadBlockedHint.style.display = isStaffOrManager ? "none" : "";
  if (uploadHint) uploadHint.textContent = `Uploading as: ${roleLabel}${isManager ? " (auto-approved)" : " (needs manager approval)"}`;
}

async function initAuth() {
  await completeLoginIfRedirected();
  const user = getStoredUser();
  if (user) {
    showApp(user);
    return true;
  }
  document.getElementById("loginBtn").addEventListener("click", startLogin);
  return false;
}

// --- Pipeline stage-list bookkeeping --------------------------------------
// Linear list of stage cards (ported from 35_rag_with_pg1_richUI's
// no-scroll technique — see style.css). retriever/general_chat and
// responder/guardrail_output are mutually-exclusive branches in the real
// graph; whichever side doesn't fire for a given run gets skipStage()'d
// (dimmed) instead of occupying a separate branch lane.
const STAGE_IDS = [
  "guardrail_input", "recall_memory", "planner",
  "retriever", "general_chat", "responder",
  "guardrail_output", "save_memory", "done",
];

const DEFAULT_DETAIL = {
  guardrail_input: "Bedrock guardrail",
  recall_memory: "AgentCore",
  planner: "document vs. general?",
  retriever: "Qdrant + Bedrock rerank",
  general_chat: "no retrieval needed",
  responder: "via Bifrost gateway",
  guardrail_output: "grounding + PII check",
  save_memory: "persist this turn",
  done: "pipeline complete",
};

function resetPipeline() {
  STAGE_IDS.forEach((id) => {
    const el = document.getElementById(`stage-${id}`);
    el.classList.remove("active", "done", "blocked", "skipped");
    el.querySelector(".stage-detail").textContent = DEFAULT_DETAIL[id];
  });
  document.getElementById("stageLog").innerHTML = "";
}

function setStage(id, state, detail) {
  const el = document.getElementById(`stage-${id}`);
  if (!el) return;
  el.classList.remove("active", "done", "blocked", "skipped");
  if (state) el.classList.add(state);
  if (detail) el.querySelector(".stage-detail").textContent = detail;
}

function skipStage(id) {
  // only dim a stage that hasn't actually run — never overwrite a real
  // active/done/blocked state (e.g. re-skipping is a no-op, not a reset)
  const el = document.getElementById(`stage-${id}`);
  if (!el || el.classList.contains("active") || el.classList.contains("done") || el.classList.contains("blocked")) return;
  el.classList.add("skipped");
}

function logStage(label, cls = "") {
  const row = document.createElement("div");
  row.className = "row";
  const t = document.createElement("span");
  t.className = "t";
  t.textContent = new Date().toLocaleTimeString([], { hour12: false });
  const msg = document.createElement("span");
  msg.className = cls;
  msg.textContent = label;
  row.appendChild(t);
  row.appendChild(msg);
  const log = document.getElementById("stageLog");
  log.appendChild(row);
  log.scrollTop = log.scrollHeight;
}

// --- Chat rendering -------------------------------------------------------
function addMessage(role, html) {
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;
  wrap.innerHTML = html;
  document.getElementById("messages").appendChild(wrap);
  document.getElementById("messages").scrollTop = document.getElementById("messages").scrollHeight;
  return wrap;
}

function escapeHtml(s) {
  return (s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderBotAnswer(finalEvent, question) {
  const intentBadge = finalEvent.intent
    ? `<span class="badge ${finalEvent.intent}">${finalEvent.intent}</span>` : "";
  let sourcesHtml = "";
  if (finalEvent.results && finalEvent.results.length) {
    sourcesHtml = `<div class="sources">${finalEvent.results
      .map((r) => {
        // Same filename can legitimately appear more than once -- these
        // are different chunks of that document, not necessarily a
        // duplicate. A text snippet is what actually distinguishes them
        // (source+score alone look identical when two chunks tie on
        // RRF score, which is common in a small corpus).
        const snippet = (r.text || "").trim().slice(0, 140);
        return `<div class="source-card">
          <span class="src-name">${escapeHtml(r.source)}</span>
          <span class="src-score"> — rrf ${Number(r.rrf_score).toFixed(3)}, rerank ${r.rerank_score != null ? Number(r.rerank_score).toFixed(3) : "n/a"}</span>
          ${snippet ? `<div class="src-snippet">${escapeHtml(snippet)}${r.text.length > 140 ? "…" : ""}</div>` : ""}
        </div>`;
      })
      .join("")}</div>`;
  }

  const el = addMessage(
    "bot",
    `<div class="answer-text">${escapeHtml(finalEvent.answer)}</div>
     ${sourcesHtml}
     <div class="meta">
       ${intentBadge}
       <span class="fb-btns" data-trace="${finalEvent.trace_id || ""}">
         <button data-rating="up">👍</button>
         <button data-rating="down">👎</button>
       </span>
     </div>`
  );

  const fb = el.querySelector(".fb-btns");
  fb.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", async () => {
      fb.querySelectorAll("button").forEach((b) => b.classList.remove("picked"));
      btn.classList.add("picked");
      try {
        await fetch(`${API_BASE}/feedback`, {
          method: "POST",
          headers: { "Content-Type": "application/json", ...authHeader() },
          body: JSON.stringify({
            question,
            answer: finalEvent.answer,
            context_sources: (finalEvent.results || []).map((r) => r.source),
            rating: btn.dataset.rating,
            trace_id: fb.dataset.trace || null,
          }),
        });
      } catch (e) {
        // FEEDBACK_ENABLED may be false on this backend — the route
        // wouldn't even exist then (404). Non-fatal either way.
        console.warn("feedback submit failed", e);
      }
    });
  });
}

function renderBlocked(finalEvent) {
  addMessage(
    "blocked",
    `⛔ <strong>Blocked at ${escapeHtml(finalEvent.blocked_at || "guardrail")}</strong><br>${escapeHtml(finalEvent.block_message || "")}`
  );
}

// --- SSE event -> pipeline animation -------------------------------------
function handleEvent(ev, question) {
  switch (ev.stage) {
    case "guardrail_input":
      if (ev.status === "start") {
        setStage("guardrail_input", "active");
      } else if (ev.status === "done") {
        setStage("guardrail_input", "done");
        setStage("recall_memory", "active");
        logStage("Input guardrail passed", "ok");
      } else if (ev.status === "blocked") {
        setStage("guardrail_input", "blocked", ev.message);
        ["recall_memory", "planner", "retriever", "general_chat", "responder", "guardrail_output", "save_memory"].forEach(skipStage);
        logStage(`Blocked at input guardrail: ${ev.message}`, "warn");
      }
      break;

    case "recall_memory":
      if (ev.status === "done") {
        setStage("recall_memory", "done");
        setStage("planner", "active");
        logStage("Memory recalled");
      }
      break;

    case "planner":
      if (ev.status === "done") {
        setStage("planner", "done");
        logStage(`Planner decided: ${ev.intent}`, "go");
      }
      break;

    case "retriever":
      if (ev.status === "start") {
        skipStage("general_chat");
        setStage("retriever", "active");
      } else if (ev.status === "done") {
        setStage("retriever", "done", `Retrieved ${(ev.results || []).length} chunk(s)`);
        setStage("responder", "active");
        logStage(`Retrieved ${(ev.results || []).length} chunk(s)`, "ok");
      }
      break;

    case "responder":
      if (ev.status === "done") {
        setStage("responder", "done");
        setStage("guardrail_output", "active");
        logStage("Answer drafted");
      }
      break;

    case "general_chat":
      if (ev.status === "start") {
        skipStage("retriever");
        skipStage("responder");
        skipStage("guardrail_output");
        setStage("general_chat", "active");
      } else if (ev.status === "done") {
        setStage("general_chat", "done");
        setStage("save_memory", "active");
        logStage("General-chat answer drafted (no retrieval needed)");
      }
      break;

    case "guardrail_output":
      if (ev.status === "start") {
        // stage already set active by responder's "done" handler above
      } else if (ev.status === "done") {
        setStage("guardrail_output", "done");
        setStage("save_memory", "active");
        logStage("Output guardrail passed", "ok");
      } else if (ev.status === "blocked") {
        setStage("guardrail_output", "blocked", ev.message);
        skipStage("save_memory");
        logStage(`Blocked at output guardrail: ${ev.message}`, "warn");
      }
      break;

    case "save_memory":
      if (ev.status === "done") {
        setStage("save_memory", "done");
        setStage("done", "active");
        logStage("Memory saved");
      }
      break;

    case "done":
      setStage("done", ev.status === "ok" ? "done" : "blocked");
      if (ev.status === "ok") {
        renderBotAnswer(ev, question);
        logStage("Response ready ✔", "ok");
      } else {
        renderBlocked(ev);
      }
      document.getElementById("sendBtn").disabled = false;
      break;
  }
}

// --- Streaming query call --------------------------------------------------
async function runQueryStream(query) {
  resetPipeline();
  setStage("guardrail_input", "active");
  logStage(`Query: "${query}"`, "go");

  let resp;
  try {
    resp = await fetch(`${API_BASE}/query/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeader() },
      body: JSON.stringify({ query }),
    });
  } catch (e) {
    logStage(`Could not reach API at ${API_BASE} — is docker compose up?`, "warn");
    document.getElementById("sendBtn").disabled = false;
    return;
  }

  if (resp.status === 401) {
    logout(); // the session ended, so log in again
    return;
  }
  if (!resp.ok || !resp.body) {
    logStage(`API returned HTTP ${resp.status}`, "warn");
    document.getElementById("sendBtn").disabled = false;
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split("\n\n");
    buffer = parts.pop(); // keep the last (possibly incomplete) chunk for next read

    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      const jsonText = line.slice(5).trim();
      if (!jsonText) continue;
      try {
        handleEvent(JSON.parse(jsonText), query);
      } catch (e) {
        console.error("bad SSE payload", jsonText, e);
      }
    }
  }
}

// --- Composer ---------------------------------------------------------------
document.getElementById("composerForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = document.getElementById("queryInput");
  const query = input.value.trim();
  if (!query) return;
  addMessage("user", escapeHtml(query));
  input.value = "";
  document.getElementById("sendBtn").disabled = true;
  runQueryStream(query);
});

// --- Health check -------------------------------------------------------
async function checkHealth(showInPanel = false) {
  const dot = document.getElementById("connectionDot");
  const label = document.getElementById("connectionLabel");
  try {
    const resp = await fetch(`${API_BASE}/health`);
    const body = await resp.json();
    if (resp.ok) {
      dot.className = "conn-dot conn-ok";
      label.textContent = "API healthy";
    } else {
      dot.className = "conn-dot conn-down";
      label.textContent = "API degraded";
    }
    if (showInPanel) {
      document.getElementById("healthResult").innerHTML =
        `<pre style="white-space:pre-wrap;margin:0;">${escapeHtml(JSON.stringify(body, null, 2))}</pre>`;
    }
  } catch (e) {
    dot.className = "conn-dot conn-down";
    label.textContent = "API unreachable";
    if (showInPanel) {
      document.getElementById("healthResult").textContent = `Could not reach ${API_BASE} — is docker compose up?`;
    }
  }
}
checkHealth();
setInterval(checkHealth, 300000);  // every 5 minutes
document.getElementById("refreshHealth").addEventListener("click", () => checkHealth(true));

// --- Upload form ----------------------------------------------------------
document.getElementById("uploadForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("uploadFile");
  const acl = ["aclPublic", "aclStaff", "aclManager"]
    .map((id) => document.getElementById(id))
    .filter((el) => el.checked)
    .map((el) => el.value);
  const resultEl = document.getElementById("uploadResult");

  if (!fileInput.files.length) return;
  if (!acl.length) {
    resultEl.textContent = "Pick at least one visibility option above.";
    return;
  }

  const form = new FormData();
  form.append("file", fileInput.files[0]);
  form.append("acl", JSON.stringify(acl));

  resultEl.textContent = "Uploading…";
  try {
    const resp = await fetch(`${API_BASE}/upload`, { method: "POST", headers: authHeader(), body: form });
    const body = await resp.json();
    if (!resp.ok) {
      resultEl.textContent = `Error: ${body.detail || JSON.stringify(body)}`;
    } else if (body.skipped) {
      resultEl.textContent = body.message;
    } else {
      const statusNote = body.approval_status === "approved"
        ? "✅ Approved immediately — queued for ingestion."
        : "⏳ Pending manager approval — not searchable yet.";
      resultEl.textContent = `${body.message}\n${statusNote}`;
    }
  } catch (err) {
    resultEl.textContent = `Upload failed: ${err}`;
  }
});

// --- Pending approvals ------------------------------------------------------
async function loadPending() {
  const profile = currentProfile();
  const resultEl = document.getElementById("pendingResult");
  if (!profile.roles.includes("staff") && !profile.roles.includes("manager")) {
    resultEl.textContent = "Only staff and managers can see this.";
    return;
  }
  resultEl.textContent = "Loading…";
  try {
    const resp = await fetch(`${API_BASE}/documents/pending`, { headers: authHeader() });
    const docs = await resp.json();
    if (!resp.ok) {
      resultEl.textContent = `Error: ${docs.detail || JSON.stringify(docs)}`;
      return;
    }
    if (!docs.length) {
      resultEl.textContent = "Nothing pending.";
      return;
    }
    resultEl.innerHTML = docs
      .map(
        (d) => `<div class="pending-item" data-doc="${d.doc_id}">
          <div><strong>${escapeHtml(d.filename)}</strong> v${d.version_number ?? "?"}</div>
          <div style="color:var(--text-1)">by ${escapeHtml(d.uploaded_by || "unknown")} · acl: ${escapeHtml((d.acl || []).join(", "))}</div>
          <div class="actions">
            <button class="approve">Approve</button>
            <button class="reject">Reject</button>
          </div>
        </div>`
      )
      .join("");

    resultEl.querySelectorAll(".pending-item").forEach((item) => {
      const docId = item.dataset.doc;
      item.querySelector(".approve").addEventListener("click", () => decideDocument(docId, "approve"));
      item.querySelector(".reject").addEventListener("click", () => decideDocument(docId, "reject"));
    });
  } catch (err) {
    resultEl.textContent = `Failed to load: ${err}`;
  }
}

async function decideDocument(docId, action) {
  try {
    const resp = await fetch(`${API_BASE}/documents/${docId}/${action}`, { method: "POST", headers: authHeader() });
    const body = await resp.json();
    if (!resp.ok) {
      alert(`Error: ${body.detail || JSON.stringify(body)}`);
    }
  } catch (err) {
    alert(`Request failed: ${err}`);
  } finally {
    loadPending();
  }
}

document.getElementById("refreshPending").addEventListener("click", loadPending);

// --- Boot -------------------------------------------------------------------
document.getElementById("logoutBtn").addEventListener("click", logout);

function bootApp() {
  resetPipeline();
  addMessage(
    "bot",
    `Welcome to Skylark Air. Ask about refunds, baggage or a disruption code, and watch each step light up on the left.`
  );
}

initAuth().then((loggedIn) => {
  if (loggedIn) bootApp();
  // else: the login gate stays visible, its own button click drives startLogin()
});
