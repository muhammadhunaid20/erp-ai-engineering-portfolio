import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = (
    Path(__file__).parents[1]
    / "applications"
    / "odoo"
    / "ai_odoo20"
    / "models"
    / "diagnostics.py"
)
SPEC = importlib.util.spec_from_file_location("ai_odoo20_diagnostics", MODULE_PATH)
diagnostics = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(diagnostics)


class FakeUser:
    def __init__(self, groups):
        self.groups = groups

    def has_group(self, group):
        return self.groups.get(group, False)


class FakeModel:
    def __init__(self, fields=None, rows=None):
        self.fields = fields or {}
        self.rows = rows or []
        self.calls = []

    def fields_get(self):
        return self.fields

    def search_read(self, domain, fields, limit, order=None):
        self.calls.append({"domain": domain, "fields": fields, "limit": limit, "order": order})
        return self.rows[:limit]


class FakeEnv:
    def __init__(self, models, groups=None, company_id=7):
        self.models = models
        self.user = FakeUser(groups or {})
        self.company = type("Company", (), {"id": company_id})()

    def __contains__(self, model_name):
        return model_name in self.models

    def __getitem__(self, model_name):
        return self.models[model_name]


class Odoo20DiagnosticTests(unittest.TestCase):
    def test_missing_stock_account_module_fails_closed(self):
        env = FakeEnv({})
        result = diagnostics.diagnose_inventory_valuation(env)
        self.assertEqual(result["status"], "unavailable")
        self.assertFalse(result["items"])

    def test_missing_roles_returns_no_record_details(self):
        valuation = FakeModel(
            fields={"company_id": {}, "account_move_id": {}},
            rows=[{"id": 99, "account_move_id": False}],
        )
        env = FakeEnv({"stock.valuation.layer": valuation})
        result = diagnostics.diagnose_inventory_valuation(env)
        self.assertEqual(result["status"], "restricted")
        self.assertFalse(result["items"])
        self.assertFalse(valuation.calls)

    def test_reports_bounded_unlinked_and_unposted_candidates(self):
        valuation = FakeModel(
            fields={
                "company_id": {},
                "account_move_id": {},
                "product_id": {},
                "stock_move_id": {},
                "create_date": {},
            },
            rows=[
                {
                    "id": 11,
                    "account_move_id": False,
                    "product_id": [3, "Product A"],
                    "stock_move_id": [21, "WH/IN/001"],
                    "create_date": "2026-12-01 10:00:00",
                },
                {
                    "id": 12,
                    "account_move_id": [31, "MISC/2026/001"],
                    "product_id": [4, "Product B"],
                    "stock_move_id": [22, "WH/OUT/001"],
                    "create_date": "2026-12-02 10:00:00",
                },
            ],
        )
        moves = FakeModel(
            fields={"name": {}, "state": {}, "date": {}},
            rows=[{"id": 31, "name": "MISC/2026/001", "state": "draft", "date": "2026-12-02"}],
        )
        env = FakeEnv(
            {"stock.valuation.layer": valuation, "account.move": moves},
            {
                "stock.group_stock_manager": True,
                "account.group_account_user": True,
            },
            company_id=7,
        )
        result = diagnostics.diagnose_inventory_valuation(env, limit=10)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["company_id"], 7)
        self.assertEqual(result["sampled_layers"], 2)
        self.assertFalse(result["sample_truncated"])
        self.assertEqual(result["potential_unlinked_layers"][0]["valuation_layer_id"], 11)
        self.assertEqual(result["linked_moves_not_posted"][0]["state"], "draft")
        self.assertIn(("company_id", "=", 7), valuation.calls[0]["domain"])
        self.assertTrue(any("not proof" in item for item in result["limitations"]))
        self.assertFalse(any("total" in key for key in result))

    def test_sample_is_bounded_and_explicitly_truncated(self):
        valuation = FakeModel(
            fields={"company_id": {}, "account_move_id": {}, "create_date": {}},
            rows=[
                {"id": 1, "account_move_id": False, "create_date": "2026-12-01"},
                {"id": 2, "account_move_id": False, "create_date": "2026-12-02"},
            ],
        )
        env = FakeEnv(
            {"stock.valuation.layer": valuation},
            {"stock.group_stock_manager": True, "account.group_account_user": True},
        )
        result = diagnostics.diagnose_inventory_valuation(env, limit=1)
        self.assertEqual(result["sampled_layers"], 1)
        self.assertTrue(result["sample_truncated"])
        self.assertTrue(any("truncated" in item for item in result["limitations"]))
        self.assertEqual(valuation.calls[0]["limit"], 2)

    def test_queue_diagnostics_are_admin_only_and_company_scoped(self):
        queue = FakeModel(
            fields={
                "company_id": {},
                "state": {},
                "name": {},
                "date_started": {},
                "date_created": {},
            },
            rows=[
                {"id": 1, "name": "F" * 200, "state": "failed", "date_started": None},
                {"id": 2, "name": "Stuck task", "state": "started", "date_started": "2020-01-01 00:00:00"},
                {"id": 3, "name": "Recent task", "state": "started", "date_started": "2099-01-01 00:00:00"},
            ],
        )
        env = FakeEnv(
            {"queue.job": queue},
            {"base.group_system": True},
            company_id=9,
        )
        result = diagnostics.diagnose_queue_jobs(env)
        self.assertEqual(result["status"], "review")
        self.assertEqual(
            {item["review_reason"] for item in result["items"]},
            {"failed", "started_for_over_one_hour"},
        )
        self.assertIn(("company_id", "=", 9), queue.calls[0]["domain"])
        self.assertNotIn("exc_info", result["items"][0])
        self.assertEqual(len(result["items"][0]["name"]), 120)

    def test_queue_diagnostics_require_system_administrator(self):
        queue = FakeModel(
            fields={"company_id": {}, "state": {}},
            rows=[{"id": 1, "state": "failed"}],
        )
        env = FakeEnv({"queue.job": queue})
        result = diagnostics.diagnose_queue_jobs(env)
        self.assertEqual(result["status"], "restricted")
        self.assertFalse(result["items"])
        self.assertFalse(queue.calls)

    def test_invalid_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            diagnostics.diagnose_inventory_valuation(FakeEnv({}), limit=101)


if __name__ == "__main__":
    unittest.main()
