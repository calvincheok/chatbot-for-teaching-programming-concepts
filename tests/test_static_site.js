/* Tests for the GitHub Pages version (docs/js), the same checks as test_engine.py.
   Run: node tests/test_static_site.js   (Node 18 or newer, no packages needed) */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const assert = require("assert/strict");

const DOCS = path.join(__dirname, "..", "docs", "js");
const FILES = ["content.js", "prompts.js", "fake-provider.js", "storage.js", "engine.js"];

// A fresh "browser" for each test: its own window and localStorage.
function browser() {
  const store = new Map();
  const ctx = {
    console, setTimeout, crypto: globalThis.crypto, performance: globalThis.performance,
    localStorage: {
      getItem: (k) => (store.has(k) ? store.get(k) : null),
      setItem: (k, v) => store.set(k, String(v)),
    },
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  for (const f of FILES) vm.runInContext(fs.readFileSync(path.join(DOCS, f), "utf8"), ctx, { filename: f });
  const provider = new ctx.PyTutor.FakeProvider({ delayMs: 0 });
  const engine = ctx.PyTutor.createEngine(provider, ctx.PyTutor.storage);
  return { P: ctx.PyTutor, provider, engine, store };
}

async function session(topic = "variables") {
  const b = browser();
  const first = await b.engine.start(topic);
  b.sid = first.session.id;
  b.say = (text) => b.engine.send(b.sid, text);
  b.first = first;
  return b;
}
async function beginner(topic = "variables") {
  const b = await session(topic);
  await b.say("No, never");
  await b.say("I don't know");
  b.last = await b.say("not sure");
  return b;
}
async function experienced() {
  const b = await session();
  await b.say("Yes, I did a Java course");
  await b.say("25");
  b.last = await b.say('3.5 is a float, "7" is a string and True is a bool');
  return b;
}
async function finishParts(b, answers = ["7", "float", "5"]) {
  let s;
  for (const a of answers) s = await b.say(a);
  return s;
}
const lastMsg = (state, back = 1) => state.messages[state.messages.length - back];

const tests = {
  // ---- assessing ----
  async "starts with welcome and first diagnostic question"() {
    const { first } = await session();
    assert.equal(first.messages.map((m) => m.task).join(","), "welcome,diagnostic_question");
    assert.equal(first.session.stage, "assess");
  },
  async "asks three questions one at a time before teaching"() {
    const b = await session();
    let s = await b.say("No, never");
    assert.equal(lastMsg(s).task, "diagnostic_question");
    s = await b.say("a box?");
    assert.equal(s.session.questions_asked, 3);
    assert.equal(s.session.stage, "assess");
    assert.ok(!s.messages.some((m) => m.task === "teach_part"));
  },
  async "new learner gets everyday diagnostic questions"() {
    const b = await session();
    const s = await b.say("No, never coded");
    assert.match(lastMsg(s).content, /game remembers your score/);
    assert.doesNotMatch(lastMsg(s).content, /```/);
  },
  async "experienced learner gets code diagnostic questions"() {
    const b = await session();
    let s = await b.say("Yes, some Python at school");
    assert.match(lastMsg(s).content, /```python/);
    s = await b.say("25");
    assert.match(lastMsg(s).content, /`3\.5`/);
  },
  async "level decision is recorded"() {
    const { last } = await beginner();
    assert.ok(last.session.level_reason);
    assert.ok(last.session.gaps.includes("what a variable is"));
  },
  // ---- teaching in parts ----
  async "beginner starts part one with an analogy"() {
    const { last } = await beginner();
    const s = last.session;
    assert.equal([s.level, s.stage, s.part, s.parts_total].join(","), "beginner,teach,1,3");
    assert.equal(lastMsg(last).task, "teach_part");
    assert.match(lastMsg(last).content, /labelled box/);
    assert.match(lastMsg(last).content, /Your turn/);
  },
  async "experienced learner gets technical teaching"() {
    const { last } = await experienced();
    assert.equal(last.session.level, "some_experience");
    assert.match(lastMsg(last).content, /binds a name to a value/);
  },
  async "answering gives feedback then the next part"() {
    const b = await beginner();
    const s = await b.say("7");
    assert.equal(lastMsg(s).task, "teach:answered");
    assert.ok(lastMsg(s).content.startsWith("Exactly, `7`"));
    assert.match(lastMsg(s).content, /Part 2/);
    assert.equal(s.session.part, 2);
  },
  async "wrong or don't-know answer is explained and lesson continues"() {
    const b = await beginner();
    const s = await b.say("I don't know");
    assert.ok(lastMsg(s).content.startsWith("It prints `7`"));
    assert.equal(s.session.part, 2);
  },
  async "confused learner gets this part again differently"() {
    const b = await beginner();
    const s = await b.say("I don't understand");
    assert.equal(lastMsg(s).task, "teach:confused");
    assert.notEqual(lastMsg(s).content, lastMsg(b.last).content);
    assert.match(lastMsg(s).content, /Another way/);
    assert.equal(`${s.session.part},${s.session.reexplains}`, "1,1");
  },
  async "confusion phrasings are recognised"() {
    for (const text of ["I don't really get it", "it doesn't make sense", "I'm confused", "不懂"]) {
      const b = await beginner();
      assert.equal(lastMsg(await b.say(text)).task, "teach:confused", text);
    }
  },
  async "question is answered and small question repeated"() {
    const b = await beginner();
    const s = await b.say("What is a float?");
    assert.equal(lastMsg(s).task, "teach:question");
    assert.match(lastMsg(s).content, /decimal point/);
    assert.match(lastMsg(s).content, /coins = 7/);
    assert.equal(s.session.part, 1);
  },
  async "just agreeing asks them to try the question"() {
    const b = await beginner();
    const s = await b.say("ok");
    assert.equal(lastMsg(s).task, "teach:unclear");
    assert.equal(s.session.part, 1);
  },
  async "after the last part comes a summary and a check question"() {
    const b = await beginner();
    const s = await finishParts(b);
    assert.match(lastMsg(s, 3).content, /whole lesson/);
    assert.equal(lastMsg(s, 2).task, "check_start");
    assert.equal(lastMsg(s).task, "check_question");
    assert.equal(`${s.session.stage},${s.session.checks_asked}`, "check,1");
  },
  async "older discuss sessions continue at the last part"() {
    const b = await beginner();
    const saved = JSON.parse(b.store.get("pytutor.sessions.v1"));
    Object.assign(saved[b.sid], { stage: "discuss" });
    delete saved[b.sid].part;
    delete saved[b.sid].checks_asked;
    delete saved[b.sid].checks_correct;
    b.store.set("pytutor.sessions.v1", JSON.stringify(saved));
    const s = await b.say("5");
    assert.equal(s.session.stage, "check");
  },
  // ---- checking ----
  async "beginner needs two correct checks"() {
    const b = await beginner();
    await finishParts(b);
    let s = await b.say("it's a string");
    assert.equal(s.session.stage, "check");
    assert.equal(s.messages.slice(-2).map((m) => m.task).join(","), "check_correct,check_question");
    s = await b.say("8");
    assert.equal(s.session.stage, "complete");
    assert.equal(lastMsg(s).content, b.P.ENGINE.COMPLETE_PASSED);
  },
  async "experienced learner needs one correct check"() {
    const b = await experienced();
    await finishParts(b, ["5", "int", "44"]);
    const s = await b.say("str");
    assert.equal(s.session.checks_needed, 1);
    assert.equal(s.session.stage, "complete");
  },
  async "wrong check answer is explained then asked again"() {
    const b = await beginner();
    await finishParts(b);
    const s = await b.say("an int");
    assert.equal(s.session.stage, "check");
    assert.equal(lastMsg(s, 2).task, "check_wrong");
    assert.match(lastMsg(s, 2).content, /quotes/);
    assert.equal(lastMsg(s).task, "check_question");
  },
  async "lesson ends after max checks, marked for review"() {
    const b = await beginner();
    await finishParts(b);
    let s;
    for (let i = 0; i < b.P.ENGINE.MAX_CHECKS; i++) s = await b.say("I don't know");
    assert.equal(s.session.stage, "complete");
    assert.equal(lastMsg(s).content, b.P.ENGINE.COMPLETE_REVIEW);
  },
  async "questions are still answered after the lesson"() {
    const b = await beginner();
    await finishParts(b);
    await b.say("str");
    await b.say("8");
    const s = await b.say("What is a bool?");
    assert.equal(lastMsg(s).task, "answer_question");
    assert.match(lastMsg(s).content, /True/);
  },
  async "number answers are matched exactly"() {
    const b = await beginner("operators");
    await finishParts(b, ["1", "False", "True"]);
    const s = await b.say("3.33");
    assert.equal(lastMsg(s, 2).task, "check_wrong");
  },
  // ---- the other topics ----
  async "operators topic full lesson"() {
    const b = await beginner("operators");
    assert.match(lastMsg(b.last).content, /calculator/);
    let s = await b.say("What is the difference between = and ==?");
    assert.match(lastMsg(s).content, /compares/);
    await finishParts(b, ["1", "False", "True"]);
    await b.say("3");
    s = await b.say("2");
    assert.equal(s.session.stage, "complete");
  },
  async "control flow topic full lesson"() {
    const b = await session("control_flow");
    await b.say("Yes, Python at school");
    await b.say("Pass");
    let s = await b.say("4 times: 1, 2, 3, 4");
    assert.equal(s.session.level, "some_experience");
    assert.match(lastMsg(s).content, /indentation/);
    await finishParts(b, ["pass", "1, 5, 9", "3"]);
    s = await b.say("big");
    assert.equal(lastMsg(s, 2).task, "check_wrong");
    s = await b.say("4 times");
    assert.equal(s.session.stage, "complete");
  },
  async "disabled topic refused"() {
    const b = browser();
    await assert.rejects(b.engine.start("oop"), (e) => e instanceof b.P.EngineError && !e.retryable);
  },
  async "provider failure saves nothing and resend works"() {
    const b = await session();
    await b.say("No, never");
    const before = b.engine.state(b.sid).messages.length;
    b.provider.failTasks = new Set(["diagnostic_question"]);
    await assert.rejects(b.say("I don't know"), (e) => e.retryable === true);
    assert.equal(b.engine.state(b.sid).messages.length, before);
    b.provider.failTasks = new Set();
    const s = await b.say("I don't know");
    assert.equal(s.messages.length, before + 2);
  },
  async "broken JSON from the model is rejected"() {
    const b = await session();
    await b.say("No");
    await b.say("no idea");
    b.provider.brokenJsonTasks = new Set(["classify_level"]);
    await assert.rejects(b.say("not sure"), (e) => /format/.test(e.message) && e.retryable);
    assert.equal(b.engine.state(b.sid).session.stage, "assess");
  },
  async "empty and too long messages are refused"() {
    const b = await session();
    await assert.rejects(b.say("   "), /Type a message/);
    await assert.rejects(b.say("x".repeat(1001)), /under 1000/);
  },
  async "sessions are saved in the browser and listed"() {
    const b = await beginner();
    const saved = JSON.parse(b.store.get("pytutor.sessions.v1"));
    assert.ok(saved[b.sid]);
    assert.equal(b.engine.sessions()[0].id, b.sid);
    assert.ok(saved[b.sid].llm_calls.length >= 5);   // every tutor call is logged
  },
  async "sessions from another browser are not visible"() {
    const b = await session();
    const other = browser();
    assert.throws(() => other.engine.state(b.sid), /not found/);
  },
  async "level decision is recorded"() {
    const { last } = await beginner();
    assert.ok(last.session.level_reason);
    assert.ok(last.session.gaps.includes("what a variable is"));
  },
  async "every task prompt includes the tutor rules"() {
    const { P } = browser();
    const fields = { number: 1, total: 3, focus: "x", level_description: "y", strategy: "z", gaps: "g", attempt: 1,
      part: 1, parts_total: 3, part_topic: "p", parts_list: "l", next_part: "n", check_difficulty: "c" };
    for (const task of ["teach_part", "teach_turn", "check_question", "grade_check", "answer_question"]) assert.ok(P.prompts.TASKS[task], task);
    for (const task of Object.keys(P.prompts.TASKS)) {
      const text = P.prompts.systemPrompt(task, P.CONCEPTS.variables, fields);
      assert.match(text, /Act as a teacher/);
      assert.match(text, /Never greet them/);
      assert.match(text, /Variables and Data Types/);
      assert.doesNotMatch(text, /\{(number|total|focus|level_description|strategy|gaps|attempt|part|parts_total|part_topic|parts_list|next_part|check_difficulty)\}/);
    }
  },
  async "browser prompts match the Python prompts exactly"() {
    const { P } = browser();
    const expected = JSON.parse(fs.readFileSync(path.join(__dirname, "prompt_samples.json"), "utf8"));
    for (const sample of expected) {
      const concept = P.CONCEPTS[sample.concept];
      const actual = sample.focus ? P.prompts.diagnosticFocus(concept, sample.focus)
        : sample.parts_list ? P.prompts.partsList(concept)
        : P.prompts.systemPrompt(sample.task, concept, sample.fields);
      assert.equal(actual, sample.prompt, sample.task || `focus ${sample.focus}` || "parts list");
    }
  },
  async "JSON parser"() {
    const { P, engine } = browser();
    assert.equal(engine.parseJsonReply('```json\n{"level": "beginner", "reason": "r"}\n```', { level: ["beginner"], reason: "string" }).level, "beginner");
    assert.throws(() => engine.parseJsonReply('{"level": "expert", "reason": "r"}', { level: ["beginner"], reason: "string" }), P.ProviderError);
    assert.throws(() => engine.parseJsonReply("not json", { level: ["beginner"] }), P.ProviderError);
    assert.throws(() => engine.parseJsonReply('{"correct": "yes", "reply": "r"}', { correct: "boolean", reply: "string" }), P.ProviderError);
  },
};

(async () => {
  let failed = 0;
  for (const [name, fn] of Object.entries(tests)) {
    try { await fn(); console.log(`ok    ${name}`); }
    catch (err) { failed++; console.log(`FAIL  ${name}\n      ${err.message}`); }
  }
  const total = Object.keys(tests).length;
  console.log(`\n${total - failed}/${total} passed`);
  process.exit(failed ? 1 : 0);
})();
