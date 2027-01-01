import uuid

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request

from ..models.ai_odoo20_workspace import MAX_PROMPT_CHARS

# Also bounds the audit trail and the query size for a hostile request.
_MAX_COMPANIES = 1000
_COMPANY_ERROR = "The selected company is not available."


def _parse_conversation_id(value):
    """Return a canonical UUID string, or None when the value is not one."""
    if not isinstance(value, str) or len(value) > 36:
        return None
    try:
        return str(uuid.UUID(value))
    except ValueError:
        return None


def _bounded_limit(value, default, maximum):
    try:
        value = int(value)
    except (TypeError, ValueError, OverflowError):
        value = default
    return max(1, min(value, maximum))


class AIOdoo20ChatController(http.Controller):

    @staticmethod
    def _require_internal_user():
        if not request.env.user.has_group("base.group_user"):
            raise AccessError("The AI assistant is available to internal Odoo users only.")

    @staticmethod
    def _audit_event(action, decision, reason_code, request_id=None, conversation_id=None):
        """Record decision metadata only; never persist prompts, answers or secrets."""
        request.env["ai.odoo20.audit"]._create_event(
            action, decision, reason_code, request_id or str(uuid.uuid4()), conversation_id
        )

    def _enter_scope(self, action, allowed_company_ids):
        """Authenticate the caller and activate only companies they are allowed to use.

        Returns False when the requested companies are invalid. The first company is
        the active one, as in Odoo's company switcher. Without any company the user's
        default company is used alone; Odoo would otherwise fall back to every company
        of the user.
        """
        self._require_internal_user()
        requested = allowed_company_ids
        permitted = request.env.user._get_company_ids()
        default = request.env.user.company_id.id
        valid = requested is None or (
            isinstance(requested, (list, tuple))
            and 0 < len(requested) <= _MAX_COMPANIES
            and all(type(company) is int for company in requested)
            and set(requested) <= set(permitted)
        )
        companies = list(dict.fromkeys(requested)) if valid and requested else [default]
        request.update_context(allowed_company_ids=companies)
        if not valid:
            self._audit_event(action, "denied", "company_not_authorized")
        return valid

    @http.route("/ai_odoo20/chat", type="jsonrpc", auth="user", methods=["POST"])
    def chat(self, prompt=None, screen_context=None, conversation_id=None, allowed_company_ids=None):
        """Answer and persist a chat turn using only the authenticated user's ERP access."""
        if not self._enter_scope("chat", allowed_company_ids):
            return {"error": _COMPANY_ERROR}
        if not isinstance(prompt, str):
            return {"error": "Please enter a text question."}
        prompt = prompt.strip()
        if not prompt:
            return {"error": "Please enter a question."}
        if len(prompt) > MAX_PROMPT_CHARS:
            return {"error": "Please keep each message under 4,000 characters."}

        workspace = request.env["ai.odoo20.workspace"]
        request_id = str(uuid.uuid4())
        if conversation_id is not None:
            conversation_id = _parse_conversation_id(conversation_id)
            if not conversation_id:
                return {"error": "Invalid conversation identifier."}
            if not workspace.search_count(workspace._own_conversation_domain(conversation_id), limit=1):
                # Another user's, another company's, deleted and unknown conversations
                # all look the same: the message starts a new private conversation.
                self._audit_event("chat", "denied", "conversation_not_found_or_not_authorized", request_id)
                conversation_id = None
        conversation_id = conversation_id or str(uuid.uuid4())

        outcome = workspace._run_assistant(prompt, screen_context)
        response = {
            "conversation_id": conversation_id,
            "request_id": request_id,
            "decision": outcome["decision"],
            "sources": outcome["sources"],
        }
        if "answer" in outcome:
            # Private to its owner and company through the model's access domain; no sudo.
            workspace.create({
                "name": prompt[:80],
                "conversation_id": conversation_id,
                "prompt": prompt,
                "response": outcome["answer"],
                "state": "completed",
            })
            response["answer"] = outcome["answer"]
        else:
            response["error"] = outcome["error"]
        workspace._audit_outcome("chat", outcome, request_id, conversation_id)
        return response

    @http.route("/ai_odoo20/conversations", type="jsonrpc", auth="user", methods=["POST"])
    def conversations(self, limit=20, allowed_company_ids=None):
        """List the user's own recent conversations in the active company."""
        if not self._enter_scope("history_read", allowed_company_ids):
            return {"error": _COMPANY_ERROR}
        result = request.env["ai.odoo20.workspace"]._get_recent_conversations(
            _bounded_limit(limit, 20, 20)
        )
        self._audit_event("history_read", "allowed", "conversation_list_returned")
        return {
            "conversations": result["conversations"],
            "truncated": result["truncated"],
        }

    @http.route("/ai_odoo20/history", type="jsonrpc", auth="user", methods=["POST"])
    def history(self, limit=20, conversation_id=None, allowed_company_ids=None):
        """Return one of the user's own conversations, by default the most recent one."""
        if not self._enter_scope("history_read", allowed_company_ids):
            return {"error": _COMPANY_ERROR}
        limit = _bounded_limit(limit, 20, 50)
        workspace = request.env["ai.odoo20.workspace"]
        requested = conversation_id is not None
        if requested:
            conversation_id = _parse_conversation_id(conversation_id)
            if not conversation_id:
                return {"error": "Invalid conversation identifier."}
        else:
            latest = workspace.search(workspace._own_conversation_domain(), limit=1, order="id desc")
            conversation_id = latest.conversation_id or None

        rows = conversation_id and workspace.search_read(
            workspace._own_conversation_domain(conversation_id),
            fields=["prompt", "response", "create_date"],
            limit=limit + 1,
            order="id desc",
        ) or []
        truncated = len(rows) > limit
        rows = rows[:limit]
        rows.reverse()
        if requested and not rows:
            self._audit_event(
                "history_read", "denied", "conversation_not_found_or_not_authorized",
                conversation_id=conversation_id,
            )
        else:
            self._audit_event(
                "history_read", "allowed", "conversation_history_returned",
                conversation_id=conversation_id,
            )
        return {
            "conversation_id": conversation_id,
            "truncated": truncated,
            "messages": [
                {"role": role, "content": content, "created_at": row["create_date"]}
                for row in rows
                for role, content in (
                    ("user", row["prompt"]),
                    ("assistant", row["response"]),
                )
            ],
        }

    @http.route("/ai_odoo20/history/clear", type="jsonrpc", auth="user", methods=["POST"])
    def clear_history(self, conversation_id=None, allowed_company_ids=None):
        """Delete one of the user's own conversations in the active company."""
        if not self._enter_scope("conversation_delete", allowed_company_ids):
            return {"error": _COMPANY_ERROR}
        conversation_id = _parse_conversation_id(conversation_id)
        if not conversation_id:
            return {"deleted": 0}
        workspace = request.env["ai.odoo20.workspace"]
        records = workspace.search(workspace._own_conversation_domain(conversation_id))
        deleted = len(records)
        records.unlink()
        self._audit_event(
            "conversation_delete", "allowed" if deleted else "denied",
            "conversation_deleted" if deleted else "conversation_not_found_or_not_authorized",
            conversation_id=conversation_id,
        )
        return {"deleted": deleted}
