"""Chooses the LLM provider, using the LLM_PROVIDER setting.

    LLM_PROVIDER=fake     pre-written replies only (default; no key needed)
    LLM_PROVIDER=gemini   Google Gemini, with the fake tutor as a labelled
                          backup if Gemini can't be reached

Any other provider can be added as another class with the same ``generate``
method; the teaching engine does not change.
"""

import os

from .base import LLMProvider, ProviderError
from .fake import FakeProvider
from .fallback import FallbackProvider
from .gemini import GeminiProvider


def get_provider() -> LLMProvider:
    choice = os.environ.get("LLM_PROVIDER", "fake").strip().lower()
    if choice == "fake":
        return FakeProvider()
    if choice == "gemini":
        return FallbackProvider(GeminiProvider(), FakeProvider())
    raise ProviderError(f"Unknown LLM_PROVIDER {choice!r}. Use 'fake' or 'gemini'.")


__all__ = ["LLMProvider", "ProviderError", "FakeProvider", "FallbackProvider", "GeminiProvider", "get_provider"]
