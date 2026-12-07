{
    'name': 'EasyBusy Chats CRM',
    'version': '17.0.4.2.1',
    'category': 'Sales/CRM',
    'summary': 'Create and merge CRM opportunities directly from EasyBusy chats.',
    'keywords': ['telegram', 'instagram', 'whatsapp', 'viber', 'webchat', 'messenger', 'facebook'],
    'images': ['static/description/banner.gif'],
    'description': """
EasyBusy Chats CRM
==================

EasyBusy Chats CRM extends the EasyBusy chat integration with CRM
opportunity management tools.

Main features
-------------
* Create a CRM opportunity from an EasyBusy conversation.
* Link the opportunity to an existing customer or create a new one.
* Detect possible duplicate opportunities by customer, phone, or email.
* Merge existing opportunities instead of creating duplicates.
* Keep the opportunity creation flow inside the chat panel.
* Optionally use the selected chat messages as the opportunity title.

Dependencies
------------
* ``easy_busy_chats``
* ``crm``
    """,
    'author': 'EasyBusyLLC',
    'license': 'LGPL-3',
    'website': 'https://easy-busy.chat',
    'depends': ['easy_busy_chats', 'crm'],
    'data': [
        'security/ir.model.access.csv',
        'views/easy_busy_create_opportunity_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'installable': True,
    'auto_install': True,
}
