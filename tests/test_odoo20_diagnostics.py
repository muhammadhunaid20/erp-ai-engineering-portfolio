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


class FakeProduct:
    def __init__(self, display_name):
        self.display_name = display_name


class FakeAccountMove:
    def __init__(self, record_id, display_name, state):
        self.id = record_id
        self.display_name = display_name
        self.state = state


class FakeStockMove:
    def __init__(
        self, record_id, name, product, account_move=None,
        should_create=True, date="2026-12-01 10:00:00",
    ):
        self.id = record_id
        self.name = name
        self.reference = name
        self.product_id = FakeProduct(product)
        self.account_move_id = account_move
        self.date = date
        self.should_create = should_create

    def _should_create_account_move(self):
        return self.should_create


class FakeModel:
    def __init__(self, fields=None, rows=None):
        self.fields = fields or {}
        self.rows = rows or []
        self.calls = []

    def fields_get(self):
        return self.fields

    def search(self, domain, limit, order=None):
        self.calls.append({"domain": domain, "limit": limit, "order": order})
        return self.rows[:limit]

    def _should_create_account_move(self):
        return True


class FakeQueueModel:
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


STOCK_MOVE_FIELDS = {
    "company_id": {},
    "state": {},
    "product_id": {},
    "account_move_id": {},
    "value": {},
    "quantity": {},
}


class Odoo20DiagnosticTests(unittest.TestCase):
    def test_missing_stock_account_module_fails_closed(self):
        env = FakeEnv({})
        result = diagnostics.diagnose_inventory_valuation(env)
        self.assertEqual(result["status"], "unavailable")
        self.assertFalse(result["items"])

    def test_missing_roles_returns_no_record_details(self):
        moves = FakeModel(fields=STOCK_MOVE_FIELDS, rows=[
            FakeStockMove(99, "WH/IN/099", "Restricted product")
        ])
        env = FakeEnv({"stock.move": moves})
        result = diagnostics.diagnose_inventory_valuation(env)
        self.assertEqual(result["status"], "restricted")
        self.assertFalse(result["items"])
        self.assertFalse(moves.calls)

    def test_reports_bounded_missing_and_unposted_journal_entries(self):
        moves = FakeModel(
            fields=STOCK_MOVE_FIELDS,
            rows=[
                FakeStockMove(
                    11, "WH/IN/001", "Product A", account_move=None,
                    should_create=True,
                ),
                FakeStockMove(
                    12, "WH/OUT/001", "Product B",
                    account_move=FakeAccountMove(31, "MISC/2026/001", "draft"),
                ),
                FakeStockMove(
                    13, "WH/IN/003", "Product C",
                    account_move=FakeAccountMove(32, "MISC/2026/002", "posted"),
                ),
                FakeStockMove(
                    14, "WH/IN/004", "Periodic product", account_move=None,
                    should_create=False,
                ),
            ],
        )
        env = FakeEnv(
            {"stock.move": moves},
            {
                "stock.group_stock_manager": True,
                "account.group_account_user": True,
            },
            company_id=7,
        )
        result = diagnostics.diagnose_inventory_valuation(env, limit=10)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["company_id"], 7)
        self.assertEqual(result["sampled_moves"], 4)
        self.assertFalse(result["sample_truncated"])
        self.assertEqual(
            result["potential_missing_journal_entries"][0]["stock_move_id"], 11
        )
        self.assertEqual(
            result["linked_moves_not_posted"][0]["account_move_state"], "draft"
        )
        self.assertEqual(len(result["items"]), 2)
        self.assertIn(("company_id", "=", 7), moves.calls[0]["domain"])
        self.assertIn(("state", "=", "done"), moves.calls[0]["domain"])
        self.assertIn(("product_id.valuation", "=", "real_time"), moves.calls[0]["domain"])
        self.assertTrue(any("No monetary amounts" in item for item in result["limitations"]))
        self.assertFalse(any("total" in key for key in result))

    def test_sample_is_bounded_and_explicitly_truncated(self):
        moves = FakeModel(
            fields=STOCK_MOVE_FIELDS,
            rows=[
                FakeStockMove(1, "WH/IN/001", "Product A"),
                FakeStockMove(2, "WH/IN/002", "Product B"),
            ],
        )
        env = FakeEnv(
            {"stock.move": moves},
            {"stock.group_stock_manager": True, "account.group_account_user": True},
        )
        result = diagnostics.diagnose_inventory_valuation(env, limit=1)
        self.assertEqual(result["sampled_moves"], 1)
        self.assertTrue(result["sample_truncated"])
        self.assertTrue(any("truncated" in item for item in result["limitations"]))
        self.assertEqual(moves.calls[0]["limit"], 2)

    def test_queue_diagnostics_are_admin_only_and_company_scoped(self):
        queue = FakeQueueModel(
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
        queue = FakeQueueModel(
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
