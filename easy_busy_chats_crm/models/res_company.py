from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    easy_busy_chat_messages_in_deal_title = fields.Boolean(
        string="Selected messages in deal title",
        default=False,
        help="Selected text messages are added to the deal title, separated by commas. "
             "If the title is too long, it ends with ***** and the rest goes to the notes.",
    )
