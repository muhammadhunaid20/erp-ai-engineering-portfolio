"""Guided, administrator-only AI provider setup."""
from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .llm_provider import (
    DEFAULT_ANTHROPIC_MODEL,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_OLLAMA_MODEL,
    LLMError,
    get_provider,
)


class AIOdoo20Settings(models.TransientModel):
    _inherit = "res.config.settings"

    ai_odoo20_provider = fields.Selection(
        [
            ("ollama", "Ollama (local / on-premises)"),
            ("openai", "OpenAI"),
            ("anthropic", "Anthropic"),
        ],
        string="AI provider",
        default="ollama",
        config_parameter="ai_odoo20.llm_provider",
    )
    ai_odoo20_model = fields.Char(
        string="Model",
        default=DEFAULT_OLLAMA_MODEL,
        config_parameter="ai_odoo20.model",
    )
    ai_odoo20_endpoint = fields.Char(
        string="Service endpoint",
        default="http://ollama:11434",
        config_parameter="ai_odoo20.base_url",
        help="Enter the service URL reachable from the Odoo server. Ollama uses its base URL; cloud providers use their API base URL.",
    )
    ai_odoo20_api_key = fields.Char(
        string="API key",
        config_parameter="ai_odoo20.api_key",
    )

    @api.onchange("ai_odoo20_provider")
    def _onchange_ai_odoo20_provider(self):
        defaults = {
            "ollama": (DEFAULT_OLLAMA_MODEL, "http://ollama:11434"),
            "openai": (DEFAULT_OPENAI_MODEL, "https://api.openai.com/v1"),
            "anthropic": (DEFAULT_ANTHROPIC_MODEL, "https://api.anthropic.com"),
        }
        model, endpoint = defaults.get(
            self.ai_odoo20_provider, defaults["ollama"]
        )
        self.ai_odoo20_model = model
        self.ai_odoo20_endpoint = endpoint

    def action_ai_odoo20_test_connection(self):
        self.ensure_one()
        provider_name = self.ai_odoo20_provider or "ollama"
        model = (self.ai_odoo20_model or "").strip()
        endpoint = (self.ai_odoo20_endpoint or "").strip()
        api_key = self.ai_odoo20_api_key or ""

        if not model:
            raise UserError(_("Enter the model name before testing the connection."))
        if not endpoint:
            raise UserError(_("Enter the service endpoint before testing the connection."))
        if provider_name in ("openai", "anthropic") and not api_key:
            raise UserError(_("Enter the API key for the selected cloud provider."))

        try:
            provider = get_provider(
                provider_name, api_key, model, base_url=endpoint
            )
            answer = provider.generate(
                "Reply with exactly: AI connection successful.",
                system="This is a short connection test. Do not include any other text.",
            )
        except LLMError as exc:
            raise UserError(_("Connection test failed: %s") % str(exc)) from exc

        if not answer:
            raise UserError(_("The provider responded without a usable answer."))

        # Save only after a successful real inference request.
        self.execute()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("AI connection successful"),
                "message": _("The selected provider and model generated a test response. The configuration has been saved."),
                "type": "success",
                "sticky": False,
            },
        }
