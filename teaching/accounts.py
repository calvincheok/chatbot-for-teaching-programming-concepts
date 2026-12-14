"""Learner accounts: register, log in (FYP2, Objective 3, report Section 3.5.3).

An account is an email address and a password. Only the email is kept about
the learner (NFR7), and the password is stored only as a salted hash.

Before logging in, a browser is identified by a random learner id in a cookie.
Each account has its own learner id, which its lessons are filed under.
Registering or logging in moves the lessons this browser started as a guest
into the account, so a learner who tries a lesson first keeps that work.
"""

from __future__ import annotations

import re
import secrets
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from . import storage

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_EMAIL = 254
MIN_PASSWORD = 8
MAX_PASSWORD = 200
WRONG_LOGIN = "Incorrect email or password."

# Checked when the email is unknown, so a wrong email takes as long as a wrong password.
_DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


class AccountError(Exception):
    """A problem the learner should see, with the HTTP status to send."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def normalise_email(email) -> str:
    return str(email or "").strip().lower()


def problems(email: str, password) -> list[str]:
    """What needs fixing in the registration form (empty when it's fine)."""
    out = []
    if not EMAIL.match(email) or len(email) > MAX_EMAIL:
        out.append("Enter a valid email address.")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        out.append(f"Use a password of at least {MIN_PASSWORD} characters.")
    elif len(password) > MAX_PASSWORD:
        out.append(f"Use a password of at most {MAX_PASSWORD} characters.")
    return out


def _move_guest_lessons(conn, guest_learner: str, learner_id: str) -> int:
    if not guest_learner or guest_learner == learner_id:
        return 0
    return conn.execute("UPDATE sessions SET learner_id = ? WHERE learner_id = ?", (learner_id, guest_learner)).rowcount


def register(conn, email, password, guest_learner: str) -> dict:
    """Create an account and move this browser's guest lessons into it. Call inside a transaction."""
    email = normalise_email(email)
    found = problems(email, password)
    if found:
        raise AccountError(" ".join(found))
    learner_id = secrets.token_hex(16)
    try:
        cur = conn.execute("INSERT INTO users (email, password_hash, learner_id, created_at) VALUES (?, ?, ?, ?)",
                           (email, generate_password_hash(password), learner_id, storage.now()))
    except sqlite3.IntegrityError:
        raise AccountError("An account with this email already exists. Log in instead.", 409) from None
    moved = _move_guest_lessons(conn, guest_learner, learner_id)
    return {"id": cur.lastrowid, "email": email, "learner_id": learner_id, "moved": moved}


def login(conn, email, password, guest_learner: str) -> dict:
    """Check the email and password, then move this browser's guest lessons into the account."""
    email = normalise_email(email)
    password = password if isinstance(password, str) else ""
    row = conn.execute("SELECT id, email, password_hash, learner_id FROM users WHERE email = ?", (email,)).fetchone()
    if not row:
        check_password_hash(_DUMMY_HASH, password)
        raise AccountError(WRONG_LOGIN, 401)
    if not check_password_hash(row["password_hash"], password):
        raise AccountError(WRONG_LOGIN, 401)
    moved = _move_guest_lessons(conn, guest_learner, row["learner_id"])
    return {"id": row["id"], "email": row["email"], "learner_id": row["learner_id"], "moved": moved}


def find(conn, user_id) -> dict | None:
    row = conn.execute("SELECT id, email, learner_id FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None
