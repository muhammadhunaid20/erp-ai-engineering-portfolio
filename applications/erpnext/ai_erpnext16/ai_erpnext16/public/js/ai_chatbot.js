(() => {
    if (window.__ai_erpnext_chat_loaded || !window.frappe) return;
    window.__ai_erpnext_chat_loaded = true;

    const button = document.createElement("button");
    button.className = "ai-erp-chat-button";
    button.textContent = "AI";
    button.title = "AI ERPNext Assistant";

    const panel = document.createElement("section");
    panel.className = "ai-erp-chat-panel";
    panel.innerHTML = '<header>AI ERPNext Assistant</header><div class="ai-erp-chat-messages"></div><form><textarea maxlength="4000" placeholder="Ask about this screen..." required></textarea><button type="submit">Send</button></form>';

    document.body.append(button, panel);
    const messages = panel.querySelector(".ai-erp-chat-messages");
    const form = panel.querySelector("form");
    const input = form.querySelector("textarea");

    function addMessage(role, text) {
        const item = document.createElement("p");
        item.className = role;
        item.textContent = text;
        messages.appendChild(item);
        messages.scrollTop = messages.scrollHeight;
    }

    button.addEventListener("click", () => panel.classList.toggle("open"));

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const message = input.value.trim();
        if (!message) return;
        input.value = "";
        addMessage("user", message);

        const route = frappe.get_route ? frappe.get_route() : [];
        const doctype = route[1] || null;
        const name = route[2] || null;

        try {
            const result = await frappe.call({
                method: "ai_erpnext16.api.chat.ask",
                args: { message, doctype, name }
            });
            addMessage("assistant", result.message?.answer || "No answer returned.");
        } catch (error) {
            addMessage("assistant", "Request failed. Access may be denied or the AI provider may be unavailable.");
        }
    });
})();
