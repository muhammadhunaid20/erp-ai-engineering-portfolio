"""LLM provider abstraction. Pure Python and unit-testable."""
import json
import urllib.error
import urllib.request

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"
DEFAULT_OLLAMA_URL = "http://ollama:11434"


class LLMError(Exception):
    """Provider failure without exposing secrets."""


class AnthropicProvider:
    name = "anthropic"
    url = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key, model=DEFAULT_ANTHROPIC_MODEL,
                 max_tokens=1024, timeout=60, opener=None):
        if not api_key:
            raise LLMError("Anthropic API key is not configured.")
        self.api_key = api_key
        self.model = model or DEFAULT_ANTHROPIC_MODEL
        self.max_tokens = max_tokens
        self.timeout = timeout
        self._open = opener or urllib.request.urlopen

    def generate(self, prompt, system=None):
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["system"] = system
        req = urllib.request.Request(
            self.url, data=json.dumps(body).encode(),
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            }, method="POST",
        )
        try:
            with self._open(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            raise LLMError("Provider returned HTTP %s." % exc.code) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise LLMError("Could not reach the provider.") from exc
        if not isinstance(payload, dict):
            raise LLMError("Provider returned an invalid response.")
        result = "".join(
            item.get("text", "") for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text"
            and isinstance(item.get("text", ""), str)
        ).strip()
        if not result:
            raise LLMError("Provider returned an empty response.")
        return result


class OllamaProvider:
    name = "ollama"

    def __init__(self, api_key=None, model=None, base_url=None,
                 timeout=120, opener=None):
        self.model = model or DEFAULT_OLLAMA_MODEL
        self.url = (base_url or DEFAULT_OLLAMA_URL).rstrip("/") + "/api/chat"
        self.timeout = timeout
        self._open = opener or urllib.request.urlopen

    def generate(self, prompt, system=None):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        req = urllib.request.Request(
            self.url, data=json.dumps(body).encode(),
            headers={"content-type": "application/json"},
            method="POST",
        )
        try:
            with self._open(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            raise LLMError("Ollama returned HTTP %s." % exc.code) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise LLMError("Could not reach Ollama. Check that its container is running.") from exc
        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        result = content.strip() if isinstance(content, str) else ""
        if not result:
            raise LLMError("Ollama returned an empty response.")
        return result


def get_provider(name, api_key=None, model=None, **kwargs):
    if name == "anthropic":
        return AnthropicProvider(api_key, model or DEFAULT_ANTHROPIC_MODEL, **kwargs)
    if name == "ollama":
        return OllamaProvider(api_key, model or DEFAULT_OLLAMA_MODEL, **kwargs)
    raise LLMError("Unknown LLM provider: %s" % name)
