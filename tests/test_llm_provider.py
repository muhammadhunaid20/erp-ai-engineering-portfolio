import http.client
import http.server
import importlib.util
import io
import json
import pathlib
import threading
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


# --- Truncated, oversized, redirected and transient failures ---------------

SUCCESS = {
    "anthropic": {"content": [{"type": "text", "text": "ok"}]},
    "openai": {"choices": [{"message": {"content": "ok"}}]},
    "ollama": {"message": {"content": "ok"}, "done": True},
}
TRUNCATED = {
    "anthropic": {**SUCCESS["anthropic"], "stop_reason": "max_tokens"},
    "openai": {"choices": [{"message": {"content": "ok"}, "finish_reason": "length"}]},
    "ollama": {**SUCCESS["ollama"], "done_reason": "length"},
}


class RaisingResponse(FakeResponse):
    def read(self, *args):
        raise http.client.IncompleteRead(b"SECRET partial", 100)


@pytest.fixture(params=sorted(SUCCESS))
def name(request, monkeypatch):
    monkeypatch.setattr(llm, "RETRY_DELAY", 0)
    return request.param


def scripted(*steps):
    """An opener that returns or raises each step in turn."""
    remaining = list(steps)

    def opener(request, timeout):
        opener.calls += 1
        step = remaining.pop(0)
        if isinstance(step, Exception):
            raise step
        return step if isinstance(step, FakeResponse) else FakeResponse(json.dumps(step).encode())
    opener.calls = 0
    return opener


def http_error(code):
    return urllib.error.HTTPError("http://provider.test", code, "SECRET", {}, io.BytesIO(b"SECRET"))


def test_truncated_body_is_a_safe_error(name):
    with pytest.raises(llm.LLMError, match="invalid response") as raised:
        llm.get_provider(name, "k", opener=scripted(RaisingResponse())).generate("hi")
    assert "SECRET" not in str(raised.value)


def test_oversized_body_is_rejected(name, monkeypatch):
    monkeypatch.setattr(llm.read_bounded, "__defaults__", (10,))
    with pytest.raises(llm.LLMError, match="invalid response"):
        llm.get_provider(name, "k", opener=scripted(SUCCESS[name])).generate("hi")


def test_output_limit_is_disclosed(name):
    answer = llm.get_provider(name, "k", opener=scripted(TRUNCATED[name])).generate("hi")
    assert answer == "ok" + llm.TRUNCATION_NOTICE


def test_unprocessed_requests_are_retried_once(name):
    refused = urllib.error.URLError(ConnectionRefusedError())
    for failure in (http_error(503), refused):
        opener = scripted(failure, SUCCESS[name])
        assert llm.get_provider(name, "k", opener=opener).generate("hi") == "ok"
        assert opener.calls == 2
    opener = scripted(http_error(503), http_error(503), SUCCESS[name])
    with pytest.raises(llm.LLMError):
        llm.get_provider(name, "k", opener=opener).generate("hi")
    assert opener.calls == 2


@pytest.mark.parametrize("failure", [
    TimeoutError(), urllib.error.URLError(TimeoutError()), http_error(401), http_error(429), http_error(500),
])
def test_other_failures_are_not_retried(name, failure):
    opener = scripted(failure, SUCCESS[name])
    with pytest.raises(llm.LLMError):
        llm.get_provider(name, "k", opener=opener).generate("hi")
    assert opener.calls == 1


def test_redirects_never_forward_the_credential():
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            seen.append(self.path)
            self.send_response(302)
            self.send_header("Location", "/stolen")
            self.end_headers()

        def do_GET(self):
            seen.append(self.path)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            pass

    with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with pytest.raises(llm.LLMError, match="HTTP 302"):
                llm.get_provider(
                    "openai", "k", base_url="http://127.0.0.1:%s/v1" % server.server_port, timeout=5
                ).generate("hi")
        finally:
            server.shutdown()
    assert seen == ["/v1/chat/completions"]


def test_ollama_requests_enough_context_for_the_safety_instructions():
    captured = {}

    def opener(request, timeout):
        captured.update(json.loads(request.data))
        return FakeResponse(json.dumps(SUCCESS["ollama"]).encode())
    llm.get_provider("ollama", opener=opener).generate("hi", system="s")
    assert captured["options"] == {"num_ctx": llm.OLLAMA_CONTEXT_TOKENS, "temperature": 0}
