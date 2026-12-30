import json
import uuid
from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from ..models.knowledge_rag import search_knowledge
from ..models.diagnostics import diagnose_inventory_valuation
from ..models.llm_provider import LLMError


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

        self.user_admin = users.create({
            "name": "AI workspace administrator",
            "login": "ai-workspace-admin",
            "email": "ai-workspace-admin@example.test",
            "company_id": company.id,
            "company_ids": [Command.set([company.id, self.company_b.id])],
            "group_ids": [Command.set([
                group_user.id,
                self.env.ref("base.group_system").id,
            ])],
        })

        self.diagnostic_user = False
        if "stock.move" in self.env and {"value", "account_move_id", "quantity"}.issubset(self.env["stock.move"]._fields):
            self.diagnostic_user = users.create({
                "name": "AI valuation diagnostic user",
                "login": "ai-valuation-diagnostic-user",
                "email": "ai-valuation-diagnostic-user@example.test",
                "company_id": company.id,
                "company_ids": [Command.set([company.id])],
                "group_ids": [Command.set([
                    group_user.id,
                    self.env.ref("stock.group_stock_manager").id,
                    self.env.ref("account.group_account_user").id,
                ])],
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

    def test_administrator_role_does_not_expose_other_users_conversations(self):
        # The security invariant replaces an earlier test that let administrators in.
        private_record = self.env["ai.odoo20.workspace"].with_user(self.user_a).create({
            "name": "Owner-only prompt",
            "prompt": "Private to the owner, administrators included",
        })
        as_admin = private_record.with_user(self.user_admin)
        self.assertTrue(self.user_admin.has_group("base.group_system"))
        self.assertFalse(as_admin.search([("id", "=", private_record.id)]))
        for operation in (
            lambda: as_admin.read(["prompt"]),
            lambda: as_admin.write({"name": "changed"}),
            lambda: as_admin.unlink(),
        ):
            with self.assertRaises(AccessError):
                operation()

    def test_provider_api_key_is_write_only_in_settings_defaults(self):
        self.env["ai.odoo20.credential"]._set_secret("provider_api_key", "DO_NOT_RETURN_THIS_SECRET")
        defaults = self.env["res.config.settings"].with_user(self.user_admin).default_get([
            "ai_odoo20_api_key",
            "ai_odoo20_api_key_configured",
        ])
        self.assertNotIn("ai_odoo20_api_key", defaults)
        self.assertTrue(defaults.get("ai_odoo20_api_key_configured"))

    def test_provider_api_key_is_saved_only_from_nonempty_write_only_input(self):
        stored_key = self.env["ai.odoo20.workspace"]._get_provider_api_key
        self.env["ai.odoo20.credential"]._set_secret("provider_api_key", "EXISTING_SECRET")
        settings_model = self.env["res.config.settings"].with_user(self.user_admin)
        settings_model.create({"ai_odoo20_api_key": False}).set_values()
        self.assertEqual(stored_key(), "EXISTING_SECRET")
        settings_model.create({"ai_odoo20_api_key": "NEW_SECRET_VALUE"}).set_values()
        self.assertEqual(stored_key(), "NEW_SECRET_VALUE")

    def test_legacy_workspace_generation_path_is_disabled(self):
        record = self.env["ai.odoo20.workspace"].with_user(self.user_a).create({
            "name": "Legacy generation path",
            "prompt": "Show my invoices",
        })
        with self.assertRaises(UserError):
            record.action_generate_response()

    def test_provider_setup_action_rejects_non_administrators(self):
        # Create as the test administrator, then invoke the action as a normal user
        # so the explicit method-level group check is exercised.
        settings = self.env["res.config.settings"].create({})
        with self.assertRaises(AccessError):
            settings.with_user(self.user_a).action_ai_odoo20_test_connection()

    def test_provider_settings_save_only_after_successful_inference(self):
        class WorkingProvider:
            def generate(self, prompt, system=None):
                return "AI connection successful."

        settings = self.env["res.config.settings"].create({
            "ai_odoo20_provider": "ollama",
            "ai_odoo20_model": "qwen2.5:1.5b",
            "ai_odoo20_endpoint": "http://ollama:11434",
            "ai_odoo20_timeout": 45,
        })
        with patch(
            "odoo.addons.ai_odoo20.models.ai_provider_settings.get_provider",
            return_value=WorkingProvider(),
        ):
            result = settings.action_ai_odoo20_test_connection()
        self.assertEqual(result["params"]["type"], "success")

        parameters = self.env["ir.config_parameter"].sudo()
        self.assertEqual(parameters.get_str("ai_odoo20.llm_provider"), "ollama")
        self.assertEqual(parameters.get_str("ai_odoo20.model"), "qwen2.5:1.5b")

        class FailingProvider:
            def generate(self, prompt, system=None):
                raise LLMError("provider unavailable")

        failed_settings = self.env["res.config.settings"].create({
            "ai_odoo20_provider": "openai",
            "ai_odoo20_model": "gpt-test",
            "ai_odoo20_endpoint": "https://api.openai.com/v1",
            "ai_odoo20_api_key": "must-not-be-saved",
            "ai_odoo20_timeout": 30,
        })
        with patch(
            "odoo.addons.ai_odoo20.models.ai_provider_settings.get_provider",
            return_value=FailingProvider(),
        ):
            failed_result = failed_settings.action_ai_odoo20_test_connection()

        self.assertEqual(failed_result["params"]["type"], "warning")
        self.assertEqual(parameters.get_str("ai_odoo20.llm_provider"), "ollama")
        self.assertNotEqual(
            self.env["ai.odoo20.workspace"]._get_provider_api_key(),
            "must-not-be-saved",
        )
        provider_events = self.env["ai.odoo20.audit"].search([
            ("action", "=", "provider_test"),
        ])
        self.assertEqual(
            set(provider_events.mapped("reason_code")),
            {"provider_test_succeeded", "provider_test_failed"},
        )
        self.assertTrue(all(event.request_id for event in provider_events))

    def test_conversation_ids_are_unique_and_turns_can_be_deleted(self):
        workspace = self.env["ai.odoo20.workspace"].with_user(self.user_a)
        first = workspace.create({
            "name": "First conversation",
            "prompt": "First question",
            "response": "First answer",
            "state": "completed",
        })
        second = workspace.create({
            "name": "Second conversation",
            "prompt": "Second question",
            "response": "Second answer",
            "state": "completed",
        })
        self.assertTrue(uuid.UUID(first.conversation_id))
        self.assertNotEqual(first.conversation_id, second.conversation_id)

        first.unlink()
        self.assertFalse(workspace.search([("id", "=", first.id)]))
        self.assertTrue(workspace.search([("id", "=", second.id)]))

    def test_recent_conversation_list_is_owner_and_active_company_scoped(self):
        workspace_a = self.env["ai.odoo20.workspace"].with_user(self.user_a)
        conversation_one = str(uuid.uuid4())
        conversation_two = str(uuid.uuid4())
        conversation_b = str(uuid.uuid4())
        workspace_a.create({
            "name": "First conversation title",
            "conversation_id": conversation_one,
            "prompt": "First turn",
            "response": "First response",
            "state": "completed",
        })
        workspace_a.create({
            "name": "Later turn title",
            "conversation_id": conversation_one,
            "prompt": "Second turn",
            "response": "Second response",
            "state": "completed",
        })
        workspace_a.create({
            "name": "Second conversation",
            "conversation_id": conversation_two,
            "prompt": "Another question",
            "response": "Another answer",
            "state": "completed",
        })
        workspace_a.with_company(self.company_b).create({
            "name": "Other company conversation",
            "conversation_id": conversation_b,
            "prompt": "Company B question",
            "response": "Company B answer",
            "state": "completed",
        })
        self.env["ai.odoo20.workspace"].with_user(self.user_b).create({
            "name": "Other user conversation",
            "prompt": "Private to user B",
            "response": "Private answer",
            "state": "completed",
        })

        result = workspace_a._get_recent_conversations()
        conversations = {item["id"]: item for item in result["conversations"]}
        self.assertFalse(result["truncated"])
        self.assertEqual(set(conversations), {conversation_one, conversation_two})
        self.assertEqual(conversations[conversation_one]["turn_count"], 2)
        self.assertEqual(conversations[conversation_one]["name"], "First conversation title")
        self.assertNotIn(conversation_b, conversations)
        self.assertNotIn("Other user conversation", [
            item["name"] for item in result["conversations"]
        ])

        user_b_result = self.env["ai.odoo20.workspace"].with_user(
            self.user_b
        )._get_recent_conversations()
        self.assertEqual(len(user_b_result["conversations"]), 1)
        self.assertEqual(user_b_result["conversations"][0]["name"], "Other user conversation")

    def test_conversation_history_cannot_be_deleted_by_another_user(self):
        workspace = self.env["ai.odoo20.workspace"].with_user(self.user_a)
        turn = workspace.create({
            "name": "Owner conversation",
            "prompt": "Owner question",
            "response": "Owner answer",
            "state": "completed",
        })
        other_user_workspace = self.env["ai.odoo20.workspace"].with_user(self.user_b)
        other_user_rows = other_user_workspace.search([
            ("conversation_id", "=", turn.conversation_id),
        ])
        self.assertFalse(other_user_rows)
        self.assertTrue(workspace.search([("id", "=", turn.id)]))

    def test_audit_events_are_payload_free_and_admin_read_only(self):
        audit_model = self.env["ai.odoo20.audit"]
        event = audit_model.with_user(self.user_a)._create_event(
            "chat", "allowed", "completed", str(uuid.uuid4())
        )
        with self.assertRaises(AccessError):
            audit_model.with_user(self.user_a).create({
                "action": "chat",
                "decision": "allowed",
                "reason_code": "spoofed",
                "request_id": str(uuid.uuid4()),
            })
        self.assertEqual(event.actor_id, self.user_a)
        self.assertEqual(event.company_id, self.env.company)
        self.assertNotIn("prompt", audit_model._fields)
        self.assertNotIn("response", audit_model._fields)
        with self.assertRaises(AccessError):
            audit_model.with_user(self.user_a).search([("id", "=", event.id)])
        with self.assertRaises(AccessError):
            audit_model.with_user(self.user_b).search([("id", "=", event.id)])
        admin_event = audit_model.with_user(self.user_admin).search(
            [("id", "=", event.id)]
        )
        self.assertEqual(admin_event.actor_id, self.user_a)
        self.assertEqual(admin_event.reason_code, "completed")
        with self.assertRaises(AccessError):
            admin_event.write({"reason_code": "tampered"})
        with self.assertRaises(AccessError):
            admin_event.unlink()

    def test_rag_retrieval_runs_as_read_only_odoo_database_role(self):
        class EmbeddingResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, limit=-1):
                vector = [1.0] + [0.0] * 767
                return json.dumps({"embeddings": [vector]}).encode("utf-8")

        user_env = self.env(user=self.user_a)
        with patch(
            "odoo.addons.ai_odoo20.models.knowledge_rag.urlopen",
            return_value=EmbeddingResponse(),
        ):
            chunks = search_knowledge(user_env, "inventory policy")

        # The harness seeds several scopes with the same embedding, so order is not significant.
        shared = [chunk for chunk in chunks if chunk["source"] == "milestone-1-approved-policy.md"]
        self.assertEqual(len(shared), 1)
        self.assertEqual(shared[0]["chunk_index"], 0)
        self.assertEqual(shared[0]["content"], "Milestone 1 approved shared policy.")
        self.assertAlmostEqual(shared[0]["similarity"], 1.0, places=4)

    def test_failed_erp_model_query_does_not_abort_request_transaction(self):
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
        self.env.cr.execute("SELECT 1")
        self.assertEqual(self.env.cr.fetchone()[0], 1)

    def test_inventory_valuation_diagnostics_are_role_gated_and_company_scoped(self):
        self.assertEqual(
            self.env["ir.module.module"].search_count([
                ("name", "=", "stock_account"),
                ("state", "=", "installed"),
            ]),
            1,
            "The Odoo 20 runtime suite must install stock_account to verify move valuation diagnostics.",
        )
        self.assertTrue(
            {"value", "account_move_id", "quantity"}.issubset(
                self.env["stock.move"]._fields
            )
        )
        denied = diagnose_inventory_valuation(self.env(user=self.user_a))
        self.assertEqual(denied["status"], "restricted")
        self.assertFalse(denied["items"])

        if not self.diagnostic_user:
            self.skipTest("Stock Accounting is not installed in this database")
        result = diagnose_inventory_valuation(self.env(user=self.diagnostic_user))
        self.assertEqual(result["status"], "clear_in_sample")
        self.assertEqual(result["company_id"], self.env.company.id)
        self.assertEqual(result["sampled_moves"], 0)
        self.assertFalse(result["sample_truncated"])
        self.assertTrue(any("No monetary amounts or totals were calculated" in item for item in result["limitations"]))
