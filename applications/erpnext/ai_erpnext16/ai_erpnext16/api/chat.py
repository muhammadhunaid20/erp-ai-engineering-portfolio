import json
import urllib.error
import urllib.request

import frappe
from frappe import _


def _provider():
    url = (
        frappe.conf.get("ai_erpnext16_ollama_url")
        or frappe.conf.get("ai_erpnext_ollama_url")
        or "http://ollama:11434"
    ).rstrip("/")
    if not url.endswith("/api/chat"):
        url += "/api/chat"
    model = (
        frappe.conf.get("ai_erpnext16_model")
        or frappe.conf.get("ai_erpnext_ollama_model")
        or "qwen2.5:1.5b"
    )
    return url, model


def _format_reconciliation(result):
    currency = result.get("currency") or ""
    return (
        "TRIAL BALANCE vs STOCK BALANCE RECONCILIATION\n"
        f"Company: {result['company']}\n"
        f"Period: {result['from_date']} to {result['to_date']}\n"
        f"Stock GL balance: {result['stock_gl_balance']:,.2f} {currency}\n"
        f"Stock report value: {result['stock_report_value']:,.2f} {currency}\n"
        f"Difference: {result['difference']:,.2f} {currency}\n"
        f"Status: {result['status']}\n"
        f"Finding: {result['message']}\n"
        "Read-only comparison; verify ledger entries before adjustments."
    )


@frappe.whitelist()
def ask(message, doctype=None, name=None):
    if frappe.session.user == "Guest":
        frappe.throw(_("Login required"), frappe.PermissionError)

    message = (message or "").strip()
    if not message or len(message) > 4000:
        frappe.throw(_("Message must contain 1-4000 characters"))

    context = "No document context was supplied."
    if doctype or name:
        if not doctype or not name:
            frappe.throw(_("Both DocType and document name are required"))
        meta = frappe.get_meta(doctype)
        if meta.istable or meta.issingle:
            frappe.throw(_("This document type is not supported"), frappe.PermissionError)

        doc = frappe.get_doc(doctype, name)
        doc.check_permission("read")

        # Fetch only the record identifier through get_list, which applies
        # the current user's record-level permissions. Do not serialize doc.
        rows = frappe.get_list(
            doctype,
            filters={"name": name},
            fields=["name"],
            limit_page_length=1,
        )
        if not rows:
            frappe.throw(_("Document is not accessible"), frappe.PermissionError)
        context = json.dumps({"doctype": doctype, "name": rows[0].name})

    reconciliation_terms = (
        "trial balance", "stock balance", "inventory reconciliation",
        "stock valuation", "inventory gl", "inventory general ledger",
    )
    if any(term in message.lower() for term in reconciliation_terms):
        from ai_erpnext16.api.reconciliation import reconcile
        result = reconcile()
        return {
            "answer": _format_reconciliation(result),
            "reconciliation": result,
        }

    url, model = _provider()
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an ERPNext assistant. Use only the supplied context. "
                    "The context may contain only a document identifier, not its "
                    "business fields. Never invent record values, claim access to "
                    "other records, execute actions, or modify ERP data. "
                    "Explain when more authorized information is needed."
                ),
            },
            {
                "role": "user",
                "content": "Current authorized context: " + context +
                           "\nQuestion: " + message,
            },
        ],
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
        message_result = result.get("message") if isinstance(result, dict) else None
        answer_value = message_result.get("content") if isinstance(message_result, dict) else None
        answer = answer_value.strip() if isinstance(answer_value, str) else ""
        if not answer:
            frappe.throw(_("The AI provider returned an empty response"))
        return {"answer": answer}
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        frappe.log_error(
            "Provider request failed (%s)." % type(exc).__name__,
            "AI ERPNext provider error",
        )
        frappe.throw(_("AI provider unavailable. Check the project AI configuration."))
