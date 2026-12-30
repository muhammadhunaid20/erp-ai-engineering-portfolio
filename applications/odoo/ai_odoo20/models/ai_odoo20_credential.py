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

    _name_uniq = models.Constraint("unique (name)", "Credential names must be unique.")

    @api.model
    def _get_secret(self, name):
        return self.sudo().search([("name", "=", name)], limit=1).value or ""

    @api.model
    def _set_secret(self, name, value):
        """Store, replace or (for an empty value) delete a secret."""
        record = self.sudo().search([("name", "=", name)], limit=1)
        value = (value or "").strip()
        if not value:
            record.unlink()
        elif record:
            record.value = value
        else:
            record.create({"name": name, "value": value})
