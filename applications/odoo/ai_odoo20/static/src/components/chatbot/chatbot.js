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
            messages: [{
                id: nextMessageId++,
                role: "assistant",
                content: "Hello! I'm your Odoo AI assistant. Ask me about the ERP data you are authorized to access.",
            }],
        });
    }

    toggleChat() {
        this.state.isOpen = !this.state.isOpen;
    }

    onInput(event) {
        this.state.prompt = event.target.value;
    }

    onKeydown(event) {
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
        } catch (error) {
            const message =
                error?.data?.message ||
                error?.message ||
                "The request could not be completed. Check the AI provider configuration.";
            this.state.messages.push({
                id: nextMessageId++,
                role: "assistant",
                content: message,
            });
        } finally {
            this.state.sending = false;
        }
    }
}

registry.category("main_components").add("ai_odoo20.chatbot", {
    Component: AIOdoo20Chatbot,
});
