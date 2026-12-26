"""Provision the RAG schema for databases already running addon 20.0.1.8.0.

The original 20.0.1.8.0 migration cannot run for installations that already
recorded that version before the migration was added. A new version ensures
Odoo executes this migration during the next module upgrade.
"""
from odoo.addons.ai_odoo20.hooks import ensure_knowledge_schema


def migrate(cr, version):
    ensure_knowledge_schema(cr)
