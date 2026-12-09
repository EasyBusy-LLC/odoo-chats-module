import logging
import requests

from psycopg2 import IntegrityError

from odoo import _, api, models
from odoo.exceptions import UserError

from .box_jwt import BoxJwt

_logger = logging.getLogger(__name__)

EASY_BUSY_PLUGIN_URL = 'https://chats.easy-busy.cloud/plugin/loader.js'
EASY_BUSY_PLUGIN_AUTH_URL = 'https://api.easy-busy.cloud/chats/v1/plugin/box-edition/auth'

# Mirrors the client-side precedence used in
# static/src/core/web/chat_actions.js (contact.phoneNumber || chat.phoneNumber),
# with defensive spellings so a provider variation does not silently disable
# the automatic linking.
PHONE_PAYLOAD_KEYS = ("phoneNumber", "phone_number", "phone", "contactPhone", "number")

# Error codes returned by get_settings; the client maps each one to a message
# (static/src/core/web/settings_messages.js).
SETTINGS_ERROR_NOT_CONFIGURED = "not_configured"
SETTINGS_ERROR_MISSING_EMAIL = "missing_email"
SETTINGS_ERROR_USER_NOT_FOUND = "user_not_found"
SETTINGS_ERROR_INVALID_CREDENTIALS = "invalid_credentials"
SETTINGS_ERROR_SUBSCRIPTION_LIMIT = "subscription_limit"
SETTINGS_ERROR_UNAVAILABLE = "unavailable"

# English text of ChatsResource.PluginBoxUserNotFound in chats-api. The API
# answers 401 both for this case and for a bad signature, so the message is
# the only way to tell them apart.
EASY_BUSY_AUTH_USER_NOT_FOUND_MESSAGE = "user not found in this company"


class EasyBusyChats(models.Model):
    _name = 'easy.busy.chats'
    _description = 'EasyBusy Chats'

    @api.model
    def get_settings(self):
        if not self.user_has_groups('easy_busy_chats.group_easy_busy_chats_user'):
            return {}

        company = self.env.company.sudo()
        client_id = company.easy_busy_client_id
        client_secret = company.easy_busy_client_secret
        email = self.env.user.email
        if not client_id or not client_secret:
            return {"error": SETTINGS_ERROR_NOT_CONFIGURED}
        if not email:
            return {"error": SETTINGS_ERROR_MISSING_EMAIL}

        try:
            jwt_token = BoxJwt.sign(email, client_secret, 7 * 24 * 60 * 60)
            response = requests.post(
                EASY_BUSY_PLUGIN_AUTH_URL,
                json={"clientId": client_id, "token": jwt_token},
                # The API localises error messages; pin English so the
                # "user not found" message can be recognised below.
                headers={"Accept-Language": "en-US"},
                timeout=10,
            )
        except requests.RequestException as ex:
            _logger.error("EasyBusy box-edition auth request failed for user %s: %s", self.env.user.id, ex)
            return {"error": SETTINGS_ERROR_UNAVAILABLE}

        if not response.ok:
            error = self._easy_busy_auth_error(response)
            _logger.warning(
                "EasyBusy box-edition auth rejected for user %s: HTTP %s %s",
                self.env.user.id, response.status_code, response.text[:500],
            )
            return {"error": error, "email": email}

        try:
            data = response.json() or {}
        except ValueError:
            data = {}
        if not data.get("token") or not data.get("companyId"):
            _logger.error("EasyBusy box-edition auth returned no token for user %s", self.env.user.id)
            return {"error": SETTINGS_ERROR_UNAVAILABLE}

        return {
            "accessToken": data.get("token") or "",
            "companyId": data.get("companyId") or "",
            "pluginUrl": EASY_BUSY_PLUGIN_URL,
            "lang": self.env.context.get("lang", "en_US").replace("_", "-"),
        }

    @api.model
    def _easy_busy_auth_error(self, response):
        try:
            message = str((response.json() or {}).get("error") or "")
        except ValueError:
            message = ""
        status = response.status_code
        if status == 401 and message.strip().lower() == EASY_BUSY_AUTH_USER_NOT_FOUND_MESSAGE:
            return SETTINGS_ERROR_USER_NOT_FOUND
        if status == 403 and message == "subscription_limit":
            return SETTINGS_ERROR_SUBSCRIPTION_LIMIT
        if status in (400, 401, 404):
            # 404: unknown client ID; 401: bad secret or secret not set in EasyBusy.
            return SETTINGS_ERROR_INVALID_CREDENTIALS
        return SETTINGS_ERROR_UNAVAILABLE

    @api.model
    def on_open_chat(self, payload):
        if not self.user_has_groups('easy_busy_chats.group_easy_busy_chats_user'):
            return {"allowed_action_ids": []}

        payload = payload or {}
        chat_data = payload.get("chat") or {}
        contact_data = payload.get("contact") or {}

        provider = (payload.get("provider") or chat_data.get("provider", "")).lower()
        account_id = payload.get("accountId") or chat_data.get("accountId")
        contact_id = (
            contact_data.get("id")
            or chat_data.get("contactId")
            or chat_data.get("id")
        )

        domain = [
            ("provider", "=", provider),
            ("contact_id", "=", contact_id),
        ]
        links = self.env["easy.busy.chat.link"].search(domain, limit=1)
        partner_record = links[:1].partner_id
        auto_linked = False

        if not partner_record:
            # No link yet: optionally recognise the contact by its phone number
            partner_record = self._easy_busy_resolve_unlinked_partner(
                provider, contact_id, chat_data, contact_data,
            )
            auto_linked = bool(partner_record)

        partner_exists = bool(partner_record)

        allowed_action_ids = self._collect_allowed_actions(chat_data, partner_exists)

        if partner_exists:
            extra = {
                "provider": provider,
                "accountId": account_id,
            }
            try:
                with self.env.cr.savepoint():
                    self.env["easy.busy.chat.link"].sudo().upsert_from_payload(
                        partner_record,
                        chat_data,
                        contact_data,
                        extra,
                    )
            except IntegrityError:
                # unique(provider, chat_id, contact_id): the very same link was
                # created concurrently, or upsert_from_payload derived a
                # slightly different contact_id than we did. Not an error here.
                _logger.info(
                    "easy_busy_chats: chat link %s/%s already exists, skipping upsert",
                    provider, contact_id,
                )

        return {
            "allowed_action_ids": allowed_action_ids,
            "contact_exists": partner_exists,
            "contact_partner_id": partner_record.id if partner_record else False,
            "contact_partner_name": partner_record.display_name if partner_record else False,
            "contact_auto_linked": auto_linked,
        }

    @api.model
    def _get_chat_link_domain(self, payload):
        """Links of the chat contact in ``payload`` (``chat``, ``contact``,
        ``provider``), or False when it can't be identified."""
        payload = payload or {}
        chat_data = payload.get("chat") or {}
        contact_data = payload.get("contact") or {}
        provider = payload.get("provider") or chat_data.get("provider")
        contact_id = (
            contact_data.get("id")
            or chat_data.get("contactId")
            or chat_data.get("id")
        )
        if not provider or not contact_id:
            return False
        return [
            ("provider", "=", str(provider).lower()),
            ("contact_id", "=", contact_id),
        ]

    @api.model
    def link_chat_to_partner(self, partner_id, payload):
        """Link a chat created in the chats plugin (``onChatCreated`` payload:
        ``chat``, ``contact``, ``provider``, ``accountId``) to a contact."""
        if not self.user_has_groups('easy_busy_chats.group_easy_busy_chats_user'):
            raise UserError(_("You are not allowed to link chats to contacts."))
        payload = payload or {}
        chat_data = payload.get("chat") or {}
        contact_data = payload.get("contact") or {}
        provider = str(payload.get("provider") or chat_data.get("provider") or "").lower()
        chat_id = chat_data.get("id")
        if not provider or not chat_id:
            return {"status": "invalid"}

        partner = self.env["res.partner"].browse(int(partner_id)).exists()
        if not partner:
            return {"status": "invalid"}
        partner.check_access_rights("write")
        partner.check_access_rule("write")

        Link = self.env["easy.busy.chat.link"]
        contact_id = contact_data.get("id", chat_id)
        existing = Link.search(
            [
                ("provider", "=", provider),
                ("chat_id", "=", chat_id),
                ("contact_id", "=", contact_id),
            ],
            limit=1,
        )
        if existing and existing.partner_id != partner:
            # Already linked to another contact: keep that link untouched.
            return {
                "status": "linked_elsewhere",
                "link_id": existing.id,
                "partner_name": existing.partner_id.display_name,
            }
        Link.upsert_from_payload(
            partner,
            chat_data,
            contact_data,
            {"provider": provider, "accountId": payload.get("accountId")},
        )
        link = Link.search(
            [
                ("partner_id", "=", partner.id),
                ("provider", "=", provider),
                ("chat_id", "=", chat_id),
            ],
            limit=1,
        )
        if not link:
            return {"status": "invalid"}
        return {"status": "linked", "link_id": link.id, "partner_name": partner.display_name}

    @api.model
    def unlink_chat_contact(self, payload):
        """Remove the links between the chat contact and Odoo contacts."""
        if not self.user_has_groups('easy_busy_chats.group_easy_busy_chats_user'):
            raise UserError(_("You are not allowed to unlink chat contacts."))
        domain = self._get_chat_link_domain(payload)
        if not domain:
            return False
        self.env["easy.busy.chat.link"].search(domain).unlink()
        return True

    def _collect_allowed_actions(self, chat_data, partner_exists):
        # "contact" is the select grouping the contact actions below.
        allowed_action_ids = ["contact"]
        if partner_exists:
            allowed_action_ids.extend(["view_contact", "unlink_contact"])
        else:
            allowed_action_ids.extend(["create_contact", "link_contact"])
        return allowed_action_ids

    def _easy_busy_resolve_unlinked_partner(self, provider, contact_id, chat_data, contact_data):
        """Contact an unlinked chat should be attached to, if any.

        Returns an empty res.partner recordset unless the company setting
        ``easy_busy_auto_link_partner_by_phone`` is enabled and exactly one
        existing contact owns the phone number reported by the messenger.
        """
        partner_model = self.env["res.partner"]
        company = self.env.company
        if not company.sudo().easy_busy_auto_link_partner_by_phone:
            return partner_model
        if not contact_id:
            # without a contact_id we cannot build a stable chat link key
            return partner_model

        number = self._easy_busy_extract_phone(chat_data, contact_data)
        if not number:
            # group chats, channels, or providers that hide the number
            return partner_model

        partner = partner_model._easy_busy_find_partner_by_phone(number, company=company)
        if partner:
            _logger.info(
                "easy_busy_chats: linking chat %s/%s to contact %s found by phone %s",
                provider, contact_id, partner.id, number,
            )
        return partner

    @staticmethod
    def _easy_busy_extract_phone(chat_data, contact_data):
        for source in (contact_data or {}, chat_data or {}):
            if not isinstance(source, dict):
                continue
            for key in PHONE_PAYLOAD_KEYS:
                value = source.get(key)
                if isinstance(value, bool):
                    # isinstance(True, int) is True in Python
                    continue
                if isinstance(value, (int, float)):
                    value = str(int(value))
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return ""
