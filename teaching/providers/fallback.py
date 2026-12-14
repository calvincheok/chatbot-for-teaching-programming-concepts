"""Uses a backup provider when the main one fails, so a live demo doesn't stall.

Every reply that comes from the backup (the fake tutor) is clearly marked
as pre-written, so it is never mistaken for an AI reply. The engine's call
log also records which provider actually answered.

The backup can't always help: the fake tutor only knows its own questions,
so if the AI asked a check question and then fails, the fake tutor can't
mark the answer. The learner then sees the usual "send again" message.
"""

from __future__ import annotations

import json
import threading

from .base import LLMProvider, ProviderError

NOTE = "*(Pre-written reply: the AI tutor couldn't be reached.)*"


def mark(text: str) -> str:
    """Add the pre-written note to a reply, keeping JSON replies valid."""
    try:
        data = json.loads(text)
    except ValueError:
        return f"{text}\n\n{NOTE}"
    if isinstance(data, dict):
        for field in ("reply", "reason"):
            if isinstance(data.get(field), str):
                data[field] = f"{data[field]} {NOTE}"
                break
    return json.dumps(data, ensure_ascii=False)


class FallbackProvider(LLMProvider):
    is_fake = False

    def __init__(self, primary: LLMProvider, backup: LLMProvider):
        self.primary = primary
        self.backup = backup
        self.name = primary.name
        self.label = getattr(primary, "label", primary.name)
        self._local = threading.local()   # the web server handles requests in parallel threads

    @property
    def last_used(self) -> str:
        """Which provider answered the most recent call in this thread (read by the engine's call log)."""
        return getattr(self._local, "used", self.primary.name)

    @property
    def model(self) -> str | None:
        """The model that answered the most recent call in this thread (None when the fake tutor did)."""
        provider = self.primary if self.last_used == self.primary.name else self.backup
        return getattr(provider, "model", None)

    def generate(self, task, system_prompt, history):
        self._local.used = self.primary.name
        try:
            return self.primary.generate(task, system_prompt, history)
        except ProviderError as exc:
            error = str(exc)
        try:
            reply = self.backup.generate(task, system_prompt, history)
        except ProviderError:
            raise ProviderError(error) from None
        self._local.used = f"{self.backup.name} (backup, after: {error[:120]})"
        return mark(reply)
