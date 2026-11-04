/* Builds the system prompt for each task, like teaching/prompts.py.
   The prompt texts themselves come from content.js, which build_pages.py
   generates from the Python file, so both versions send identical prompts. */
"use strict";
var PyTutor = window.PyTutor || (window.PyTutor = {});

PyTutor.prompts = (function () {
  const P = PyTutor.PROMPTS;

  // Fills {name} placeholders. Placeholders not in `fields` (like the JSON shapes) are left alone.
  function fill(template, fields) {
    return template.replace(/\{(\w+)\}/g, (match, key) => (key in fields ? String(fields[key]) : match));
  }

  function systemPrompt(task, concept, fields) {
    const rules = fill(P.BASE_RULES, { concept_title: concept.title, subtopics: concept.subtopics });
    return rules + "\n\n" + fill(P.TASKS[task], fields || {});
  }

  // What diagnostic question `number` (1-based) should ask about. Questions 2 and 3
  // depend on the answer to question 1, so the instruction holds both versions.
  function diagnosticFocus(concept, number) {
    if (number <= 1 || !(concept.focus || []).length) return P.EXPERIENCE_FOCUS;
    const focus = concept.focus[(number - 2) % concept.focus.length];
    return "Look at their answer to question 1.\n" +
      `- If they have never programmed: ${focus.new} Use everyday words and no programming terms.\n` +
      `- If they have programmed before: ${focus.experienced}`;
  }

  function partsList(concept) {
    return concept.parts.map((topic, i) => `${i + 1}. ${topic}`).join("\n");
  }

  return { LEVELS: P.LEVELS, STRATEGIES: P.STRATEGIES, TASKS: P.TASKS, CHECK_DIFFICULTY: P.CHECK_DIFFICULTY,
           systemPrompt, diagnosticFocus, partsList };
})();
