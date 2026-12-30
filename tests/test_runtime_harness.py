import os
import re
import subprocess
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts/test_odoo_runtime.sh"


def run_harness(**environment):
    """Every case here is refused by the script before it uses Docker."""
    return subprocess.run(["bash", str(RUNNER)], cwd=ROOT, env={**os.environ, **environment},
                          text=True, capture_output=True, check=False)


class TestOdooRuntimeHarness(unittest.TestCase):
    def test_runtime_harness_is_disposable_and_has_no_fixed_host_ports(self):
        compose = (ROOT / "deployment/tests/odoo-runtime.compose.yaml").read_text()
        runner = RUNNER.read_text()

        self.assertIn("tmpfs:", compose)
        self.assertEqual(re.findall(r'^\s+- "(\S+:\S+:\d+)"$', compose, re.M),
                         ["127.0.0.1:${ODOO_TEST_PORT:-0}:8069"])
        self.assertNotIn("external:", compose)
        self.assertNotIn("container_name:", compose)
        self.assertNotIn("127.0.0.1:8069", runner)
        self.assertIn("down --volumes --remove-orphans", runner)
        self.assertIn("trap cleanup EXIT INT TERM", runner)

    def test_harness_starts_no_second_model_server(self):
        compose = (ROOT / "deployment/tests/odoo-runtime.compose.yaml").read_text()
        self.assertNotIn("ollama/ollama", compose)

    def test_runtime_harness_rejects_version_mismatch(self):
        for environment in (
            {"ODOO_VERSION": "19.0", "ODOO_ADDON": "ai_odoo20"},
            {"ODOO_VERSION": "20.0", "ODOO_ADDON": "ai_odoo19"},
        ):
            with self.subTest(environment=environment):
                result = run_harness(**environment)
                self.assertEqual(result.returncode, 2)
                self.assertIn("restricted to AI Odoo 20", result.stderr)

    def test_browser_dependency_is_pinned_and_test_only(self):
        requirements = (ROOT / "requirements-browser.txt").read_text()
        self.assertRegex(requirements, r"(?m)^playwright==\d+\.\d+\.\d+$")
        for path in ("requirements-dev.txt", "ai-platform/mcp/requirements.txt",
                     "applications/odoo/ai_odoo20/__manifest__.py"):
            self.assertNotIn("playwright", (ROOT / path).read_text())


if __name__ == "__main__":
    unittest.main()
