/* Chat page for the Chatbot for Teaching Basic Programming Concepts.
   The page only shows what the teaching engine returns and passes learner
   messages on; all teaching decisions are made by the engine. It talks to
   the engine through window.Backend (static/backend-server.js). The GitHub
   Pages copy in docs/ is frozen at FYP1 and keeps its own older copy of this
   file, so account features here only appear when Backend offers them. */
"use strict";

const LEVEL_TEXT = { beginner: "a complete beginner", some_experience: "someone with some programming experience" };
const QUICK = {
  assess: ["I don't know"],
  teach: ["I don't know", "I don't get it"],
  discuss: ["I don't know", "I don't get it"],      // sessions saved before the lesson had parts
  check: ["I don't know"],
  complete: [],
};
const STATUS = {
  new: { label: "Not started", action: "Start" },
  active: { label: "In progress", action: "Continue" },
  done: { label: "Done", action: "Review" },
};

const $ = (id) => document.getElementById(id);
const ui = { session: null, busy: false, drafts: {}, concepts: [], progress: {}, user: null, accountMode: "login" };

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) node.append(kid instanceof Node ? kid : document.createTextNode(kid));
  return node;
}
const newRequestId = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}${Math.random()}`).replace(/[^a-z0-9]/gi, "").slice(0, 32);
const time = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

/* ---- safe Markdown: paragraphs, lists, **bold**, *italic*, `code`, ```code blocks``` ---- */
function inline(text) {
  const frag = document.createDocumentFragment();
  for (const part of text.split(/(`[^`\n]+`|\*\*[^*\n]+\*\*|\*[^*\n]+\*)/g)) {
    if (!part) continue;
    if (/^`.+`$/.test(part)) frag.append(el("code", { text: part.slice(1, -1) }));
    else if (/^\*\*.+\*\*$/.test(part)) frag.append(el("strong", {}, inline(part.slice(2, -2))));
    else if (/^\*.+\*$/.test(part)) frag.append(el("em", {}, inline(part.slice(1, -1))));
    else frag.append(part);
  }
  return frag;
}
function markdown(text) {
  const frag = document.createDocumentFragment();
  for (const chunk of text.split(/(```[a-zA-Z]*\n[\s\S]*?```)/g)) {
    if (!chunk) continue;
    const code = chunk.match(/^```[a-zA-Z]*\n([\s\S]*?)```$/);
    if (code) { frag.append(el("pre", {}, el("code", { text: code[1].replace(/\n$/, "") }))); continue; }
    for (const block of chunk.split(/\n{2,}/)) {
      const lines = block.trim().split("\n").filter(Boolean);
      if (!lines.length) continue;
      if (lines.every((l) => /^\s*[-*]\s+/.test(l))) {
        frag.append(el("ul", {}, lines.map((l) => el("li", {}, inline(l.replace(/^\s*[-*]\s+/, ""))))));
      } else if (lines.every((l) => /^\s*\d+\.\s+/.test(l))) {
        frag.append(el("ol", {}, lines.map((l) => el("li", {}, inline(l.replace(/^\s*\d+\.\s+/, ""))))));
      } else {
        const p = el("p");
        lines.forEach((l, i) => { if (i) p.append(el("br")); p.append(inline(l)); });
        frag.append(p);
      }
    }
  }
  return frag;
}

/* ---- page address: ?session=<id> in a lesson, nothing on the topic list.
   Each move between them is a browser history entry, so the browser's Back
   button also returns to the topic list. ---- */
function setAddress(sessionId, mode) {
  const url = Backend.basePath + (sessionId ? `?session=${sessionId}` : "");
  if (mode === "none" || location.pathname + location.search === url) return;
  if (mode === "push") history.pushState(null, "", url);
  else history.replaceState(null, "", url);
}

function saveDraft() {
  if (ui.session) ui.drafts[ui.session.id] = $("input").value;
}

/* ---- topic list ---- */
async function loadProgress() {
  const [concepts, sessions] = await Promise.all([Backend.concepts(), Backend.sessions()]);
  ui.concepts = concepts;
  ui.progress = {};
  for (const s of sessions) {            // newest first, so the first one per topic is the latest
    if (!ui.progress[s.concept]) ui.progress[s.concept] = { id: s.id, status: s.stage === "complete" ? "done" : "active" };
  }
}

async function showStart(mode = "push") {
  saveDraft();
  ui.session = null;
  $("chatView").hidden = true;
  $("accountView").hidden = true;
  $("startView").hidden = false;
  $("failed").hidden = true;
  $("siteNote").hidden = !Backend.siteNote;
  $("siteNote").textContent = Backend.siteNote || "";
  $("storageNote").hidden = !Backend.storageNote;
  $("storageNote").textContent = Backend.storageNote || "";
  window.scrollTo(0, 0);
  setAddress(null, mode);
  try {
    await loadProgress();
    $("topicList").replaceChildren(...ui.concepts.map(topicItem));
  } catch (err) {
    $("topicList").replaceChildren(el("li", { class: "topic" }, el("span", { text: err.message })));
  }
}

function topicItem(c) {
  const main = el("div", { class: "topic-main" },
    el("span", { class: "topic-title", text: c.title }),
    el("span", { class: "topic-sub", text: c.subtopics || "" }));
  if (!c.enabled) return el("li", { class: "topic off" }, main, el("span", { class: "chip later", text: "Later phase" }));
  const progress = ui.progress[c.id];
  const status = progress ? progress.status : "new";
  return el("li", { class: `topic ${status}` },
    main,
    el("span", { class: `chip ${status}`, text: STATUS[status].label }),
    el("div", { class: "topic-actions" },
      el("button", { type: "button", onclick: (e) => (progress ? openSession(progress.id) : startTopic(c.id, e.currentTarget)) }, STATUS[status].action),
      progress ? el("button", { type: "button", class: "link", onclick: (e) => startTopic(c.id, e.currentTarget) }, "Start over") : null));
}

async function startTopic(concept, button) {
  if (button) button.disabled = true;
  try {
    render(await Backend.start(concept), "push");
  } catch (err) {
    if (button) {
      button.disabled = false;
      button.textContent = "Try again";
      button.title = err.message;
    }
    if (ui.session) alertFailed(err.message, null);
  }
}

async function openSession(id, mode = "push") {
  try { render(await Backend.state(id), mode); }
  catch (err) { showStart("replace"); }
}

/* ---- lesson view ---- */
function render(data, mode = "replace") {
  const s = data.session;
  const switching = !ui.session || ui.session.id !== s.id;
  if (switching) saveDraft();
  ui.session = s;
  $("startView").hidden = true;
  $("accountView").hidden = true;
  $("chatView").hidden = false;
  $("siteNote").hidden = true;
  renderTutorChip(data);
  $("chatTitle").textContent = s.concept_title;
  setAddress(s.id, mode);
  renderTrack(s);
  renderLevel(s);
  $("messages").replaceChildren(...data.messages.map(renderMessage));
  renderFinish(s);
  renderQuick(s);
  if (switching) {
    $("failed").hidden = true;
    $("input").value = ui.drafts[s.id] || "";
    autosize();
  }
  $("input").placeholder = s.stage === "complete" ? "Ask a question..." : "Type your answer...";
  scrollDown();
}

// Which tutor answers: the fake one (pre-written replies) or a real AI model.
function renderTutorChip(data) {
  const chip = $("fakeChip");
  chip.hidden = false;
  chip.classList.toggle("ai", !data.fake_tutor);
  chip.textContent = data.fake_tutor ? "Fake tutor" : (data.tutor_label || "AI tutor");
  chip.title = data.fake_tutor
    ? "Prototype: replies are pre-written test content, not a real AI model."
    : "Replies come from a real AI model. If it can't be reached, a pre-written reply is used and marked as such.";
}

// Four phases: diagnostic questions, the lesson in parts, check questions, done.
function renderTrack(s) {
  const asked = s.stage === "assess" ? s.questions_asked - 1 : s.questions_total;
  const needed = s.checks_needed || 2;
  const at = { assess: 0, teach: 1, discuss: 1, check: 2, complete: 4 }[s.stage];   // complete: all four filled
  const parts = s.parts_total || 3;
  const partsDone = at > 1 ? parts : at === 1 ? (s.part || parts) - 1 : 0;
  const dots = (n, filled) => Array.from({ length: n }, (_, i) => el("span", { class: i < filled ? "filled" : "" }));
  const phase = (i, label, line) => el("div", { class: `phase ${i < at ? "done" : i === at ? "now" : ""}${line ? " dots" : ""}` },
    el("div", { class: "bar-line" }, line || []), el("span", { text: label }));
  $("track").replaceChildren(
    phase(0, s.stage === "assess" ? `Questions (${Math.min(asked + 1, s.questions_total)} of ${s.questions_total})` : "Questions",
      dots(s.questions_total, asked)),
    phase(1, at === 1 ? `Lesson (${Math.min(partsDone + 1, parts)} of ${parts})` : "Lesson", dots(parts, partsDone)),
    phase(2, s.stage === "check" ? `Check (${s.checks_correct} of ${needed})` : "Check", dots(needed, Math.min(s.checks_correct || 0, needed))),
    phase(3, "Done"),
  );
}

function renderLevel(s) {
  const note = $("levelNote");
  note.hidden = !s.level;
  if (s.level) {
    note.replaceChildren(el("strong", { text: `Explaining for ${LEVEL_TEXT[s.level]}. ` }), s.level_reason || "");
    note.title = `Why: ${s.level_reason || ""}`;
  }
}

function renderMessage(m) {
  const body = el("div", { class: "body" });
  if (m.role === "learner") body.textContent = m.content;
  else body.append(markdown(m.content));
  const kind = m.task === "check_correct" ? " right" : m.task === "check_wrong" ? " wrong" : "";
  return el("div", { class: `msg ${m.role}${kind}` }, body, m.role === "app" ? null : el("span", { class: "stamp", text: time(m.created_at) }));
}

/* ---- end of a lesson: what to do next ---- */
function nextTopic(current) {
  const enabled = ui.concepts.filter((c) => c.enabled);
  const start = enabled.findIndex((c) => c.id === current);
  for (let i = 1; i < enabled.length; i++) {
    const c = enabled[(start + i) % enabled.length];
    if (!ui.progress[c.id] || ui.progress[c.id].status !== "done") return c;
  }
  return null;
}

async function renderFinish(s) {
  const card = $("finishCard");
  card.hidden = true;
  if (s.stage !== "complete") return;
  if (!ui.concepts.length) { try { await loadProgress(); } catch { /* the buttons still work without it */ } }
  if (!ui.session || ui.session.id !== s.id || ui.busy) return;
  ui.progress[s.concept] = { id: s.id, status: "done" };
  const next = nextTopic(s.concept);
  const review = s.checks_asked > 0 && s.checks_correct < (s.checks_needed || 1);
  card.replaceChildren(
    el("h2", { text: review ? "Lesson finished" : "Lesson complete" }),
    el("p", { text: review
      ? `Some parts of ${s.concept_title} were still tricky. It's worth trying it again later with "Start over". You can still ask questions below.`
      : `You've finished ${s.concept_title}. You can still ask questions below, or move on.` }),
    el("div", { class: "finish-actions" },
      next ? el("button", { type: "button", onclick: (e) => goToTopic(next.id, e.currentTarget) }, `Next topic: ${next.title}`) : null,
      el("button", { type: "button", class: next ? "secondary" : "", onclick: () => showStart() }, "Back to all topics")));
  card.hidden = false;
}

function goToTopic(id, button) {
  const progress = ui.progress[id];
  if (progress) openSession(progress.id);
  else startTopic(id, button);
}

function renderQuick(s) {
  $("quick").replaceChildren(...(QUICK[s.stage] || []).map((text) =>
    el("button", { type: "button", onclick: () => send(text) }, text)));
  setBusy(ui.busy);
}

function scrollDown() {
  requestAnimationFrame(() => window.scrollTo({ top: document.body.scrollHeight, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }));
}

/* ---- sending: the text stays in the box until the engine confirms ---- */
function setBusy(busy) {
  ui.busy = busy;
  $("sendBtn").disabled = busy;
  document.querySelectorAll("#quick button").forEach((b) => { b.disabled = busy; });
}

async function send(text, retry) {
  text = (text || "").trim();
  if (!text || ui.busy || !ui.session) return;
  const request = retry || { text, id: newRequestId(), session: ui.session.id };
  $("failed").hidden = true;
  $("finishCard").hidden = true;
  setBusy(true);
  const bubble = el("div", { class: "msg learner" }, el("div", { class: "body", text: request.text }));
  const typing = el("div", { class: "msg tutor" }, el("div", { class: "typing", "aria-label": "Tutor is typing" }, el("span"), el("span"), el("span")));
  $("messages").append(bubble, typing);
  scrollDown();
  const stillHere = () => ui.session && ui.session.id === request.session;
  let data = null;
  try {
    data = await Backend.send(request.session, request.text, request.id);
  } catch (err) {
    bubble.remove();
    typing.remove();
    setBusy(false);
    if (!stillHere()) return;
    if (!$("input").value.trim()) { $("input").value = request.text; autosize(); }
    alertFailed(err.message, err.retryable ? () => send(request.text, request) : null);
    renderFinish(ui.session);
    return;
  }
  setBusy(false);
  if (stillHere()) {
    if ($("input").value.trim() === request.text) { $("input").value = ""; autosize(); }
    render(data);
  } else if ((ui.drafts[request.session] || "").trim() === request.text) {
    ui.drafts[request.session] = "";   // they left while it was sending; the message was saved anyway
  }
}

function alertFailed(message, retry) {
  $("failedText").textContent = message;
  $("retryBtn").hidden = !retry;
  $("retryBtn").onclick = retry;
  $("failed").hidden = false;
}

function autosize() {
  const box = $("input");
  box.style.height = "auto";
  box.style.height = Math.min(box.scrollHeight, 160) + "px";
}

/* ---- wiring ---- */
$("input").addEventListener("input", autosize);
$("input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("composer").requestSubmit(); }
});
$("composer").addEventListener("submit", (e) => { e.preventDefault(); send($("input").value); });
/* ---- accounts (FYP2): log in, create an account, log out ----
   Logging in is optional. Without an account, lessons are kept for this
   browser only; logging in or registering moves them into the account. */
const ACCOUNT_TEXT = {
  login: { title: "Log in", lead: "Log in to see your lessons on any device.", submit: "Log in",
           switchText: "No account yet?", switchBtn: "Create one", autocomplete: "current-password" },
  register: { title: "Create an account", lead: "An account keeps your progress, so you can continue on any device.",
              submit: "Create account", switchText: "Already have an account?", switchBtn: "Log in", autocomplete: "new-password" },
};

function renderAccount() {
  const available = typeof Backend.me === "function";
  $("accountBtn").hidden = !available;
  $("accountBtn").textContent = ui.user ? "Log out" : "Log in";
  $("accountEmail").hidden = !ui.user;
  $("accountEmail").textContent = ui.user || "";
  $("accountNote").hidden = !available || !!ui.user;
}

async function refreshAccount() {
  if (typeof Backend.me !== "function") return renderAccount();
  try { ui.user = (await Backend.me()).email; } catch { ui.user = null; }
  renderAccount();
}

function setAccountMode(mode) {
  const t = ACCOUNT_TEXT[mode];
  ui.accountMode = mode;
  $("accountTitle").textContent = t.title;
  $("accountLead").textContent = t.lead;
  $("accountSubmit").textContent = t.submit;
  $("switchText").textContent = t.switchText;
  $("switchBtn").textContent = t.switchBtn;
  $("password").autocomplete = t.autocomplete;
  $("passwordHint").hidden = mode !== "register";
  $("accountError").hidden = true;
}

function showAccount(mode = "login", nav = "push") {
  saveDraft();
  ui.session = null;
  $("chatView").hidden = true;
  $("startView").hidden = true;
  $("failed").hidden = true;
  $("accountView").hidden = false;
  setAccountMode(mode);
  const url = Backend.basePath + "?account";
  if (nav === "push" && location.pathname + location.search !== url) history.pushState(null, "", url);
  else if (nav === "replace") history.replaceState(null, "", url);
  window.scrollTo(0, 0);
  $("email").focus();
}

async function submitAccount(e) {
  e.preventDefault();
  const email = $("email").value.trim();
  const password = $("password").value;
  const button = $("accountSubmit");
  button.disabled = true;
  $("accountError").hidden = true;
  try {
    const result = await Backend[ui.accountMode](email, password);
    ui.user = result.email;
    $("password").value = "";
    renderAccount();
    showStart("replace");
  } catch (err) {
    $("accountError").textContent = err.message;
    $("accountError").hidden = false;
  } finally {
    button.disabled = false;
  }
}

async function accountButton() {
  if (!ui.user) return showAccount("login");
  try {
    await Backend.logout();
  } catch (err) {
    return alert(err.message);
  }
  ui.user = null;
  renderAccount();
  showStart();
}

$("accountBtn").addEventListener("click", accountButton);
$("accountNoteBtn").addEventListener("click", () => showAccount("register"));
$("switchBtn").addEventListener("click", () => setAccountMode(ui.accountMode === "login" ? "register" : "login"));
$("guestBtn").addEventListener("click", () => showStart());
$("accountForm").addEventListener("submit", submitAccount);

// Leaving a lesson is always safe: progress is saved, and unsent text is kept for when you come back.
$("homeBtn").addEventListener("click", () => showStart());
$("backBtn").addEventListener("click", () => showStart());

function route(nav) {
  const params = new URLSearchParams(location.search);
  if (params.has("account") && typeof Backend.me === "function") return showAccount(ui.accountMode, "none");
  const id = params.get("session");
  if (id) openSession(id, nav); else showStart(nav);
}
window.addEventListener("popstate", () => route("none"));

refreshAccount().then(() => route("replace"));
