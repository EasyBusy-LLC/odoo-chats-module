/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";

/**
 * Maps the result of `easy.busy.chats.get_settings` to the message shown
 * instead of the chats when EasyBusy cannot be opened.
 *
 * Returns `null` when the settings are usable, otherwise
 * `{ title, description, canOpenSettings }`. `canOpenSettings` is only true
 * for administrators, and only when the fix is in the Odoo settings.
 */
export function getSettingsMessage(settings, isAdmin) {
    const error = settings?.error;
    if (!error && settings?.accessToken && settings?.companyId) {
        return null;
    }

    switch (error) {
        case "not_configured":
            return isAdmin
                ? {
                      title: _t("EasyBusy Chats is not configured"),
                      description: _t(
                          "Enter the EasyBusy Client ID and Client Secret in Settings."
                      ),
                      canOpenSettings: true,
                  }
                : {
                      title: _t("EasyBusy Chats is not configured"),
                      description: _t(
                          "Contact your administrator to get access."
                      ),
                      canOpenSettings: false,
                  };
        case "invalid_credentials":
            return isAdmin
                ? {
                      title: _t("EasyBusy rejected the connection keys"),
                      description: _t(
                          "Check the EasyBusy Client ID and Client Secret in Settings."
                      ),
                      canOpenSettings: true,
                  }
                : {
                      title: _t("EasyBusy rejected the connection keys"),
                      description: _t(
                          "Contact your administrator to get access."
                      ),
                      canOpenSettings: false,
                  };
        case "user_not_found":
            return {
                title: _t("EasyBusy user not found"),
                description: _t(
                    "No user with the email %s was found in the connected company. Ask your EasyBusy administrator to add this user or change the email of your Odoo user.",
                    settings.email || ""
                ),
                canOpenSettings: false,
            };
        case "missing_email":
            return {
                title: _t("Your user has no email"),
                description: _t(
                    "Add an email to your Odoo user. It must match the email of your EasyBusy account."
                ),
                canOpenSettings: false,
            };
        case "subscription_limit":
            return {
                title: _t("EasyBusy user limit reached"),
                description: _t(
                    "The EasyBusy plan has no free seats. Ask your administrator to upgrade it."
                ),
                canOpenSettings: false,
            };
        default:
            return {
                title: _t("Failed to load settings"),
                description: _t("EasyBusy Chats settings are unavailable right now."),
                canOpenSettings: false,
            };
    }
}
