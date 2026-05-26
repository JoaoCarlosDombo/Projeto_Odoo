# -*- coding: utf-8 -*-
{
    'name': 'Angola - Localização e Faturação Fiscais (AGT)',
    'version': '1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Módulo base para conformidade fiscal AGT, assinatura de faturas e SAF-T (AO).',
    'author': 'Desenvolvedor Joao CArlos',
    'depends':['account', 'base'],
    'data': [
        'security/ir.model.access.csv',
        'data/account_tax_data.xml',
        'views/account_move_views.xml',
        'views/account_tax_views.xml',
        'views/report_invoice_templates.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
