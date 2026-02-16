{
    'name': 'Omani Custom',
    'version': '13.0.0.0.0',
    'author': 'Maneesha',
    'website': '',
    'description': """ """,
    'depends': ['base', 'sale'],
    'category': 'General',
    'data': [

          'security/ir.model.access.csv',

         'views/sale_order.xml',

         'reports/reports.xml',

         'reports/omani_report_template.xml',

    ],
    'qweb': [],
    'demo': [
        ],
    'application': True,
    'license': 'OPL-1',
    'price': 299,
    'currency': 'EUR',
    'installable': True,
}
