# Chatbot for Teaching Basic Programming Concepts

Prototype for the FYP "Chatbot for Teaching Basic Programming Concepts".
FYP1 built **Objective 1**: a conversational teaching engine that assesses
what the learner already knows through dialogue, then explains at a suitable
level and depth. FYP2 builds on it, following the sprints in Table 3.12 of
the FYP1 report.

**FYP2 progress (Sprint 5, weeks 8 to 10):** optional learner accounts, so
progress follows the learner to any device (FR13), and a fourth topic,
**Functions and Scope** (FR9).

Four topics work: **Variables and Data Types**, **Operators**,
**Control Flow** and **Functions and Scope**. OOP Basics and Introductory
Data Structures are listed for a later sprint.

The Flask version can use a real AI model (**Google Gemini**, free tier) or
a **fake tutor** whose replies are pre-written test content. The GitHub Pages
version always uses the fake tutor, because an API key can't be kept secret
in browser code.

## Try it online (GitHub Pages): the FYP1 demo, frozen

**Live preview:** https://calvincheok.github.io/chatbot-for-teaching-programming-concepts/

The GitHub Pages copy in `docs/` is **frozen as the FYP1 demo** (decided on
14 Dec 2026). It shows the three FYP1 topics without accounts. FYP2 features
are built only in the Flask version, so they don't have to be written twice.

GitHub Pages can only host static files, not a Python server, so the `docs/`
folder holds a version of the prototype that runs entirely in the browser.
It uses the same teaching flow, prompts and fake tutor as the Flask version,
but never a real AI.
Sessions are saved in each visitor's own browser (localStorage), so they
don't move between devices and nothing is sent to a server.

To publish it (one time):
1. Push the whole project, including the `docs/` folder, to the `main` branch.
2. On GitHub, open the repo, then **Settings > Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, then
   branch `main` and folder `/docs`, and click **Save**.
4. Wait a minute or two. The link above then works, and later pushes update it automatically.

## Run the Flask version on your computer

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5050 in a browser on a computer or phone. (Port 5050
is used so it doesn't clash with other local projects on 5000.)

Without any settings it uses the fake tutor. The badge at the top right of
the page always shows which tutor is answering.

### Using Gemini (the real AI)

1. Get a free API key at https://aistudio.google.com/apikey. No credit card is needed.
2. Copy `.env.example` to a new file called `.env` in the same folder, and paste the key into it.
   `.env` stays on your computer: `.gitignore` keeps it out of GitHub. Never put the key in the code or in a chat.
3. Run `python check_gemini.py`. It lists the models your key can use and sends two test requests.
4. Run `python app.py`. The badge now shows "Gemini".

By default it uses `gemini-flash-latest`, Google's name for its newest Flash
model. It can be slow, so `GEMINI_MODEL=gemini-flash-lite-latest` is
recommended. Google renames its models often, so if a name stops working,
set `GEMINI_MODEL` in `.env` to one of the names `check_gemini.py` lists.

Things to know about the free tier:
- Google may use free-tier requests to improve its products. That's fine for
  testing and the demo, but before real learners use it (the FYP2 user study),
  switch to a paid key or say so in the consent form.
- There's a request limit. One lesson takes about 10 to 12 requests.
  `check_gemini.py` shows the limit errors clearly if you hit it.

**If Gemini can't be reached** (no internet, quota used up, Google down),
the fake tutor answers instead, so a live demo doesn't stall. Every such
reply is marked *"Pre-written reply: the AI tutor couldn't be reached."* The
fake tutor can't mark answers to check questions the AI wrote, so in that
one case the learner sees the usual "Send again" message.

Other ways to use it:
- `python try_in_terminal.py operators` lets you chat with the engine in the terminal (topic: `variables`, `operators` or `control_flow`). It uses the same `.env` settings.
- `python report_speed.py` shows how long the AI took to reply, per task and per learner message, against a 15-second target (`--target 10` changes it). It only reads the database.
- `python -m unittest discover tests` runs the 92 tests for the Flask version (one, the GitHub Pages sync check, is skipped while `docs/` is frozen). They never call Gemini, so they cost nothing.
- `node tests/test_code_runner_browser.js` runs 8 browser tests for the code runner trial (needs Playwright and `python get_pyodide.py` first; it skips itself otherwise).
- `node tests/test_static_site.js` runs the 32 tests for the frozen GitHub Pages version (Node 18 or newer).

The database is saved in `data/teaching.db`. Delete that file to start fresh.
An older database is upgraded automatically when the app starts.

### Accounts

Logging in is optional. Without an account, lessons are kept for this
browser only (a random learner id in a cookie). **Log in** at the top right
opens the log in and create-account form:

- An account is an email address and a password of at least 8 characters.
  Only the email is kept; the password is stored as a salted hash (NFR7).
- Lessons started in this browser before logging in move into the account.
- Logged in on another device, the learner sees the same topics and can
  continue a lesson where they left it.
- The login lasts 30 days. Its signing key is created in
  `data/secret_key.txt` on first start (git-ignored), or set with
  `FYP_SECRET_KEY` in `.env`. Deleting the file logs everyone out.

### GitHub Pages copy

`docs/` is frozen as the FYP1 demo, so `python build_pages.py` no longer
writes it. `python build_pages.py --check` lists what differs from the current
Python code, and `--force` rebuilds it anyway (it would then show FYP2 topics
without FYP2 features such as accounts).

## What happens in a session

1. **Getting to know you.** The tutor asks 3 diagnostic questions, one at a
   time. The first asks about coding experience, and the next two depend on
   the answer:
   - *Never coded:* everyday questions without jargon, such as how to share 7
     sweets between 2 friends.
   - *Coded before:* a short piece of code to reason about, such as what
     `7 // 2` gives.
2. **Choosing a level.** The AI reads the answers and picks a level, either
   *beginner* or *some experience*. It records the reason and what the
   learner didn't know yet.
3. **Lesson in 3 parts.** Each topic is taught in 3 short parts (for
   Variables: what a variable is, the basic types, converting between types).
   Each part starts from a real-life situation, shows code, and ends with a
   small question for the learner. Beginners get everyday analogies (proposal
   Section 4.2). Learners with some experience get technical terms and common
   mistakes. Each reply from the learner is sorted into one of four types:
   - *Answered:* feedback on the answer (with the right answer if it was
     wrong), then the next part. After the last part, a short summary.
   - *Confused:* the same part again, explained a different way.
   - *Question:* the tutor answers it, then repeats the small question.
   - *Unclear* (for example only "ok"): the tutor asks them to try the question.

   Every learner message needs only one AI reply, so the wait stays short.
4. **Check.** The tutor asks check questions about what the lesson taught,
   one at a time. Beginners get questions that apply one idea directly;
   learners with some experience get ones that need an extra step.
   - A correct answer is confirmed with a short reason.
   - A wrong answer (or "I don't know") gets the right answer, a new
     explanation of that specific point, and another check question.
   - Beginners need 2 correct answers, learners with some experience need 1.
   - After 4 check questions the lesson ends anyway and is marked as worth
     reviewing, so the learner never gets stuck.

   These are quick comprehension checks that belong to the teaching
   (Objective 1). Graded practice exercises are still FYP2.
5. **Done.** A finish card offers the next topic or the topic list. The
   learner can still ask questions in the finished lesson.

The app decides the order of these steps. The AI only writes the content for
the step the app asks for. This keeps it acting as a tutor rather than a
general question-answering chatbot, which is the problem the proposal
identifies.

### Moving around

- **Topic list:** shows each topic as *Not started*, *In progress* or
  *Done*, with Start, Continue or Review, plus "Start over".
- **In a lesson:** the "All topics" button (and the "Chatbot for Teaching Basic Programming Concepts" title) goes
  back to the list. Progress is saved after every message, so leaving is always
  safe, and unsent text is kept for when you come back.
- **Browser Back button:** also works, because each lesson has its own address (`?session=...`).
- **Log in / Log out:** the button at the top right. The form has its own address (`?account`).

## What each part does

| File | Purpose |
|---|---|
| `teaching/engine.py` | The teaching engine. It controls the steps above, sends each request to the AI, checks the reply, and saves the result. If the AI fails or replies in the wrong format, nothing is saved and the learner can send the message again. |
| `teaching/prompts.py` | The prompt engineering. Each turn, the AI receives a structured system prompt and the recent conversation (proposal Section 4.2). The system prompt holds the tutor's rules plus the instruction for the current step. The level strategies live here too. |
| `teaching/concepts.py` | The topics from proposal Table 3.1, with what the diagnostic questions should focus on. Three are switched on. |
| `teaching/providers/base.py` | The single interface between the engine and any AI provider. |
| `teaching/providers/gemini.py` | Calls the Google Gemini API directly (no extra package). Turns the conversation into Gemini's format, asks for JSON where the step needs it, and turns every failure into a clear error message. |
| `teaching/providers/fallback.py` | Uses the fake tutor when Gemini fails, and marks those replies as pre-written. |
| `teaching/providers/fake.py` | The fake tutor: simple keyword rules standing in for a real model's judgement. |
| `teaching/providers/fake_content.py` | The fake tutor's pre-written questions, explanations, answers and check questions for each topic. |
| `teaching/accounts.py` | Learner accounts (FYP2): register, log in, and moving a browser's guest lessons into the account. Passwords are stored as salted hashes. |
| `teaching/storage.py` | The SQLite database. It stores every message, every teaching decision (which level was chosen and why, each re-explanation, each check answer) and every AI call, including which provider and model actually answered, how long it took, and any error (a reply rejected for being in the wrong format counts as a failed call). The call log shows how many requests real usage takes. |
| `app.py` | The Flask web server and JSON API, including log in, log out and registering. It ignores requests from other websites. A double click or network retry of the same message is processed only once, so the AI is never called twice for one message. |
| `templates/index.html`, `static/chat.css`, `static/chat.js` | The chat page, shared by both versions. It shows the topic list with progress, the lesson progress track, the chosen level, quick-reply buttons, the conversation and the finish card. Enter sends and Shift + Enter makes a new line. If sending fails, the message stays in the box with a "Send again" button. |
| `static/backend-server.js` | Connects the page to the Flask API. |
| `try_in_terminal.py` | A terminal chat for trying the engine without the web page. |
| `check_gemini.py` | Checks your Gemini key and model before running the app. |
| `report_speed.py` | Reports AI reply times from the call log, per task and per learner message, against the 15-second target. Read-only. |
| `.env.example` | A template for the `.env` settings file. |
| `build_pages.py` | Built the GitHub Pages version in `docs/` from the files above. Frozen since FYP2: it writes nothing unless run with `--force`. |
| `docs/` | The GitHub Pages version. `docs/js/engine.js`, `prompts.js` and `fake-provider.js` are the browser versions of the Python engine, prompts and fake tutor. `storage.js` saves sessions in the browser instead of SQLite, and `backend-local.js` connects the page to them. `index.html`, `chat.js`, `chat.css` and `js/content.js` are generated by `build_pages.py`. |
| `tests/test_engine.py` | 43 functional tests for the Flask version, including the Functions and Scope lessons and a check that `docs/` is up to date (skipped while it is frozen). |
| `tests/test_accounts.py` | 12 tests for accounts: registering, wrong logins, privacy, lessons moving into the account, a second device, logging out. |
| `tests/test_providers.py` | 17 tests for the Gemini provider and the backup, with the HTTP request replaced by a stub. |
| `static/runner/`, `templates/runner_trial.html`, `get_pyodide.py` | The code runner trial (see `notes/code-runner-trial.md`). |
| `tests/test_code_runner.py`, `tests/test_code_runner_browser.js` | 20 unit tests and 8 browser tests for the code runner trial. |
| `tests/test_static_site.js` | 32 matching tests for the GitHub Pages version. They also check that the browser builds exactly the same prompts as Python (`tests/prompt_samples.json`). |

## Code runner trial (FYP2 prototype)

A separate page, not part of the lessons yet, that runs Python in the
learner's browser with Pyodide in a Web Worker and stops infinite loops after
3 seconds (report Section 3.4.1). Run `python get_pyodide.py` once to
download Pyodide into `vendor/pyodide/` (about 14 MB, not committed; without
it the page loads Pyodide from the jsDelivr CDN), then open
http://127.0.0.1:5050/prototype/code-runner. The findings are in
`notes/code-runner-trial.md`.

## Real, fake and not built yet

**Working, and checked by the automated tests and in a browser:**
- the step-by-step flow and level choice, for all four topics, with the fake tutor
- accounts: register, log in, log out, guest lessons moving into the account, and the same progress on a second device (also checked in Edge on a desktop and a phone-sized screen)
- adaptive diagnostic questions, the lesson in 3 parts with a small question each, and re-explaining a part when the learner is confused
- check questions, with re-explanation after a wrong answer
- answering questions
- prompts built per step
- checks on the AI's replies
- failure handling with resend
- duplicate-message protection (Flask version)
- saving progress, continuing or starting a topic over
- moving between the topic list and lessons, including the browser Back button
- desktop and mobile layout
- the backup to the fake tutor when the AI can't be reached, with marked replies

**Working with the real Gemini API, but still being tuned:**
- `check_gemini.py` and a first lesson worked on the development laptop with
  `GEMINI_MODEL=gemini-flash-lite-latest`. Replies took about 9 to 13 seconds.
  `gemini-flash-latest` took longer than the 30-second limit.
- The lesson-in-parts prompts are new and haven't been tried with Gemini
  yet. How well they teach needs real lessons, and the prompts in
  `prompts.py` will probably need more tuning.

**Fake:**
- Every tutor reply is pre-written.
- The fake tutor judges replies with keyword rules and knows answers to only a few common questions per topic. Each part has one second explanation, so a second "I don't get it" on the same part repeats it.
- It marks answers by pattern matching, so an answer worded in an unexpected way can be marked wrong. A real model would judge the meaning. Each topic has 4 pre-written check questions, the same for both levels.
- If the learner asks a question during the check, the fake tutor treats it as an answer.

**Not built yet (later FYP2 sprints):**
- A second AI provider as a backup (Groq has been considered; it needs its own key).
- OOP Basics and Introductory Data Structures (Sprint 6).
- Practice exercises with hint-only feedback (Sprints 6 and 7). The code runner works as a separate trial page but isn't in the lessons yet.
- The My Progress page, the pre- and post-quiz, ratings and the evaluation results page (Sprint 8).
- For accounts: password reset, email confirmation and a limit on repeated wrong logins. These are not in the FYP design; they would matter before the app is put on the internet.
- The Functions and Scope prompts have not been tried with Gemini yet.

**Not evaluated yet.** The tests show the software follows its rules, not
that learners understand better. That needs the pre/post concept quizzes
and the satisfaction questionnaire planned in proposal Section 4.6.

## Adding another AI provider

1. Write a new class in `teaching/providers/` with the same `generate(task, system_prompt, history)` method as `gemini.py`.
2. Select it in `teaching/providers/__init__.py` using the `LLM_PROVIDER` setting.
3. Keep the API key on the server, in `.env`.

The engine and the page do not need to change.

The GitHub Pages version can't call a real AI by itself, because an API key
placed in browser code can be read by anyone who opens the page. To put the
real AI online, the Flask version has to be hosted somewhere that keeps the
key on the server.
