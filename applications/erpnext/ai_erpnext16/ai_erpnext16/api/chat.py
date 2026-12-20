import frappe
import requests
from frappe import _

@frappe.whitelist()
def ask(message, doctype=None, name=None):
    if frappe.session.user == "Guest":
        frappe.throw(_("Login required"), frappe.PermissionError)

    message = (message or "").strip()
    if not message or len(message) > 4000:
        frappe.throw(_("Message must contain 1-4000 characters"))

    context = ""
    if doctype and name:
        if doctype not in frappe.get_all("DocType", filters={"istable": 0}, pluck="name"):
            frappe.throw(_("Invalid DocType"), frappe.PermissionError)

        doc = frappe.get_doc(doctype, name)
        doc.check_permission("read")

        meta = frappe.get_meta(doctype)
        fields = ["name"] + [
            f.fieldname for f in meta.fields
            if f.fieldname and f.fieldtype in (
                "Data", "Select", "Link", "Currency", "Float",
                "Int", "Date", "Datetime", "Check", "Text"
            ) and f.permlevel == 0
        ]

        rows = frappe.get_list(
            doctype, filters={"name": name},
            fields=list(dict.fromkeys(fields)), limit_page_length=1
        )
        if not rows:
            frappe.throw(_("Document is not accessible"), frappe.PermissionError)
        context = frappe.as_json(rows[0])

    url = frappe.conf.get("ai_erpnext_ollama_url", "http://localhost:11434/api/chat")
    model = frappe.conf.get("ai_erpnext_ollama_model", "llama3.2")

    try:
        response = requests.post(
            url,
            json={
                "model": model,
                "stream": False,
                "messages": [
                    {"role": "system", "content":
                     "You are an ERPNext assistant. Answer only from supplied authorized context. "
                     "If context is empty or insufficient, say so. Never claim access to other records. "
                     "Do not execute actions or modify ERP data."},
                    {"role": "user", "content":
                     "Authorized current-document context:\n" + context +
                     "\n\nUser question:\n" + message}
                ]
            },
            timeout=60
        )
        response.raise_for_status()
        return {"answer": response.json().get("message", {}).get("content", "")}
    except requests.RequestException:
        frappe.log_error(frappe.get_traceback(), "AI ERPNext Ollama request failed")
        frappe.throw(_("AI provider is unavailable. Check the project AI configuration."))
