{
    'name': 'AI Odoo 20 App',
    'author': 'Muhammad Hunaid',
    'version': '20.0.1.3.0',
    'category': 'Productivity',
    'summary': 'Conversational AI assistant available throughout the Odoo backend',
    'depends': ['base', 'web'],
    'data': [
        'security/ir.access.csv',
        'views/ai_odoo20_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ai_odoo20/static/src/components/chatbot/chatbot.js',
            'ai_odoo20/static/src/components/chatbot/chatbot.xml',
            'ai_odoo20/static/src/components/chatbot/chatbot.scss',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
