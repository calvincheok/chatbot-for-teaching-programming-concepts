"""Runs a learner's Python code and checks it against test cases.

FYP2 code runner trial (report Section 3.4.1). This file runs inside Pyodide
in a Web Worker in the learner's browser, never on the server. It is plain
Python, so the unit tests (tests/test_code_runner.py) also run it in CPython.

It doesn't stop infinite loops: runner.js does that from outside, by
interrupting or ending the worker when the time limit passes.

A test case is a dict:
  {"name": ..., "stdin": "3\\n4\\n", "expected_output": "7\\n"}   compare printed output
  {"name": ..., "call": "add(2, 3)", "expected": "5"}              compare a value
`expected` is a Python literal, compared with == (see _same_value).
"""

import ast
import builtins
import io
import sys
import traceback

FILENAME = "<your code>"
MAX_OUTPUT = 10_000   # characters kept from print(); a print loop can't fill the memory


class OutputLimit(Exception):
    pass


class LimitedOutput(io.StringIO):
    def write(self, text):
        if self.tell() + len(text) > MAX_OUTPUT:
            super().write(text[: max(0, MAX_OUTPUT - self.tell())])
            raise OutputLimit()
        return super().write(text)


def _error(exc):
    """The learner-facing part of an error: its type, message and line in their code."""
    line = getattr(exc, "lineno", None) if isinstance(exc, SyntaxError) else None
    if line is None:
        for frame in reversed(traceback.extract_tb(exc.__traceback__)):
            if frame.filename == FILENAME:
                line = frame.lineno
                break
    if isinstance(exc, OutputLimit):
        return {"type": "OutputLimit", "message": f"Your code printed more than {MAX_OUTPUT} characters, so it was stopped.", "line": None}
    message = exc.msg if isinstance(exc, SyntaxError) else str(exc)
    if isinstance(exc, EOFError):
        message = "input() was called but there was no more input to read."
    return {"type": type(exc).__name__, "message": message, "line": line}


def _execute(code, stdin=""):
    """Runs code in a fresh namespace. Returns (namespace, output, error or None)."""
    namespace = {"__name__": "__main__", "__builtins__": builtins}
    out = LimitedOutput()
    old = sys.stdin, sys.stdout, sys.stderr
    sys.stdin, sys.stdout, sys.stderr = io.StringIO(stdin), out, out
    try:
        exec(compile(code, FILENAME, "exec"), namespace)
        error = None
    except KeyboardInterrupt:
        raise                       # the time limit: runner.js reports it
    except BaseException as exc:    # SystemExit too: exit() must not end the worker
        error = None if isinstance(exc, SystemExit) and exc.code in (None, 0) else _error(exc)
    finally:
        sys.stdin, sys.stdout, sys.stderr = old
    return namespace, out.getvalue(), error


def _same_output(actual, expected):
    clean = lambda s: [line.rstrip() for line in s.strip("\n").splitlines()]
    return clean(actual) == clean(expected)


def _same_value(actual, expected):
    """== but stricter on types: 1 doesn't pass for True and "5" doesn't pass for 5.
    Whole and decimal numbers may still match (2 == 2.0)."""
    numbers = (int, float)
    if isinstance(actual, bool) or isinstance(expected, bool):
        same_type = type(actual) is type(expected)
    elif isinstance(actual, numbers) and isinstance(expected, numbers):
        same_type = True
    else:
        same_type = type(actual) is type(expected)
    return same_type and actual == expected


def _check(code, test):
    result = {"name": test.get("name", "")}
    if "call" in test:
        namespace, output, error = _execute(code, test.get("stdin", ""))
        if error is None:
            saved, sys.stdout = sys.stdout, LimitedOutput()
            try:
                actual = eval(compile(test["call"], "<test>", "eval"), namespace)
                result["actual"] = repr(actual)
                result["passed"] = _same_value(actual, ast.literal_eval(test["expected"]))
            except KeyboardInterrupt:
                raise
            except BaseException as exc:
                error = _error(exc)
            finally:
                sys.stdout = saved
        result["expected"] = test["expected"]
    else:
        namespace, output, error = _execute(code, test.get("stdin", ""))
        result["actual"] = output
        result["expected"] = test["expected_output"]
        result["passed"] = error is None and _same_output(output, test["expected_output"])
    if error is not None:
        result["passed"] = False
        result["error"] = error
    return result


def run(code, stdin="", tests=()):
    """Runs the code once (for its output), then once more for each test case."""
    _, output, error = _execute(code, stdin)
    results = [_check(code, t) for t in tests]
    return {"output": output, "error": error, "tests": results,
            "passed": bool(results) and all(r["passed"] for r in results)}
