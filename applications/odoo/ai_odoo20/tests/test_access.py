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

    def test_unconfigured_provider_is_not_silently_ollama(self):
        self.env["ir.config_parameter"].sudo().set_param("ai_odoo20.llm_provider", "unconfigured")
        workspace = self.env["ai.odoo20.workspace"]
        with self.assertRaises(UserError):
            workspace._get_llm_provider()
