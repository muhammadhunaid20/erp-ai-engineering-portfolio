from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TestOdooRuntimeHarness(unittest.TestCase):
    def test_runtime_harness_is_disposable_and_has_no_host_ports(self):
        compose = (ROOT / "deployment/tests/odoo-runtime.compose.yaml").read_text()
        runner = (ROOT / "scripts/test_odoo_runtime.sh").read_text()

        self.assertIn("tmpfs:", compose)
        self.assertNotIn("ports:", compose)
        self.assertIn("down --volumes --remove-orphans", runner)
        self.assertIn("trap cleanup EXIT INT TERM", runner)

    def test_runtime_harness_rejects_version_mismatch(self):
        runner = (ROOT / "scripts/test_odoo_runtime.sh").read_text()

        self.assertIn("19.0) ODOO_ADDON", runner)
        self.assertIn("20.0) ODOO_ADDON", runner)
        self.assertIn("ERP adapter version and Odoo image version must match", runner)
