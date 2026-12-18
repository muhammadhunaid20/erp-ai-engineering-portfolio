from odoo import models, fields

class ProjectAAIWorkspace(models.Model):
    _name = 'project.a.ai.workspace'
    _description = 'Project A AI Workspace'

    name = fields.Char(string='Task Name', required=True)
    prompt = fields.Text(string='AI Prompt')
    response = fields.Text(string='AI Response')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('completed', 'Completed'),
    ], default='draft')
