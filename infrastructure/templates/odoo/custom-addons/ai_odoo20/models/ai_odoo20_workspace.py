from odoo import models, fields

class AIOdoo20Workspace(models.Model):
    _name = 'ai.odoo20.workspace'
    _description = 'AI Odoo 20 App'

    name = fields.Char(string='Task Name', required=True)
    prompt = fields.Text(string='AI Prompt')
    response = fields.Text(string='AI Response')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('completed', 'Completed'),
    ], default='draft')
