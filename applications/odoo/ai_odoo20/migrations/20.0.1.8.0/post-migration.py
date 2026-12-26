"""Provision the RAG table when upgrading an existing Odoo 20 addon."""
from odoo.addons.ai_odoo20.hooks import ensure_knowledge_schema


def migrate(cr, version):
    ensure_knowledge_schema(cr)
