"""Minimal, privacy-preserving audit events for Odoo AI chat requests."""

from odoo import fields, models


class AIOdoo20Audit(models.Model):
    _name = "ai.odoo20.audit"
    _description = "Odoo AI Request Audit"
    _order = "create_date desc, id desc"

    request_id = fields.Char(required=True, readonly=True, index=True)
    user_id = fields.Many2one(
        "res.users", readonly=True, index=True, ondelete="set null"
    )
    company_id = fields.Many2one(
        "res.company", readonly=True, index=True, ondelete="set null"
    )
    event_type = fields.Selection(
        [
            ("greeting", "Greeting"),
            ("erp_chat", "ERP Chat"),
            ("knowledge_chat", "Knowledge Chat"),
            ("report_date", "Reporting Date"),
            ("report_limitation", "Report Limitation"),
            ("payroll_blocked", "Payroll Blocked"),
            ("provider_error", "Provider Error"),
        ],
        required=True,
        readonly=True,
        index=True,
    )
    status = fields.Selection(
        [
            ("success", "Success"),
            ("blocked", "Blocked"),
            ("degraded", "Degraded"),
            ("error", "Error"),
        ],
        required=True,
        readonly=True,
        index=True,
    )
    duration_ms = fields.Integer(readonly=True)

    # Deliberately do not store prompts, model responses, record identifiers,
    # provider secrets, or retrieved business payloads in the audit table.
