{
    "name": "AI Odoo 20 Payroll",
    "version": "20.0.1.0.0",
    "category": "Human Resources/Payroll",
    "summary": "Community-compatible payroll engine with country localization support",
    "author": "ERP AI Engineering Portfolio",
    "license": "LGPL-3",
    "depends": ["base", "hr", "account"],
    "data": ["security/payroll_groups.xml", "security/ir.model.access.csv", "views/payroll_views.xml"],
    "application": True,
    "installable": True
}
