{
    'name': 'EasyBusy Chats',
    'version': '17.0.4.0.0',
    'category': 'Services/Chats',
    'summary': 'Unified messenger inbox in Odoo with contact linking and chat history.',
    'keywords': ['telegram', 'instagram', 'whatsapp', 'viber', 'webchat', 'messenger', 'facebook'],
    'images': ['static/description/banner.gif'],
    'description': """
EasyBusy Chats for Odoo
=======================

EasyBusy Chats adds a dedicated chats workspace to Odoo so teams can manage
customer conversations from multiple messenger channels in one place.

Supported channels
------------------
* Telegram
* WhatsApp
* Viber
* Facebook Messenger
* Instagram
* Website chats

Key features
------------
* Open the EasyBusy chat workspace inside Odoo from a dedicated menu.
* Connect the Odoo company to EasyBusy once with a client ID and secret;
  users are signed in automatically by their email.
* Link chats to existing contacts or create a new contact from a conversation.
* Optionally recognise the contact of a chat automatically from its phone number
  (per-company setting).
* Store linked messenger chats on the partner form.
* Open the original conversation directly from Odoo.
* Restrict access with the dedicated EasyBusy Chats user group.

Getting started
---------------
1. Install the module.
2. Open Settings > EasyBusy Chats and enter the client ID and client secret.
3. Make sure each user's email matches their EasyBusy account.
4. Open the **Chats** menu and start working with linked conversations.
    """,
    'author': 'EasyBusyLLC',
    'license': 'LGPL-3',
    'website': 'https://easy-busy.chat',
    'depends': ['base_setup'],
    'data': [
        'security/easy_busy_chats_security.xml',
        'security/ir.model.access.csv',
        'views/easy_busy_chats_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_partner_views.xml',
        'views/easy_busy_link_contact_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'easy_busy_chats/static/src/**/*',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
