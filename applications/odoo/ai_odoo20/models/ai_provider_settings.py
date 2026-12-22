"""Guided, administrator-only AI provider setup."""
from odoo import _, fields, models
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
        help="For Ollama, enter its reachable base URL. For cloud providers, the standard API URL is used unless you enter a compatible endpoint.",
    )
    ai_odoo20_api_key = fields.Char(
        string="API key",
        config_parameter="ai_odoo20.api_key",
    )

    def action_ai_odoo20_test_connection(self):
        self.ensure_one()
        provider_name = self.ai_odoo20_provider or "ollama"
        model = (self.ai_odoo20_model or "").strip()
        endpoint = (self.ai_odoo20_endpoint or "").strip()
        api_key = self.ai_odoo20_api_key or ""

        if not model:
            raise UserError(_("Enter the model name before testing the connection."))
        if provider_name in ("openai", "anthropic") and not api_key:
            raise UserError(_("Enter the API key for the selected cloud provider."))

        options = {}
        if provider_name == "ollama":
            if not endpoint:
                raise UserError(_("Enter the Ollama service endpoint."))
            options["base_url"] = endpoint
        elif endpoint:
            options["base_url"] = endpoint

        try:
            provider = get_provider(provider_name, api_key, model, **options)
            answer = provider.generate(
                "Reply with exactly: AI connection successful.",
                system="This is a short connection test. Do not include any other text.",
            )
        except LLMError as exc:
            raise UserError(_("Connection test failed: %s") % str(exc)) from exc

        if not answer:
            raise UserError(_("The provider responded without a usable answer."))

        # Persist the tested configuration only after a successful model response.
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
