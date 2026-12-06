from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize(
    ("public_url", "expected_url"),
    [(None, "http://backend:8000"), ("http://example.test:8000/", "http://example.test:8000")],
)
def test_api_docs_url_uses_browser_address(monkeypatch, public_url, expected_url):
    monkeypatch.setenv("API_URL", "http://backend:8000")
    if public_url is None:
        monkeypatch.delenv("PUBLIC_API_URL", raising=False)
    else:
        monkeypatch.setenv("PUBLIC_API_URL", public_url)

    ready = {
        "boots": 0,
        "embedders": {"text": "test", "image": "test"},
        "llm": "disabled",
    }

    def get(url, **kwargs):
        return Mock(json=Mock(return_value=ready if url.endswith("/ready") else []))

    with patch("requests.get", side_effect=get) as request:
        app = AppTest.from_file(Path(__file__).resolve().parent.parent / "ui" / "streamlit_app.py").run()

    assert not app.exception
    assert any(f"[API docs]({expected_url}/docs)" in caption.value for caption in app.caption)
    assert {call.args[0] for call in request.call_args_list} == {
        "http://backend:8000/ready",
        "http://backend:8000/boots",
    }
