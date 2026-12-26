"""Milestone 1 must never execute Odoo 19 or other ERP adapters."""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "scripts" / "test_odoo_runtime.sh"


def test_runtime_harness_rejects_odoo19_before_docker():
    env = os.environ.copy()
    env.update({"ODOO_VERSION": "19.0", "ODOO_ADDON": "ai_odoo19"})
    result = subprocess.run(
        ["bash", str(HARNESS)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert "restricted to AI Odoo 20" in result.stderr


def test_runtime_harness_rejects_mismatched_adapter_before_docker():
    env = os.environ.copy()
    env.update({"ODOO_VERSION": "20.0", "ODOO_ADDON": "ai_odoo19"})
    result = subprocess.run(
        ["bash", str(HARNESS)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2
    assert "restricted to AI Odoo 20" in result.stderr
