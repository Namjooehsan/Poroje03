"""Smoke tests for the Global Post Engine's safe intake behavior."""
import os
import tempfile
import unittest

_test_db = tempfile.TemporaryDirectory()
os.environ.update({
    "APP_SECRET": "test-only-secret",
    "DATABASE_URL": "",
    "DATABASE_PATH": os.path.join(_test_db.name, "tests.sqlite3"),
    "BUFFER_API_KEY": "",
    "GLOBAL_PROVIDERS": "facebook,pinterest",
    "IRAN_PROVIDERS": "",
    "ENABLE_LIVE_PUBLISHING": "false",
    "AUTO_PUBLISH": "false",
})

import app as engine  # noqa: E402


class IntakeSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = engine.app.test_client()
        self.headers = {"X-App-Secret": "test-only-secret"}

    def test_health_reports_draft_only(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["draft_only"])
        self.assertFalse(payload["auto_publish"])

    def test_post_requires_secret(self):
        response = self.client.post("/api/posts", json={"text": "hello"})
        self.assertEqual(response.status_code, 401)

    def test_post_rejects_empty_text(self):
        response = self.client.post(
            "/api/posts", headers=self.headers, json={"text": "   "}
        )
        self.assertEqual(response.status_code, 400)

    def test_post_rejects_non_https_media(self):
        response = self.client.post(
            "/api/posts",
            headers=self.headers,
            json={"text": "hello", "media": ["http://example.com/image.jpg"]},
        )
        self.assertEqual(response.status_code, 400)

    def test_global_post_waits_for_buffer_credentials_without_publishing(self):
        response = self.client.post(
            "/api/posts",
            headers=self.headers,
            json={"text": "CI smoke test", "scope": "global", "media": []},
        )
        self.assertEqual(response.status_code, 202)
        payload = response.get_json()
        self.assertEqual(payload["status"], "queued")
        statuses = {item["status"] for item in payload["schedule"]}
        self.assertIn("queued", statuses)
        self.assertIn("skipped", statuses)
        self.assertNotIn("error", statuses)

    def test_iran_only_post_is_blocked_without_verified_adapter(self):
        response = self.client.post(
            "/api/posts",
            headers=self.headers,
            json={"text": "محتوای آزمایشی", "scope": "iran_only", "media": []},
        )
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.get_json()["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
