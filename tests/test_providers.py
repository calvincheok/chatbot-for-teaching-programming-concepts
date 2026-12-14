"""Tests for the Gemini provider and the fake-tutor backup.

Gemini itself is never called here: the HTTP request is replaced by a stub,
so these tests check how requests are built and how replies and errors are
handled. Run `python check_gemini.py` to test against the real API.
"""

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, load_env_file
from teaching.providers import get_provider
from teaching.providers.base import LLMProvider, ProviderError
from teaching.providers.fake import FakeProvider
from teaching.providers.fallback import NOTE, FallbackProvider
from teaching.providers.gemini import (CONTINUE_TURN, OPENING_TURN, GeminiProvider, build_request,
                                       read_reply, to_contents)

HEADERS = {"X-Requested-With": "fyp-chat"}


def gemini_reply(text):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": "STOP"}]}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class AlwaysFails(LLMProvider):
    name = "broken"

    def generate(self, task, system_prompt, history):
        raise ProviderError("Gemini error 429: the free quota is used up for now.")


class GeminiRequestTests(unittest.TestCase):
    def test_history_becomes_gemini_contents(self):
        contents = to_contents([
            {"role": "assistant", "content": "Welcome"},
            {"role": "assistant", "content": "Question 1"},
            {"role": "user", "content": "No"},
        ])
        self.assertEqual([c["role"] for c in contents], ["user", "model", "user"])
        self.assertEqual(contents[0]["parts"][0]["text"], OPENING_TURN)
        self.assertEqual(contents[1]["parts"][0]["text"], "Welcome\n\nQuestion 1")   # same side joined

    def test_contents_always_end_with_the_user(self):
        contents = to_contents([{"role": "user", "content": "hi"}, {"role": "assistant", "content": "Let me explain again."}])
        self.assertEqual(contents[-1], {"role": "user", "parts": [{"text": CONTINUE_TURN}]})
        self.assertEqual(to_contents([])[0]["role"], "user")

    def test_json_tasks_ask_for_json(self):
        for task in ("classify_level", "teach_turn", "grade_check"):
            self.assertEqual(build_request(task, "S", [])["generationConfig"]["responseMimeType"], "application/json", task)
        self.assertNotIn("responseMimeType", build_request("teach_part", "S", [])["generationConfig"])
        self.assertEqual(build_request("teach_part", "SYSTEM", [])["systemInstruction"]["parts"][0]["text"], "SYSTEM")

    def test_teach_turn_keeps_the_normal_temperature(self):
        self.assertEqual(build_request("teach_turn", "S", [])["generationConfig"]["temperature"], 0.7)
        self.assertEqual(build_request("teach_part", "S", [])["generationConfig"]["temperature"], 0.7)
        self.assertEqual(build_request("classify_level", "S", [])["generationConfig"]["temperature"], 0.4)
        self.assertEqual(build_request("grade_check", "S", [])["generationConfig"]["temperature"], 0.4)

    def test_reply_text_is_read_and_thoughts_skipped(self):
        data = {"candidates": [{"content": {"parts": [{"text": "thinking...", "thought": True}, {"text": "Hello"}]}}]}
        self.assertEqual(read_reply(data), "Hello")

    def test_blocked_or_empty_replies_are_errors(self):
        with self.assertRaisesRegex(ProviderError, "SAFETY"):
            read_reply({"promptFeedback": {"blockReason": "SAFETY"}})
        with self.assertRaisesRegex(ProviderError, "MAX_TOKENS"):
            read_reply({"candidates": [{"content": {"parts": []}, "finishReason": "MAX_TOKENS"}]})
        with self.assertRaises(ProviderError):
            read_reply({})


class GeminiProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = GeminiProvider(api_key="test-key", model="test-model")

    def test_missing_key_is_a_clear_error(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with self.assertRaisesRegex(ProviderError, "GEMINI_API_KEY"):
                GeminiProvider()

    def test_successful_call(self):
        sent = {}

        def fake_urlopen(request, timeout):
            sent["url"], sent["key"], sent["body"] = request.full_url, request.get_header("X-goog-api-key"), json.loads(request.data)
            return FakeResponse(json.dumps(gemini_reply("Have you coded before?")).encode())

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            reply = self.provider.generate("diagnostic_question", "SYSTEM", [{"role": "user", "content": "hi"}])
        self.assertEqual(reply, "Have you coded before?")
        self.assertIn("/models/test-model:generateContent", sent["url"])
        self.assertEqual(sent["key"], "test-key")
        self.assertNotIn("test-key", sent["url"])   # the key travels in a header, not the URL

    def test_quota_error_is_explained(self):
        error = urllib.error.HTTPError("u", 429, "Too Many Requests", {}, io.BytesIO(b'{"error": {"message": "Quota exceeded"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaisesRegex(ProviderError, "429.*quota"):
                self.provider.generate("explain", "S", [])

    def test_no_internet_is_explained(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("no route")):
            with self.assertRaisesRegex(ProviderError, "internet"):
                self.provider.generate("explain", "S", [])


class FallbackTests(unittest.TestCase):
    def test_backup_reply_is_marked_as_pre_written(self):
        provider = FallbackProvider(AlwaysFails(), FakeProvider())
        system = "You are teaching one concept: Variables and Data Types (x).\nAsk diagnostic question number 1 of 3."
        reply = provider.generate("diagnostic_question", system, [])
        self.assertTrue(reply.endswith(NOTE))
        self.assertTrue(provider.last_used.startswith("fake (backup"))

    def test_marked_json_reply_stays_valid(self):
        provider = FallbackProvider(AlwaysFails(), FakeProvider())
        system = "one concept: Variables and Data Types (x). some programming experience. teaching part 1 of 3"
        data = json.loads(provider.generate("teach_turn", system, [{"role": "user", "content": "5"}]))
        self.assertEqual(data["intent"], "answered")
        self.assertIn(NOTE, data["reply"])

    def test_call_log_gets_the_model_that_answered(self):
        class Primary(FakeProvider):
            name, model = "gemini", "gemini-test-model"
        system = "You are teaching one concept: Variables and Data Types (x).\nAsk diagnostic question number 1 of 3."
        provider = FallbackProvider(Primary(), FakeProvider())
        provider.generate("diagnostic_question", system, [])
        self.assertEqual(provider.model, "gemini-test-model")
        failing = AlwaysFails()
        failing.model = "gemini-test-model"
        provider = FallbackProvider(failing, FakeProvider())
        provider.generate("diagnostic_question", system, [])
        self.assertIsNone(provider.model)          # the fake tutor answered

    def test_when_both_fail_the_ai_error_is_shown(self):
        provider = FallbackProvider(AlwaysFails(), AlwaysFails())
        with self.assertRaisesRegex(ProviderError, "quota"):
            provider.generate("explain", "S", [])

    def test_full_lesson_still_works_when_the_ai_is_down(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = create_app(os.path.join(tmp, "t.db"), FallbackProvider(AlwaysFails(), FakeProvider())).test_client()

            def post(url, **body):
                body["request_id"] = os.urandom(8).hex()
                res = client.post(url, json=body, headers=HEADERS)
                self.assertEqual(res.status_code, 200, res.get_json())
                return res.get_json()

            state = post("/api/sessions", concept="variables")
            self.assertFalse(state["fake_tutor"])
            sid = state["session"]["id"]
            for text in ["No, never", "I don't know", "not sure", "7", "float", "5", "str", "8"]:
                state = post(f"/api/sessions/{sid}/messages", text=text)
            self.assertEqual(state["session"]["stage"], "complete")
            tutor = [m["content"] for m in state["messages"] if m["role"] == "tutor" and m["task"] != "welcome"]
            self.assertTrue(all(NOTE in t for t in tutor))


class SettingsTests(unittest.TestCase):
    def test_provider_choice(self):
        with mock.patch.dict(os.environ, {"LLM_PROVIDER": "fake"}):
            self.assertIsInstance(get_provider(), FakeProvider)
        with mock.patch.dict(os.environ, {"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "k", "GEMINI_MODEL": "m"}):
            provider = get_provider()
            self.assertIsInstance(provider, FallbackProvider)
            self.assertEqual(provider.label, "Gemini (m)")
        with mock.patch.dict(os.environ, {"LLM_PROVIDER": "other"}):
            with self.assertRaises(ProviderError):
                get_provider()

    def test_env_file_is_read_without_overriding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, ".env")
            with open(path, "w") as f:
                f.write("# comment\nFYP_TEST_A='from file'\nFYP_TEST_B=from file\n")
            with mock.patch.dict(os.environ, {"FYP_TEST_B": "already set"}):
                load_env_file(path)
                self.assertEqual(os.environ["FYP_TEST_A"], "from file")
                self.assertEqual(os.environ["FYP_TEST_B"], "already set")
                os.environ.pop("FYP_TEST_A")


if __name__ == "__main__":
    unittest.main()
