{
    'name': 'Odoo AI 20 App',
    'author': 'Muhammad Hunaid',
    'version': '20.0.1.11.0',
    'category': 'Productivity',
    'summary': 'Plug-and-configure AI assistant for Odoo 20 Community',
    'depends': ['base', 'web'],
    'post_init_hook': 'post_init_hook',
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
