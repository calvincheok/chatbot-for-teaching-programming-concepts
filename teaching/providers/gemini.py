"""Google Gemini provider, using the Gemini API's REST endpoint directly.

No extra package is needed: it uses Python's built-in urllib. The API key
is read from the GEMINI_API_KEY environment variable (or the .env file, see
app.py) and only ever stays on the server.

Settings (environment variables):
    GEMINI_API_KEY   required
    GEMINI_MODEL     optional, default "gemini-flash-latest" (Google's alias
                     for its newest Flash model). Run `python check_gemini.py`
                     to see which models your key can use.
"""

from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request

from .base import LLMProvider, ProviderError

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-flash-latest"

# Tasks whose reply must be JSON (see prompts.py). Gemini can be told to return JSON only.
JSON_TASKS = {"classify_level", "teach_turn", "grade_check"}
# Tasks that mainly make a decision get a lower temperature. teach_turn is JSON too, but it also
# writes the next lesson part, so it keeps the normal, livelier temperature.
LOW_TEMPERATURE_TASKS = {"classify_level", "grade_check"}

# Gemini expects the conversation to start and end with the user. These fill the gaps.
OPENING_TURN = "(The learner has opened the lesson.)"
CONTINUE_TURN = "(Continue with the current task.)"


def to_contents(history: list[dict]) -> list[dict]:
    """Convert the engine's history into Gemini's ``contents``.

    Roles become "user" and "model", back-to-back messages from the same
    side are joined, and the list always starts and ends with a user turn.
    """
    contents: list[dict] = []
    for message in history:
        role = "model" if message["role"] == "assistant" else "user"
        text = message["content"]
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"][0]["text"] += "\n\n" + text
        else:
            contents.append({"role": role, "parts": [{"text": text}]})
    if not contents or contents[0]["role"] != "user":
        contents.insert(0, {"role": "user", "parts": [{"text": OPENING_TURN}]})
    if contents[-1]["role"] != "user":
        contents.append({"role": "user", "parts": [{"text": CONTINUE_TURN}]})
    return contents


def build_request(task: str, system_prompt: str, history: list[dict]) -> dict:
    config: dict = {"temperature": 0.4 if task in LOW_TEMPERATURE_TASKS else 0.7}
    if task in JSON_TASKS:
        config["responseMimeType"] = "application/json"
    return {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": to_contents(history),
        "generationConfig": config,
    }


def read_reply(data: dict) -> str:
    """Pull the reply text out of a generateContent response, or explain why there is none."""
    blocked = (data.get("promptFeedback") or {}).get("blockReason")
    if blocked:
        raise ProviderError(f"Gemini refused the request ({blocked}).")
    candidates = data.get("candidates") or []
    if not candidates:
        raise ProviderError("Gemini returned no reply.")
    candidate = candidates[0]
    parts = (candidate.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if not text.strip():
        reason = candidate.get("finishReason", "unknown")
        raise ProviderError(f"Gemini returned an empty reply (finish reason: {reason}).")
    return text


def explain_http_error(status: int, body: str) -> str:
    try:
        message = json.loads(body).get("error", {}).get("message", "")
    except (ValueError, AttributeError):
        message = ""
    hints = {
        400: "check the API key and model name",
        401: "the API key is not valid",
        402: "this key's Google project is on prepaid billing with no credit left; use a key from a free-tier project or add credit in AI Studio",
        403: "the API key is not allowed to use this model",
        404: "this model name doesn't exist for your key; run check_gemini.py to list the ones you can use",
        429: "the free quota is used up for now; wait a minute or try again tomorrow",
        500: "Gemini had an internal error; try again",
        503: "Gemini is overloaded right now; try again",
    }
    hint = hints.get(status, "unexpected error")
    return f"Gemini error {status}: {hint}." + (f" ({message[:200]})" if message else "")


class GeminiProvider(LLMProvider):
    name = "gemini"
    label = "Gemini"
    is_fake = False

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: float = 30):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not self.api_key:
            raise ProviderError("GEMINI_API_KEY is not set. Put it in the .env file (see README).")
        self.model = model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
        self.label = f"Gemini ({self.model})"
        self.timeout = timeout

    def _post(self, url: str, body: dict) -> dict:
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise ProviderError(explain_http_error(exc.code, exc.read().decode("utf-8", "replace"))) from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
            raise ProviderError(f"Couldn't reach Gemini ({getattr(exc, 'reason', exc)}). Check the internet connection.") from exc
        except ValueError as exc:
            raise ProviderError("Gemini sent a reply that isn't valid JSON.") from exc

    def generate(self, task, system_prompt, history):
        data = self._post(API_URL.format(model=self.model), build_request(task, system_prompt, history))
        return read_reply(data)
