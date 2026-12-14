"""Functional tests for the teaching engine and API, using the fake tutor.

They check that the app follows its teaching rules. They do not measure
teaching quality; that needs a real model and the planned user study.
"""

import os
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from teaching import prompts
from teaching.concepts import CONCEPTS
from teaching import storage
from teaching.engine import COMPLETE_PASSED, COMPLETE_REVIEW, MAX_CHECKS, parse_json_reply
from teaching.providers.base import ProviderError
from teaching.providers.fake import FakeProvider

HEADERS = {"X-Requested-With": "fyp-chat"}


class EngineFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.provider = FakeProvider()
        self.client = create_app(os.path.join(self.tmp.name, "t.db"), self.provider).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, url, rid=None, expect=200, **body):
        body["request_id"] = rid or uuid.uuid4().hex
        res = self.client.post(url, json=body, headers=HEADERS)
        self.assertEqual(res.status_code, expect, res.get_json())
        return res.get_json()

    def start(self, concept="variables"):
        state = self.post("/api/sessions", concept=concept)
        self.sid = state["session"]["id"]
        return state

    def say(self, text, **kw):
        return self.post(f"/api/sessions/{self.sid}/messages", text=text, **kw)

    def beginner(self, concept="variables"):
        self.start(concept)
        self.say("No, never")
        self.say("I don't know")
        return self.say("not sure")

    def experienced(self):
        self.start()
        self.say("Yes, I did a Java course")
        self.say("25")
        return self.say("3.5 is a float, \"7\" is a string and True is a bool")

    def finish_parts(self, answers=("7", "float", "5")):
        for answer in answers:
            state = self.say(answer)
        return state

    def last(self, state, back=1):
        return state["messages"][-back]

    # ---- assessing -------------------------------------------------------
    def test_starts_with_welcome_and_first_diagnostic_question(self):
        state = self.start()
        tasks = [m["task"] for m in state["messages"]]
        self.assertEqual(tasks, ["welcome", "diagnostic_question"])
        self.assertEqual(state["session"]["stage"], "assess")

    def test_asks_three_questions_one_at_a_time_before_teaching(self):
        self.start()
        state = self.say("No, never")
        self.assertEqual(self.last(state)["task"], "diagnostic_question")
        state = self.say("a box?")
        self.assertEqual(state["session"]["questions_asked"], 3)
        self.assertEqual(state["session"]["stage"], "assess")
        self.assertNotIn("teach_part", [m["task"] for m in state["messages"]])

    def test_new_learner_gets_everyday_diagnostic_questions(self):
        self.start()
        state = self.say("No, never coded")
        self.assertIn("game remembers your score", self.last(state)["content"])
        self.assertNotIn("```", self.last(state)["content"])

    def test_experienced_learner_gets_code_diagnostic_questions(self):
        self.start()
        state = self.say("Yes, some Python at school")
        self.assertIn("```python", self.last(state)["content"])
        state = self.say("25")
        self.assertIn("`3.5`", self.last(state)["content"])

    def test_level_decision_is_recorded(self):
        self.beginner()
        state = self.client.get(f"/api/sessions/{self.sid}").get_json()
        self.assertTrue(state["session"]["level_reason"])
        self.assertIn("what a variable is", state["session"]["gaps"])

    # ---- teaching in parts ---------------------------------------------------
    def test_beginner_starts_part_one_with_an_analogy(self):
        state = self.beginner()
        s = state["session"]
        self.assertEqual((s["level"], s["stage"], s["part"], s["parts_total"]), ("beginner", "teach", 1, 3))
        self.assertEqual(self.last(state)["task"], "teach_part")
        self.assertIn("labelled box", self.last(state)["content"])
        self.assertIn("Your turn", self.last(state)["content"])          # every part ends with a small question

    def test_experienced_learner_gets_technical_teaching(self):
        state = self.experienced()
        self.assertEqual(state["session"]["level"], "some_experience")
        self.assertIn("binds a name to a value", self.last(state)["content"])

    def test_answering_gives_feedback_then_the_next_part(self):
        self.beginner()
        state = self.say("7")
        reply = self.last(state)
        self.assertEqual(reply["task"], "teach:answered")
        self.assertTrue(reply["content"].startswith("Exactly, `7`"))
        self.assertIn("Part 2", reply["content"])
        self.assertEqual(state["session"]["part"], 2)

    def test_wrong_or_dont_know_answer_is_explained_and_lesson_continues(self):
        self.beginner()
        state = self.say("I don't know")
        self.assertTrue(self.last(state)["content"].startswith("It prints `7`"))
        self.assertEqual(state["session"]["part"], 2)

    def test_confused_learner_gets_this_part_again_differently(self):
        first = self.last(self.beginner())["content"]
        state = self.say("I don't understand")
        self.assertEqual(self.last(state)["task"], "teach:confused")
        self.assertNotEqual(self.last(state)["content"], first)
        self.assertIn("Another way", self.last(state)["content"])
        self.assertEqual((state["session"]["part"], state["session"]["reexplains"]), (1, 1))

    def test_confusion_phrasings_are_recognised(self):
        for text in ["I don't really get it", "it doesn't make sense", "I'm confused", "不懂"]:
            with self.subTest(text=text):
                self.beginner()
                self.assertEqual(self.last(self.say(text))["task"], "teach:confused")

    def test_question_is_answered_and_small_question_repeated(self):
        self.beginner()
        state = self.say("What is a float?")
        self.assertEqual(self.last(state)["task"], "teach:question")
        self.assertIn("decimal point", self.last(state)["content"])
        self.assertIn("coins = 7", self.last(state)["content"])
        self.assertEqual(state["session"]["part"], 1)

    def test_just_agreeing_asks_them_to_try_the_question(self):
        self.beginner()
        state = self.say("ok")
        self.assertEqual(self.last(state)["task"], "teach:unclear")
        self.assertEqual(state["session"]["part"], 1)

    def test_after_the_last_part_comes_a_summary_and_a_check_question(self):
        self.beginner()
        state = self.finish_parts()
        self.assertIn("whole lesson", self.last(state, 3)["content"])
        self.assertEqual(self.last(state, 2)["task"], "check_start")
        self.assertEqual(self.last(state)["task"], "check_question")
        self.assertEqual((state["session"]["stage"], state["session"]["checks_asked"]), ("check", 1))

    def test_older_discuss_sessions_continue_at_the_last_part(self):
        self.beginner()
        conn = storage.connect(os.path.join(self.tmp.name, "t.db"))
        conn.execute("UPDATE sessions SET stage = 'discuss', part = 0 WHERE id = ?", (self.sid,))
        conn.close()
        state = self.say("5")
        self.assertEqual(state["session"]["stage"], "check")

    # ---- checking ------------------------------------------------------------
    def test_beginner_needs_two_correct_checks(self):
        self.beginner()
        self.finish_parts()
        state = self.say("it's a string")
        self.assertEqual(state["session"]["stage"], "check")          # 1 of 2
        self.assertEqual([m["task"] for m in state["messages"][-2:]], ["check_correct", "check_question"])
        state = self.say("8")
        self.assertEqual(state["session"]["stage"], "complete")
        self.assertEqual(self.last(state)["content"], COMPLETE_PASSED)

    def test_experienced_learner_needs_one_correct_check(self):
        self.experienced()
        self.finish_parts(("5", "int", "44"))
        state = self.say("str")
        self.assertEqual(state["session"]["checks_needed"], 1)
        self.assertEqual(state["session"]["stage"], "complete")

    def test_wrong_check_answer_is_explained_then_asked_again(self):
        self.beginner()
        self.finish_parts()
        state = self.say("an int")
        self.assertEqual(state["session"]["stage"], "check")
        self.assertEqual(self.last(state, 2)["task"], "check_wrong")
        self.assertIn("quotes", self.last(state, 2)["content"])
        self.assertEqual(self.last(state)["task"], "check_question")
        self.assertEqual(state["session"]["checks_correct"], 0)

    def test_lesson_ends_after_max_checks_marked_for_review(self):
        self.beginner()
        self.finish_parts()
        for _ in range(MAX_CHECKS):
            state = self.say("I don't know")
        self.assertEqual(state["session"]["stage"], "complete")
        self.assertEqual(state["session"]["checks_asked"], MAX_CHECKS)
        self.assertEqual(self.last(state)["content"], COMPLETE_REVIEW)

    def test_questions_are_still_answered_after_the_lesson(self):
        self.beginner()
        self.finish_parts()
        self.say("str")
        self.say("8")
        state = self.say("What is a bool?")
        self.assertEqual(self.last(state)["task"], "answer_question")
        self.assertIn("True", self.last(state)["content"])

    def test_number_answers_are_matched_exactly(self):
        self.beginner("operators")
        self.finish_parts(("1", "False", "True"))
        state = self.say("3.33")                                       # 10 // 3 is 3, not 3.33
        self.assertEqual(self.last(state, 2)["task"], "check_wrong")

    # ---- the other topics ----------------------------------------------------
    def test_operators_topic_full_lesson(self):
        state = self.beginner("operators")
        self.assertIn("calculator", self.last(state)["content"])
        state = self.say("What is the difference between = and ==?")
        self.assertIn("compares", self.last(state)["content"])
        self.finish_parts(("1", "False", "True"))
        self.say("3")
        state = self.say("2")
        self.assertEqual(state["session"]["stage"], "complete")

    def test_control_flow_topic_full_lesson(self):
        self.start("control_flow")
        self.say("Yes, Python at school")
        self.say("Pass")
        state = self.say("4 times: 1, 2, 3, 4")
        self.assertEqual(state["session"]["level"], "some_experience")
        self.assertIn("indentation", self.last(state)["content"])
        self.finish_parts(("pass", "1, 5, 9", "3"))
        state = self.say("big")
        self.assertEqual(self.last(state, 2)["task"], "check_wrong")
        state = self.say("4 times")
        self.assertEqual(state["session"]["stage"], "complete")

    def test_functions_topic_full_lesson_for_a_beginner(self):
        state = self.beginner("functions")
        self.assertEqual(state["session"]["level"], "beginner")
        self.assertIn("recipe", self.last(state)["content"])
        state = self.say("What is the difference between return and print?")
        self.assertIn("hands the value back", self.last(state)["content"])
        state = self.finish_parts(("3", "17", "no, it's local"))
        self.assertEqual(state["session"]["stage"], "check")
        self.say("15")
        state = self.say("twice")
        self.assertEqual(state["session"]["stage"], "complete")
        self.assertEqual(self.last(state)["content"], COMPLETE_PASSED)

    def test_functions_topic_for_an_experienced_learner(self):
        self.start("functions")
        self.say("Yes, I did a Java course")
        self.say("8")
        state = self.say("5, because the x inside is local")
        self.assertEqual(state["session"]["level"], "some_experience")
        self.assertIn("default", self.last(state)["content"])
        state = self.say("12")                                          # wrong: power(3) + power(2, 3) is 17
        self.assertIn("It prints `17`", self.last(state)["content"])
        self.finish_parts(("None", "2 1"))
        state = self.say("15")
        self.assertEqual(state["session"]["stage"], "complete")

    def test_disabled_topic_refused(self):
        self.post("/api/sessions", concept="oop", expect=404)

    def test_blocked_without_header(self):
        res = self.client.post("/api/sessions", json={"request_id": uuid.uuid4().hex})
        self.assertEqual(res.status_code, 403)

    def test_provider_failure_saves_nothing_and_retry_works(self):
        self.start()
        self.say("No, never")
        before = len(self.client.get(f"/api/sessions/{self.sid}").get_json()["messages"])
        self.provider.fail_tasks = {"diagnostic_question"}
        rid = uuid.uuid4().hex
        err = self.say("I don't know", rid=rid, expect=502)
        self.assertTrue(err["retryable"])
        after = len(self.client.get(f"/api/sessions/{self.sid}").get_json()["messages"])
        self.assertEqual(before, after)
        self.provider.fail_tasks = set()
        state = self.say("I don't know", rid=rid)
        self.assertEqual(len(state["messages"]), before + 2)

    def test_broken_json_from_model_is_rejected(self):
        self.start()
        self.say("No")
        self.say("no idea")
        self.provider.broken_json_tasks = {"classify_level"}
        err = self.say("not sure", expect=502)
        self.assertIn("format", err["error"])
        state = self.client.get(f"/api/sessions/{self.sid}").get_json()
        self.assertEqual(state["session"]["stage"], "assess")

    def calls(self):
        conn = storage.connect(os.path.join(self.tmp.name, "t.db"))
        try:
            return [dict(r) for r in conn.execute("SELECT task, ok, error, model FROM llm_calls ORDER BY id")]
        finally:
            conn.close()

    def test_rejected_reply_is_logged_as_a_failed_call(self):
        self.start()
        self.say("No")
        self.say("no idea")
        self.provider.broken_json_tasks = {"classify_level"}
        self.say("not sure", expect=502)
        last = self.calls()[-1]
        self.assertEqual((last["task"], last["ok"]), ("classify_level", 0))
        self.assertIn("Reply rejected", last["error"])
        self.assertTrue(all(c["ok"] for c in self.calls()[:-1]))
        self.assertIsNone(last["model"])          # the fake tutor has no model name

    def test_check_question_prompt_lists_the_questions_already_asked(self):
        seen = []
        generate = self.provider.generate
        self.provider.generate = lambda task, system, history: (seen.append((task, system)), generate(task, system, history))[1]
        self.beginner()
        self.finish_parts()
        state = self.say("an int")                                    # wrong, so a second check question follows
        first_check = next(m["content"] for m in state["messages"] if m["task"] == "check_question")
        prompts_sent = [system for task, system in seen if task == "check_question"]
        self.assertEqual(len(prompts_sent), 2)
        self.assertIn("none yet", prompts_sent[0])
        self.assertIn(first_check.strip(), prompts_sent[1])

    def test_speed_report_groups_calls_by_learner_message(self):
        import report_speed
        path = os.path.join(self.tmp.name, "speed.db")
        storage.init(path)
        t = lambda sec: f"2026-12-01T10:00:{sec:02d}+00:00"
        calls = [  # (task, ok, seconds taken, logged at)
            ("grade_check", 1, 4000, 10), ("check_question", 1, 3000, 13),     # one message: 7 s
            ("teach_turn", 1, 20000, 40),                                       # one message: 20 s
            ("grade_check", 1, 1000, 50), ("grade_check", 1, 1000, 55),         # a retried message: left out
        ]
        conn = storage.connect(path)
        try:
            conn.execute("INSERT INTO sessions (id, learner_id, concept, stage, created_at, updated_at) VALUES ('s', 'l', 'variables', 'check', ?, ?)",
                         (t(0), t(0)))
            for task, ok, ms, sec in calls:
                conn.execute("INSERT INTO llm_calls (session_id, provider, model, task, ok, duration_ms, created_at) VALUES ('s', 'gemini', 'm', ?, ?, ?, ?)",
                             (task, ok, ms, t(sec)))
            for sec in (13, 40, 55):
                conn.execute("INSERT INTO messages (session_id, role, content, created_at) VALUES ('s', 'learner', 'x', ?)", (t(sec),))
        finally:
            conn.close()
        conn = report_speed.open_read_only(path)
        try:
            calls = report_speed.load_calls(conn)
            waits, retried = report_speed.message_waits(conn, calls)
        finally:
            conn.close()
        self.assertEqual(retried, 1)
        self.assertEqual(sorted((w["tasks"], w["seconds"]) for w in waits),
                         [("grade_check + check_question", 7.0), ("teach_turn", 20.0)])
        rows = {r["task"]: r for r in report_speed.per_call(calls, 15)}
        self.assertEqual((rows["teach_turn"]["over"], rows["grade_check"]["n"]), (1, 3))
        self.assertEqual(report_speed.per_message(waits, 15)[1]["over"], 1)

    def test_duplicate_request_runs_once(self):
        self.start()
        rid = uuid.uuid4().hex
        a = self.say("No, never", rid=rid)
        b = self.say("No, never", rid=rid)
        self.assertEqual(a, b)
        self.assertEqual(sum(1 for m in b["messages"] if m["role"] == "learner"), 1)

    def test_sessions_are_private_to_each_learner(self):
        self.start()
        other = create_app(os.path.join(self.tmp.name, "t.db"), self.provider).test_client()
        self.assertEqual(other.get(f"/api/sessions/{self.sid}").status_code, 404)

    def test_level_decision_is_recorded(self):
        self.beginner()
        state = self.client.get(f"/api/sessions/{self.sid}").get_json()
        self.assertTrue(state["session"]["level_reason"])
        self.assertIn("what a variable is", state["session"]["gaps"])


class PromptTests(unittest.TestCase):
    FIELDS = dict(number=1, total=3, focus="x", level_description="y", strategy="z", gaps="g", attempt=1,
                  part=1, parts_total=3, part_topic="p", parts_list="l", next_part="n", check_difficulty="c",
                  asked_checks="- a")

    def test_every_task_prompt_includes_the_tutor_rules(self):
        concept = CONCEPTS["variables"]
        self.assertTrue({"teach_part", "teach_turn", "check_question", "grade_check", "answer_question"} <= set(prompts.TASKS))
        for task in prompts.TASKS:
            text = prompts.system_prompt(task, concept, **self.FIELDS)
            self.assertIn("Act as a teacher", text)
            self.assertIn("Never greet them", text)
            self.assertIn("Variables and Data Types", text)

    def test_teaching_prompt_uses_level_strategy_and_parts(self):
        concept = CONCEPTS["variables"]
        text = prompts.system_prompt("teach_part", concept, level_description=prompts.LEVELS["beginner"],
                                     strategy=prompts.STRATEGIES["beginner"], gaps="what a variable is",
                                     parts_total=3, parts_list=prompts.parts_list(concept), part_topic=concept["parts"][0])
        self.assertIn("everyday analogy", text)
        self.assertIn("what a variable is", text)
        self.assertIn("3. type conversion", text)
        self.assertIn("real-life situation", text)

    def test_every_enabled_topic_has_three_parts(self):
        for concept in CONCEPTS.values():
            if concept["enabled"]:
                self.assertEqual(len(concept["parts"]), 3)
                self.assertEqual(len(concept["focus"]), 2)

    def test_diagnostic_focus_has_both_versions(self):
        self.assertIn("experience", prompts.diagnostic_focus(CONCEPTS["operators"], 1))
        text = prompts.diagnostic_focus(CONCEPTS["operators"], 2)
        self.assertIn("sweets", text)
        self.assertIn("7 / 2", text)
        self.assertIn("range(1, 5)", prompts.diagnostic_focus(CONCEPTS["control_flow"], 3))

    def test_old_database_gets_new_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "old.db")
            conn = storage.connect(path)
            conn.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY, learner_id TEXT, concept TEXT, stage TEXT)")
            conn.close()
            storage.init(path)
            conn = storage.connect(path)
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(sessions)")}
            conn.close()
            self.assertTrue({"checks_asked", "checks_correct", "part"} <= columns)

    def test_old_call_log_gets_the_model_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "old.db")
            conn = storage.connect(path)
            conn.execute("CREATE TABLE llm_calls (id INTEGER PRIMARY KEY, session_id TEXT, provider TEXT NOT NULL, task TEXT NOT NULL, "
                         "ok INTEGER NOT NULL, error TEXT, duration_ms INTEGER NOT NULL, created_at TEXT NOT NULL)")
            conn.close()
            storage.init(path)
            conn = storage.connect(path)
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(llm_calls)")}
            conn.close()
            self.assertIn("model", columns)

    def test_prompts_ask_for_honest_varied_praise(self):
        concept = CONCEPTS["variables"]
        rules = prompts.system_prompt("grade_check", concept, **self.FIELDS)
        self.assertIn('never write "Spot on"', rules)
        self.assertIn("work out the correct answer yourself", rules)
        self.assertIn("Call it right only if it is fully right", prompts.system_prompt("teach_turn", concept, **self.FIELDS))
        self.assertIn("do not grade, praise or correct", prompts.system_prompt("teach_part", concept, **self.FIELDS))

    @unittest.skip("docs/ is frozen as the FYP1 demo since 2026-12-14 (see build_pages.py), so it no longer follows the Python code")
    def test_github_pages_files_are_up_to_date(self):
        import build_pages
        self.assertEqual(build_pages.stale(), [], "Run: python build_pages.py")

    def test_json_parser(self):
        self.assertEqual(parse_json_reply('```json\n{"level": "beginner", "reason": "r"}\n```',
                                          {"level": {"beginner"}, "reason": str})["level"], "beginner")
        with self.assertRaises(ProviderError):
            parse_json_reply('{"level": "expert", "reason": "r"}', {"level": {"beginner"}, "reason": str})
        with self.assertRaises(ProviderError):
            parse_json_reply("not json", {"level": {"beginner"}})
        with self.assertRaises(ProviderError):
            parse_json_reply('{"correct": "yes", "reply": "r"}', {"correct": bool, "reply": str})


if __name__ == "__main__":
    unittest.main()
