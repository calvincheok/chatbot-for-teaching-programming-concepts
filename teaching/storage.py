"""SQLite storage for sessions, messages and events.

Messages are only ever added, never changed, so every conversation can be
reviewed later. Events record the teaching decisions (the level chosen, each
re-explanation), and llm_calls records every provider call so real usage
can be measured once a paid API is connected.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL,
    concept TEXT NOT NULL,
    stage TEXT NOT NULL,              -- assess | teach | check | complete (older sessions: discuss)
    level TEXT,                       -- beginner | some_experience
    level_reason TEXT,
    gaps TEXT NOT NULL DEFAULT '[]',
    questions_asked INTEGER NOT NULL DEFAULT 0,
    reexplains INTEGER NOT NULL DEFAULT 0,
    part INTEGER NOT NULL DEFAULT 0,  -- which lesson part is being taught (1-based)
    checks_asked INTEGER NOT NULL DEFAULT 0,
    checks_correct INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    role TEXT NOT NULL,               -- learner | tutor | app
    content TEXT NOT NULL,
    task TEXT,                        -- which teaching step produced it
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    kind TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    provider TEXT NOT NULL,
    model TEXT,                       -- e.g. gemini-flash-lite-latest; empty for the fake tutor
    task TEXT NOT NULL,
    ok INTEGER NOT NULL,
    error TEXT,
    duration_ms INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

-- Learner accounts (FYP2, report Section 3.5.3). Only the email is kept about the
-- learner; the password is stored as a salted hash. learner_id is the id the
-- account's sessions are filed under (sessions.learner_id).
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    learner_id TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

-- A repeated request id returns the first answer instead of running twice.
CREATE TABLE IF NOT EXISTS requests (
    request_id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL,
    response TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Columns added after the first version. Older databases get them on start-up.
ADDED_COLUMNS = {
    "sessions": {
        "checks_asked": "INTEGER NOT NULL DEFAULT 0",
        "checks_correct": "INTEGER NOT NULL DEFAULT 0",
        "part": "INTEGER NOT NULL DEFAULT 0",
    },
    "llm_calls": {
        "model": "TEXT",
    },
}


def init(path: str) -> None:
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
        for table, columns in ADDED_COLUMNS.items():
            existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
            for name, definition in columns.items():
                if name not in existing:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
    finally:
        conn.close()


def dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def loads(value, default=None):
    return json.loads(value) if value else default
