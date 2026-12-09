/** @odoo-module **/

import { Component, onWillStart, onWillDestroy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { getChatCallbacks } from "./chat_callbacks";
import { getSettingsMessage } from "./settings_messages";

export class ChatsClientAction extends Component {

    static props = ["*"];
    static template = "easy_busy_chats.ChatsClientAction";

    setup() {
        const orm = useService("orm");
        const actionService = useService("action");
        const userService = useService("user");
        const notification = useService("notification");
        // Instance returned by `renderChatsApp` (chats.getSelectedMessages(), …).
        let chats = null;
        const intervals = new Set();
        const services = {
            orm,
            action: actionService,
            notification,
            getChatsInstance: () => chats,
        };
        const chatCallbacks = getChatCallbacks({ services });

        const hash = window.location.hash.slice(1);
        // Chat to select: action params (e.g. from the conversation dialog),
        // otherwise the URL hash fragment.
        const getUrlParams = () => {
            const actionParams = this.props.action?.params || {};
            if (actionParams.selectedProvider || actionParams.selectedChatId || actionParams.selectedAccountId) {
                return {
                    selectedAccountId: actionParams.selectedAccountId || null,
                    selectedProvider: actionParams.selectedProvider || null,
                    selectedChatId: actionParams.selectedChatId || null,
                };
            }

            const params = new URLSearchParams(hash);
            return {
                selectedAccountId: params.get("accountid"),
                selectedProvider: params.get("provider"),
                selectedChatId: params.get("chatid"),
            };
        };

        const openSettings = () =>
            actionService.doAction(
                {
                    type: "ir.actions.act_window",
                    name: _t("Settings"),
                    res_model: "res.config.settings",
                    views: [[false, "form"]],
                    target: "inline",
                    context: { module: "easy_busy_chats", bin_size: false },
                },
                { onClose: () => actionService.doAction("reload") }
            );

        const showSettingsMessage = ({ title, description, canOpenSettings }) => {
            const messageContainer = document.getElementById("chat_container_holder_text");
            if (!messageContainer) {
                return;
            }

            const wrapper = document.createElement("div");
            wrapper.className = "o_easy_busy_chats_message";

            const titleElement = document.createElement("p");
            titleElement.className = "o_easy_busy_chats_message_title";
            titleElement.textContent = title;

            const descriptionElement = document.createElement("p");
            descriptionElement.className = "o_easy_busy_chats_message_description";
            descriptionElement.textContent = description;

            wrapper.append(titleElement, descriptionElement);
            if (canOpenSettings) {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "btn btn-primary";
                button.textContent = _t("Open Settings");
                button.addEventListener("click", () => {
                    void openSettings();
                });
                wrapper.append(button);
            }
            messageContainer.replaceChildren(wrapper);
            messageContainer.style.display = "block";
        };

        const processSettingsSetup = (chatSettings) => {
            const message = getSettingsMessage(chatSettings, userService.isAdmin);
            if (message) {
                showSettingsMessage(message);
                return false;
            }
            return true;
        };

        const initializeChat = (chatSettings) => {
            const { selectedProvider, selectedChatId, selectedAccountId } = getUrlParams();
            const interval = setInterval(() => {
                if (window.renderChatsApp) {
                    clearInterval(interval);
                    intervals.delete(interval);

                    try {
                        window.localStorage.setItem('token', chatSettings.accessToken);
                    } catch (error) {
                        console.log(error);
                    }

                    chats = window.renderChatsApp('chat_container_holder', {
                        companyId: chatSettings.companyId,
                        accessToken: chatSettings.accessToken,
                        lang: chatSettings.lang,
                        productType: 'Chat',
                        selectedProvider: selectedProvider,
                        selectedChatId: selectedChatId,
                        selectedAccountId: selectedAccountId,
                        callbacks: chatCallbacks,
                    });

                    const messageContainer = document.getElementById("chat_container_holder_text");
                    if (messageContainer) {
                        messageContainer.replaceChildren();
                        messageContainer.style.display = "none";
                    }
                }
            }, 100);
            intervals.add(interval);
        };

        onWillStart(async () => {
            const chatSettings = await orm.call("easy.busy.chats", "get_settings");

            if (!window.renderChatsApp) {
                const waitInitInterval = setInterval(() => {
                    const container = document.getElementById('chat_container');
                    if (!container) return;

                    clearInterval(waitInitInterval);
                    intervals.delete(waitInitInterval);

                    if (!processSettingsSetup(chatSettings)) return;

                    const script = document.createElement('script');
                    script.src = chatSettings.pluginUrl;
                    script.onload = () => initializeChat(chatSettings);

                    document.head.appendChild(script);
                }, 200);
                intervals.add(waitInitInterval);
            } else {
                if (processSettingsSetup(chatSettings)) {
                    initializeChat(chatSettings);
                }
            }
        });

        onWillDestroy(() => {
            for (const interval of intervals) {
                clearInterval(interval);
            }
            intervals.clear();
            if (typeof chats?.unmount === "function") {
                chats.unmount();
            } else if (window.unmountChatsApp) {
                window.unmountChatsApp('chat_container_holder');
            }
            chats = null;
            //document.querySelector('.o_content').classList.remove('chats-active');
        });
    }
}

registry.category("actions").add("easy_busy_chats.action_chats", ChatsClientAction);
