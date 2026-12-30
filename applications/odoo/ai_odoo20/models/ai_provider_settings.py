"""Guided, administrator-only AI provider setup."""
import uuid
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from .llm_provider import (
    DEFAULT_ANTHROPIC_MODEL,
    DEFAULT_TIMEOUT,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OLLAMA_URL,
    LLMError,
    get_provider,
)


class AIOdoo20Settings(models.TransientModel):
    _inherit = "res.config.settings"

    ai_odoo20_provider = fields.Selection(
        [
            ("unconfigured", "Not configured"),
            ("ollama", "Ollama (local / on-premises)"),
            ("openai", "OpenAI"),
            ("anthropic", "Anthropic"),
        ],
        string="AI provider",
        default="unconfigured",
        config_parameter="ai_odoo20.llm_provider",
    )
    ai_odoo20_model = fields.Char(
        string="Model",
        default="",
        config_parameter="ai_odoo20.model",
    )
    ai_odoo20_endpoint = fields.Char(
        string="Service endpoint",
        default="",
        config_parameter="ai_odoo20.base_url",
        help="Enter the service URL reachable from the Odoo server. Ollama uses its base URL; cloud providers use their API base URL.",
    )
    # Deliberately has no config_parameter: Odoo's automatic settings
    # default_get would otherwise return the stored secret to the browser.
    ai_odoo20_api_key = fields.Char(string="API key")
    ai_odoo20_api_key_configured = fields.Boolean(
        string="API key configured",
        default=lambda self: bool(
            self.env["ir.config_parameter"].sudo().get_param("ai_odoo20.api_key")
        ),
        readonly=True,
    )

    def set_values(self):
        super().set_values()
        # Write-only semantics: blank input preserves the existing key, while
        # a newly supplied key is persisted server-side after settings save.
        for record in self:
            if record.ai_odoo20_api_key:
                self.env["ir.config_parameter"].sudo().set_param(
                    "ai_odoo20.api_key", record.ai_odoo20_api_key
                )
    ai_odoo20_timeout = fields.Integer(
        string="Request timeout (seconds)",
        default=DEFAULT_TIMEOUT,
        config_parameter="ai_odoo20.timeout",
        help="Maximum time to wait for the provider response. Use a value from 1 to 300 seconds.",
    )

    @api.onchange("ai_odoo20_provider")
    def _onchange_ai_odoo20_provider(self):
        defaults = {
            "unconfigured": ("", ""),
            "ollama": (DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_URL),
            "openai": (DEFAULT_OPENAI_MODEL, "https://api.openai.com/v1"),
            "anthropic": (DEFAULT_ANTHROPIC_MODEL, "https://api.anthropic.com"),
        }
        model, endpoint = defaults.get(self.ai_odoo20_provider, defaults["unconfigured"])
        self.ai_odoo20_model = model
        self.ai_odoo20_endpoint = endpoint

    def action_ai_odoo20_test_connection(self):
        self.ensure_one()
        if not self.env.user.has_group("base.group_system"):
            raise AccessError(_("Only Odoo system administrators can test or save AI provider settings."))
        provider_name = self.ai_odoo20_provider
        model = (self.ai_odoo20_model or "").strip()
        endpoint = (self.ai_odoo20_endpoint or "").strip()
        api_key = self.ai_odoo20_api_key or ""

        if not provider_name or provider_name == "unconfigured":
            raise UserError(_("Select an AI provider before testing the connection."))
        if not model:
            raise UserError(_("Enter the model name before testing the connection."))
        if not endpoint:
            raise UserError(_("Enter the service endpoint before testing the connection."))
        if provider_name in ("openai", "anthropic") and not api_key:
            raise UserError(_("Enter the API key for the selected cloud provider."))
        if not 1 <= self.ai_odoo20_timeout <= 300:
            raise UserError(_("Set the request timeout to a value from 1 to 300 seconds."))

        request_id = str(uuid.uuid4())
        try:
            provider = get_provider(
                provider_name, api_key, model,
                base_url=endpoint, timeout=self.ai_odoo20_timeout,
            )
            answer = provider.generate(
                "Reply with exactly: AI connection successful.",
                system="This is a short connection test. Do not include any other text.",
            )
        except LLMError as exc:
            self.env["ai.odoo20.audit"]._create_event(
                "provider_test", "error", "provider_test_failed", request_id
            )
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("AI connection test failed"),
                    "message": _("Connection test failed: %s") % str(exc),
                    "type": "warning",
                    "sticky": True,
                },
            }

        if not answer:
            self.env["ai.odoo20.audit"]._create_event(
                "provider_test", "error", "provider_test_empty_response", request_id
            )
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("AI connection test failed"),
                    "message": _("The provider responded without a usable answer."),
                    "type": "warning",
                    "sticky": True,
                },
            }

        # Save only after a successful real inference request.
        self.execute()
        self.env["ai.odoo20.audit"]._create_event(
            "provider_test", "allowed", "provider_test_succeeded", request_id
        )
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
