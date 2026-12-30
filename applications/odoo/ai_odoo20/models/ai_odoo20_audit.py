"""Minimal, payload-free audit trail for AI Odoo 20 actions."""

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


class AIOdoo20Audit(models.Model):
    _name = "ai.odoo20.audit"
    _description = "AI Odoo 20 Audit Event"
    _order = "create_date desc, id desc"

    actor_id = fields.Many2one(
        "res.users",
        string="Actor",
        required=True,
        readonly=True,
        default=lambda self: self.env.user,
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        readonly=True,
        default=lambda self: self.env.company,
        index=True,
    )
    project_key = fields.Char(
        string="Project",
        required=True,
        readonly=True,
        default=lambda self: (
            self.env["ir.config_parameter"].sudo().get_str(
                "ai_odoo20.rag_project_key"
            ) or "project_a"
        ),
        index=True,
    )
    action = fields.Selection(
        [
            ("chat", "Chat"),
            ("history_read", "History Read"),
            ("conversation_delete", "Conversation Delete"),
            ("provider_test", "Provider Connection Test"),
            ("generate_response", "Workspace Generate Response"),
        ],
        required=True,
        readonly=True,
        index=True,
    )
    decision = fields.Selection(
        [
            ("allowed", "Allowed"),
            ("completed", "Completed"),
            ("refused", "Refused"),
            ("denied", "Denied"),
            ("error", "Error"),
        ],
        required=True,
        readonly=True,
        index=True,
    )
    reason_code = fields.Char(required=True, readonly=True, index=True)
    request_id = fields.Char(required=True, readonly=True, index=True)
    conversation_id = fields.Char(readonly=True, index=True)
    prompt_version = fields.Char(readonly=True, help="Version of the assistant instructions in use.")
    provider = fields.Char(readonly=True, help="Provider type only; never the endpoint or credential.")
    duration_ms = fields.Integer(string="Duration (ms)", readonly=True, aggregator="avg")

    @api.model
    def _create_event(self, action, decision, reason_code, request_id, conversation_id=None,
                      prompt_version=None, provider=None, duration_ms=0):
        """Create an immutable event as the caller; never accept caller-supplied identity."""
        if not self.env.user.has_group("base.group_user"):
            raise AccessError(_("Only authenticated internal users can generate AI audit events."))
        if action not in dict(self._fields["action"].selection):
            raise ValidationError(_("Unsupported AI audit action."))
        if decision not in dict(self._fields["decision"].selection):
            raise ValidationError(_("Unsupported AI audit decision."))
        if not isinstance(reason_code, str) or not reason_code or len(reason_code) > 80:
            raise ValidationError(_("Invalid AI audit reason code."))
        if not isinstance(request_id, str) or len(request_id) > 36:
            raise ValidationError(_("Invalid AI audit request identifier."))
        return self.sudo().create({
            "actor_id": self.env.uid,
            "company_id": self.env.company.id,
            "project_key": (
                self.env["ir.config_parameter"].sudo().get_str(
                    "ai_odoo20.rag_project_key"
                ) or "project_a"
            ),
            "action": action,
            "decision": decision,
            "reason_code": reason_code,
            "request_id": request_id,
            "conversation_id": conversation_id,
            "prompt_version": prompt_version,
            "provider": provider,
            "duration_ms": duration_ms,
        })
