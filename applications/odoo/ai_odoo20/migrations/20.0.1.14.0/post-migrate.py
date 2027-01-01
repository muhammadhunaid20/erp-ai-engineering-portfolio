"""Bind a stored provider key to the provider and endpoint it is used with."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    credential = api.Environment(cr, SUPERUSER_ID, {})["ai.odoo20.credential"]
    cr.execute(
        "UPDATE ai_odoo20_credential SET target = %s WHERE target IS NULL",
        (" ".join(credential._saved_target()),),
    )
