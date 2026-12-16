import base64
import io
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image
from streamlit.testing.v1 import AppTest


def photo_bytes(color):
    buffer = io.BytesIO()
    Image.new("RGB", (2, 2), color).save(buffer, format="JPEG")
    return buffer.getvalue()


class StreamlitPhotoTest(unittest.TestCase):
    def setUp(self):
        ready = {"boots": 0, "embedders": {"text": "test", "image": "test"}, "llm": "disabled"}
        self.get = patch("requests.get", side_effect=lambda url, **kwargs: Mock(
            json=Mock(return_value=ready if url.endswith("/ready") else [])
        ))
        self.get.start()
        self.addCleanup(self.get.stop)
        response = {
            "answer": "No matches", "latency_ms": 1, "understood_by": "rules", "variant": "A",
            "tools_used": [], "filters_applied": {}, "results": [],
        }
        self.post = patch("requests.post", return_value=Mock(status_code=200, json=Mock(return_value=response)))
        self.request = self.post.start()
        self.addCleanup(self.post.stop)
        self.app = AppTest.from_file(Path(__file__).resolve().parent.parent / "ui" / "streamlit_app.py").run()
        self.assertFalse(self.app.exception)

    def choose(self, label):
        self.app.button(key="photo_menu_button").click().run()
        self.assertEqual(len(self.app.get("dialog")), 1)
        next(button for button in self.app.button if button.label == label).click().run()
        self.assertFalse(self.app.exception)

    def test_device_upload_keeps_multiple_photos(self):
        self.choose("Load photo from device")
        first, second = photo_bytes("red"), photo_bytes("blue")
        self.app.file_uploader[0].upload("first.jpg", first)
        self.app.file_uploader[0].upload("second.jpg", second).run()
        self.assertEqual(self.app.session_state["selected_photos"], [])
        next(button for button in self.app.button if button.label == "Use selected photos").click().run()
        self.assertEqual(self.app.session_state["selected_photos"], [first, second])
        self.assertEqual(len(self.app.get("dialog")), 0)
        next(button for button in self.app.button if button.label == "Search").click().run()

        payload = self.request.call_args.kwargs["json"]
        self.assertEqual(base64.b64decode(payload["image_base64"]), first)
        self.assertEqual([base64.b64decode(image) for image in payload["images_base64"]], [second])
        self.assertFalse(self.app.exception)

    def test_camera_retake_and_confirmation_control_search_image(self):
        self.choose("Take a photo")
        first, second = photo_bytes("red"), photo_bytes("blue")
        self.app.camera_input[0].upload("capture.jpg", first).run()
        self.assertEqual(self.app.session_state["camera_draft"], first)
        self.assertEqual(self.app.session_state["selected_photos"], [])
        next(button for button in self.app.button if button.label == "Retake").click().run()
        self.assertIsNone(self.app.session_state["camera_draft"])
        self.app.camera_input[0].upload("capture.jpg", second).run()
        next(button for button in self.app.button if button.label == "Use the photo").click().run()
        self.assertEqual(self.app.session_state["selected_photos"], [second])
        self.assertIsNone(self.app.session_state["camera_draft"])
        self.assertEqual(len(self.app.get("dialog")), 0)

        next(button for button in self.app.button if button.label == "Search").click().run()
        payload = self.request.call_args.kwargs["json"]
        self.assertEqual(base64.b64decode(payload["image_base64"]), second)
        self.assertEqual(payload["images_base64"], [])
        self.assertFalse(self.app.exception)

    def test_canceling_new_photo_keeps_previous_selection(self):
        self.choose("Take a photo")
        selected = photo_bytes("red")
        self.app.camera_input[0].upload("capture.jpg", selected).run()
        next(button for button in self.app.button if button.label == "Use the photo").click().run()
        self.choose("Load photo from device")
        self.app.file_uploader[0].upload("new.jpg", photo_bytes("blue")).run()
        self.app.text_area[0].set_value("hiking boots").run()
        self.assertEqual(self.app.session_state["selected_photos"], [selected])
        self.assertEqual(len(self.app.get("dialog")), 0)
        self.choose("Load photo from device")
        self.assertEqual(len(self.app.file_uploader), 1)
        next(button for button in self.app.button if button.label == "Use selected photos")
        self.assertEqual(self.app.session_state["selected_photos"], [selected])


if __name__ == "__main__":
    unittest.main()
