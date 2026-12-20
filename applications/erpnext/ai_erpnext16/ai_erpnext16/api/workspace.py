import json
import urllib.request
import urllib.error

import frappe


@frappe.whitelist()
def generate_response(name):
    """Generate an Ollama response for a workspace the current user can edit."""
    if frappe.session.user == "Guest":
        frappe.throw("Login is required.")

    doc = frappe.get_doc("AI Workspace", name)
    doc.check_permission("write")

    if not doc.prompt or not doc.prompt.strip():
        frappe.throw("Enter a prompt first.")

    base_url = (frappe.conf.get("ai_erpnext16_ollama_url") or "http://ollama:11434").rstrip("/")
    model = frappe.conf.get("ai_erpnext16_model") or "qwen2.5:1.5b"
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": doc.prompt}],
        "stream": False
    }).encode("utf-8")

    request = urllib.request.Request(
        base_url + "/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=90) as result:
            data = json.loads(result.read().decode("utf-8"))
        answer = data.get("message", {}).get("content", "").strip()
        if not answer:
            frappe.throw("The AI provider returned an empty response.")
        doc.response = answer
        doc.status = "Completed"
        doc.save()
        return {"name": doc.name, "response": answer, "status": doc.status}
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        frappe.log_error(title="AI ERPNext provider error", message=str(exc))
        frappe.throw("AI provider unavailable. Check the Ollama URL, model, and service.")
