import ast
import csv
import importlib.util
import io
import json
import pathlib
import sys
import types
import urllib.error
import xml.etree.ElementTree as ET

import pytest


ROOT = pathlib.Path(__file__).resolve().parents[1]
ERP_ADAPTERS = {
    "ai_erpnext15": ROOT / "applications/erpnext/ai_erpnext15/ai_erpnext15",
    "ai_erpnext16": ROOT / "applications/erpnext/ai_erpnext16/ai_erpnext16",
}
ODOO_ADAPTERS = {
    "ai_odoo19": ROOT / "applications/odoo/ai_odoo19",
    "ai_odoo20": ROOT / "applications/odoo/ai_odoo20",
}


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("app_name,root", ERP_ADAPTERS.items())
def test_reconciliation_selects_fiscal_year_for_requested_date(app_name, root):
    fake_frappe = types.ModuleType("frappe")
    fake_frappe._ = lambda text: text
    fake_frappe.whitelist = lambda *args, **kwargs: lambda function: function
    requested = {}

    def get_list(doctype, **kwargs):
        requested["doctype"] = doctype
        requested.update(kwargs)
        return [types.SimpleNamespace(name="2026-2027")]

    fake_frappe.get_list = get_list
    fake_frappe.throw = lambda message: (_ for _ in ()).throw(RuntimeError(message))
    utils = types.ModuleType("frappe.utils")
    utils.getdate = lambda value: value
    utils.today = lambda: "2026-12-21"
    old_frappe = sys.modules.get("frappe")
    old_utils = sys.modules.get("frappe.utils")
    sys.modules["frappe"] = fake_frappe
    sys.modules["frappe.utils"] = utils
    try:
        module = _load_module(root / "api/reconciliation.py", app_name + "_reconciliation")
        assert module._resolve_fiscal_year("Demo", None, "2026-12-21") == "2026-2027"
    finally:
        if old_frappe is None:
            sys.modules.pop("frappe", None)
        else:
            sys.modules["frappe"] = old_frappe
        if old_utils is None:
            sys.modules.pop("frappe.utils", None)
        else:
            sys.modules["frappe.utils"] = old_utils
    assert requested["doctype"] == "Fiscal Year"
    assert requested["filters"]["year_start_date"] == ["<=", "2026-12-21"]


@pytest.mark.parametrize("app_name,root", ERP_ADAPTERS.items())
def test_reconciliation_rejects_reversed_dates_without_translation_failure(app_name, root):
    fake_frappe = types.ModuleType("frappe")
    fake_frappe._ = lambda text: text
    fake_frappe.whitelist = lambda *args, **kwargs: lambda function: function
    fake_frappe.session = types.SimpleNamespace(user="Administrator")
    fake_frappe.defaults = types.SimpleNamespace(get_user_default=lambda key: "Demo")
    fake_frappe.get_doc = lambda doctype, name: types.SimpleNamespace(
        year_start_date="2026-07-01", year_end_date="2027-06-30"
    )
    fake_frappe.throw = lambda message, *args, **kwargs: (_ for _ in ()).throw(
        RuntimeError(message)
    )
    utils = types.ModuleType("frappe.utils")
    utils.getdate = lambda value: value
    utils.today = lambda: "2026-12-21"
    old_frappe = sys.modules.get("frappe")
    old_utils = sys.modules.get("frappe.utils")
    sys.modules["frappe"] = fake_frappe
    sys.modules["frappe.utils"] = utils
    try:
        module = _load_module(root / "api/reconciliation.py", app_name + "_bad_dates")
        with pytest.raises(RuntimeError, match="From Date cannot be after To Date"):
            module.reconcile(
                from_date="2027-06-30",
                to_date="2026-07-01",
                fiscal_year="2026-2027",
            )
    finally:
        if old_frappe is None:
            sys.modules.pop("frappe", None)
        else:
            sys.modules["frappe"] = old_frappe
        if old_utils is None:
            sys.modules.pop("frappe.utils", None)
        else:
            sys.modules["frappe.utils"] = old_utils


@pytest.mark.parametrize("app_name,root", ERP_ADAPTERS.items())
def test_reconciliation_chat_format_uses_newlines(app_name, root):
    fake_frappe = types.ModuleType("frappe")
    fake_frappe._ = lambda text: text
    fake_frappe.whitelist = lambda *args, **kwargs: lambda function: function
    old_frappe = sys.modules.get("frappe")
    sys.modules["frappe"] = fake_frappe
    try:
        module = _load_module(root / "api/chat.py", app_name + "_chat")
        answer = module._format_reconciliation({
            "company": "Demo", "from_date": "2026-07-01", "to_date": "2027-06-30",
            "currency": "PKR", "stock_gl_balance": 100.0,
            "stock_report_value": 100.0, "difference": 0.0, "status": "MATCH",
            "message": "The totals match.",
        })
    finally:
        if old_frappe is None:
            sys.modules.pop("frappe", None)
        else:
            sys.modules["frappe"] = old_frappe
    assert "Company: Demo\nPeriod:" in answer
    assert "\\n" not in answer


@pytest.mark.parametrize("app_name,root", ERP_ADAPTERS.items())
def test_frappe_chat_provider_errors_are_generic_and_secret_safe(app_name, root, monkeypatch):
    fake_frappe = types.ModuleType("frappe")
    fake_frappe._ = lambda text: text
    fake_frappe.whitelist = lambda *args, **kwargs: lambda function: function
    fake_frappe.conf = {
        f"{app_name}_ollama_url": "http://user:private-token@provider.invalid"
    }
    fake_frappe.session = types.SimpleNamespace(user="Administrator")
    logged = []
    fake_frappe.log_error = lambda message, title: logged.append((message, title))

    def throw(message, *args, **kwargs):
        raise RuntimeError(message)

    fake_frappe.throw = throw
    old_frappe = sys.modules.get("frappe")
    monkeypatch.setitem(sys.modules, "frappe", fake_frappe)

    def unavailable(request, timeout=None):
        raise urllib.error.URLError("http://user:private-token@provider.invalid failed")

    monkeypatch.setattr("urllib.request.urlopen", unavailable)
    module = _load_module(root / "api/chat.py", app_name + "_chat_failure")
    with pytest.raises(RuntimeError, match="AI provider unavailable") as exc:
        module.ask("Check provider connectivity")

    assert "private-token" not in str(exc.value)
    assert "private-token" not in logged[0][0]
    assert logged[0][0] == "Provider request failed (URLError)."
    if old_frappe is None:
        sys.modules.pop("frappe", None)
    else:
        sys.modules["frappe"] = old_frappe


@pytest.mark.parametrize("app_name,root", ERP_ADAPTERS.items())
def test_frappe_chat_rejects_malformed_provider_payload(app_name, root, monkeypatch):
    fake_frappe = types.ModuleType("frappe")
    fake_frappe._ = lambda text: text
    fake_frappe.whitelist = lambda *args, **kwargs: lambda function: function
    fake_frappe.conf = {}
    fake_frappe.session = types.SimpleNamespace(user="Administrator")
    fake_frappe.throw = lambda message, *args, **kwargs: (_ for _ in ()).throw(
        RuntimeError(message)
    )
    old_frappe = sys.modules.get("frappe")
    monkeypatch.setitem(sys.modules, "frappe", fake_frappe)

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: FakeResponse(b"[]"))
    module = _load_module(root / "api/chat.py", app_name + "_chat_malformed")
    with pytest.raises(RuntimeError, match="AI provider returned an empty response"):
        module.ask("Test malformed provider output")

    if old_frappe is None:
        sys.modules.pop("frappe", None)
    else:
        sys.modules["frappe"] = old_frappe


@pytest.mark.parametrize("addon_name,root", ODOO_ADAPTERS.items())
def test_odoo_provider_success_and_secret_safe_error(addon_name, root):
    provider = _load_module(root / "models/llm_provider.py", addon_name + "_provider")

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    seen = {}

    def opener(request, timeout=None):
        seen["body"] = json.loads(request.data)
        return FakeResponse(json.dumps({
            "content": [{"type": "text", "text": "Connected"}]
        }).encode())

    llm = provider.get_provider("anthropic", "test-secret", opener=opener)
    assert llm.generate("Ping", system="test") == "Connected"
    assert seen["body"]["messages"][0]["content"] == "Ping"

    def failed(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 401, "unauthorized", {}, None)

    llm = provider.get_provider("anthropic", "private-secret", opener=failed)
    with pytest.raises(provider.LLMError) as exc:
        llm.generate("Ping")
    assert "private-secret" not in str(exc.value)

    malformed = provider.get_provider(
        "anthropic", "test-secret", opener=lambda request, timeout=None: FakeResponse(b"[]")
    )
    with pytest.raises(provider.LLMError, match="invalid response"):
        malformed.generate("Ping")


@pytest.mark.parametrize("addon_name,root", ODOO_ADAPTERS.items())
def test_odoo_manifest_access_control_and_owner_rule(addon_name, root):
    manifest = ast.literal_eval((root / "__manifest__.py").read_text(encoding="utf-8"))
    assert "base" in manifest["depends"]

    access_path = root / "security/ir.access.csv"
    with access_path.open(encoding="utf-8", newline="") as stream:
        access = list(csv.DictReader(stream))
    assert len(access) == 1
    assert set(access[0]) == {
        "id", "name", "model_id:id", "group_id:id",
        "perm_read", "perm_write", "perm_create", "perm_unlink",
    }
    assert access[0]["perm_read"] == "1"

    rules = ET.parse(root / f"security/{addon_name}_rules.xml").getroot()
    assert rules.find(".//field[@name='domain_force']").text == "[('user_id', '=', user.id)]"

    model_file = root / "models" / f"{addon_name}_workspace.py"
    tree = ast.parse(model_file.read_text(encoding="utf-8"))
    model_classes = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
    assert model_classes == [
        "AIOdoo19Workspace" if addon_name == "ai_odoo19" else "AIOdoo20Workspace"
    ]
    model = next(node for node in tree.body if isinstance(node, ast.ClassDef))
    assert {node.name for node in model.body if isinstance(node, ast.FunctionDef)} >= {
        "create", "write"
    }
