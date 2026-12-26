from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAIWorkspaceAccess(TransactionCase):

    def setUp(self):
        super().setUp()
        group_user = self.env.ref("base.group_user")
        company = self.env.company
        users = self.env["res.users"].with_context(no_reset_password=True)
        self.user_a = users.create({
            "name": "AI workspace user A",
            "login": "ai-workspace-user-a",
            "email": "ai-workspace-user-a@example.test",
            "company_id": company.id,
            "company_ids": [Command.set([company.id])],
            "group_ids": [Command.set([group_user.id])],
        })
        self.user_b = users.create({
            "name": "AI workspace user B",
            "login": "ai-workspace-user-b",
            "email": "ai-workspace-user-b@example.test",
            "company_id": company.id,
            "company_ids": [Command.set([company.id])],
            "group_ids": [Command.set([group_user.id])],
        })

    def test_workspace_records_are_private_to_the_owner(self):
        workspace = self.env["ai.odoo20.workspace"].with_user(self.user_a).create({
            "name": "Private prompt",
            "prompt": "A private test question",
        })
        self.assertEqual(workspace.user_id, self.user_a)
        self.assertFalse(
            self.env["ai.odoo20.workspace"].with_user(self.user_b).search([("id", "=", workspace.id)])
        )
        with self.assertRaises(AccessError):
            workspace.with_user(self.user_b).read(["name"])

    def test_chat_context_contains_only_user_accessible_companies(self):
        context = self.env["ai.odoo20.workspace"].with_user(
            self.user_a
        )._get_authorized_erp_context("hello")
        self.assertEqual(context["current_company"], self.env.company.display_name)
        self.assertEqual(context["accessible_companies"], [self.env.company.display_name])

    def test_sensitive_areas_require_their_native_erp_roles(self):
        # A plain internal user must not receive data from sensitive ERP areas
        # merely by asking a question. Each area is gated before model reads.
        workspace = self.env["ai.odoo20.workspace"].with_user(self.user_a)
        questions = (
            "show employee details and attendance",
            "show accounting invoices and payments",
            "show sales orders and customers",
            "show purchase orders and vendors",
            "show inventory stock and warehouse quantities",
        )
        for question in questions:
            with self.subTest(question=question):
                context = workspace._get_authorized_erp_context(question)
                self.assertFalse(context["records"])
                self.assertTrue(any(
                    "lacks the required Odoo role" in item
                    for item in context["limitations"]
                ))

    def test_ai_audit_is_metadata_only_and_admin_restricted(self):
        audit_model = self.env["ai.odoo20.audit"]
        audit = audit_model.sudo().create({
            "request_id": "audit-test-request",
            "user_id": self.user_a.id,
            "company_id": self.env.company.id,
            "event_type": "erp_chat",
            "status": "success",
            "duration_ms": 12,
        })
        self.assertNotIn("prompt", audit._fields)
        self.assertNotIn("response", audit._fields)
        with self.assertRaises(AccessError):
            audit_model.with_user(self.user_a).search([("id", "=", audit.id)])

    def test_unconfigured_provider_is_not_silently_ollama(self):
        # Fresh CI database has no provider parameters. Verify the safe default.
        workspace = self.env["ai.odoo20.workspace"]
        with self.assertRaises(UserError):
            workspace._get_llm_provider()


    def test_failed_erp_query_does_not_abort_request_transaction(self):
        from unittest.mock import patch
        from ..models import ai_odoo20_workspace as workspace_module

        route = {
            "keywords": ["testrecords"],
            "group": "base.group_user",
            "models": ["res.partner"],
            "fields": ["name"],
        }
        partner_model = self.env["res.partner"]

        def fail_with_sql_error(records, **kwargs):
            records.env.cr.execute(
                "SELECT * FROM ai_odoo20_missing_table_for_regression_test"
            )

        with patch.dict(workspace_module.MODEL_ROUTES, {"regression": route}), patch.object(
            type(partner_model), "search_read", fail_with_sql_error
        ):
            context = self.env["ai.odoo20.workspace"].with_user(
                self.user_a
            )._get_authorized_erp_context("testrecords regression")

        self.assertTrue(context["limitations"])
        # This succeeds only if the failed model query was rolled back to its
        # savepoint instead of leaving the request cursor in an aborted state.
        self.env.cr.execute("SELECT 1")
        self.assertEqual(self.env.cr.fetchone()[0], 1)
