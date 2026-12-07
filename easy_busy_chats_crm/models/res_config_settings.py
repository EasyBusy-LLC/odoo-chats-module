from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    easy_busy_chat_messages_in_deal_title = fields.Boolean(
        related="company_id.easy_busy_chat_messages_in_deal_title",
        readonly=False,
    )
