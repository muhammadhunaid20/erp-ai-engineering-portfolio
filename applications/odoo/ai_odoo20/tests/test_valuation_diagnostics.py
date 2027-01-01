"""Inventory valuation diagnostics against real Odoo stock moves and journal entries."""
import json

from odoo import Command
from odoo.tests import TransactionCase, tagged

from ..models.diagnostics import diagnose_inventory_valuation
from .common import AIOdoo20Fixtures

QUESTION = "Check stock valuation reconciliation discrepancies"
UNAVAILABLE = "Part of the requested ERP information is not available to this account."


@tagged("post_install", "-at_install")
class TestValuationDiagnostics(AIOdoo20Fixtures, TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.stock_company = cls._create_stock_company("AI synthetic stock company")
        cls.other_company = cls._create_stock_company("AI synthetic other stock company")
        both = cls.stock_company | cls.other_company
        cls.controller = cls._create_ai_user(
            "ai-stock-controller", both, "stock.group_stock_manager", "account.group_account_user")
        cls.stock_only = cls._create_ai_user("ai-stock-only", both, "stock.group_stock_user")

        cls.posted = cls._receive(cls.stock_company, "Diagnostium Posted")
        cls.missing = cls._receive(cls.stock_company, "Diagnostium Missing")
        cls.unposted = cls._receive(cls.stock_company, "Diagnostium Unposted")
        cls.periodic = cls._receive(cls.stock_company, "Diagnostium Periodic", valuation="periodic")
        # Odoo 20 posts nothing for a plain vendor receipt; the bill does. It must not be reported.
        cls.vendor_receipt = cls._receive(cls.stock_company, "Diagnostium Vendor", from_vendor=True)
        cls.foreign = cls._receive(cls.other_company, "Diagnostium Foreign")
        # The inconsistencies the diagnostic exists to find.
        cls.missing.account_move_id = False
        cls.foreign.account_move_id = False
        cls.unposted.account_move_id.button_draft()
        cls.env.flush_all()

    @classmethod
    def _create_stock_company(cls, name):
        company = cls.env["res.company"].create({"name": name})
        cls.env.user.company_ids = [Command.link(company.id)]
        cls.env["account.chart.template"]._load("generic_coa", company, install_demo=False)
        cls._inventory_location(company).valuation_account_id = cls.env["account.account"].create({
            "name": "Synthetic inventory account", "code": "100101",
            "account_type": "asset_current", "company_ids": [Command.set(company.ids)]})
        return company

    @classmethod
    def _inventory_location(cls, company):
        return cls.env["stock.location"].search(
            [("usage", "=", "inventory"), ("company_id", "=", company.id)], limit=1)

    @classmethod
    def _receive(cls, company, name, valuation="real_time", from_vendor=False):
        """Move ten units into stock through the normal Odoo flow and return the completed move."""
        source = cls.env.ref("stock.stock_location_suppliers") if from_vendor else cls._inventory_location(company)
        env = cls.env(context={"allowed_company_ids": company.ids})
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        category = env["product.category"].create({
            "name": name, "property_valuation": valuation, "property_cost_method": "standard"})
        product = env["product.product"].create({
            "name": name, "is_storable": True, "standard_price": 7313.37,
            "categ_id": category.id, "company_id": company.id})
        move = env["stock.move"].create({
            "product_id": product.id,
            "product_uom_qty": 10,
            "uom_id": product.uom_id.id,
            "location_id": source.id,
            "location_dest_id": warehouse.lot_stock_id.id,
            "picking_type_id": warehouse.in_type_id.id,
        })
        move._action_confirm()
        move._action_assign()
        move.picked = True
        move._action_done()
        return move

    def _env(self, user, company):
        return self.env(user=user, context={"allowed_company_ids": company.ids})

    def test_fixtures_have_the_entries_odoo_creates(self):
        self.assertEqual(self.posted.account_move_id.state, "posted")
        self.assertEqual(self.unposted.account_move_id.state, "draft")
        self.assertFalse(self.periodic.account_move_id)
        self.assertFalse(self.vendor_receipt.account_move_id)

    def test_real_inconsistencies_are_found_in_the_active_company_only(self):
        result = diagnose_inventory_valuation(self._env(self.controller, self.stock_company))
        self.assertEqual(result["status"], "review", result["limitations"])
        self.assertEqual(result["sampled_moves"], 4)
        self.assertEqual(
            [item["stock_move_id"] for item in result["potential_missing_journal_entries"]],
            [self.missing.id])
        self.assertEqual(
            [(item["stock_move_id"], item["account_move_state"]) for item in result["linked_moves_not_posted"]],
            [(self.unposted.id, "draft")])
        self.assertNotIn("Foreign", json.dumps(result))
        self.assertNotIn("7313", json.dumps(result), "Diagnostics must not report monetary values")

        other = diagnose_inventory_valuation(self._env(self.controller, self.other_company))
        self.assertEqual([item["stock_move_id"] for item in other["items"]], [self.foreign.id])

    def test_a_truncated_sample_is_labelled(self):
        result = diagnose_inventory_valuation(self._env(self.controller, self.stock_company), limit=1)
        self.assertEqual((result["sampled_moves"], result["sample_truncated"]), (1, True))
        self.assertTrue(any("truncated" in item for item in result["limitations"]))

    def test_diagnostic_changes_nothing(self):
        moves = self.posted | self.missing | self.unposted
        before = moves.mapped(lambda move: (move.account_move_id.id, move.account_move_id.state, move.write_date))
        diagnose_inventory_valuation(self._env(self.controller, self.stock_company))
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(before, moves.mapped(
            lambda move: (move.account_move_id.id, move.account_move_id.state, move.write_date)))

    def test_findings_reach_the_assistant_only_for_the_required_roles(self):
        def ask(user):
            workspace = self._env(user, self.stock_company)["ai.odoo20.workspace"]
            return workspace._get_authorized_erp_context(QUESTION)

        findings = ask(self.controller)["diagnostics"][0]
        self.assertEqual({item["stock_move_id"] for item in findings["items"]}, {self.missing.id, self.unposted.id})

        denied = ask(self.stock_only)
        self.assertNotIn("diagnostics", denied)
        self.assertIn(UNAVAILABLE, denied["limitations"])
        # Naming the missing role or module would tell the user which of them applies.
        self.assertNotIn("role", " ".join(denied["limitations"]))
        self.assertNotIn("accounting read access", " ".join(denied["limitations"]))
