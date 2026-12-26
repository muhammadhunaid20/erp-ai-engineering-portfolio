import { Component, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

let nextMessageId = 1;

export class AIOdoo20Chatbot extends Component {
    static template = "ai_odoo20.Chatbot";

    setup() {
        this.state = proxy({
            isOpen: false,
            prompt: "",
            sending: false,
            loadingHistory: true,
            messages: [{
                id: nextMessageId++,
                role: "assistant",
                content: "Hello! I'm your Odoo AI assistant. Ask me about the ERP data you are authorized to access.",
            }],
        });
        this.loadHistory();
    }

    async loadHistory() {
        try {
            const result = await rpc("/ai_odoo20/history", { limit: 20 });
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
            // Chat remains usable when history is temporarily unavailable.
        } finally {
            this.state.loadingHistory = false;
        }
    }

    toggleChat() {
        this.state.isOpen = !this.state.isOpen;
    }

    onKeydown(event) {
        if (event.key === "Escape" && this.state.isOpen) {
            event.preventDefault();
            this.toggleChat();
            return;
        }
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            this.sendMessage();
        }
    }

    async sendMessage() {
        const prompt = this.state.prompt.trim();
        if (!prompt || this.state.sending) {
            return;
        }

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
            });
            this.state.messages.push({
                id: nextMessageId++,
                role: "assistant",
                content: result.answer || result.error || "The assistant returned an empty response.",
            });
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
