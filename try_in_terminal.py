"""Chat with the teaching engine in the terminal, before the web page exists.

Run:  python try_in_terminal.py [topic]     topic: variables (default), operators, control_flow
Type your replies. Type 'quit' to stop. Uses the tutor set in .env (the fake one if there's no .env).
"""

import os
import re
import sys
import tempfile

from app import load_env_file
from teaching.engine import EngineError, TeachingEngine
from teaching.providers import ProviderError, get_provider


def show(message: dict) -> None:
    who = {"tutor": "Tutor", "app": "App", "learner": "You"}[message["role"]]
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", message["content"])
    print(f"\n[{who}] {text}")


def main() -> None:
    db = os.path.join(tempfile.gettempdir(), "fyp_terminal_try.db")
    load_env_file()
    try:
        provider = get_provider()
    except ProviderError as exc:
        print(exc)
        return
    print(f"Tutor: {getattr(provider, 'label', provider.name)}")
    engine = TeachingEngine(db, provider)
    learner = "terminal-learner".ljust(32, "x")
    topic = sys.argv[1] if len(sys.argv) > 1 else "variables"
    try:
        state = engine.start(learner, topic)
    except EngineError as exc:
        print(exc.message)
        return
    for m in state["messages"]:
        show(m)
    seen = len(state["messages"])
    while True:
        try:
            text = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit"}:
            break
        try:
            state = engine.send(state["session"]["id"], learner, text)
        except EngineError as exc:
            print(f"\n[Error] {exc.message}")
            continue
        for m in state["messages"][seen:]:
            if m["role"] != "learner":
                show(m)
        seen = len(state["messages"])
        s = state["session"]
        print(f"\n  (stage: {s['stage']}, level: {s['level'] or 'not decided yet'}, re-explanations: {s['reexplains']}, "
              f"checks correct: {s['checks_correct']} of {s['checks_asked']} asked)")


if __name__ == "__main__":
    main()
