"""Fake LLM provider for building and testing without API costs.

It returns pre-written replies (fake_content.py) and uses simple keyword
rules where a real model would use judgement. It reads the same system
prompt a real model would get (to see the topic, the learner's level and
which question to ask), so it also checks that the prompts carry the right
information. It says nothing about how good the real model's teaching will be.

docs/js/fake-provider.js is the same logic for the GitHub Pages version.
"""

from __future__ import annotations

import json
import re

from ..concepts import CONCEPTS
from .base import LLMProvider, ProviderError
from .fake_content import AFTER_LESSON, PATTERNS, TOPICS, UNKNOWN_QUESTION

RX = {name: re.compile(p) for name, p in PATTERNS.items()}


def _last(history: list[dict], role: str) -> str:
    for message in reversed(history):
        if message["role"] == role:
            return message["content"]
    return ""


def _number(pattern: str, text: str) -> int:
    match = re.search(pattern, text)
    if not match:
        raise ProviderError("The fake tutor could not read the prompt.")
    return int(match.group(1))


def _topic(system_prompt: str) -> dict:
    for concept_id, concept in CONCEPTS.items():
        if f"one concept: {concept['title']} (" in system_prompt and concept_id in TOPICS:
            return TOPICS[concept_id]
    raise ProviderError("The fake tutor has no content for this topic.")


def _has_coded(answer: str) -> bool:
    return bool(RX["experience"].search(answer)) and not RX["no_experience"].search(answer)


def _faq(topic: dict, text: str) -> str:
    for keywords, answer in topic["faq"]:
        if any(k in text for k in keywords):
            return answer
    return UNKNOWN_QUESTION


def _part_text(part: dict, intro: str = "teach") -> str:
    return f"{part[intro]}\n\n{part['question']}"


class FakeProvider(LLMProvider):
    name = "fake"
    label = "Fake tutor"
    is_fake = True

    def __init__(self, fail_tasks: set[str] | None = None, broken_json_tasks: set[str] | None = None):
        # Tests use these to prove failures are handled, not hidden.
        self.fail_tasks = fail_tasks or set()
        self.broken_json_tasks = broken_json_tasks or set()

    def generate(self, task, system_prompt, history):
        if task in self.fail_tasks:
            raise ProviderError(f"Fake failure in {task}.")
        if task in self.broken_json_tasks:
            return "Sure! Here is my answer: level beginner"

        topic = _topic(system_prompt)
        text = _last(history, "user").lower()
        answers = [m["content"].lower() for m in history if m["role"] == "user"]

        if task == "diagnostic_question":
            number = _number(r"question number (\d+)", system_prompt)
            question = topic["diagnostic"][(number - 1) % len(topic["diagnostic"])]
            if isinstance(question, dict):   # questions 2 and 3 depend on the answer to question 1
                question = question["experienced" if answers and _has_coded(answers[-(number - 1)]) else "new"]
            return question

        if task == "classify_level":
            answers = answers[-3:]
            coded = bool(answers) and _has_coded(answers[0])
            gaps = [rule["gap"] for i, rule in enumerate(topic["classify"], start=1)
                    if not (len(answers) > i and re.search(rule["pattern"], answers[i]))]
            level = "some_experience" if coded and len(gaps) < len(topic["classify"]) else "beginner"
            reason = ("They have coded before and answered the questions well." if level == "some_experience"
                      else "They are new to programming." if not coded else "They have coded a little but are new to these ideas.")
            return json.dumps({"level": level, "reason": reason, "gaps": gaps})

        level = "some_experience" if "some programming experience" in system_prompt else "beginner"
        parts = topic["parts"][level]

        if task == "teach_part":
            return _part_text(parts[0])

        if task == "teach_turn":
            number = _number(r"teaching part (\d+) of", system_prompt)
            part = parts[min(number, len(parts)) - 1]
            if "?" in text:
                reply, intent = f"{_faq(topic, text)}\n\n{part['question']}", "question"
            elif RX["confused"].search(text):
                reply, intent = _part_text(part, "again"), "confused"
            elif RX["only_agreeing"].search(text):
                reply, intent = f"Great! Before we move on, have a go at this:\n\n{part['question']}", "unclear"
            else:
                feedback = part["right"] if re.search(part["answer"], text) else part["wrong"]
                follow = _part_text(parts[number]) if number < len(parts) else topic["summary"]
                reply, intent = f"{feedback}\n\n{follow}", "answered"
            return json.dumps({"intent": intent, "reply": reply})

        if task == "check_question":
            number = _number(r"check question (\d+)", system_prompt)
            return topic["checks"][(number - 1) % len(topic["checks"])]["question"]

        if task == "grade_check":
            asked = _last(history, "assistant")
            for check in topic["checks"]:
                if check["question"] in asked:
                    correct = bool(re.search(check["answer"], text))
                    return json.dumps({"correct": correct, "reply": check["right" if correct else "wrong"]})
            raise ProviderError("The fake tutor could not find the check question it asked.")

        if task == "answer_question":
            return _faq(topic, text) if "?" in text else AFTER_LESSON

        raise ProviderError(f"The fake provider has no reply for task {task!r}.")
