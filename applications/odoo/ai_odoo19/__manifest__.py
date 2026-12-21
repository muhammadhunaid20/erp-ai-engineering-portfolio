{
    'name': 'AI Odoo 19 App',
    'author': 'Muhammad Hunaid',
    'version': '19.0.1.0.0',
    'category': 'Productivity',
    'summary': 'AI workspace foundation for Odoo 19',
    'depends': ['base'],
    'data': [
        'security/ir.access.csv',
        'security/ai_odoo19_rules.xml',
        'views/ai_odoo19_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
