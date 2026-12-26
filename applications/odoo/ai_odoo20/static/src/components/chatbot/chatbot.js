import { Component, proxy, useEffect, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

let nextMessageId = 1;

export class AIOdoo20Chatbot extends Component {
    static template = "ai_odoo20.Chatbot";

    setup() {
        this.launcherRef = useRef("launcher");
        this.composerRef = useRef("composer");
        this._assistantWasOpened = false;
        this.state = proxy({
            isOpen: false,
            prompt: "",
            sending: false,
            loadingHistory: true,
            historyTruncated: false,
            historyUnavailable: false,
            conversationsError: false,
            conversationId: null,
            conversations: [],
            conversationsTruncated: false,
            showHistory: false,
            messages: [{
                id: nextMessageId++,
                role: "assistant",
                content: "Hello! I'm your Odoo AI assistant. Ask me about the ERP data you are authorized to access.",
            }],
        });
        useEffect(
            () => {
                if (this.state.isOpen) {
                    this._assistantWasOpened = true;
                    this.composerRef.el?.focus();
                } else if (this._assistantWasOpened) {
                    this.launcherRef.el?.focus();
                }
            },
            () => [this.state.isOpen]
        );
        this.loadHistory();
    }

    async loadConversations() {
        try {
            const result = await rpc("/ai_odoo20/conversations", { limit: 20 });
            this.state.conversations = Array.isArray(result.conversations)
                ? result.conversations
                : [];
            this.state.conversationsTruncated = Boolean(result.truncated);
            this.state.conversationsError = false;
        } catch {
            this.state.conversations = [];
            this.state.conversationsTruncated = false;
            this.state.conversationsError = true;
        }
    }

    async selectConversation(conversationId) {
        if (!conversationId || this.state.sending || this.state.loadingHistory) {
            return;
        }
        this.state.showHistory = false;
        this.state.loadingHistory = true;
        this.state.conversationId = conversationId;
        this.state.messages = [];
        try {
            const result = await rpc("/ai_odoo20/history", {
                limit: 20,
                conversation_id: conversationId,
            });
            if (result.error) {
                throw new Error("Conversation history is unavailable");
            }
            this.state.historyTruncated = Boolean(result.truncated);
            this.state.historyUnavailable = false;
            const history = Array.isArray(result.messages) ? result.messages : [];
            this.state.messages = history.map((message) => ({
                id: nextMessageId++,
                role: message.role,
                content: message.content,
            }));
        } catch {
            this.state.conversationId = null;
            this.state.historyTruncated = false;
            this.state.historyUnavailable = true;
            this.state.messages = [{
                id: nextMessageId++,
                role: "assistant",
                content: "This conversation could not be loaded. Please try again.",
            }];
        } finally {
            this.state.loadingHistory = false;
        }
    }

    toggleHistory() {
        this.state.showHistory = !this.state.showHistory;
        if (this.state.showHistory) {
            this.loadConversations();
        }
    }

    async loadHistory() {
        try {
            const result = await rpc("/ai_odoo20/history", { limit: 20 });
            if (result.error) {
                throw new Error("Conversation history is unavailable");
            }
            this.state.conversationId = result.conversation_id || null;
            this.state.historyTruncated = Boolean(result.truncated);
            this.state.historyUnavailable = false;
            const history = Array.isArray(result.messages) ? result.messages : [];
            if (history.length) {
                this.state.messages = [
                    this.state.messages[0],
                    ...history.map((message) => ({
                        id: nextMessageId++,
                        role: message.role,
                        content: message.content,
                    })),
                ];
            }
        } catch {
            this.state.historyTruncated = false;
            this.state.historyUnavailable = true;
            // Chat remains usable when history is temporarily unavailable.
        } finally {
            this.state.loadingHistory = false;
        }
    }

    toggleChat() {
        this.state.isOpen = !this.state.isOpen;
    }

    startNewConversation() {
        // The server creates the UUID on the first message; no browser crypto API required.
        this.state.conversationId = null;
        this.state.historyTruncated = false;
        this.state.historyUnavailable = false;
        this.state.showHistory = false;
        this.state.messages = [{
            id: nextMessageId++,
            role: "assistant",
            content: "New conversation started. Ask me about the Odoo data you are authorized to access.",
        }];
        this.state.prompt = "";
    }

    async clearConversation() {
        const conversationId = this.state.conversationId;
        if (conversationId && !window.confirm(
            "Delete this conversation and all of its stored messages?"
        )) {
            return;
        }
        if (conversationId) {
            try {
                const result = await rpc("/ai_odoo20/history/clear", {
                    conversation_id: conversationId,
                });
                if (!result || result.deleted < 1) {
                    this.state.messages.push({
                        id: nextMessageId++,
                        role: "assistant",
                        content: "This conversation could not be deleted. Please try again.",
                    });
                    return;
                }
            } catch {
                this.state.messages.push({
                    id: nextMessageId++,
                    role: "assistant",
                    content: "This conversation could not be deleted. Please try again.",
                });
                return;
            }
        }
        this.startNewConversation();
        await this.loadConversations();
    }

    onKeydown(event) {
        if (event.key === "Escape" && this.state.showHistory) {
            event.preventDefault();
            this.state.showHistory = false;
            return;
        }
        if (event.key === "Escape" && this.state.isOpen) {
            event.preventDefault();
            this.toggleChat();
            return;
        }
        if (event.key === "Enter" && !event.shiftKey && event.target?.tagName === "TEXTAREA") {
            event.preventDefault();
            this.sendMessage();
        }
    }

    async sendMessage() {
        const prompt = this.state.prompt.trim();
        if (!prompt || this.state.sending) {
            return;
        }
        this.state.showHistory = false;
        this.state.historyUnavailable = false;

        this.state.messages.push({
            id: nextMessageId++,
            role: "user",
            content: prompt,
        });
        this.state.prompt = "";
        this.state.sending = true;

        try {
            const result = await rpc("/ai_odoo20/chat", {
                prompt,
                screen_context: document.title || "",
                conversation_id: this.state.conversationId,
            });
            if (result.conversation_id) {
                this.state.conversationId = result.conversation_id;
            }
            this.state.messages.push({
                id: nextMessageId++,
                role: "assistant",
                content: result.answer || result.error || "The assistant returned an empty response.",
            });
            if (result.answer) {
                this.loadConversations();
            }
        } catch {
            // Do not surface raw RPC/server details in the chat transcript.
            this.state.messages.push({
                id: nextMessageId++,
                role: "assistant",
                content: "AI assistant is temporarily unavailable. Check the provider configuration or contact an administrator.",
            });
        } finally {
            this.state.sending = false;
        }
    }
}

registry.category("main_components").add("ai_odoo20.chatbot", {
    Component: AIOdoo20Chatbot,
});
