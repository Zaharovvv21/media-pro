import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class PwaAssetsTests(unittest.TestCase):
    def test_manifest_has_install_metadata(self):
        manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "MEDIA PRO — Digital Studio")
        self.assertEqual(manifest["display"], "standalone")
        self.assertTrue(manifest["start_url"])
        self.assertTrue(manifest["scope"])
        self.assertTrue(manifest["icons"])

    def test_customer_page_registers_relative_pwa_assets(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="manifest.webmanifest"', page)
        self.assertIn("serviceWorker.register('sw.js')", page)
        self.assertIn('href="icon.svg"', page)

    def test_worker_public_assets_include_customer_app_and_admin_dashboard(self):
        public = ROOT / "public"
        for name in ("index.html", "manifest.webmanifest", "sw.js", "icon.svg", "admin.html"):
            self.assertTrue((public / name).is_file(), name)
        self.assertEqual((public / "index.html").read_text(encoding="utf-8"),
                         (ROOT / "index.html").read_text(encoding="utf-8"))

    def test_service_worker_does_not_cache_api_requests(self):
        worker = (ROOT / "sw.js").read_text(encoding="utf-8")
        self.assertIn("request.method!=='GET'", worker)
        self.assertIn("url.origin!==self.location.origin", worker)
        self.assertIn("url.pathname.includes('/api/')", worker)
        self.assertIn("APP_ROOT", worker)


if __name__ == "__main__":
    unittest.main()
