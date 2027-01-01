"""Provider adapters used by the Odoo AI application."""
import http.client
import json
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-4-5"
DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"
DEFAULT_OLLAMA_URL = "http://ollama:11434"
DEFAULT_TIMEOUT = 60
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
# Only failures where the provider did not process the request are retried, once.
# Timeouts are not: a retry would hold the Odoo worker for twice the time limit.
RETRY_STATUS = (502, 503, 504)
RETRY_DELAY = 0.5
# Large enough for the bounded system prompt and context. Ollama otherwise drops the
# beginning of a long prompt, including the safety instructions, without an error.
OLLAMA_CONTEXT_TOKENS = 8192
TRUNCATION_NOTICE = "\n\n[This answer was cut off at the provider's output limit and may be incomplete.]"


class LLMError(Exception):
    """Provider failure without exposing secrets."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse redirects, which would forward the API key and prompt to another host."""

    def redirect_request(self, *args, **kwargs):
        return None


_default_opener = urllib.request.build_opener(_NoRedirect).open


def read_bounded(response, limit=MAX_RESPONSE_BYTES):
    """Read a complete HTTP body, refusing anything larger than ``limit`` bytes."""
    data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("The response is too large.")
    return data


def _is_transient(exc):
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in RETRY_STATUS
    reason = getattr(exc, "reason", exc)
    return isinstance(reason, ConnectionRefusedError)


def _open_with_retry(req, timeout, opener):
    try:
        return opener(req, timeout=timeout)
    except urllib.error.URLError as exc:
        if not _is_transient(exc):
            raise
    time.sleep(RETRY_DELAY)
    return opener(req, timeout=timeout)


def _post_json(url, body, headers, timeout, opener):
    try:
        req = urllib.request.Request(
            url, data=json.dumps(body).encode(),
            headers={"content-type": "application/json", **headers},
            method="POST",
        )
    except (TypeError, ValueError) as exc:
        raise LLMError("The provider endpoint is invalid. Use a complete HTTP or HTTPS URL.") from exc
    try:
        with _open_with_retry(req, timeout, opener) as resp:
            payload = json.loads(read_bounded(resp).decode())
            if not isinstance(payload, dict):
                raise LLMError("Provider returned an invalid response.")
            return payload
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            message = "Provider rejected the credentials or account permissions."
        elif exc.code == 404:
            message = "Provider endpoint or model was not found. Check the endpoint and model identifier."
        elif exc.code == 429:
            message = "Provider rate limit or quota reached. Check the provider account."
        else:
            message = "Provider returned HTTP %s. Check the provider, model and credentials." % exc.code
        raise LLMError(
            message
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LLMError(
            "Could not reach the selected AI provider. Check its endpoint and network access."
        ) from exc
    except (http.client.HTTPException, ValueError, TypeError, RecursionError) as exc:
        # Includes truncated bodies (IncompleteRead), oversized bodies and invalid JSON.
        raise LLMError("Provider returned an invalid response.") from exc


def _endpoint(base_url, default):
    value = (base_url or default or "").strip().rstrip("/")
    try:
        parsed = urlsplit(value)
        # Accessing port validates malformed values such as ``:bad``.
        parsed.port
        valid = (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        valid = False
    if not valid:
        raise LLMError("Enter a valid HTTP or HTTPS provider endpoint without credentials or query parameters.")
    return value


class AnthropicProvider:
    name = "anthropic"
    url = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key, model=DEFAULT_ANTHROPIC_MODEL,
                 max_tokens=1024, timeout=DEFAULT_TIMEOUT, opener=None, base_url=None):
        if not api_key:
            raise LLMError("Anthropic API key is not configured.")
        self.api_key = api_key
        self.model = model or DEFAULT_ANTHROPIC_MODEL
        self.max_tokens = max_tokens
        self.timeout = timeout
        endpoint = _endpoint(base_url, "https://api.anthropic.com")
        if endpoint.endswith("/v1/messages"):
            self.url = endpoint
        elif endpoint.endswith("/v1"):
            self.url = endpoint + "/messages"
        else:
            self.url = endpoint + "/v1/messages"
        self._open = opener or _default_opener

    def generate(self, prompt, system=None):
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["system"] = system
        payload = _post_json(
            self.url, body,
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
            self.timeout, self._open,
        )
        content = payload.get("content") or []
        if not isinstance(content, list):
            raise LLMError("Provider returned an invalid response.")
        result = "".join(
            item.get("text", "") for item in content
            if isinstance(item, dict) and item.get("type") == "text"
            and isinstance(item.get("text", ""), str)
        ).strip()
        if not result:
            raise LLMError("Provider returned an empty response.")
        return result + (TRUNCATION_NOTICE if payload.get("stop_reason") == "max_tokens" else "")


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key, model=DEFAULT_OPENAI_MODEL,
                 timeout=DEFAULT_TIMEOUT, opener=None, base_url="https://api.openai.com/v1"):
        if not api_key:
            raise LLMError("OpenAI API key is not configured.")
        self.api_key = api_key
        self.model = model or DEFAULT_OPENAI_MODEL
        endpoint = _endpoint(base_url, "https://api.openai.com/v1")
        self.url = endpoint if endpoint.endswith("/chat/completions") else endpoint + "/chat/completions"
        self.timeout = timeout
        self._open = opener or _default_opener

    def generate(self, prompt, system=None):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = _post_json(
            self.url,
            {"model": self.model, "messages": messages, "stream": False},
            {"authorization": "Bearer " + self.api_key},
            self.timeout, self._open,
        )
        choices = payload.get("choices") or []
        if not isinstance(choices, list):
            raise LLMError("Provider returned an invalid response.")
        first = choices[0] if choices and isinstance(choices[0], dict) else {}
        message = first.get("message") or {}
        if not isinstance(message, dict):
            message = {}
        result = (
            message.get("content", "").strip()
            if isinstance(message.get("content", ""), str) else ""
        )
        if not result:
            raise LLMError("Provider returned an empty response.")
        return result + (TRUNCATION_NOTICE if first.get("finish_reason") == "length" else "")


class OllamaProvider:
    name = "ollama"

    def __init__(self, api_key=None, model=None, base_url=None,
                 timeout=DEFAULT_TIMEOUT, opener=None):
        self.model = model or DEFAULT_OLLAMA_MODEL
        self.base_url = _endpoint(base_url, DEFAULT_OLLAMA_URL)
        self.url = self.base_url + "/api/chat"
        self.timeout = timeout
        self._open = opener or _default_opener

    def generate(self, prompt, system=None):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = _post_json(
            self.url,
            {
                "model": self.model, "messages": messages, "stream": False,
                "options": {"num_ctx": OLLAMA_CONTEXT_TOKENS, "temperature": 0},
            },
            {}, self.timeout, self._open,
        )
        if payload.get("done") is False:
            raise LLMError("Provider returned an incomplete response.")
        message = payload.get("message") or {}
        if not isinstance(message, dict):
            raise LLMError("Provider returned an invalid response.")
        content = message.get("content", "")
        result = content.strip() if isinstance(content, str) else ""
        if not result:
            raise LLMError("Ollama returned an empty response.")
        return result + (TRUNCATION_NOTICE if payload.get("done_reason") == "length" else "")


def get_provider(name, api_key=None, model=None, **kwargs):
    if name == "anthropic":
        return AnthropicProvider(api_key, model or DEFAULT_ANTHROPIC_MODEL, **kwargs)
    if name == "openai":
        return OpenAIProvider(api_key, model or DEFAULT_OPENAI_MODEL, **kwargs)
    if name == "ollama":
        return OllamaProvider(api_key, model or DEFAULT_OLLAMA_MODEL, **kwargs)
    raise LLMError("Unknown AI provider.")
