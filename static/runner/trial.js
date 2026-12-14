/* The code runner trial page: example exercises, run, show results. */
"use strict";

const EXAMPLES = [
  {
    title: "Add two numbers (checks printed output)",
    task: "Read two whole numbers with input() and print their sum.",
    code: "a = int(input())\nb = int(input())\nprint(a + b)\n",
    stdin: "3\n4\n",
    tests: [
      { name: "3 + 4", stdin: "3\n4\n", expected_output: "7\n" },
      { name: "negative numbers", stdin: "-5\n2\n", expected_output: "-3\n" },
      { name: "zeros", stdin: "0\n0\n", expected_output: "0\n" },
    ],
  },
  {
    title: "is_even function (checks a returned value)",
    task: "Write a function is_even(n) that returns True when n is even.",
    code: "def is_even(n):\n    return n % 2 == 0\n",
    stdin: "",
    tests: [
      { name: "is_even(4)", call: "is_even(4)", expected: "True" },
      { name: "is_even(7)", call: "is_even(7)", expected: "False" },
      { name: "is_even(0)", call: "is_even(0)", expected: "True" },
    ],
  },
  {
    title: "A wrong answer (one test fails)",
    task: "Same task as is_even, but this version has a bug.",
    code: "def is_even(n):\n    return n % 2 == 1\n",
    stdin: "",
    tests: [
      { name: "is_even(4)", call: "is_even(4)", expected: "True" },
      { name: "is_even(7)", call: "is_even(7)", expected: "False" },
    ],
  },
  {
    title: "Runtime error",
    task: "Shows how an error and its line number come back.",
    code: "total = 10\ncount = 0\nprint(total / count)\n",
    stdin: "",
    tests: [],
  },
  {
    title: "Infinite loop",
    task: "Never ends. The runner should stop it after the time limit.",
    code: "n = 0\nwhile True:\n    n += 1\n",
    stdin: "",
    tests: [],
  },
  {
    title: "Infinite loop that ignores the interrupt",
    task: "It catches the KeyboardInterrupt and keeps going, so the worker has to be ended and Python reloaded.",
    code: "while True:\n    try:\n        while True:\n            pass\n    except KeyboardInterrupt:\n        print(\"I won't stop!\")\n",
    stdin: "",
    tests: [],
  },
  {
    title: "Printing forever",
    task: "The output limit stops it before the page fills up.",
    code: "while True:\n    print('hello')\n",
    stdin: "",
    tests: [],
  },
];

const $ = (id) => document.getElementById(id);
const TIMEOUT_MS = 3000;
$("limit").textContent = TIMEOUT_MS / 1000;

const runner = new CodeRunner(window.PYODIDE_URL, {
  timeoutMs: TIMEOUT_MS,
  onStatus(state, info) {
    if (state === "loading") { $("status").textContent = "Loading Python…"; $("runBtn").disabled = true; }
    if (state === "ready") {
      $("status").textContent = "Ready";
      $("loadTime").textContent = `${(info.loadMs / 1000).toFixed(1)} s`;
      $("stopMode").textContent = info.canInterrupt
        ? "Interrupt first (keeps Python loaded), then end the worker if needed"
        : "End the worker and reload Python (this browser can't interrupt)";
      $("runBtn").disabled = false;
    }
    if (state === "failed") { $("status").textContent = `Couldn't load Python: ${(info && info.message) || "unknown error"}`; }
  },
});

EXAMPLES.forEach((ex, i) => $("example").add(new Option(ex.title, i)));
function pick(i) {
  const ex = EXAMPLES[i];
  $("task").textContent = ex.task;
  $("code").value = ex.code;
  $("stdin").value = ex.stdin;
  $("results").hidden = true;
  $("runInfo").textContent = "";
}
$("example").addEventListener("change", (e) => pick(e.target.value));
pick(0);

// Tab in the code box indents instead of leaving the box.
$("code").addEventListener("keydown", (e) => {
  if (e.key !== "Tab" || e.shiftKey) return;
  e.preventDefault();
  e.target.setRangeText("    ", e.target.selectionStart, e.target.selectionEnd, "end");
});

function describe(error) {
  return `${error.type}${error.line ? ` on line ${error.line}` : ""}: ${error.message}`;
}

$("runBtn").addEventListener("click", async () => {
  const ex = EXAMPLES[$("example").value];
  $("runBtn").disabled = true;
  $("runInfo").textContent = "Running…";
  let result;
  try {
    result = await runner.run($("code").value, { stdin: $("stdin").value, tests: ex.tests });
  } catch (err) {
    result = { status: "failed", message: err.message };
  }
  window.lastResult = result;   // for the browser test
  $("results").hidden = false;
  $("error").hidden = true;
  $("tests").replaceChildren();
  if (result.status === "timeout") {
    $("output").textContent = "";
    $("error").hidden = false;
    $("error").textContent = `Stopped: your code ran for more than ${result.timeoutMs / 1000} seconds. Is there a loop that never ends?`;
    $("runInfo").textContent = result.stoppedBy === "interrupt"
      ? `Stopped by an interrupt after ${(result.totalMs / 1000).toFixed(1)} s.`
      : `Stopped by ending the worker after ${(result.totalMs / 1000).toFixed(1)} s. Reloading Python…`;
  } else if (result.status === "failed") {
    $("output").textContent = "";
    $("error").hidden = false;
    $("error").textContent = `The runner failed: ${result.message}`;
    $("runInfo").textContent = "";
  } else {
    $("output").textContent = result.output || "(nothing printed)";
    if (result.error) { $("error").hidden = false; $("error").textContent = describe(result.error); }
    for (const t of result.tests) {
      const row = $("tests").insertRow();
      row.insertCell().textContent = t.name;
      row.insertCell().textContent = t.expected;
      row.insertCell().textContent = t.error ? describe(t.error) : t.actual;
      const cell = row.insertCell();
      cell.textContent = t.passed ? "Passed" : "Failed";
      cell.className = t.passed ? "pass" : "fail";
    }
    if (!result.tests.length) $("tests").insertRow().insertCell().textContent = "This example has no test cases.";
    const passed = result.tests.filter((t) => t.passed).length;
    $("runInfo").textContent = `Ran in ${result.runMs} ms` + (result.tests.length ? `, ${passed} of ${result.tests.length} tests passed.` : ".");
  }
  await runner.ready.catch(() => {});
  $("runBtn").disabled = false;
});
