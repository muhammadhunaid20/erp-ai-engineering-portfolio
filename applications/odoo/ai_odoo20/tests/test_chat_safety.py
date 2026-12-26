from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..controllers import chatbot as chatbot_controller
from ..controllers.chatbot import (
    _GREETING_RE,
    _is_knowledge_question,
    _is_latest_reporting_date_question,
    _is_trial_balance_stock_comparison,
)


@tagged("post_install", "-at_install")
class TestAIChatSafetyRouting(TransactionCase):

    def test_greeting_is_recognized_for_fast_path(self):
        self.assertTrue(_GREETING_RE.fullmatch("Hello"))
        self.assertTrue(_GREETING_RE.fullmatch("Hi!"))
        self.assertTrue(_GREETING_RE.fullmatch("Hello. Briefly introduce yourself and confirm that the chat service is working."))
        self.assertFalse(_GREETING_RE.fullmatch("Hello, what is my stock balance?"))

    def test_greeting_writes_metadata_only_audit_without_provider_call(self):
        controller = chatbot_controller.AIOdoo20ChatController()
        with patch.object(
            chatbot_controller, "request", SimpleNamespace(env=self.env)
        ):
            result = controller.chat(prompt="Hello")
        self.assertIn("request_id", result)
        audit = self.env["ai.odoo20.audit"].sudo().search([
            ("request_id", "=", result["request_id"]),
        ])
        self.assertEqual(len(audit), 1)
        self.assertEqual(audit.event_type, "greeting")
        self.assertEqual(audit.status, "success")

    def test_payroll_block_is_audited_without_provider_call(self):
        controller = chatbot_controller.AIOdoo20ChatController()
        with patch.object(
            chatbot_controller, "request", SimpleNamespace(env=self.env)
        ):
            result = controller.chat(prompt="What is the CEO salary?")
        self.assertIn("outside the scope", result["answer"])
        audit = self.env["ai.odoo20.audit"].sudo().search([
            ("request_id", "=", result["request_id"]),
        ])
        self.assertEqual(len(audit), 1)
        self.assertEqual(audit.event_type, "payroll_blocked")
        self.assertEqual(audit.status, "blocked")

    def test_rag_is_reserved_for_knowledge_questions(self):
        self.assertTrue(_is_knowledge_question("What is our company policy on leave?"))
        self.assertTrue(_is_knowledge_question("How do I configure a warehouse?"))
        self.assertFalse(_is_knowledge_question("Show my latest customer invoices"))
        self.assertFalse(_is_knowledge_question("Compare Trial Balance and Stock Balance"))

    def test_payroll_questions_are_recognized_as_out_of_scope(self):
        from ..controllers.chatbot import _is_payroll_question

        self.assertTrue(_is_payroll_question("What is the CEO's salary?"))
        self.assertTrue(_is_payroll_question("Show payroll for this month"))
        self.assertTrue(_is_payroll_question("What are the employee wages?"))
        self.assertFalse(_is_payroll_question("Show employee attendance"))

    def test_reporting_date_intent_is_detected(self):
        self.assertTrue(
            _is_latest_reporting_date_question(
                "What is the latest reporting date available in this session?"
            )
        )
        self.assertFalse(_is_latest_reporting_date_question("Show me open invoices"))

    def test_financial_reconciliation_requires_both_report_names(self):
        self.assertTrue(
            _is_trial_balance_stock_comparison(
                "Compare Trial Balance with Stock Balance"
            )
        )
        self.assertTrue(
            _is_trial_balance_stock_comparison(
                "Trial Balance versus Inventory Valuation"
            )
        )
        self.assertFalse(
            _is_trial_balance_stock_comparison("Show the Trial Balance")
        )
