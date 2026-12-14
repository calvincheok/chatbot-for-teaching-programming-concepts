"""Tests for the code runner trial (FYP2, report Section 3.4.1).

static/runner/harness.py runs inside Pyodide in the browser, but it is plain
Python, so it is tested here in CPython. Stopping infinite loops happens in
the browser (runner.js) and is tested in tests/test_code_runner_browser.js.
"""

import importlib.util
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app import create_app
from teaching.providers.fake import FakeProvider

spec = importlib.util.spec_from_file_location("harness", os.path.join(ROOT, "static", "runner", "harness.py"))
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

ADD = "a = int(input())\nb = int(input())\nprint(a + b)\n"
IS_EVEN = "def is_even(n):\n    return n % 2 == 0\n"


class HarnessTests(unittest.TestCase):
    def test_output_and_stdin(self):
        r = harness.run(ADD, "3\n4\n")
        self.assertEqual(r["output"], "7\n")
        self.assertIsNone(r["error"])

    def test_output_test_cases(self):
        tests = [{"name": "a", "stdin": "3\n4\n", "expected_output": "7"},
                 {"name": "b", "stdin": "1\n1\n", "expected_output": "3\n"}]
        r = harness.run(ADD, "3\n4\n", tests)
        self.assertEqual([t["passed"] for t in r["tests"]], [True, False])
        self.assertFalse(r["passed"])

    def test_output_comparison_ignores_trailing_spaces_only(self):
        self.assertTrue(harness._same_output("7 \n\n", "7"))
        self.assertFalse(harness._same_output(" 7", "7"))
        self.assertFalse(harness._same_output("7\n8", "7"))

    def test_value_test_cases(self):
        tests = [{"name": "4", "call": "is_even(4)", "expected": "True"},
                 {"name": "7", "call": "is_even(7)", "expected": "False"}]
        r = harness.run(IS_EVEN, "", tests)
        self.assertTrue(r["passed"])
        self.assertEqual(r["tests"][0]["actual"], "True")

    def test_wrong_value_fails(self):
        r = harness.run("def is_even(n):\n    return 1\n", "", [{"call": "is_even(4)", "expected": "True"}])
        self.assertFalse(r["tests"][0]["passed"])
        self.assertEqual(r["tests"][0]["actual"], "1")

    def test_value_types_must_match(self):
        self.assertFalse(harness._same_value(1, True))
        self.assertFalse(harness._same_value("5", 5))
        self.assertTrue(harness._same_value(2, 2.0))
        self.assertTrue(harness._same_value([1, "a"], [1, "a"]))

    def test_missing_function_is_an_error_not_a_crash(self):
        r = harness.run("x = 1\n", "", [{"call": "is_even(4)", "expected": "True"}])
        self.assertFalse(r["tests"][0]["passed"])
        self.assertEqual(r["tests"][0]["error"]["type"], "NameError")

    def test_runtime_error_has_line_number(self):
        r = harness.run("total = 10\ncount = 0\nprint(total / count)\n")
        self.assertEqual(r["error"], {"type": "ZeroDivisionError", "message": "division by zero", "line": 3})

    def test_error_inside_a_function_points_at_the_learners_line(self):
        r = harness.run("def f():\n    return [][1]\n\nf()\n")
        self.assertEqual(r["error"]["type"], "IndexError")
        self.assertEqual(r["error"]["line"], 2)

    def test_syntax_error(self):
        r = harness.run("print('hi'\n")
        self.assertEqual(r["error"]["type"], "SyntaxError")
        self.assertEqual(r["error"]["line"], 1)

    def test_input_with_no_input_left(self):
        r = harness.run("name = input()\n")
        self.assertEqual(r["error"]["type"], "EOFError")
        self.assertIn("no more input", r["error"]["message"])

    def test_output_limit(self):
        r = harness.run("while True:\n    print('hello')\n")
        self.assertEqual(len(r["output"]), harness.MAX_OUTPUT)
        self.assertEqual(r["error"]["type"], "OutputLimit")

    def test_exit_does_not_end_the_runner(self):
        self.assertIsNone(harness.run("print(1)\nexit()\nprint(2)\n")["error"])
        self.assertEqual(harness.run("import sys\nsys.exit(3)\n")["error"]["type"], "SystemExit")

    def test_each_run_starts_fresh(self):
        harness.run("leftover = 1\n")
        self.assertEqual(harness.run("print(leftover)\n")["error"]["type"], "NameError")

    def test_stdout_is_restored(self):
        before = sys.stdout, sys.stdin
        harness.run(ADD, "1\n2\n", [{"call": "a", "stdin": "1\n2\n", "expected": "1"}])
        self.assertEqual((sys.stdout, sys.stdin), before)

    def test_keyboard_interrupt_is_passed_on(self):
        # runner.js uses KeyboardInterrupt to stop code at the time limit.
        with self.assertRaises(KeyboardInterrupt):
            harness.run("raise KeyboardInterrupt\n")


class TrialPageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = create_app(os.path.join(self.tmp.name, "t.db"), FakeProvider()).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_page_is_labelled_as_a_prototype(self):
        res = self.client.get("/prototype/code-runner")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Code runner trial", res.data)
        self.assertIn(b"isn't part of the lessons yet", res.data)

    def test_page_and_runner_files_are_cross_origin_isolated(self):
        for url in ("/prototype/code-runner", "/static/runner/runner-worker.js", "/static/runner/harness.py"):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, url)
            self.assertEqual(res.headers["Cross-Origin-Opener-Policy"], "same-origin")
            self.assertEqual(res.headers["Cross-Origin-Embedder-Policy"], "credentialless")

    def test_chat_page_is_not_isolated(self):
        self.assertNotIn("Cross-Origin-Embedder-Policy", self.client.get("/").headers)

    def test_pyodide_files_cannot_escape_the_folder(self):
        self.assertEqual(self.client.get("/vendor/pyodide/../../app.py").status_code, 404)


if __name__ == "__main__":
    unittest.main()
