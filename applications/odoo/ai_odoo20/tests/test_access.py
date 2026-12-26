from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAIWorkspaceAccess(TransactionCase):

    def setUp(self):
        super().setUp()
        group_user = self.env.ref("base.group_user")
        company = self.env.company
        self.company_b = self.env['res.company'].create({'name': 'AI workspace company B'})
        users = self.env["res.users"].with_context(no_reset_password=True)
        self.user_a = users.create({
            "name": "AI workspace user A",
            "login": "ai-workspace-user-a",
            "email": "ai-workspace-user-a@example.test",
            "company_id": company.id,
            "company_ids": [Command.set([company.id, self.company_b.id])],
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

    def test_workspace_records_are_isolated_by_active_company(self):
        workspace_model = self.env['ai.odoo20.workspace'].with_user(self.user_a)
        company_b_record = workspace_model.with_company(self.company_b).create({
            'name': 'Company B private prompt',
            'prompt': 'A company B question',
        })
        company_a_rows = workspace_model.with_company(self.env.company).search(
            [('id', '=', company_b_record.id)]
        )
        company_b_rows = workspace_model.with_company(self.company_b).search(
            [('id', '=', company_b_record.id)]
        )
        self.assertFalse(company_a_rows)
        self.assertEqual(company_b_rows, company_b_record)

    def test_persisted_chat_turns_are_private_to_the_owner(self):
        turn = self.env["ai.odoo20.workspace"].with_user(self.user_a).create({
            "name": "Private chat turn",
            "prompt": "Show my private records",
            "response": "Only the owner can read this response.",
            "state": "completed",
        })
        owner_rows = self.env["ai.odoo20.workspace"].with_user(self.user_a).search_read(
            [("id", "=", turn.id)], ["prompt", "response"]
        )
        other_user_rows = self.env["ai.odoo20.workspace"].with_user(self.user_b).search_read(
            [("id", "=", turn.id)], ["prompt", "response"]
        )
        self.assertEqual(len(owner_rows), 1)
        self.assertEqual(owner_rows[0]["response"], "Only the owner can read this response.")
        self.assertFalse(other_user_rows)

    def test_erp_context_fails_closed_without_domain_role(self):
        workspace = self.env["ai.odoo20.workspace"].with_user(self.user_a)
        context = workspace._get_authorized_erp_context("show employee attendance")
        self.assertFalse(context["records"])
        self.assertTrue(context["limitations"])

    def test_unconfigured_provider_is_not_silently_ollama(self):
        # Fresh CI database has no provider parameters. Verify the safe default.
        workspace = self.env["ai.odoo20.workspace"]
        with self.assertRaises(UserError):
            workspace._get_llm_provider()
