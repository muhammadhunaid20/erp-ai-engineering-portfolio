import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "scripts" / "test_odoo20_browser.py"
SPEC = importlib.util.spec_from_file_location("odoo20_browser_smoke", SCRIPT)
browser_smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(browser_smoke)


def test_backend_urls_default_to_same_origin_web_backend():
    assert browser_smoke.backend_urls("http://localhost:8069") == [
        "http://localhost:8069/web"
    ]


def test_backend_urls_accept_multiple_relative_backend_paths(monkeypatch):
    monkeypatch.setenv("ODOO20_BROWSER_PATHS", "/web,/web#action=123")
    assert browser_smoke.backend_urls("https://odoo.example.test") == [
        "https://odoo.example.test/web",
        "https://odoo.example.test/web#action=123",
    ]


def test_backend_urls_reject_external_origins(monkeypatch):
    monkeypatch.setenv("ODOO20_BROWSER_PATHS", "https://attacker.example/")
    with pytest.raises(RuntimeError, match="Odoo origin"):
        browser_smoke.backend_urls("https://odoo.example.test")


def test_required_environment_variable_fails_closed(monkeypatch):
    monkeypatch.delenv("ODOO20_BROWSER_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="ODOO20_BROWSER_PASSWORD"):
        browser_smoke.required("ODOO20_BROWSER_PASSWORD")


def test_chatbot_declares_and_uses_focus_targets():
    root = Path(__file__).parents[1] / "applications" / "odoo" / "ai_odoo20"
    template = (root / "static/src/components/chatbot/chatbot.xml").read_text()
    component = (root / "static/src/components/chatbot/chatbot.js").read_text()
    assert 't-ref="this.launcherRef"' in template
    assert 't-ref="this.composerRef"' in template
    assert "onPatched(() => {" in component
    assert "this.launcherRef = signal.ref()" in component
    assert "this.composerRef = signal.ref()" in component
    assert "this.composerRef()?.focus()" in component
    assert "this.launcherRef()?.focus()" in component
    assert "this._assistantWasOpen" in component
    assert "this.el" not in component
    assert "useRef" not in component
    assert "useEffect" not in component
