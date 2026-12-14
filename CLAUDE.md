# Project context for Claude

This file lets any Claude session, including a cloud session while Calvin's
laptop is off, continue the work. The repo is **public**: keep personal
details (student ID, emails, supervisor's name, survey answers) out of this
file. Update it and push at the end of every work session.

## The project

Final Year Project (FYP) "Chatbot for Teaching Basic Programming Concepts": a
chat tutor that teaches basic Python. FYP1 (finished, Dec 2026) built
Objective 1. FYP2 completes the rest, following the FYP1 report's design
(Chapter 3) and sprints (Table 3.12).

Objectives:
1. A teaching engine that assesses the learner before teaching (built).
2. An exercise and feedback module that gives hints, not answers.
3. A backend for sessions, progress and user accounts.
4. Evaluation: pre- and post-quiz, ratings, results page, a study with learners.

## Working with Calvin

- Calvin makes the major decisions (scope, direction, deleting his files,
  spending money, making something new public). Claude decides minor things
  itself and reports them afterwards.
- Explain clearly and keep him updated; he welcomes honest disagreement.
- Never claim a feature works if it isn't built and tested. Never fabricate data.
- Pushing to `main` is allowed for finished, tested work; GitHub Pages serves
  `docs/`, which is frozen (see below).

## How to run and test

- `pip install -r requirements.txt`, then `python app.py`: http://127.0.0.1:5050
  (Calvin's Windows uses `py` instead of `python`).
- Without settings it uses the fake tutor (pre-written replies). Gemini needs a
  local `.env` with `LLM_PROVIDER=gemini`, `GEMINI_API_KEY` and
  `GEMINI_MODEL=gemini-flash-lite-latest`. Never commit `.env`, never print a key.
- `python -m unittest discover -s tests`: 92 tests, 1 skipped (the docs sync check).
- Code runner: `python get_pyodide.py` once (downloads Pyodide into `vendor/`, gitignored),
  then `node tests/test_code_runner_browser.js` (8 Playwright tests). The Pyodide CDN
  (cdn.jsdelivr.net) is blocked in the cloud environment; the npm registry works.
- `python report_speed.py`: AI reply times from the call log against the 15 s target.

## Decisions

- Stack: Flask, plain HTML/CSS/JS, SQLite. FYP2 builds on this code (no rewrite).
- `docs/` (GitHub Pages) is frozen as the FYP1 demo since 2026-12-14. FYP2
  features go in the Flask version only. `build_pages.py` writes nothing
  without `--force`.
- Accounts are optional. A guest is a random id in a cookie; registering or
  logging in moves guest lessons into the account. Only the email is kept and
  the password is stored as a salted hash. The `users` table has an extra
  `learner_id` column that is not in the FYP1 report's ERD.
- The tutor's role line in `teaching/prompts.py` ("patient Python tutor") is kept on purpose.
- Learner code must run in a sandbox in the browser, never on the server (report 3.4.1).
  Trial result: Pyodide 314.0.8 in a module Web Worker; 3 s limit; interrupt via
  SharedArrayBuffer, else terminate and reload the worker.
- Performance targets (report Table 3.8): at most 15 s per reply, at least 95%
  of JSON replies valid, fallback under 5%.

## FYP2 plan and status

| Sprint | Weeks | Work | Status |
|---|---|---|---|
| 5 | 8-10 | User accounts, backend sessions, Functions and Scope topic | Done (commit f6c72b6) |
| - | - | 1 to 2 day trial of the in-browser code runner | Done: `/prototype/code-runner`, findings in `notes/code-runner-trial.md` |
| 6 | 10-12 | OOP basics and data structures topics; exercise format and test cases | Next |
| 7 | 12-14 | Practice module: sandboxed code runner, hint-only feedback | |
| 8 | 14-16 | My Progress page, pre/post quiz, rating, evaluation results page | |
| 9 | 16-19 | Testing (report Table 3.9, T1-T13) and the study with learners | |
| 10 | 18-22 | Final report | |

Open items:
- Functions and Scope has not been tried with the real Gemini yet.
- Not built for accounts (not in the design): password reset, email
  confirmation, limit on repeated wrong logins.
- Before the user study: switch to a paid Gemini key or disclose that
  free-tier requests may be used by Google.
- No second AI provider as a backup yet.
- Code runner (needs the laptop): try `/prototype/code-runner` with Pyodide from the
  jsDelivr CDN (no `vendor/`), and in Firefox, Safari/iPhone and Edge. Only Chromium
  was tested. Safari can't interrupt loops (no `credentialless`), so it reloads Python instead.

## Where other things are

- The FYP1 report, report source, sample reports, slides, poster, log reports
  and survey data are NOT in this repo (they hold personal details). Copies are
  in Calvin's private Google Drive folder "FYP (files for Claude)"; use the
  Google Drive connector. Its README explains how to rejoin the split files.
  Save new report or log versions there too. Never copy them into this repo.
- Claude's fuller notes are in `MEMORY.md` on the laptop; a dated snapshot is
  in the same Drive folder.
