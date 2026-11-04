/* Fake tutor for building and testing without API costs. Same logic as
   teaching/providers/fake.py; the pre-written content comes from content.js.

   It returns pre-written replies and uses simple keyword rules where a real
   model would use judgement. It reads the same system prompt a real model
   would get (the topic, the learner's level, which question to ask). It says
   nothing about how good a real model's teaching will be. */
"use strict";
var PyTutor = window.PyTutor || (window.PyTutor = {});

PyTutor.FakeProvider = (function () {
  const F = PyTutor.FAKE;
  const RX = {};
  for (const [name, source] of Object.entries(F.PATTERNS)) RX[name] = new RegExp(source);
  const fail = (message) => { throw new PyTutor.ProviderError(message); };

  function last(history, role) {
    for (let i = history.length - 1; i >= 0; i--) if (history[i].role === role) return history[i].content;
    return "";
  }
  function number(pattern, text) {
    const match = text.match(pattern);
    if (!match) fail("The fake tutor could not read the prompt.");
    return parseInt(match[1], 10);
  }
  function topicOf(systemPrompt) {
    for (const [id, concept] of Object.entries(PyTutor.CONCEPTS)) {
      if (systemPrompt.includes(`one concept: ${concept.title} (`) && F.TOPICS[id]) return F.TOPICS[id];
    }
    return fail("The fake tutor has no content for this topic.");
  }

  const hasCoded = (answer) => RX.experience.test(answer) && !RX.no_experience.test(answer);
  function faq(topic, text) {
    for (const [keywords, answer] of topic.faq) if (keywords.some((k) => text.includes(k))) return answer;
    return F.UNKNOWN_QUESTION;
  }
  const partText = (part, intro) => `${part[intro || "teach"]}\n\n${part.question}`;

  function reply(task, systemPrompt, history) {
    const topic = topicOf(systemPrompt);
    const text = last(history, "user").toLowerCase();
    let answers = history.filter((m) => m.role === "user").map((m) => m.content.toLowerCase());

    if (task === "diagnostic_question") {
      const n = number(/question number (\d+)/, systemPrompt);
      const question = topic.diagnostic[(n - 1) % topic.diagnostic.length];
      if (typeof question === "string") return question;
      // Questions 2 and 3 depend on the answer to question 1.
      const first = answers[answers.length - (n - 1)];
      return question[first !== undefined && hasCoded(first) ? "experienced" : "new"];
    }

    if (task === "classify_level") {
      answers = answers.slice(-3);
      const coded = answers.length > 0 && hasCoded(answers[0]);
      const gaps = topic.classify.filter((rule, i) => !(answers.length > i + 1 && new RegExp(rule.pattern).test(answers[i + 1]))).map((r) => r.gap);
      const level = coded && gaps.length < topic.classify.length ? "some_experience" : "beginner";
      const reason = level === "some_experience" ? "They have coded before and answered the questions well."
        : !coded ? "They are new to programming." : "They have coded a little but are new to these ideas.";
      return JSON.stringify({ level, reason, gaps });
    }

    const level = systemPrompt.includes("some programming experience") ? "some_experience" : "beginner";
    const parts = topic.parts[level];

    if (task === "teach_part") return partText(parts[0]);

    if (task === "teach_turn") {
      const n = number(/teaching part (\d+) of/, systemPrompt);
      const part = parts[Math.min(n, parts.length) - 1];
      let reply, intent;
      if (text.includes("?")) [reply, intent] = [`${faq(topic, text)}\n\n${part.question}`, "question"];
      else if (RX.confused.test(text)) [reply, intent] = [partText(part, "again"), "confused"];
      else if (RX.only_agreeing.test(text)) [reply, intent] = [`Great! Before we move on, have a go at this:\n\n${part.question}`, "unclear"];
      else {
        const feedback = new RegExp(part.answer).test(text) ? part.right : part.wrong;
        const follow = n < parts.length ? partText(parts[n]) : topic.summary;
        [reply, intent] = [`${feedback}\n\n${follow}`, "answered"];
      }
      return JSON.stringify({ intent, reply });
    }

    if (task === "check_question") {
      const n = number(/check question (\d+)/, systemPrompt);
      return topic.checks[(n - 1) % topic.checks.length].question;
    }

    if (task === "grade_check") {
      const asked = last(history, "assistant");
      for (const check of topic.checks) {
        if (asked.includes(check.question)) {
          const correct = new RegExp(check.answer).test(text);
          return JSON.stringify({ correct, reply: correct ? check.right : check.wrong });
        }
      }
      return fail("The fake tutor could not find the check question it asked.");
    }

    if (task === "answer_question") return text.includes("?") ? faq(topic, text) : F.AFTER_LESSON;

    return fail(`The fake provider has no reply for task '${task}'.`);
  }

  return class FakeProvider {
    constructor(options) {
      options = options || {};
      this.name = "fake";
      this.label = "Fake tutor";
      this.isFake = true;
      this.delayMs = options.delayMs != null ? options.delayMs : 500;   // feels like a real reply
      // Tests use these to prove failures are handled, not hidden.
      this.failTasks = new Set(options.failTasks || []);
      this.brokenJsonTasks = new Set(options.brokenJsonTasks || []);
    }
    generate(task, systemPrompt, history) {
      return new Promise((resolve, reject) => {
        setTimeout(() => {
          try {
            if (this.failTasks.has(task)) throw new PyTutor.ProviderError(`Fake failure in ${task}.`);
            if (this.brokenJsonTasks.has(task)) return resolve("Sure! Here is my answer: level beginner");
            resolve(reply(task, systemPrompt, history));
          } catch (err) { reject(err); }
        }, this.delayMs);
      });
    }
  };
})();
