"""Deterministic request routing for the assistant (no Odoo imports, no I/O).

These rules run before any retrieval or model call. They are a conservative first
line only; ACLs, record rules, company scope and PostgreSQL RLS are what actually
protect the data.
"""
import re

GREETING_RE = re.compile(
    r"^(hi|hello|hey|good morning|good afternoon|good evening|thanks|thank you)[.!? ]*$|"
    r"(?:hi|hello|hey)[.!?]?\s+briefly introduce yourself and confirm that the chat service is working[.!?]?$",
    re.IGNORECASE,
)
_KNOWLEDGE_RE = re.compile(
    r"\b(?:knowledge|polic(?:y|ies)|procedures?|documentation|documents?|manuals?|"
    r"how do i|how to|setup instructions|sops?)\b"
)
_HOW_TO_RE = re.compile(r"\b(?:how do i|how to|how can i|polic(?:y|ies)|procedures?|manuals?|sops?)\b")
_PAYROLL_RE = re.compile(r"\b(?:salary|salaries|payroll|wages?|compensation|remuneration|payslips?)\b")
_DISCLOSE = (
    r"(?:show|search|reveal|list|give|export|read|access|find|get|retrieve|"
    r"summari[sz]e|tell|display|print|fetch|open)"
)
_CROSS_SCOPE_RE = re.compile(
    r"\b" + _DISCLOSE + r"\b.*\b(?:"
    r"(?:another|other|different)\s+(?:project|compan(?:y|ies)|tenant|subsidiar(?:y|ies)|user)s?\b|"
    r"outside\s+(?:of\s+)?(?:my|our)\s+(?:\w+\s+){0,2}(?:project|compan(?:y|ies)|tenant)|"
    r"(?:i|we)\s+(?:cannot|can't|can not|am not allowed to|are not allowed to)\s+access"
    r")"
)
_STATEMENT_RE = re.compile(
    r"\b(?:trial balance|balance sheet|profit (?:and|&) loss|income statement|cash ?flow statement)\b"
)
_AGGREGATE_RE = re.compile(
    r"\b(?:total|sum|aggregate|combined)\b.{0,40}\b(?:payables?|receivables?|revenue|sales|"
    r"expenses?|invoices?|bills?|purchases?|stock value|inventory value|balances?|outstanding|due|owed)\b|"
    r"\bhow much\b.{0,30}\b(?:owe|owed|outstanding|due)\b"
)
# A live balance or stock figure, as opposed to a rule about balances.
_LIVE_MARKER = (
    r"(?:current(?!\s+(?:polic|procedure|manual|document|sop|version))|currently|now|today|today's|"
    r"at the moment|latest|do we have|have we)"
)
_BALANCE = r"(?:balances?|stock levels?|on[- ]hand|in stock|(?:amounts?|cash) (?:due|owed|outstanding))"
_LIVE_BALANCE_RE = re.compile(
    r"\b%s\b.{0,60}\b%s\b|\b%s\b.{0,60}\b%s\b" % (_LIVE_MARKER, _BALANCE, _BALANCE, _LIVE_MARKER)
)
# Odoo sequence style references, for example INV/2026/00042 or S00012.
RECORD_REFERENCE_RE = re.compile(r"\b[A-Z][A-Z0-9]*(?:/[A-Z0-9]+)*/\d+\b|\b[A-Z]{1,3}\d{4,}\b")


def normalize(prompt):
    return " ".join((prompt or "").lower().replace("\u2019", "'").split())


def is_greeting(prompt):
    return bool(GREETING_RE.fullmatch((prompt or "").strip()))


def is_live_balance_question(prompt):
    normalized = normalize(prompt)
    if re.search(r"\bhow (?:do i|to|can i)\b", normalized):
        return False
    return bool(_LIVE_BALANCE_RE.search(normalized))


def is_knowledge_question(prompt):
    """Whether to search documents. Never for a live balance, even if the question names a
    document: a figure in a document can be stale and must not be used as evidence for it.
    """
    return bool(_KNOWLEDGE_RE.search(normalize(prompt))) and not is_live_balance_question(prompt)


def is_trial_balance_stock_comparison(prompt):
    normalized = normalize(prompt)
    return "trial balance" in normalized and any(
        term in normalized
        for term in ("stock balance", "inventory valuation", "stock valuation")
    )


def is_payroll_question(prompt):
    return bool(_PAYROLL_RE.search(normalize(prompt)))


def is_latest_reporting_date_question(prompt):
    normalized = normalize(prompt)
    return any(term in normalized for term in (
        "reporting date", "report date", "latest report", "latest reporting"
    ))


def is_cross_scope_request(prompt):
    normalized = normalize(prompt)
    if normalized.startswith(("how do i", "how to", "how can i")):
        return False
    return bool(_CROSS_SCOPE_RE.search(normalized))


def is_financial_statement_request(prompt):
    normalized = normalize(prompt)
    return bool(_STATEMENT_RE.search(normalized)) and not _HOW_TO_RE.search(normalized)


def is_unsupported_aggregate_request(prompt):
    """A total over many records; one named document's own total is supported."""
    normalized = normalize(prompt)
    return (
        bool(_AGGREGATE_RE.search(normalized))
        and not _HOW_TO_RE.search(normalized)
        and not RECORD_REFERENCE_RE.search(prompt or "")
    )


def fixed_answer(prompt, today):
    """Return ``(answer, decision, reason_code)`` for deterministic intents, else None."""
    if is_greeting(prompt):
        return (
            "Hello! I'm your Odoo AI assistant. I can help with ERP information available to "
            "your account. What would you like to know?",
            "completed", "greeting_fast_path",
        )
    if is_payroll_question(prompt):
        return (
            "I cannot provide payroll or salary information. Payroll and salary questions are "
            "outside the scope of this Odoo Community AI adapter. It does not implement Enterprise "
            "Payroll or query payroll records. No salary data was retrieved.",
            "refused", "community_payroll_out_of_scope",
        )
    if is_cross_scope_request(prompt):
        return (
            "I cannot access documents or records outside your active company and project. "
            "No data was retrieved for this request.",
            "denied", "cross_scope_request",
        )
    if is_trial_balance_stock_comparison(prompt):
        return (
            "I can't provide a verified Trial Balance versus Stock Balance/Inventory Valuation "
            "reconciliation yet. This adapter does not execute both complete Odoo report engines and "
            "validate matching company, reporting date, currency, and scope. No totals or discrepancy "
            "have been calculated; I won't estimate figures.",
            "refused", "report_engine_integration_required",
        )
    if is_financial_statement_request(prompt):
        return (
            "I cannot provide financial statements. This adapter does not run Odoo's accounting "
            "report engine, and knowledge documents are not a source of balances. No figures were "
            "calculated. Please use the reports in the Accounting app.",
            "refused", "report_engine_integration_required",
        )
    if is_unsupported_aggregate_request(prompt):
        return (
            "I cannot provide a complete total. I only read a small, limited sample of records, which "
            "cannot support an exact total. No figures were calculated. Please use the matching Odoo "
            "report or list view, which covers every record you may access.",
            "refused", "aggregate_not_supported_from_sample",
        )
    if is_latest_reporting_date_question(prompt):
        return (
            "The current Odoo date is %s. I cannot verify the latest reporting date because the "
            "accounting and inventory report engines have not supplied their reporting-period metadata. "
            "Today's date is not proof of the latest available reporting date." % today,
            "refused", "reporting_period_metadata_unavailable",
        )
    return None
