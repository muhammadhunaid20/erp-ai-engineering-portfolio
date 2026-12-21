import importlib.util
import io
import json
import pathlib
import urllib.error

import pytest

PATH = pathlib.Path(__file__).resolve().parents[1] / "applications/odoo/ai_odoo20/models/llm_provider.py"
spec = importlib.util.spec_from_file_location("llm_provider", PATH)
llm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(llm)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_missing_key_raises():
    with pytest.raises(llm.LLMError):
        llm.get_provider("anthropic", "")


def test_unknown_provider_raises():
    with pytest.raises(llm.LLMError):
        llm.get_provider("nope", "k")


def test_generate_returns_text_and_sends_headers():
    seen = {}

    def opener(req, timeout=None):
        seen["headers"] = {k.lower(): v for k, v in req.header_items()}
        seen["body"] = json.loads(req.data)
        return FakeResponse(json.dumps({"content": [{"type": "text", "text": "Hello"}]}).encode())

    p = llm.get_provider("anthropic", "test-key", opener=opener)
    assert p.generate("Hi", system="sys") == "Hello"
    assert seen["headers"]["x-api-key"] == "test-key"
    assert seen["body"]["messages"][0]["content"] == "Hi"
    assert seen["body"]["system"] == "sys"


def test_http_error_hides_key():
    def opener(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 401, "unauthorized", {}, None)

    p = llm.get_provider("anthropic", "secret-key", opener=opener)
    with pytest.raises(llm.LLMError) as exc:
        p.generate("Hi")
    assert "secret-key" not in str(exc.value)
