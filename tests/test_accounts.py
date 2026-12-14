"""Tests for learner accounts (FYP2 Sprint 5, report Section 3.5.3, FR13 and NFR7).

They use the fake tutor, so they never call Gemini.
"""

import os
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from teaching import storage
from teaching.providers.fake import FakeProvider

HEADERS = {"X-Requested-With": "fyp-chat"}
PASSWORD = "correct horse 42"


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "t.db")
        self.app = create_app(self.db, FakeProvider())
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, url, client=None, expect=200, **body):
        res = (client or self.client).post(url, json=body, headers=HEADERS)
        self.assertEqual(res.status_code, expect, res.get_json())
        return res.get_json()

    def start_lesson(self, client=None, concept="variables"):
        return self.post("/api/sessions", client=client, concept=concept, request_id=uuid.uuid4().hex)

    def me(self, client=None):
        return (client or self.client).get("/api/me").get_json()["email"]

    def sessions(self, client=None):
        return (client or self.client).get("/api/sessions").get_json()

    # ---- registering and logging in --------------------------------------
    def test_register_logs_in_and_keeps_only_the_email_and_a_hash(self):
        self.assertIsNone(self.me())
        result = self.post("/api/register", email="  Learner@Example.com ", password=PASSWORD)
        self.assertEqual(result["email"], "learner@example.com")
        self.assertEqual(self.me(), "learner@example.com")
        conn = storage.connect(self.db)
        row = dict(conn.execute("SELECT * FROM users").fetchone())
        conn.close()
        self.assertEqual(set(row), {"id", "email", "password_hash", "learner_id", "created_at"})
        self.assertNotIn(PASSWORD, row["password_hash"])
        self.assertTrue(row["password_hash"].startswith(("scrypt:", "pbkdf2:")))

    def test_invalid_registration_says_what_to_fix(self):
        err = self.post("/api/register", expect=400, email="not-an-email", password="short")
        self.assertIn("valid email", err["error"])
        self.assertIn("at least 8 characters", err["error"])
        self.assertIsNone(self.me())

    def test_email_can_only_be_used_once(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        other = self.app.test_client()
        err = self.post("/api/register", client=other, expect=409, email="A@example.com", password=PASSWORD)
        self.assertIn("already exists", err["error"])

    def test_wrong_password_or_unknown_email_gets_the_same_message(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        self.post("/api/logout")
        wrong = self.post("/api/login", expect=401, email="a@example.com", password="wrong password")
        unknown = self.post("/api/login", expect=401, email="b@example.com", password=PASSWORD)
        self.assertEqual(wrong["error"], "Incorrect email or password.")
        self.assertEqual(wrong["error"], unknown["error"])
        self.assertIsNone(self.me())

    def test_account_requests_from_other_websites_are_blocked(self):
        res = self.client.post("/api/register", json={"email": "a@example.com", "password": PASSWORD})
        self.assertEqual(res.status_code, 403)

    def test_passwords_are_never_saved_with_the_request_log(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD, request_id=uuid.uuid4().hex)
        conn = storage.connect(self.db)
        saved = [r["response"] for r in conn.execute("SELECT response FROM requests")]
        conn.close()
        self.assertFalse(any(PASSWORD in s for s in saved))

    # ---- lessons follow the account ----------------------------------------
    def test_guest_lessons_move_into_the_account_on_register(self):
        lesson = self.start_lesson()
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        self.assertEqual([s["id"] for s in self.sessions()], [lesson["session"]["id"]])

    def test_progress_follows_the_learner_to_another_device(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        lesson = self.start_lesson(concept="functions")
        phone = self.app.test_client()                      # another browser, with its own guest cookie
        self.assertEqual(self.sessions(phone), [])
        self.post("/api/login", client=phone, email="a@example.com", password=PASSWORD)
        self.assertEqual([s["id"] for s in self.sessions(phone)], [lesson["session"]["id"]])
        sid = lesson["session"]["id"]
        state = self.post(f"/api/sessions/{sid}/messages", client=phone, text="No, never", request_id=uuid.uuid4().hex)
        self.assertEqual(state["session"]["questions_asked"], 2)

    def test_logging_in_on_a_browser_with_guest_lessons_keeps_both(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        self.start_lesson(concept="operators")
        laptop = self.app.test_client()
        guest_lesson = self.start_lesson(client=laptop, concept="control_flow")
        self.post("/api/login", client=laptop, email="a@example.com", password=PASSWORD)
        concepts = sorted(s["concept"] for s in self.sessions(laptop))
        self.assertEqual(concepts, ["control_flow", "operators"])
        self.assertIn(guest_lesson["session"]["id"], [s["id"] for s in self.sessions()])

    def test_logout_hides_the_account_lessons(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        lesson = self.start_lesson()
        self.post("/api/logout")
        self.assertIsNone(self.me())
        self.assertEqual(self.sessions(), [])
        sid = lesson["session"]["id"]
        self.assertEqual(self.client.get(f"/api/sessions/{sid}").status_code, 404)

    def test_other_learners_cannot_open_an_account_lesson(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        sid = self.start_lesson()["session"]["id"]
        other = self.app.test_client()
        self.post("/api/register", client=other, email="b@example.com", password=PASSWORD)
        self.assertEqual(other.get(f"/api/sessions/{sid}").status_code, 404)

    def test_login_survives_a_restart(self):
        self.post("/api/register", email="a@example.com", password=PASSWORD)
        cookie = self.client.get_cookie("session")
        restarted = create_app(self.db, FakeProvider()).test_client()
        restarted.set_cookie("session", cookie.value)
        self.assertEqual(self.me(restarted), "a@example.com")


if __name__ == "__main__":
    unittest.main()
