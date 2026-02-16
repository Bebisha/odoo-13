{
    'name': 'KG FLAROMAN',
    'version': '13.0.1.0.0',
    'category': 'Extra Tools',
    'summary': 'Customization for FLAROMAN',
    'sequence': '10',
    'license': 'AGPL-3',
    'author': 'Ameen',
    'maintainer': 'KG',
    'website': 'www.klystronglobal.com',
    'depends': ['account','crm', 'sale','percent_field','sale_crm'],
    'data': [
        'security/security_estimation.xml',
        'data/sequence.xml',
        'data/data.xml',

        'data/cron_scheduler_bid_reach.xml',
        'data/cron_mail_template.xml',
        'data/stage_notification.xml',

        'inherited_views/crm_view.xml',
        'inherited_views/res_config_setting.xml',

        'views/end_user_view.xml',
        'views/estimation_view.xml',
        'views/custom_timesheet.xml',
        'views/custom_project_task.xml',
        'views/custom_rfq.xml',
        'views/custom_timesheet_validation.xml',
        'views/flar_product_view.xml',

        'wizard/estimation_wizard.xml',
        'security/ir.model.access.csv',

    ],
    'installable': True,
    'application': False,
    'auto_install': False,

}
