"""Provider adapters used by the Odoo AI application."""
import json
import urllib.error
import urllib.request

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-4-5"
DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"
DEFAULT_OLLAMA_URL = "http://ollama:11434"


class LLMError(Exception):
    """Provider failure without exposing secrets."""


def _post_json(url, body, headers, timeout, opener):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"content-type": "application/json", **headers},
        method="POST",
    )
    try:
        with opener(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        raise LLMError(
            "Provider returned HTTP %s. Check the provider, model and credentials." % exc.code
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LLMError(
            "Could not reach the selected AI provider. Check its endpoint and network access."
        ) from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise LLMError("Provider returned an invalid response.") from exc


class AnthropicProvider:
    name = "anthropic"
    url = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key, model=DEFAULT_ANTHROPIC_MODEL,
                 max_tokens=1024, timeout=60, opener=None, base_url=None):
        if not api_key:
            raise LLMError("Anthropic API key is not configured.")
        self.api_key = api_key
        self.model = model or DEFAULT_ANTHROPIC_MODEL
        self.max_tokens = max_tokens
        self.timeout = timeout
        endpoint = (base_url or "https://api.anthropic.com").rstrip("/")
        if endpoint.endswith("/v1/messages"):
            self.url = endpoint
        elif endpoint.endswith("/v1"):
            self.url = endpoint + "/messages"
        else:
            self.url = endpoint + "/v1/messages"
        self._open = opener or urllib.request.urlopen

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
        result = "".join(
            item.get("text", "") for item in payload.get("content", [])
            if item.get("type") == "text"
        ).strip()
        if not result:
            raise LLMError("Provider returned an empty response.")
        return result


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key, model=DEFAULT_OPENAI_MODEL,
                 timeout=60, opener=None, base_url="https://api.openai.com/v1"):
        if not api_key:
            raise LLMError("OpenAI API key is not configured.")
        self.api_key = api_key
        self.model = model or DEFAULT_OPENAI_MODEL
        endpoint = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.url = endpoint if endpoint.endswith("/chat/completions") else endpoint + "/chat/completions"
        self.timeout = timeout
        self._open = opener or urllib.request.urlopen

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
        result = (
            (choices[0].get("message", {}).get("content") or "").strip()
            if choices else ""
        )
        if not result:
            raise LLMError("Provider returned an empty response.")
        return result


class OllamaProvider:
    name = "ollama"

    def __init__(self, api_key=None, model=None, base_url=None,
                 timeout=120, opener=None):
        self.model = model or DEFAULT_OLLAMA_MODEL
        self.base_url = (base_url or DEFAULT_OLLAMA_URL).rstrip("/")
        self.url = self.base_url + "/api/chat"
        self.timeout = timeout
        self._open = opener or urllib.request.urlopen

    def generate(self, prompt, system=None):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = _post_json(
            self.url, {"model": self.model, "messages": messages, "stream": False},
            {}, self.timeout, self._open,
        )
        result = payload.get("message", {}).get("content", "").strip()
        if not result:
            raise LLMError("Ollama returned an empty response.")
        return result


def get_provider(name, api_key=None, model=None, **kwargs):
    if name == "anthropic":
        return AnthropicProvider(api_key, model or DEFAULT_ANTHROPIC_MODEL, **kwargs)
    if name == "openai":
        return OpenAIProvider(api_key, model or DEFAULT_OPENAI_MODEL, **kwargs)
    if name == "ollama":
        return OllamaProvider(api_key, model or DEFAULT_OLLAMA_MODEL, **kwargs)
    raise LLMError("Unknown AI provider.")
