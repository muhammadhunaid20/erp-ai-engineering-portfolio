(() => {
    function initializeChat() {
        if (window.__ai_erpnext_chat_loaded || !window.frappe || !document.body) return false;
        window.__ai_erpnext_chat_loaded = true;

        const button = document.createElement("button");
        button.className = "ai-erp-chat-button";
        button.textContent = "AI";
        button.title = "AI ERPNext Assistant";
        button.setAttribute("aria-label", "Open AI ERPNext Assistant");

        const panel = document.createElement("section");
        panel.className = "ai-erp-chat-panel";

        const header = document.createElement("header");
        header.textContent = "AI ERPNext Assistant";
        const messages = document.createElement("div");
        messages.className = "ai-erp-chat-messages";
        const form = document.createElement("form");
        const input = document.createElement("textarea");
        input.maxLength = 4000;
        input.placeholder = "Ask about this screen...";
        input.required = true;
        const send = document.createElement("button");
        send.type = "submit";
        send.textContent = "Send";
        form.append(input, send);
        panel.append(header, messages, form);
        document.body.append(button, panel);

        function addMessage(role, text) {
            const item = document.createElement("p");
            item.className = role;
            item.textContent = String(text || "");
            messages.appendChild(item);
            messages.scrollTop = messages.scrollHeight;
        }

        button.addEventListener("click", () => panel.classList.toggle("open"));

        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = input.value.trim();
            if (!message) return;
            input.value = "";
            send.disabled = true;
            addMessage("user", message);

            const route = frappe.get_route ? frappe.get_route() : [];
            const isForm = route[0] === "Form" && route[1] && route[2];
            try {
                const result = await frappe.call({
                    method: "ai_erpnext15.api.chat.ask",
                    args: {
                        message,
                        doctype: isForm ? route[1] : null,
                        name: isForm ? route[2] : null
                    }
                });
                addMessage("assistant", result.message?.answer || "No answer returned.");
            } catch (error) {
                addMessage("assistant", error?.message || "Request failed. Check access and AI provider configuration.");
            } finally {
                send.disabled = false;
                input.focus();
            }
        });
        return true;
    }

    if (initializeChat()) return;
    const retryTimer = window.setInterval(() => {
        if (initializeChat()) {
            window.clearInterval(retryTimer);
            document.removeEventListener("DOMContentLoaded", startWhenReady);
            window.removeEventListener("load", startWhenReady);
        }
    }, 250);
    const startWhenReady = () => {
        if (initializeChat()) {
            window.clearInterval(retryTimer);
            document.removeEventListener("DOMContentLoaded", startWhenReady);
            window.removeEventListener("load", startWhenReady);
        }
    };
    document.addEventListener("DOMContentLoaded", startWhenReady);
    window.addEventListener("load", startWhenReady);
})();
