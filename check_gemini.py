"""Check that the Gemini API works with your key, before running the app.

Run:  python check_gemini.py

It reads GEMINI_API_KEY (and GEMINI_MODEL, if set) from .env, then:
  1. lists the Flash models your key can use,
  2. sends one normal request and one JSON request, using the app's real
     prompts, and shows the replies and how long they took.

Each check uses 2 requests from the free quota.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

from app import load_env_file
from teaching import prompts
from teaching.concepts import CONCEPTS
from teaching.providers.base import ProviderError
from teaching.providers.gemini import DEFAULT_MODEL, GeminiProvider


def list_models(key: str) -> list[str]:
    request = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
        headers={"x-goog-api-key": key})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    return sorted(m["name"].removeprefix("models/") for m in data.get("models", [])
                  if "generateContent" in m.get("supportedGenerationMethods", []))


def timed(provider, task, system, history):
    started = time.monotonic()
    reply = provider.generate(task, system, history)
    return reply, time.monotonic() - started


def main() -> None:
    load_env_file()
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key or key == "paste-your-key-here":
        sys.exit("GEMINI_API_KEY is missing. Copy .env.example to .env and paste your key in it.")

    print("1. Models your key can use (Flash only):")
    try:
        names = [n for n in list_models(key) if "flash" in n]
    except urllib.error.HTTPError as exc:
        sys.exit(f"   Failed with HTTP {exc.code}. The key is probably wrong. {exc.read().decode('utf-8', 'replace')[:300]}")
    except urllib.error.URLError as exc:
        sys.exit(f"   Couldn't reach Google ({exc.reason}). Check the internet connection.")
    for name in names:
        print("   -", name)

    provider = GeminiProvider()
    print(f"\n2. Testing model: {provider.model}" + ("  (Google's newest Flash)" if provider.model == DEFAULT_MODEL else ""))
    concept = CONCEPTS["variables"]
    try:
        system = prompts.system_prompt("diagnostic_question", concept, number=1, total=3,
                                       focus=prompts.diagnostic_focus(concept, 1))
        reply, seconds = timed(provider, "diagnostic_question", system, [])
        print(f"\n   Diagnostic question ({seconds:.1f}s):\n   {reply.strip()}")

        system = prompts.system_prompt("respond", concept, level_description=prompts.LEVELS["beginner"])
        history = [{"role": "assistant", "content": "A variable is a named box that holds a value. Does that make sense?"},
                   {"role": "user", "content": "what is the difference between a float and an int?"}]
        reply, seconds = timed(provider, "respond", system, history)
        data = json.loads(reply)
        print(f"\n   JSON reply ({seconds:.1f}s): intent = {data.get('intent')!r}\n   {data.get('reply', '').strip()}")
    except ProviderError as exc:
        sys.exit(f"\n   Failed: {exc}\n   If the model name is the problem, set GEMINI_MODEL in .env to one from the list above.")
    except ValueError:
        sys.exit("\n   The JSON reply wasn't valid JSON. Try another model from the list above.")

    print("\nAll good. Set LLM_PROVIDER=gemini in .env and run: python app.py")


if __name__ == "__main__":
    main()
