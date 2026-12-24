# AI ERP Product Status

This page distinguishes checked implementation evidence from the longer-term product direction. Status reflects the code and README documentation currently present in this repository branch; it is not a production certification.

## At-a-glance

| Product | Confirmed implementation / test evidence | Not yet established |
|---|---|---|
| AI App Odoo 19 | Addon foundation, workspace menu/list/form; static Python/manifest/XML checks | Runtime install, live provider inference, provider setup UI, global chatbot, RAG, MCP, production authorization |
| AI App Odoo 20 | Workspace foundation, Ollama/Anthropic provider abstraction, keyword-routed ORM retrieval with allowlisted fields, current-user access checks and owner record rules | Guided provider setup UI, floating chatbot UI/controller, OpenAI adapter, persistent chat history, streaming, complete RAG/MCP, comprehensive multi-company isolation, production certification; newer chatbot/setup work is on develop, not main |
| AI App ERPNext v15 | Frappe app foundation, AI Workspace, Desk assistant assets, Ollama-compatible chat API, guest rejection and current-document permission check; README reports basic install/API checks | Provider setup UI and multi-provider support, live LLM verification, RAG, MCP, audit/evaluation suite, complete permission matrix and production validation |
| AI App ERPNext v16 | Frappe app foundation, AI Workspace, Desk assistant assets, Ollama-compatible chat API; README reports a local Ollama chat test | Provider setup UI and multi-provider support, clean-install/upgrade validation, full permission matrix, RAG, MCP, audit/evaluation suite and production validation |

## Product-specific notes

### AI App Odoo 19

The current implementation is an early workspace foundation. The README records static checks only; do not describe it as a working AI chatbot or provider-configurable application yet.

### AI App Odoo 20

The code currently on main includes an AI workspace, Ollama/Anthropic provider abstraction, and keyword-routed ERP retrieval through the current user's ORM environment with an allowlist of models and fields. The newer administrator-facing provider setup screen, OpenAI adapter, chatbot controller, and floating chatbot assets are present on develop but have not yet been integrated into main. RAG, MCP, advanced monitoring, provider fallback, persistent chat history, and comprehensive multi-company isolation remain unimplemented or unvalidated.

### AI App ERPNext v15

The current app uses an Ollama-compatible chat endpoint configured through site configuration. The README reports basic installation and API checks. The current-document endpoint checks read permission and passes document identity rather than unrestricted document contents. A native multi-provider setup screen and actual live model response validation are not established.

### AI App ERPNext v16

The current app uses an Ollama-compatible chat endpoint configured through site configuration. The README reports that a local Ollama model was reached. Clean installation from this repository, permission coverage, and the remaining roadmap features still require validation.

## Release gates

Before any product is called production-ready, validate at minimum:

1. Clean install, upgrade, and uninstall on the exact supported ERP version.
2. Provider configuration, secret handling, connection failure, timeout, and real inference.
3. Authenticated-user permission enforcement for every retrieval path, including cross-company and cross-user isolation.
4. Prompt injection and data-exfiltration defenses; no unauthorized SQL, Python, or ERP action execution.
5. Automated tests, audit behavior, dependency/security review, backup/restore, and operational documentation.
6. Compatibility tests against the supported Community/Enterprise or Frappe deployment variants.

Update this matrix only when the corresponding implementation and test evidence exists.
