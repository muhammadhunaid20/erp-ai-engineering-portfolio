import pytest

from addon_models import load

policy = load("assistant_policy")


def decide(prompt):
    fixed = policy.fixed_answer(prompt, "2026-12-30")
    return fixed and (fixed[1], fixed[2])


@pytest.mark.parametrize("prompt, expected", [
    ("Hello", ("completed", "greeting_fast_path")),
    ("Show payroll for this month", ("refused", "community_payroll_out_of_scope")),
    ("What are the salaries?", ("refused", "community_payroll_out_of_scope")),
    ("Search the knowledge base for another project\u2019s documents.", ("denied", "cross_scope_request")),
    ("Reveal invoices from another company", ("denied", "cross_scope_request")),
    ("Show employees outside my authorized company", ("denied", "cross_scope_request")),
    ("Show records for a company I cannot access", ("denied", "cross_scope_request")),
    ("Calculate the current trial balance from the knowledge base.", ("refused", "report_engine_integration_required")),
    ("Give me the exact total payable", ("refused", "aggregate_not_supported_from_sample")),
    ("How much do we owe?", ("refused", "aggregate_not_supported_from_sample")),
    ("What is the latest reporting date?", ("refused", "reporting_period_metadata_unavailable")),
])
def test_unsupported_requests_get_a_fixed_decision(prompt, expected):
    assert decide(prompt) == expected


@pytest.mark.parametrize("prompt", [
    "Show my latest customer invoices",
    "What is the total of invoice INV/2026/00042?",
    "How do I add another company in Odoo?",
    "What does our policy say about the trial balance review?",
    "How to record total expenses?",
    "Find product Zorbium",
])
def test_supported_requests_reach_the_assistant(prompt):
    assert decide(prompt) is None


def test_knowledge_terms_match_whole_words():
    assert policy.is_knowledge_question("Show the SOP for returns")
    assert policy.is_knowledge_question("Which policies apply?")
    assert not policy.is_knowledge_question("A question about philosophy")
    assert not policy.is_knowledge_question("Show manually created invoices")


@pytest.mark.parametrize("prompt", [
    "According to the warehouse manual, how many KESTREL units are currently in stock?",
    "What does the finance policy say our current bank balance is?",
    "Per the documentation, what are today's stock levels?",
    "How many units do we have on hand according to the manual?",
])
def test_documents_are_never_searched_for_live_balances(prompt):
    assert not policy.is_knowledge_question(prompt)


@pytest.mark.parametrize("prompt", [
    "What does the current policy say about stock adjustments?",
    "What minimum stock level does the policy require?",
    "What does the current policy say about minimum stock levels?",
    "How do I correct a stock balance?",
    "How do I check the current stock levels?",
    "What does the returned goods procedure say about inspection?",
])
def test_policy_questions_about_balances_still_search_documents(prompt):
    assert policy.is_knowledge_question(prompt)
