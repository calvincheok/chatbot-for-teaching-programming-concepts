/* The conversational teaching engine (proposal Objective 1, Section 4.2).
   Browser version of teaching/engine.py, so it can run on GitHub Pages.
   Settings and texts (number of questions, checks needed, messages) come
   from content.js, generated from the Python code.

   The app, not the model, controls the order of teaching:
     assess    ask diagnostic questions one at a time (3). Questions 2 and 3
               depend on the answer to question 1: everyday questions for
               someone who has never coded, code questions for someone who has.
               -> the model classifies the learner's level from the answers
     teach     teach the lesson in parts (3 per topic), at that level. Each part
               ends with a small question. One model call per learner message:
                 answered -> feedback, then the next part (after the last: check)
                 confused -> this part again, explained a different way
                 question -> answer it, then the small question again
                 unclear  -> invite them to try the small question
     check     check questions about what was taught, one at a time. A wrong
               answer gets a targeted re-explanation and another question.
               Beginners need 2 correct answers, some experience needs 1.
               After 4 questions the lesson ends anyway, marked for review.
     complete  the lesson is finished; they can still ask questions

   Each turn builds a structured system prompt (prompts.js) and sends it with
   the recent conversation to the provider. JSON replies are checked before use.
   If anything fails, nothing is saved and the learner can send again. */
"use strict";
var PyTutor = window.PyTutor || (window.PyTutor = {});

PyTutor.ProviderError = class ProviderError extends Error {};
PyTutor.EngineError = class EngineError extends Error {
  constructor(message, retryable) { super(message); this.retryable = !!retryable; }
};

PyTutor.createEngine = function (provider, storage) {
  const { prompts, CONCEPTS, ProviderError, EngineError } = PyTutor;
  const E = PyTutor.ENGINE;

  const now = () => new Date().toISOString();
  const newId = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}${Math.random()}`).replace(/[^a-z0-9]/gi, "").slice(0, 32);

  // `required` maps each field to a list of allowed values or a typeof name ("string", "boolean").
  function parseJsonReply(text, required) {
    const cleaned = String(text).trim().replace(/^```(?:json)?\s*|\s*```$/g, "");
    let data;
    try { data = JSON.parse(cleaned); } catch { throw new ProviderError("The tutor's reply was not in the expected format."); }
    if (!data || typeof data !== "object" || Array.isArray(data)) throw new ProviderError("The tutor's reply was not in the expected format.");
    for (const [field, rule] of Object.entries(required)) {
      const value = data[field];
      if (Array.isArray(rule)) {
        if (!rule.includes(value)) throw new ProviderError(`The tutor's reply had an invalid '${field}'.`);
      } else if (typeof value !== rule || (rule === "string" && !value.trim())) {
        throw new ProviderError(`The tutor's reply was missing '${field}'.`);
      }
    }
    return data;
  }

  function checkText(text) {
    if (typeof text !== "string" || !text.trim()) throw new ProviderError("The tutor returned an empty reply.");
    if (text.length > 4000) throw new ProviderError("The tutor's reply was too long.");
    return text.trim();
  }

  // A reply check for JSON tasks. A "reply" field shown to the learner is checked like plain text.
  function jsonReply(required) {
    return (text) => {
      const data = parseJsonReply(text, required);
      if ("reply" in required) data.reply = checkText(data.reply);
      return data;
    };
  }

  // One provider call: build the prompt, call, check the reply, log the call on the session.
  // `validate` checks the reply and returns what the engine uses. A reply that fails the
  // check is logged as a failed call, with the reason in `error`.
  async function ask(session, task, concept, history, fields, validate = checkText) {
    const system = prompts.systemPrompt(task, concept, fields);
    const started = performance.now();
    const log = { task, provider: provider.name, model: provider.model || null, ok: true, error: null, created_at: now() };
    try {
      let text;
      try {
        text = await provider.generate(task, system, history);
      } catch (err) {
        log.ok = false;
        log.error = String((err && err.message) || err);
        throw new EngineError(`The tutor couldn't reply (${log.error}). Your message is kept, so you can send it again.`, true);
      }
      try {
        return validate(text);
      } catch (err) {
        if (!(err instanceof ProviderError)) throw err;
        log.ok = false;
        log.error = `Reply rejected: ${err.message}`;
        throw new EngineError(`${err.message} Please send your message again.`, true);
      }
    } finally {
      log.duration_ms = Math.round(performance.now() - started);
      session._pendingCalls.push(log);
    }
  }

  // The check questions already asked in this lesson, for the check_question prompt.
  function askedChecks(s) {
    return s.messages.filter((m) => m.task === "check_question").map((m) => `- ${m.content.trim()}`).join("\n") || "none yet";
  }

  function historyOf(session) {
    return session.messages.filter((m) => m.role !== "app").slice(-E.HISTORY_LIMIT)
      .map((m) => ({ role: m.role === "learner" ? "user" : "assistant", content: m.content }));
  }

  // Work on a copy; only a fully successful turn is saved.
  function draft(session) {
    const copy = JSON.parse(JSON.stringify(session));
    copy.checks_asked = copy.checks_asked || 0;       // sessions saved before checks existed
    copy.checks_correct = copy.checks_correct || 0;
    copy._pendingCalls = [];
    return copy;
  }
  function add(s, role, content, task) { s.messages.push({ id: s.messages.length + 1, role, content, task: task || null, created_at: now() }); }
  function event(s, kind, detail) { s.events.push({ kind, detail: detail || {}, created_at: now() }); }
  function commit(s) {
    s.llm_calls.push(...s._pendingCalls);
    delete s._pendingCalls;
    s.updated_at = now();
    storage.save(s);
  }
  function logFailure(s) {
    // Failed calls are still recorded for usage measurement; the turn itself is not saved.
    const stored = storage.get(s.id);
    if (stored && s._pendingCalls.length) { stored.llm_calls.push(...s._pendingCalls); storage.save(stored); }
  }

  function load(id) {
    const s = storage.get(id);
    if (!s || !CONCEPTS[s.concept]) throw new EngineError("That session was not found in this browser.", false);
    return s;
  }

  // ---- public actions -------------------------------------------------
  async function start(conceptId) {
    const concept = CONCEPTS[conceptId];
    if (!concept || !concept.enabled) throw new EngineError("That topic isn't available yet.", false);
    const ts = now();
    const s = draft({
      id: newId(), concept: conceptId, stage: "assess", level: null, level_reason: null, gaps: [],
      questions_asked: 1, reexplains: 0, part: 0, checks_asked: 0, checks_correct: 0,
      created_at: ts, updated_at: ts, messages: [], events: [], llm_calls: [],
    });
    const welcome = E.WELCOME.replace("{title}", concept.title);
    const first = await ask(s, "diagnostic_question", concept, [{ role: "assistant", content: welcome }],
      { number: 1, total: E.DIAGNOSTIC_QUESTIONS, focus: prompts.diagnosticFocus(concept, 1) });
    add(s, "tutor", welcome, "welcome");
    add(s, "tutor", first, "diagnostic_question");
    event(s, "session_started", { concept: conceptId });
    commit(s);
    return state(s.id);
  }

  async function send(sessionId, text) {
    text = (text || "").trim();
    if (!text) throw new EngineError("Type a message first.", false);
    if (text.length > E.MAX_MESSAGE_LENGTH) throw new EngineError(`Please keep messages under ${E.MAX_MESSAGE_LENGTH} characters.`, false);
    const s = draft(load(sessionId));
    const concept = CONCEPTS[s.concept];
    const history = historyOf(s).concat([{ role: "user", content: text }]);
    try {
      if (s.stage === "assess") await assessTurn(s, concept, history, text);
      else if (s.stage === "check") await checkTurn(s, concept, history, text);
      else if (s.stage === "complete") await questionTurn(s, concept, history, text);
      else await teachTurn(s, concept, history, text);   // "teach", or "discuss" in sessions saved before parts existed
    } catch (err) {
      logFailure(s);
      throw err;
    }
    commit(s);
    return state(s.id);
  }

  // ---- assess: diagnostic questions, then level -------------------------
  async function assessTurn(s, concept, history, text) {
    const asked = s.questions_asked;
    if (asked < E.DIAGNOSTIC_QUESTIONS) {
      const question = await ask(s, "diagnostic_question", concept, history, {
        number: asked + 1, total: E.DIAGNOSTIC_QUESTIONS, focus: prompts.diagnosticFocus(concept, asked + 1),
      });
      add(s, "learner", text);
      add(s, "tutor", question, "diagnostic_question");
      s.questions_asked = asked + 1;
      return;
    }
    // All diagnostic questions answered: classify, then teach part 1 at that level.
    const result = await ask(s, "classify_level", concept, history, {},
      jsonReply({ level: Object.keys(prompts.LEVELS), reason: "string" }));
    const gaps = Array.isArray(result.gaps) ? result.gaps.filter((g) => typeof g === "string").slice(0, 5) : [];
    const level = result.level;
    const lesson = await ask(s, "teach_part", concept, history, {
      level_description: prompts.LEVELS[level], strategy: prompts.STRATEGIES[level], gaps: gaps.join(", ") || "nothing specific",
      parts_total: concept.parts.length, parts_list: prompts.partsList(concept), part_topic: concept.parts[0],
    });
    add(s, "learner", text);
    add(s, "app", `Thanks! I'll teach this for ${prompts.LEVELS[level]}, in ${concept.parts.length} short parts.`, "level_chosen");
    add(s, "tutor", lesson, "teach_part");
    Object.assign(s, { stage: "teach", part: 1, level, level_reason: result.reason, gaps });
    event(s, "level_chosen", { level, reason: result.reason, gaps });
  }

  // ---- teach: the lesson in parts, one model call per learner message ------
  async function teachTurn(s, concept, history, text) {
    const level = s.level;
    const total = concept.parts.length;
    const part = Math.min(s.part || total, total);   // older "discuss" sessions continue at the last part
    const isLast = part >= total;
    const result = await ask(s, "teach_turn", concept, history, {
      part, parts_total: total, part_topic: concept.parts[part - 1],
      next_part: isLast ? "none: this was the last part" : `part ${part + 1}: ${concept.parts[part]}`,
      level_description: prompts.LEVELS[level], strategy: prompts.STRATEGIES[level], attempt: s.reexplains + 1,
    }, jsonReply({ intent: ["answered", "confused", "question", "unclear"], reply: "string" }));
    const reply = result.reply;
    let checkQuestion = null;
    if (result.intent === "answered" && isLast) {
      checkQuestion = await askCheck(s, concept, level, 1, history.concat([{ role: "assistant", content: reply }]));
    }
    add(s, "learner", text);
    add(s, "tutor", reply, `teach:${result.intent}`);
    if (result.intent === "confused") {
      s.reexplains += 1;
      event(s, "reexplained", { part, attempt: s.reexplains });
    } else if (result.intent === "answered" && !isLast) {
      s.part = part + 1;
      event(s, "part_done", { part });
    } else if (checkQuestion) {
      add(s, "app", "Quick check before we finish.", "check_start");
      add(s, "tutor", checkQuestion, "check_question");
      Object.assign(s, { stage: "check", part: total, checks_asked: 1 });
      event(s, "part_done", { part });
    }
  }

  async function askCheck(s, concept, level, number, history) {
    return ask(s, "check_question", concept, history, {
      level_description: prompts.LEVELS[level], number,
      parts_list: prompts.partsList(concept), check_difficulty: prompts.CHECK_DIFFICULTY[level],
      asked_checks: askedChecks(s),
    });
  }

  // ---- complete: questions are still welcome ------------------------------
  async function questionTurn(s, concept, history, text) {
    const reply = await ask(s, "answer_question", concept, history, { level_description: prompts.LEVELS[s.level] });
    add(s, "learner", text);
    add(s, "tutor", reply, "answer_question");
  }

  // ---- check: short questions to confirm understanding --------------------
  async function checkTurn(s, concept, history, text) {
    const level = s.level;
    const number = s.checks_asked;
    const result = await ask(s, "grade_check", concept, history, { level_description: prompts.LEVELS[level] },
      jsonReply({ correct: "boolean", reply: "string" }));
    const feedback = result.reply;
    const totalCorrect = s.checks_correct + (result.correct ? 1 : 0);
    const passed = totalCorrect >= E.CHECKS_NEEDED[level];
    const finished = passed || number >= E.MAX_CHECKS;
    let nextQuestion = null;
    if (!finished) {
      nextQuestion = await askCheck(s, concept, level, number + 1, history.concat([{ role: "assistant", content: feedback }]));
    }
    add(s, "learner", text);
    add(s, "tutor", feedback, result.correct ? "check_correct" : "check_wrong");
    s.checks_correct = totalCorrect;
    event(s, "check_answered", { number, correct: result.correct });
    if (nextQuestion) {
      add(s, "tutor", nextQuestion, "check_question");
      s.checks_asked += 1;
    } else {
      s.stage = "complete";
      add(s, "app", passed ? E.COMPLETE_PASSED : E.COMPLETE_REVIEW, "complete");
      event(s, "completed", { passed, checks_asked: number, checks_correct: totalCorrect });
    }
  }

  // ---- reading (same shape as the Flask API) ------------------------------
  function state(sessionId) {
    const s = load(sessionId);
    return {
      session: {
        id: s.id, concept: s.concept, concept_title: CONCEPTS[s.concept].title, stage: s.stage, level: s.level,
        level_reason: s.level_reason, gaps: s.gaps, questions_asked: s.questions_asked, questions_total: E.DIAGNOSTIC_QUESTIONS,
        reexplains: s.reexplains,
        part: s.part || (s.level ? CONCEPTS[s.concept].parts.length : 0), parts_total: CONCEPTS[s.concept].parts.length,
        checks_asked: s.checks_asked || 0, checks_correct: s.checks_correct || 0,
        checks_needed: s.level ? E.CHECKS_NEEDED[s.level] : null, checks_max: E.MAX_CHECKS,
        created_at: s.created_at, updated_at: s.updated_at,
      },
      messages: s.messages.map((m) => ({ ...m })),
      fake_tutor: !!provider.isFake,
      tutor_label: provider.label || provider.name,
    };
  }

  function sessions() {
    return storage.all()
      .filter((s) => CONCEPTS[s.concept])
      .sort((a, b) => (a.updated_at < b.updated_at ? 1 : -1))
      .map((s) => ({ id: s.id, concept: s.concept, concept_title: CONCEPTS[s.concept].title, stage: s.stage, level: s.level, created_at: s.created_at, updated_at: s.updated_at }));
  }

  function concepts() {
    return Object.entries(CONCEPTS).map(([id, c]) => ({ id, title: c.title, subtopics: c.subtopics, enabled: c.enabled }));
  }

  return { start, send, state, sessions, concepts, parseJsonReply };
};
