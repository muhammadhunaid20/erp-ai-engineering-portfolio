{
    'name': 'AI Odoo 20 App',
    'author': 'Muhammad Hunaid',
    'version': '20.0.1.1.0',
    'category': 'Productivity',
    'summary': 'AI workspace foundation for Odoo 20',
    'depends': ['base'],
    'data': [
        'security/ir.access.csv',
        'security/ai_odoo20_rules.xml',
        'views/ai_odoo20_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
