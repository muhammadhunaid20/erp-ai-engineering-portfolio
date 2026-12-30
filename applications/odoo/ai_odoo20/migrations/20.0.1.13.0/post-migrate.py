"""Move the provider API key out of ir.config_parameter, which administrators can read over RPC."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    parameter = env["ir.config_parameter"].search([("key", "=", "ai_odoo20.api_key")])
    if parameter:
        env["ai.odoo20.credential"]._set_secret("provider_api_key", parameter.value)
        parameter.unlink()
    # The settings form used to store typed keys on its transient rows.
    cr.execute("ALTER TABLE res_config_settings DROP COLUMN IF EXISTS ai_odoo20_api_key")
