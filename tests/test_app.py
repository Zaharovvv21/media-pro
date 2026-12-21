import os
import tempfile
import unittest
import app as service

class MediaProApiTests(unittest.TestCase):
    def setUp(self):
        handle, self.db_path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(handle)
        self.old = (service.DB_PATH, service.ADMIN_API_KEY, service.BOT_TOKEN, service.ADMIN_CHAT_ID)
        service.DB_PATH, service.ADMIN_API_KEY = self.db_path, "test-admin-key"
        service.BOT_TOKEN, service.ADMIN_CHAT_ID = "", ""
        service.init_db()
        self.client = service.app.test_client()

    def tearDown(self):
        service.DB_PATH, service.ADMIN_API_KEY, service.BOT_TOKEN, service.ADMIN_CHAT_ID = self.old
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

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

    def test_webhook_requires_secret(self):
        self.assertEqual(self.client.post("/telegram/webhook", json={}).status_code, 403)

if __name__ == "__main__":
    unittest.main()
