"""How long the AI takes to reply, read from the llm_calls table. It never changes the database.

    py report_speed.py                                   data/teaching.db, 15-second target
    py report_speed.py data/teaching-backup-before-demo.db --target 10

Two tables:
  per call      for each model and task: calls, failed calls, average, median and slowest
                time, and how many calls went over the target
  per message   how long the learner waited after sending a message. One message can need
                two AI calls (for example marking a check answer, then asking the next check
                question), so the wait is the two added together. Messages whose calls
                included a failure are left out (the learner had to send them again). So
                are messages where the same task ran twice: before the call log recorded
                rejected replies as failures, that was the only sign of a retry.

Calls logged before the model column was added show the provider name (e.g. "gemini") instead.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import statistics
from collections import defaultdict
from pathlib import Path

DEFAULT_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "teaching.db")


def open_read_only(path: str) -> sqlite3.Connection:
    if not os.path.exists(path):
        raise SystemExit(f"No database at {path}.")
    conn = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def who(row) -> str:
    """The model if it was recorded, otherwise the provider (backup replies are marked)."""
    if row["model"]:
        return row["model"]
    provider = row["provider"] or "?"
    return provider.split(" (")[0] + (" (backup)" if "backup" in provider else "")


def load_calls(conn) -> list[dict]:
    columns = {r["name"] for r in conn.execute("PRAGMA table_info(llm_calls)")}
    model = "model" if "model" in columns else "NULL AS model"
    rows = conn.execute(f"SELECT id, session_id, provider, {model}, task, ok, duration_ms, created_at FROM llm_calls ORDER BY id")
    return [dict(r) for r in rows]


def summarise(seconds: list[float], target: float) -> dict:
    return {"n": len(seconds), "avg": statistics.mean(seconds), "median": statistics.median(seconds),
            "max": max(seconds), "over": sum(1 for s in seconds if s > target)}


def per_call(calls: list[dict], target: float) -> list[dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for call in calls:
        groups[(who(call), call["task"])].append(call)
    out = []
    for (name, task), items in sorted(groups.items()):
        stats = summarise([c["duration_ms"] / 1000 for c in items], target)
        out.append({"who": name, "task": task, "failed": sum(1 for c in items if not c["ok"]), **stats})
    return out


def message_waits(conn, calls: list[dict]) -> tuple[list[dict], int]:
    """Group each session's calls under the learner message they answered.

    A learner message is saved after its AI calls finish, so a call belongs to the
    first learner message in its session saved at or after the call. Returns the
    waits and how many messages were left out because they included a retry.
    """
    learner = defaultdict(list)
    for r in conn.execute("SELECT session_id, created_at FROM messages WHERE role = 'learner' ORDER BY id"):
        learner[r["session_id"]].append(r["created_at"])
    turns: dict[tuple, list[dict]] = defaultdict(list)
    for call in calls:
        times = learner.get(call["session_id"], [])
        index = next((i for i, t in enumerate(times) if t >= call["created_at"]), None)
        if index is not None:
            turns[(call["session_id"], index)].append(call)
    waits, retried = [], 0
    for items in turns.values():
        tasks = [c["task"] for c in items]
        if not all(c["ok"] for c in items) or len(set(tasks)) < len(tasks):
            retried += 1
            continue
        waits.append({"who": who(items[0]), "tasks": " + ".join(tasks),
                      "seconds": sum(c["duration_ms"] for c in items) / 1000})
    return waits, retried


def per_message(waits: list[dict], target: float) -> list[dict]:
    groups: dict[tuple, list[float]] = defaultdict(list)
    for w in waits:
        groups[(w["who"], w["tasks"])].append(w["seconds"])
    return [{"who": name, "tasks": tasks, **summarise(secs, target)} for (name, tasks), secs in sorted(groups.items())]


def table(rows: list[dict], columns: list[tuple[str, str]]) -> str:
    def fmt(value):
        return f"{value:.1f}" if isinstance(value, float) else str(value)
    cells = [[title for _, title in columns]] + [[fmt(r[key]) for key, _ in columns] for r in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(columns))]
    lines = ["  ".join(cell.ljust(w) if i < 2 else cell.rjust(w) for i, (cell, w) in enumerate(zip(row, widths))) for row in cells]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Report AI reply times from the llm_calls table (read-only).")
    parser.add_argument("db", nargs="?", default=DEFAULT_DB, help="SQLite database (default: data/teaching.db)")
    parser.add_argument("--target", type=float, default=15.0, help="target reply time in seconds (default: 15)")
    args = parser.parse_args(argv)

    conn = open_read_only(args.db)
    try:
        calls = load_calls(conn)
        if not calls:
            print("No AI calls recorded yet.")
            return
        waits, retried = message_waits(conn, calls)
    finally:
        conn.close()

    target = args.target
    print(f"Database: {args.db}")
    print(f"{len(calls)} calls from {calls[0]['created_at']} to {calls[-1]['created_at']}. Target: {target:g} s. Times in seconds.\n")
    print("Per call")
    print(table(per_call(calls, target), [("who", "model"), ("task", "task"), ("n", "calls"), ("failed", "failed"),
                                          ("avg", "avg"), ("median", "median"), ("max", "max"), ("over", f"over {target:g}s")]))
    if waits:
        seconds = [w["seconds"] for w in waits]
        over = sum(1 for s in seconds if s > target)
        print("\nPer learner message (the wait after pressing Send)")
        print(table(per_message(waits, target), [("who", "model"), ("tasks", "AI calls"), ("n", "messages"),
                                                 ("avg", "avg"), ("median", "median"), ("max", "max"), ("over", f"over {target:g}s")]))
        print(f"\nAll {len(seconds)} messages: average {statistics.mean(seconds):.1f} s, slowest {max(seconds):.1f} s, "
              f"{over} over {target:g} s ({over / len(seconds):.0%}).")
    if retried:
        print(f"Left out: {retried} message(s) whose calls included a failure or a retry.")


if __name__ == "__main__":
    main()
