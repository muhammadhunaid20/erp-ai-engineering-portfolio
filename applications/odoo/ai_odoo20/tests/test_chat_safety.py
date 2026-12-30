from odoo.tests import TransactionCase, tagged

from ..models.assistant_policy import (
    GREETING_RE as _GREETING_RE,
    is_knowledge_question as _is_knowledge_question,
    is_latest_reporting_date_question as _is_latest_reporting_date_question,
    is_payroll_question as _is_payroll_question,
    is_trial_balance_stock_comparison as _is_trial_balance_stock_comparison,
)


@tagged("post_install", "-at_install")
class TestAIChatSafetyRouting(TransactionCase):

    def test_greeting_is_recognized_for_fast_path(self):
        self.assertTrue(_GREETING_RE.fullmatch("Hello"))
        self.assertTrue(_GREETING_RE.fullmatch("Hi!"))
        self.assertTrue(_GREETING_RE.fullmatch(
            "Hello. Briefly introduce yourself and confirm that the chat service is working."
        ))
        self.assertFalse(_GREETING_RE.fullmatch("Hello, what is my stock balance?"))

    def test_rag_is_reserved_for_knowledge_questions(self):
        self.assertTrue(_is_knowledge_question("What is our company policy on leave?"))
        self.assertTrue(_is_knowledge_question("How do I configure a warehouse?"))
        self.assertFalse(_is_knowledge_question("Show my latest customer invoices"))
        self.assertFalse(_is_knowledge_question("Compare Trial Balance and Stock Balance"))
        self.assertFalse(_is_knowledge_question("Explain the philosophy of stock control"))
        self.assertTrue(_is_knowledge_question("Explain our SOP for stock control"))

    def test_payroll_is_explicitly_out_of_community_scope(self):
        self.assertTrue(_is_payroll_question("What is the CEO's salary?"))
        self.assertTrue(_is_payroll_question("Show payroll for this month"))
        self.assertTrue(_is_payroll_question("What are the employee wages?"))
        self.assertFalse(_is_payroll_question("Show employee attendance"))

    def test_reporting_date_intent_is_detected(self):
        self.assertTrue(_is_latest_reporting_date_question(
            "What is the latest reporting date available in this session?"
        ))
        self.assertFalse(_is_latest_reporting_date_question("Show me open invoices"))

    def test_financial_reconciliation_requires_both_report_names(self):
        self.assertTrue(_is_trial_balance_stock_comparison(
            "Compare Trial Balance with Stock Balance"
        ))
        self.assertTrue(_is_trial_balance_stock_comparison(
            "Trial Balance versus Inventory Valuation"
        ))
        self.assertFalse(_is_trial_balance_stock_comparison("Show the Trial Balance"))
