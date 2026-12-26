"""Minimal, payload-free audit trail for AI Odoo 20 actions."""

from odoo import fields, models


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
            self.env["ir.config_parameter"].sudo().get_param(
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
        ],
        required=True,
        readonly=True,
        index=True,
    )
    decision = fields.Selection(
        [
            ("allowed", "Allowed"),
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
