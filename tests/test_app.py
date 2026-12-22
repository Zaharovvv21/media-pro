import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import app as service

class MediaProApiTests(unittest.TestCase):
    def setUp(self):
        handle, self.db_path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(handle)
        self.old = (service.DB_PATH, service.ADMIN_API_KEY, service.BOT_TOKEN, service.ADMIN_CHAT_ID,
                    service.ALLOWED_ORIGIN, service.WEBHOOK_SECRET)
        service.DB_PATH, service.ADMIN_API_KEY = self.db_path, "test-admin-key"
        service.BOT_TOKEN, service.ADMIN_CHAT_ID = "", ""
        service.ALLOWED_ORIGIN, service.WEBHOOK_SECRET = "https://studio.example", "test-webhook-secret"
        service.init_db()
        self.client = service.app.test_client()

    def tearDown(self):
        (service.DB_PATH, service.ADMIN_API_KEY, service.BOT_TOKEN, service.ADMIN_CHAT_ID,
         service.ALLOWED_ORIGIN, service.WEBHOOK_SECRET) = self.old
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_customer_page_uses_same_origin_api(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("const API_BASE = window.location.origin;", page)
        self.assertNotIn("PASTE_YOUR_BACKEND_HTTPS_URL_HERE", page)

    def test_render_deploys_main_branch(self):
        config = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("branch: main", config)

    def test_customer_and_admin_pages_are_served(self):
        customer = self.client.get("/")
        admin = self.client.get("/admin")
        self.assertEqual(customer.status_code, 200)
        self.assertIn(b"MEDIA PRO", customer.data)
        self.assertEqual(admin.status_code, 200)
        self.assertIn(b"ADMIN", admin.data)

    def test_postgres_query_adapter_uses_psycopg_placeholders(self):
        class RecordingConnection:
            query = None
            params = None

            def execute(self, query, params=()):
                self.query = query
                self.params = params
                return self

        old_url = service.DATABASE_URL
        try:
            service.DATABASE_URL = "postgresql://example.invalid/media_pro"
            connection = RecordingConnection()
            service.execute(connection, "SELECT * FROM orders WHERE id=?", (17,))
            self.assertEqual(connection.query, "SELECT * FROM orders WHERE id=%s")
            self.assertEqual(connection.params, (17,))
        finally:
            service.DATABASE_URL = old_url

    def test_pwa_assets_are_served(self):
        for path in ("/manifest.webmanifest", "/sw.js", "/icon.svg"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["ok"])

    def test_create_and_admin_list(self):
        r = self.client.post("/api/orders", json={"name":"Test","contact":"@test","service":"Видео и монтаж","details":"demo"})
        self.assertEqual(r.status_code, 201)
        denied = self.client.get("/api/admin/orders")
        self.assertEqual(denied.status_code, 401)
        listed = self.client.get("/api/admin/orders", headers={"X-Admin-Key":"test-admin-key"})
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.get_json()["orders"]), 1)

    def test_reject_invalid_service(self):
        r = self.client.post("/api/orders", json={"name":"Test","contact":"@test","service":"invalid"})
        self.assertEqual(r.status_code, 400)

    def test_update_status(self):
        r = self.client.post("/api/orders", json={"name":"Test","contact":"@test","service":"Логотипы и дизайн"})
        order_id = r.get_json()["order_id"]
        updated = self.client.patch(f"/api/admin/orders/{order_id}", json={"status":"in_progress"}, headers={"X-Admin-Key":"test-admin-key"})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["status"], "in_progress")

    def test_cors_allows_only_configured_origin(self):
        allowed = self.client.get("/health", headers={"Origin": "https://studio.example"})
        denied = self.client.get("/health", headers={"Origin": "https://other.example"})
        self.assertEqual(allowed.headers.get("Access-Control-Allow-Origin"), "https://studio.example")
        self.assertIsNone(denied.headers.get("Access-Control-Allow-Origin"))

    def test_webhook_requires_secret(self):
        self.assertEqual(self.client.post("/telegram/webhook", json={}).status_code, 403)


    def test_webhook_rejects_wrong_secret(self):
        response = self.client.post(
            "/telegram/webhook", json={},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"}
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_callback_updates_existing_order(self):
        from unittest.mock import patch, Mock
        service.ADMIN_CHAT_ID = "12345"
        service.BOT_TOKEN = "test-bot-token"
        created = self.client.post("/api/orders", json={
            "name": "Test", "contact": "@test", "service": "Видео и монтаж"
        })
        order_id = created.get_json()["order_id"]
        payload = {"callback_query": {
            "id": "callback-2", "data": f"status:{order_id}:done",
            "from": {"id": 12345},
            "message": {"chat": {"id": 12345}, "message_id": 8}
        }}
        with patch.object(service.requests, "post") as post:
            post.return_value = Mock()
            response = self.client.post(
                "/telegram/webhook", json=payload,
                headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"}
            )
        self.assertEqual(response.status_code, 200)
        with service.db() as conn:
            row = conn.execute("SELECT status FROM orders WHERE id=?", (order_id,)).fetchone()
        self.assertEqual(row["status"], "done")
        self.assertEqual(post.call_count, 2)

    def test_admin_callback_does_not_confirm_missing_order(self):
        from unittest.mock import patch, Mock
        service.ADMIN_CHAT_ID = "12345"
        service.BOT_TOKEN = "test-bot-token"
        payload = {"callback_query": {
            "id": "callback-3", "data": "status:999999:done",
            "from": {"id": 12345},
            "message": {"chat": {"id": 12345}, "message_id": 9}
        }}
        with patch.object(service.requests, "post") as post:
            post.return_value = Mock()
            response = self.client.post(
                "/telegram/webhook", json=payload,
                headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["order_found"])
        post.assert_called_once()

    def test_webhook_ignores_non_admin_callback(self):
        service.ADMIN_CHAT_ID = "12345"
        created = self.client.post("/api/orders", json={
            "name": "Test", "contact": "@test", "service": "Видео и монтаж"
        })
        order_id = created.get_json()["order_id"]
        payload = {"callback_query": {
            "id": "callback-1", "data": f"status:{order_id}:done",
            "from": {"id": 99999},
            "message": {"chat": {"id": 12345}, "message_id": 7}
        }}
        response = self.client.post(
            "/telegram/webhook", json=payload,
            headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"}
        )
        self.assertEqual(response.status_code, 200)
        with service.db() as conn:
            row = conn.execute("SELECT status FROM orders WHERE id=?", (order_id,)).fetchone()
        self.assertEqual(row["status"], "new")

if __name__ == "__main__":
    unittest.main()
