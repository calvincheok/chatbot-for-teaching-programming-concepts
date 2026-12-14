"""Flask backend for the teaching engine (FYP1 prototype, extended in FYP2).

Serves the chat page at / and this JSON API:
    GET  /api/me                            the logged-in account's email, or null
    POST /api/register                      create an account {email, password}
    POST /api/login                         log in {email, password}
    POST /api/logout                        log out
    GET  /api/concepts                      topics and which are enabled
    POST /api/sessions                      start a session {concept}
    GET  /api/sessions                      this learner's sessions
    GET  /api/sessions/<id>                 one session's messages and state
    POST /api/sessions/<id>/messages        send a learner message {text}

Code runner trial (FYP2, a separate prototype, not part of the lessons yet):
    GET  /prototype/code-runner             runs Python in the browser with Pyodide
    GET  /vendor/pyodide/<file>             Pyodide, if get_pyodide.py has downloaded it

Every lesson POST carries a request_id. If the same request arrives twice (a
double click or a network retry), the first result is returned instead of
calling the AI again.

Who is asking: before logging in, each browser has a random learner id in a
cookie (a guest). After logging in, the account's own learner id is used, and
the lessons this browser started as a guest are moved into the account.

Run:  python app.py   (http://127.0.0.1:5050)
Settings such as LLM_PROVIDER and GEMINI_API_KEY are read from a .env file.
"""

from __future__ import annotations

import json
import os
import secrets
import threading
from datetime import timedelta
from functools import wraps

from flask import Flask, abort, g, jsonify, render_template, request, send_from_directory, session

from teaching import accounts, storage
from teaching.concepts import CONCEPTS
from teaching.engine import EngineError, TeachingEngine
from teaching.providers import get_provider

COOKIE = "fyp_learner"
HERE = os.path.dirname(os.path.abspath(__file__))
PYODIDE_VERSION = "314.0.8"   # keep in step with get_pyodide.py
PYODIDE_DIR = os.path.join(HERE, "vendor", "pyodide")
PYODIDE_CDN = f"https://cdn.jsdelivr.net/npm/pyodide@{PYODIDE_VERSION}/"
# Cross-origin isolation lets the code runner use SharedArrayBuffer to interrupt
# an infinite loop without reloading Pyodide. "credentialless" still allows
# Google Fonts and the Pyodide CDN, which don't send the stricter CORP header.
ISOLATION_HEADERS = {"Cross-Origin-Opener-Policy": "same-origin",
                     "Cross-Origin-Embedder-Policy": "credentialless"}


def load_env_file(path: str = os.path.join(HERE, ".env")) -> None:
    """Read KEY=value lines from .env into the environment (settings such as the API key).

    The .env file stays on this computer: .gitignore keeps it out of GitHub.
    Values already set in the environment win.
    """
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def secret_key(folder: str) -> str:
    """The key that signs the login cookie: FYP_SECRET_KEY, or a random one kept in the data folder.

    Keeping it in a file means logins survive a restart. The file is git-ignored.
    """
    if os.environ.get("FYP_SECRET_KEY"):
        return os.environ["FYP_SECRET_KEY"]
    path = os.path.join(folder, "secret_key.txt")
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def create_app(db_path: str | None = None, provider=None) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024
    path = db_path or os.environ.get("FYP_DB", os.path.join(HERE, "data", "teaching.db"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    app.secret_key = secret_key(os.path.dirname(path))
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      PERMANENT_SESSION_LIFETIME=timedelta(days=30))
    engine = TeachingEngine(path, provider or get_provider())
    in_flight: set[str] = set()
    in_flight_lock = threading.Lock()

    # Each browser gets a random guest id cookie. A logged-in learner uses the account's id instead.
    @app.before_request
    def identify():
        token = request.cookies.get(COOKIE, "")
        g.new_cookie = None
        if len(token) != 32 or not token.isalnum():
            token = secrets.token_hex(16)
            g.new_cookie = token
        g.guest = token
        g.user = None
        if "user_id" in session:
            with engine._db() as conn:
                g.user = accounts.find(conn, session["user_id"])
            if not g.user:              # the account no longer exists
                session.clear()
        g.learner = g.user["learner_id"] if g.user else token

    @app.after_request
    def remember(response):
        if request.path.startswith(("/prototype/", "/static/runner/", "/vendor/pyodide/")):
            response.headers.update(ISOLATION_HEADERS)
        if g.get("new_cookie"):
            response.set_cookie(COOKIE, g.new_cookie, max_age=60 * 60 * 24 * 365, httponly=True, samesite="Lax")
        return response

    def api(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if request.method != "POST":
                try:
                    return jsonify(fn(*args, **kwargs))
                except EngineError as exc:
                    return jsonify(error=exc.message, retryable=exc.retryable), exc.status
            # Simple protection against requests made by other websites.
            if request.headers.get("X-Requested-With") != "fyp-chat":
                return jsonify(error="Request blocked."), 403
            body = request.get_json(silent=True) or {}
            rid = str(body.get("request_id") or "")
            if not 8 <= len(rid) <= 64:
                return jsonify(error="Missing request id."), 400
            with engine._db() as conn:
                seen = conn.execute("SELECT response FROM requests WHERE request_id = ? AND learner_id = ?", (rid, g.learner)).fetchone()
            if seen:
                return app.response_class(seen["response"], mimetype="application/json")
            with in_flight_lock:
                if rid in in_flight:
                    return jsonify(error="Still working on this message.", retryable=True), 409
                in_flight.add(rid)
            try:
                g.body = body
                result = fn(*args, **kwargs)
            except EngineError as exc:
                return jsonify(error=exc.message, retryable=exc.retryable), exc.status
            finally:
                with in_flight_lock:
                    in_flight.discard(rid)
            payload = json.dumps(result, ensure_ascii=False)
            with engine._db() as conn:
                conn.execute("INSERT OR IGNORE INTO requests (request_id, learner_id, response, created_at) VALUES (?, ?, ?, ?)",
                             (rid, g.learner, payload, storage.now()))
            return app.response_class(payload, mimetype="application/json")
        return wrapper

    # Account requests skip the request_id store: their replies are never saved, and passwords never are.
    def account_api(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if request.headers.get("X-Requested-With") != "fyp-chat":
                return jsonify(error="Request blocked."), 403
            g.body = request.get_json(silent=True) or {}
            try:
                return jsonify(fn(*args, **kwargs))
            except accounts.AccountError as exc:
                return jsonify(error=exc.message, retryable=False), exc.status
        return wrapper

    def log_in(user: dict) -> dict:
        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        return {"email": user["email"], "moved": user["moved"]}

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/me")
    @api
    def me():
        return {"email": g.user["email"] if g.user else None}

    @app.post("/api/register")
    @account_api
    def register():
        with engine._transaction() as conn:
            user = accounts.register(conn, g.body.get("email"), g.body.get("password"), g.guest)
        return log_in(user)

    @app.post("/api/login")
    @account_api
    def login():
        with engine._transaction() as conn:
            user = accounts.login(conn, g.body.get("email"), g.body.get("password"), g.guest)
        return log_in(user)

    @app.post("/api/logout")
    @account_api
    def logout():
        session.clear()
        return {"email": None}

    @app.get("/api/concepts")
    @api
    def concepts():
        return [{"id": k, "title": v["title"], "subtopics": v["subtopics"], "enabled": v["enabled"]} for k, v in CONCEPTS.items()]

    @app.post("/api/sessions")
    @api
    def start_session():
        return engine.start(g.learner, str(g.body.get("concept", "variables")))

    @app.get("/api/sessions")
    @api
    def list_sessions():
        return engine.sessions(g.learner)

    @app.get("/api/sessions/<session_id>")
    @api
    def get_session(session_id):
        return engine.state(session_id, g.learner)

    @app.post("/api/sessions/<session_id>/messages")
    @api
    def send_message(session_id):
        return engine.send(session_id, g.learner, str(g.body.get("text", "")))

    @app.get("/prototype/code-runner")
    def code_runner_trial():
        local = os.path.isfile(os.path.join(PYODIDE_DIR, "pyodide.mjs"))
        return render_template("runner_trial.html", pyodide_url="/vendor/pyodide/" if local else PYODIDE_CDN,
                               pyodide_source="this server (vendor/pyodide)" if local else "the jsDelivr CDN",
                               pyodide_version=PYODIDE_VERSION)

    @app.get("/vendor/pyodide/<path:name>")
    def pyodide_file(name):
        if not os.path.isdir(PYODIDE_DIR):
            abort(404)
        return send_from_directory(PYODIDE_DIR, name, max_age=60 * 60 * 24 * 7)

    return app


if __name__ == "__main__":
    load_env_file()
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", 5050)))
