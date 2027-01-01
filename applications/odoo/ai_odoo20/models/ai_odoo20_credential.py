"""Write-only storage for the AI provider credential."""
from odoo import api, fields, models


class AIOdoo20Credential(models.Model):
    """Server-side secret store.

    The model deliberately has no access record and its value is closed to every
    group, so not even a system administrator can read it over RPC. Storage is still
    plaintext in PostgreSQL: protect the database and its backups.
    """
    _name = "ai.odoo20.credential"
    _description = "AI Odoo 20 Provider Credential"

    name = fields.Char(required=True, readonly=True)
    value = fields.Char(readonly=True, groups=".")

    target = fields.Char(
        readonly=True, groups=".",
        help="Provider and endpoint the value was entered for. It is never returned for another one.",
    )

    _name_uniq = models.Constraint("unique (name)", "Credential names must be unique.")

    @api.model
    def _saved_target(self):
        """The configured provider and endpoint."""
        icp = self.env["ir.config_parameter"].sudo()
        return (
            icp.get_str("ai_odoo20.llm_provider") or "unconfigured",
            (icp.get_str("ai_odoo20.base_url") or "").strip().rstrip("/"),
        )

    @api.model
    def _get_secret(self, name):
        """Return the secret only for the target it was entered for.

        The settings form deletes the key when the target changes; this also covers a
        change made directly in System Parameters.
        """
        record = self.sudo().search([("name", "=", name)], limit=1)
        return record.value or "" if record.target == " ".join(self._saved_target()) else ""

    @api.model
    def _set_secret(self, name, value):
        """Store, replace or (for an empty value) delete a secret."""
        record = self.sudo().search([("name", "=", name)], limit=1)
        value = (value or "").strip()
        if not value:
            record.unlink()
        elif record:
            record.write({"value": value, "target": " ".join(self._saved_target())})
        else:
            record.create({"name": name, "value": value, "target": " ".join(self._saved_target())})
