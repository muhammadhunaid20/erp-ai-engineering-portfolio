"""The live chat regression script must report a failed case through its exit status."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "deployment" / "scripts" / "odoo20_chat_loop.py"
SPEC = importlib.util.spec_from_file_location("odoo20_chat_loop", SCRIPT)
loop = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(loop)


@pytest.mark.parametrize("answer,status", [("Hello, I am your assistant.", 0), ("Unrelated text.", 1),
                                           (loop.ChatError("timeout"), 1)])
def test_exit_status_reflects_failed_cases(monkeypatch, tmp_path, answer, status):
    class Client:
        def login(self):
            return {"uid": 7}

        def chat(self, prompt):
            if isinstance(answer, Exception):
                raise answer
            return 200, answer, 0.1

    monkeypatch.setattr(loop, "OdooChat", Client)
    monkeypatch.setattr(loop, "CASES", [("greeting", "Hello")])
    monkeypatch.setattr(loop, "OUT", tmp_path / "results.jsonl")
    assert loop.main() == status
