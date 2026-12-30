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

API_KEY_NAME = "provider_api_key"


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
    ai_odoo20_api_key = fields.Char(
        string="API key",
        compute="_compute_ai_odoo20_api_key",
        inverse="_inverse_ai_odoo20_api_key",
        help="Write-only. A stored key is never sent back to the browser.",
    )
    # Holds a typed key between the form save and Save/Test Connection. Closed to
    # every group, so it cannot be read over RPC, and emptied once it is stored.
    ai_odoo20_api_key_pending = fields.Char(groups=".")
    ai_odoo20_api_key_configured = fields.Boolean(string="API key is stored", readonly=True)
    ai_odoo20_timeout = fields.Integer(
        string="Request timeout (seconds)",
        default=DEFAULT_TIMEOUT,
        config_parameter="ai_odoo20.timeout",
        help="Maximum time to wait for the provider response. Use a value from 1 to 300 seconds.",
    )

    @api.depends("ai_odoo20_api_key_pending")
    def _compute_ai_odoo20_api_key(self):
        self.ai_odoo20_api_key = False

    def _inverse_ai_odoo20_api_key(self):
        for settings in self:
            if settings.ai_odoo20_api_key:
                settings.sudo().ai_odoo20_api_key_pending = settings.ai_odoo20_api_key
        self.invalidate_recordset(["ai_odoo20_api_key"])

    @api.model
    def get_values(self):
        values = super().get_values()
        values["ai_odoo20_api_key_configured"] = bool(
            self.env["ai.odoo20.credential"]._get_secret(API_KEY_NAME)
        )
        return values

    @api.model
    def _ai_odoo20_saved_target(self):
        """Where the stored key may be sent: it is only valid for this provider and endpoint."""
        icp = self.env["ir.config_parameter"].sudo()
        return (
            icp.get_str("ai_odoo20.llm_provider") or "unconfigured",
            (icp.get_str("ai_odoo20.base_url") or "").strip().rstrip("/"),
        )

    def set_values(self):
        previous_target = self._ai_odoo20_saved_target()
        super().set_values()
        credentials = self.env["ai.odoo20.credential"]
        pending = self.sudo().ai_odoo20_api_key_pending
        if pending:
            credentials._set_secret(API_KEY_NAME, pending)
            self.sudo().ai_odoo20_api_key_pending = False
        elif self._ai_odoo20_saved_target() != previous_target:
            # Never send a key to a different provider or host than it was entered for.
            credentials._set_secret(API_KEY_NAME, False)

    @api.onchange("ai_odoo20_provider")
    def _onchange_ai_odoo20_provider(self):
        defaults = {
            "unconfigured": ("", ""),
            "ollama": (DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_URL),
            "openai": (DEFAULT_OPENAI_MODEL, "https://api.openai.com/v1"),
            "anthropic": (DEFAULT_ANTHROPIC_MODEL, "https://api.anthropic.com"),
        }
        icp = self.env["ir.config_parameter"].sudo()
        if self.ai_odoo20_provider == (icp.get_str("ai_odoo20.llm_provider") or "unconfigured"):
            # Odoo also runs onchanges when the form opens: keep the saved values then.
            model, endpoint = icp.get_str("ai_odoo20.model"), icp.get_str("ai_odoo20.base_url")
        else:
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
        api_key = self.sudo().ai_odoo20_api_key_pending or ""
        if not api_key and (provider_name, endpoint.rstrip("/")) == self._ai_odoo20_saved_target():
            api_key = self.env["ai.odoo20.credential"]._get_secret(API_KEY_NAME)

        if not provider_name or provider_name == "unconfigured":
            raise UserError(_("Select an AI provider before testing the connection."))
        if not model:
            raise UserError(_("Enter the model name before testing the connection."))
        if not endpoint:
            raise UserError(_("Enter the service endpoint before testing the connection."))
        if provider_name in ("openai", "anthropic") and not api_key:
            raise UserError(_("Enter the API key for the selected cloud provider. A stored key is only reused for the provider and endpoint it was saved with."))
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
            "provider_test", "completed", "provider_test_succeeded", request_id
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
