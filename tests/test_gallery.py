import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.main import app, state
from app.core.models import ProductImage


class GalleryTest(unittest.TestCase):
    def setUp(self):
        image_dir = tempfile.TemporaryDirectory()
        self.addCleanup(image_dir.cleanup)
        path = Path(image_dir.name) / "BOOT-001" / "side_left.png"
        path.parent.mkdir()
        path.write_bytes(b"test image")
        static = next(route.app for route in app.routes if route.name == "images")
        for attribute, value in (("directory", image_dir.name), ("config_checked", False)):
            patcher = patch.object(static, attribute, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        catalog = {
            "BOOT-001": SimpleNamespace(images=[
                ProductImage(view="side_left", path="images/BOOT-001/side_left.png"),
                ProductImage(view="detail", path="images/BOOT-001/detail photo.png"),
            ]),
            "EMPTY": SimpleNamespace(images=[]),
        }
        agent = SimpleNamespace(engine=SimpleNamespace(catalog=catalog))
        patcher = patch.object(state, "agent", agent, create=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_gallery_returns_views_and_fetchable_urls(self):
        for prefix in ("", "/api"):
            with self.subTest(prefix=prefix):
                response = self.client.get(f"{prefix}/boots/BOOT-001/gallery")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), [
                    {"view": "side_left", "url": "/images/BOOT-001/side_left.png"},
                    {"view": "detail", "url": "/images/BOOT-001/detail%20photo.png"},
                ])
                self.assertEqual(self.client.get(response.json()[0]["url"]).status_code, 200)

    def test_empty_and_unknown_boots(self):
        response = self.client.get("/boots/EMPTY/gallery")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

        response = self.client.get("/boots/UNKNOWN/gallery")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Boot not found"})


if __name__ == "__main__":
    unittest.main()
