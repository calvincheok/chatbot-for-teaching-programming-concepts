# Code runner trial (FYP2, before Sprint 6)

A short trial of running learner Python in the browser, as the FYP1 report's
design requires (Section 3.4.1: learner code runs in a sandbox in the
learner's browser, with a time limit, never on the server). It was built as a
separate prototype page and is not connected to the lessons.

Try it: `python get_pyodide.py` (once), then `python app.py` and open
http://127.0.0.1:5050/prototype/code-runner

## What was built

| File | Purpose |
|---|---|
| `static/runner/harness.py` | Runs the code in a fresh namespace, feeds `input()`, captures `print()`, checks test cases, reports errors with the learner's line number. Plain Python, so it is unit-tested in CPython too. |
| `static/runner/runner-worker.js` | A module Web Worker that loads Pyodide and runs the harness. |
| `static/runner/runner.js` | `CodeRunner`: sends code to the worker and enforces the time limit. |
| `templates/runner_trial.html`, `static/runner/trial.js`, `trial.css` | The trial page with 7 example exercises. |
| `get_pyodide.py` | Downloads Pyodide 314.0.8 from the npm registry into `vendor/pyodide/` (not committed). |
| `tests/test_code_runner.py` | 20 unit tests: the harness, and the page and its headers. |
| `tests/test_code_runner_browser.js` | 8 browser tests in Chromium with Playwright. |

## Answers to the trial's questions

**1. Which approach works?** Pyodide (CPython compiled to WebAssembly) in a
Web Worker. The worker keeps a long run off the page's main thread, so the
page never freezes. Pyodide 314 only supports *module* workers
(`new Worker(url, {type: "module"})`); a classic worker fails with
"Classic web workers are not supported". Module workers work in current
Chrome, Edge, Firefox and Safari.

**2. How are infinite loops stopped?** In two steps, after a 3 s limit:
1. **Interrupt.** If the page is cross-origin isolated, the runner shares a
   1-byte `SharedArrayBuffer` with Pyodide (`setInterruptBuffer`) and writes
   SIGINT to it. Python raises `KeyboardInterrupt` inside the loop. Pyodide
   stays loaded, so the next run is instant. Measured: stopped at 3.0 s.
2. **Terminate.** If the browser isn't isolated, or the code catches
   `KeyboardInterrupt` and carries on, the runner waits 1 s more, then ends
   the worker and loads a fresh one. This always works. Measured: stopped at
   4.0 s, then about 1.8 s to reload locally.

Isolation needs two headers on the page and the runner files:
`Cross-Origin-Opener-Policy: same-origin` and
`Cross-Origin-Embedder-Policy: credentialless`. They are sent only for
`/prototype/`, `/static/runner/` and `/vendor/pyodide/`, not for the chat page.
`credentialless` (rather than `require-corp`) still lets Google Fonts and the
jsDelivr CDN load. Safari doesn't support `credentialless` yet, so Safari
falls back to step 2. That's slower but still safe.

A `print()` loop is also limited: output stops at 10,000 characters with an
"OutputLimit" error, so it can't use up the browser's memory before the time
limit.

**3. How are test cases checked?** Two kinds, both run in the browser:
- *Output tests* give `input()` lines and compare what was printed
  (trailing spaces and blank lines at the end are ignored). Suited to the
  Variables, Operators and Control Flow topics.
- *Value tests* run the code, then evaluate a call such as `is_even(4)` and
  compare it with an expected Python literal. Suited to Functions and later
  topics. The comparison is stricter than `==` on types: `1` does not pass
  for `True` and `"5"` does not pass for `5`, but `2` passes for `2.0`.
  (The first version used plain `==` and a unit test caught that `1 == True`.)

Each test runs the code again in a fresh namespace, so one test can't affect
another. Errors come back as type, message and line number, ready to be
turned into hints in Sprint 7.

**4. How long does loading take?** Measured in headless Chromium against the
local Flask server, which serves the files uncompressed (about 14 MB):

| Network | First visit | Later visit (browser cache) |
|---|---|---|
| No limit (local) | 1.7 to 2.0 s | about 2 s |
| 20 Mbps | 7.9 s | not measured |
| 5 Mbps | 24 s | 1.5 to 2 s |

About 1.5 to 2 s of each load is starting Python, not downloading. The CDN
serves the files compressed (the `.wasm` drops from 9.6 MB to about 3.5 MB
with gzip; `python_stdlib.zip` is already compressed), so a first visit from
the CDN should be roughly half these times. That is an estimate: the CDN is
blocked in the cloud environment where this was measured.

Running code once loaded is fast: the examples ran in 1 to 4 ms.

## Recommendations for Sprints 6 and 7

- Use this approach (Pyodide, module worker, interrupt then terminate).
- Start loading Pyodide in the background as soon as a lesson opens, so it's
  ready by the time the learner reaches an exercise. A first visit on a slow
  connection is the only slow case.
- Load Pyodide from the jsDelivr CDN for the study (compressed, cached
  across sites), with `vendor/pyodide/` as the offline option for demos.
  If self-hosting is chosen instead, serve the files compressed.
- Exercise format: a task, starter code, and a list of output or value tests
  in the format above. Keep a few hidden tests so learners can't just print
  the expected answers.

## Limits found

- A learner can raise `KeyboardInterrupt` themselves; it's reported as a
  time-out. Harmless.
- Interactive `input()` (typing while the code runs) isn't supported. Input
  is given up front, one line each. That's normal for auto-graded exercises.
- Only Chromium was tested here. Firefox, Safari and a real phone need a
  check on the laptop.
- The CDN path (`cdn.jsdelivr.net/npm/pyodide@314.0.8/`) couldn't be tested
  here because the host is blocked in this environment.
