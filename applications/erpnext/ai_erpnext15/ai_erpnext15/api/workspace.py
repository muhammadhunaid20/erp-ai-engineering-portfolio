import json
import urllib.error
import urllib.request

import frappe


@frappe.whitelist()
def generate_response(name):
    if frappe.session.user == "Guest":
        frappe.throw("Login is required.", frappe.PermissionError)

    doc = frappe.get_doc("AI Workspace", name)
    doc.check_permission("write")

    if not doc.prompt or not doc.prompt.strip():
        frappe.throw("Enter a prompt first.")

    base_url = (
        frappe.conf.get("ai_erpnext15_ollama_url")
        or frappe.conf.get("ai_erpnext_ollama_url")
        or "http://ollama:11434"
    ).rstrip("/")
    model = (
        frappe.conf.get("ai_erpnext15_model")
        or frappe.conf.get("ai_erpnext_ollama_model")
        or "qwen2.5:1.5b"
    )
    endpoint = base_url if base_url.endswith("/api/chat") else base_url + "/api/chat"
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": doc.prompt[:4000]}],
        "stream": False,
    }).encode("utf-8")
    request = urllib.request.Request(
        endpoint, data=payload,
        headers={"Content-Type": "application/json"}, method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=90) as result:
            data = json.loads(result.read().decode("utf-8"))
        message_data = data.get("message") if isinstance(data, dict) else None
        answer_value = message_data.get("content") if isinstance(message_data, dict) else None
        answer = answer_value.strip() if isinstance(answer_value, str) else ""
        if not answer:
            frappe.throw("The AI provider returned an empty response.")
        doc.response = answer
        doc.status = "Completed"
        doc.save()
        return {"name": doc.name, "response": answer, "status": doc.status}
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        frappe.log_error(
            "Provider request failed (%s)." % type(exc).__name__,
            "AI ERPNext provider error",
        )
        frappe.throw("AI provider unavailable. Check the Ollama URL and model.")
