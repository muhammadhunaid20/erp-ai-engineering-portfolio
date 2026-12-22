import json
import logging

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request

from ..models.ai_odoo20_workspace import SYSTEM_PROMPT
from ..models.llm_provider import LLMError

_logger = logging.getLogger(__name__)


class AIOdoo20ChatController(http.Controller):

    @http.route(
        "/ai_odoo20/chat",
        type="jsonrpc",
        auth="user",
        methods=["POST"],
    )
    def chat(self, prompt=None, screen_context=None):
        """Answer a chat prompt using only the authenticated user's ERP access."""
        prompt = (prompt or "").strip()
        if not prompt:
            return {"error": "Please enter a question."}
        if len(prompt) > 4000:
            return {"error": "Please keep each message under 4,000 characters."}

        workspace = request.env["ai.odoo20.workspace"]
        erp_context = workspace._get_authorized_erp_context(prompt)

        screen_context = (screen_context or "").strip()[:160]
        system = SYSTEM_PROMPT
        if screen_context:
            system += "\n\nThe user is currently viewing this Odoo screen: "
            system += screen_context
            system += ". This is navigation context only, not proof of access to a record."
        system += "\n\nAUTHORIZED ERP CONTEXT:\n"
        system += json.dumps(erp_context, default=str)[:12000]

        try:
            provider = workspace._get_llm_provider()
            answer = provider.generate(prompt, system=system)
        except (LLMError, UserError) as exc:
            _logger.warning(
                "AI chat request failed for user_id=%s: %s",
                request.env.uid,
                exc,
            )
            raise UserError("AI assistant is unavailable: %s" % exc) from exc

        return {"answer": answer}
